#!/usr/bin/env node
// evidence.mjs: build the before/after report from screenshots.mjs and lighthouse.mjs
// output. Pages are paired by path ("/services.html" pairs with "/services/").
import { existsSync } from 'node:fs'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { parseArgs } from 'node:util'
import { matchKey, mdTable, loadUrlMap } from './lib.mjs'

const HELP = `Usage: node evidence.mjs --before <dir> --after <dir> --out <dir> [--map url-map.csv]

  --before <dir>   Folder with shots/ and lighthouse/ for the current site
  --after <dir>    Same for the redesign (local preview or deploy preview)
  --out <dir>      Where report.md and report.html go (images are linked, not copied)
  --map <csv>      Optional old,new path pairs for pages whose URL changed
  -h, --help       Show this help`

const { values: opt } = parseArgs({
  options: {
    before: { type: 'string' }, after: { type: 'string' }, out: { type: 'string' },
    map: { type: 'string' }, help: { type: 'boolean', short: 'h' },
  },
})
if (opt.help || !opt.before || !opt.after || !opt.out) { console.log(HELP); process.exit(opt.help ? 0 : 2) }

const readJson = async (f, fallback) => (existsSync(f) ? JSON.parse(await readFile(f, 'utf8')) : fallback)

const fmtMs = (v) => (v == null ? '' : `${(v / 1000).toFixed(2)} s`)
const delta = (b, a, higherIsBetter = true, unit = '') => {
  if (b == null || a == null) return ''
  const d = a - b
  // Compare at display precision, so a 0.3 ms jitter shows as "=" rather than "▼ +0.00 s".
  const shown = unit === 's' ? Number((d / 1000).toFixed(2)) : unit === 'ms' ? Math.round(d) : Number(d.toFixed(3))
  if (shown === 0) return '='
  const good = higherIsBetter ? d > 0 : d < 0
  return `${good ? '▲' : '▼'} ${d > 0 ? '+' : ''}${unit === 's' ? shown.toFixed(2) + ' s' : unit === 'ms' ? shown + ' ms' : shown}`
}

async function main() {
  await mkdir(opt.out, { recursive: true })
  const map = await loadUrlMap(opt.map)
  const keyOf = (url) => { const k = matchKey(url); return map.has(k) ? matchKey(map.get(k)) : k }
  const lhB = await readJson(path.join(opt.before, 'lighthouse', 'summary.json'), [])
  const lhA = await readJson(path.join(opt.after, 'lighthouse', 'summary.json'), [])
  const shB = await readJson(path.join(opt.before, 'shots', 'manifest.json'), [])
  const shA = await readJson(path.join(opt.after, 'shots', 'manifest.json'), [])
  const rel = (p) => path.relative(opt.out, p).split(path.sep).join('/')

  const md = ['# Before and after', '', `Generated ${new Date().toISOString().slice(0, 10)}.`, '']
  md.push('## Lighthouse (median run)', '')
  const rows = []
  for (const b of lhB) {
    const a = lhA.find((x) => x.formFactor === b.formFactor && matchKey(x.url) === keyOf(b.url))
    const page = new URL(b.url).pathname
    for (const c of ['performance', 'accessibility', 'best-practices', 'seo']) {
      rows.push([page, b.formFactor, c, b.scores[c], a?.scores[c] ?? 'n/a', delta(b.scores[c], a?.scores[c])])
    }
    rows.push([page, b.formFactor, 'LCP', fmtMs(b.metrics.LCP), fmtMs(a?.metrics.LCP), delta(b.metrics.LCP, a?.metrics.LCP, false, 's')])
    rows.push([page, b.formFactor, 'CLS', b.metrics.CLS?.toFixed(3), a?.metrics.CLS?.toFixed(3), delta(b.metrics.CLS, a?.metrics.CLS, false)])
    rows.push([page, b.formFactor, 'TBT', `${Math.round(b.metrics.TBT ?? 0)} ms`, a ? `${Math.round(a.metrics.TBT ?? 0)} ms` : 'n/a', delta(b.metrics.TBT, a?.metrics.TBT, false, 'ms')])
  }
  md.push(rows.length ? mdTable(['Page', 'Form factor', 'Metric', 'Before', 'After', 'Change'], rows) : '_No Lighthouse summaries found._', '')

  md.push('## Screenshots', '')
  const html = []
  for (const b of shB) {
    const a = shA.find((x) => matchKey(x.url) === keyOf(b.url))
    md.push(`### ${new URL(b.url).pathname}`, '', `Before: ${b.url}  `, `After: ${a?.url ?? '(no matching page)'}`, '')
    const cells = []
    for (const vp of Object.keys(b.files)) {
      const bf = b.files[vp] && rel(path.join(opt.before, 'shots', b.files[vp]))
      const af = a?.files[vp] && rel(path.join(opt.after, 'shots', a.files[vp]))
      md.push(`- ${vp}: [before](${bf ?? ''}) · [after](${af ?? ''})`)
      cells.push(`<tr><th>${vp}</th><td>${bf ? `<img src="${bf}" alt="Before, ${vp}">` : ''}</td><td>${af ? `<img src="${af}" alt="After, ${vp}">` : ''}</td></tr>`)
    }
    md.push('')
    html.push(`<h2>${new URL(b.url).pathname}</h2><table><tr><th></th><th>Before</th><th>After</th></tr>${cells.join('')}</table>`)
  }
  const unmatched = shA.filter((a) => !shB.some((b) => keyOf(b.url) === matchKey(a.url)))
  if (unmatched.length) md.push('New pages without a "before":', ...unmatched.map((u) => `- ${u.url}`), '')

  await writeFile(path.join(opt.out, 'report.md'), md.join('\n'))
  await writeFile(path.join(opt.out, 'report.html'), `<!doctype html><html lang="en"><meta charset="utf-8"><title>Before and after</title>
<style>body{font:15px/1.5 system-ui,sans-serif;margin:2rem;max-width:1400px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:.5rem;vertical-align:top}img{max-width:100%;height:auto;display:block}</style>
<h1>Before and after</h1><p>Scores and metrics: see report.md.</p>${html.join('\n')}</html>`)
  console.log(`Wrote ${path.join(opt.out, 'report.md')} and report.html (${lhB.length} Lighthouse rows, ${shB.length} screenshot pages)`)
}

main().catch((e) => { console.error(e); process.exit(2) })
