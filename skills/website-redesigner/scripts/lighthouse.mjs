#!/usr/bin/env node
// lighthouse.mjs: run Lighthouse on a set of pages (mobile and/or desktop), keep the
// median run per page, and write summary.json for evidence.mjs.
import { existsSync } from 'node:fs'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { spawnSync } from 'node:child_process'
import { parseArgs } from 'node:util'
import { requireFromCwd, resolveFromCwd, slugFromUrl, mdTable, loadUrlMap, rebase } from './lib.mjs'

const HELP = `Usage: node lighthouse.mjs (--url <url> ... | --inventory <inventory.json>) --out <dir> [options]

Options
  --url <url>            Page to audit (repeat for several)
  --inventory <file>     Audit pages from a crawl.mjs inventory (status < 400)
  --map <csv>            old,new URL map used with --base for pages that moved
  --base <url>           Rewrite inventory URLs onto this origin (audit the new build)
  --max <n>              Page limit (default: 5; Lighthouse is slow)
  --form-factor <f>      mobile | desktop | both (default: both)
  --runs <n>             Runs per page and form factor; the median performance run is kept (default: 3)
  --out <dir>            Output folder (e.g. redesign/evidence/before/lighthouse)
  --chrome-path <file>   Chrome or Chromium to use. Default: CHROME_PATH, else Playwright's Chromium
  -h, --help             Show this help

Needs Lighthouse in the current folder (npm i -D lighthouse) or uses npx lighthouse@13.
Lighthouse 13 needs Node 22.19+. Audit the old and new site with the same machine, browser and
settings, or the comparison means little.`

const { values: opt } = parseArgs({
  options: {
    url: { type: 'string', multiple: true },
    inventory: { type: 'string' },
    base: { type: 'string' },
    map: { type: 'string' },
    max: { type: 'string', default: '5' },
    'form-factor': { type: 'string', default: 'both' },
    runs: { type: 'string', default: '3' },
    out: { type: 'string' },
    'chrome-path': { type: 'string' },
    help: { type: 'boolean', short: 'h' },
  },
})
if (opt.help || !opt.out || (!opt.url && !opt.inventory)) { console.log(HELP); process.exit(opt.help ? 0 : 2) }

const CATEGORIES = ['performance', 'accessibility', 'best-practices', 'seo']
const METRICS = {
  LCP: 'largest-contentful-paint', CLS: 'cumulative-layout-shift', TBT: 'total-blocking-time',
  FCP: 'first-contentful-paint', SI: 'speed-index',
}

function lighthouseCommand() {
  try { return [process.execPath, [resolveFromCwd('lighthouse/cli/index.js')], false] } catch { /* fall back */ }
  return ['npx', ['--yes', 'lighthouse@13.7.0'], process.platform === 'win32']
}

function chromePath() {
  if (opt['chrome-path']) return opt['chrome-path']
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH
  try {
    const p = requireFromCwd('playwright').chromium.executablePath()
    if (existsSync(p)) return p
  } catch { /* none */ }
  return undefined // let chrome-launcher find an installed Chrome
}

async function targets() {
  let urls = opt.url ?? []
  if (opt.inventory) {
    const inv = JSON.parse(await readFile(opt.inventory, 'utf8'))
    urls = urls.concat(inv.pages.filter((p) => p.status < 400).map((p) => p.url))
  }
  if (opt.base) { const map = await loadUrlMap(opt.map); urls = urls.map((u) => rebase(u, opt.base, map)) }
  return [...new Set(urls)].slice(0, Number(opt.max))
}

async function main() {
  await mkdir(opt.out, { recursive: true })
  const [cmd, baseArgs, shell] = lighthouseCommand()
  const env = { ...process.env }
  const chrome = chromePath()
  if (chrome) env.CHROME_PATH = chrome
  const factors = opt['form-factor'] === 'both' ? ['mobile', 'desktop'] : [opt['form-factor']]
  const runs = Math.max(1, Number(opt.runs))
  const summary = []

  for (const url of await targets()) {
    for (const ff of factors) {
      const results = []
      for (let r = 1; r <= runs; r++) {
        const file = path.join(opt.out, `${slugFromUrl(url)}__${ff}__run${r}.json`)
        const args = [
          ...baseArgs, url,
          '--output=json', `--output-path=${file}`,
          `--only-categories=${CATEGORIES.join(',')}`,
          '--quiet', '--chrome-flags=--headless=new',
          ...(ff === 'desktop' ? ['--preset=desktop'] : ['--form-factor=mobile']),
        ]
        const res = spawnSync(cmd, args, { env, stdio: ['ignore', 'ignore', 'pipe'], shell, encoding: 'utf8' })
        if (res.status !== 0 || !existsSync(file)) {
          console.warn(`FAILED ${ff} ${url} (run ${r}): ${(res.stderr || res.error?.message || '').split('\n').slice(-3).join(' ')}`)
          continue
        }
        const lhr = JSON.parse(await readFile(file, 'utf8'))
        const scores = Object.fromEntries(CATEGORIES.map((c) => [c, lhr.categories[c]?.score == null ? null : Math.round(lhr.categories[c].score * 100)]))
        const metrics = Object.fromEntries(Object.entries(METRICS).map(([k, id]) => [k, lhr.audits[id]?.numericValue ?? null]))
        results.push({ file: path.basename(file), scores, metrics, lighthouseVersion: lhr.lighthouseVersion })
        console.log(`${ff.padEnd(7)} run ${r}  perf ${scores.performance}  a11y ${scores.accessibility}  bp ${scores['best-practices']}  seo ${scores.seo}  ${url}`)
      }
      if (!results.length) continue
      results.sort((a, b) => (a.scores.performance ?? 0) - (b.scores.performance ?? 0))
      const median = results[Math.floor(results.length / 2)]
      summary.push({ url, formFactor: ff, runs: results.length, ...median })
    }
  }

  await writeFile(path.join(opt.out, 'summary.json'), JSON.stringify(summary, null, 2))
  const fmt = (ms) => (ms == null ? '' : `${(ms / 1000).toFixed(2)} s`)
  console.log('\n' + mdTable(
    ['Page', 'Form factor', 'Perf', 'A11y', 'BP', 'SEO', 'LCP', 'CLS', 'TBT'],
    summary.map((s) => [new URL(s.url).pathname, s.formFactor, s.scores.performance, s.scores.accessibility,
      s.scores['best-practices'], s.scores.seo, fmt(s.metrics.LCP), s.metrics.CLS?.toFixed(3), `${Math.round(s.metrics.TBT ?? 0)} ms`]),
  ))
  process.exit(summary.length ? 0 : 1)
}

main().catch((e) => { console.error(e); process.exit(2) })
