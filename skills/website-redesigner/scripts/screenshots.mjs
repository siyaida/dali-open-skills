#!/usr/bin/env node
// screenshots.mjs: full-page screenshots at mobile, tablet and desktop widths,
// for the before/after evidence. Animations are frozen and lazy images loaded first.
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { parseArgs } from 'node:util'
import { loadPlaywright, slugFromUrl, sleep, VIEWPORTS, loadUrlMap, rebase } from './lib.mjs'

const HELP = `Usage: node screenshots.mjs (--url <url> ... | --inventory <inventory.json>) --out <dir> [options]

Options
  --url <url>            A page to capture (repeat for several)
  --inventory <file>     Use the pages in a crawl.mjs inventory (status < 400)
  --map <csv>            old,new URL map used with --base for pages that moved
  --base <url>           Rewrite inventory URLs onto this origin (e.g. http://localhost:4321)
  --max <n>              Page limit (default: 10)
  --out <dir>            Output folder (e.g. redesign/evidence/before/shots)
  --viewports <list>     Comma list of mobile,tablet,desktop (default: all three)
  --delay <ms>           Pause between pages on a remote site (default: 1500)
  --no-full-page         Capture the first screen only
  -h, --help             Show this help

Writes <slug>__<viewport>.png and manifest.json. Needs Playwright in the current folder.`

const { values: opt } = parseArgs({
  options: {
    url: { type: 'string', multiple: true },
    inventory: { type: 'string' },
    base: { type: 'string' },
    map: { type: 'string' },
    max: { type: 'string', default: '10' },
    out: { type: 'string' },
    viewports: { type: 'string', default: 'mobile,tablet,desktop' },
    delay: { type: 'string', default: '1500' },
    'no-full-page': { type: 'boolean', default: false },
    help: { type: 'boolean', short: 'h' },
  },
})
if (opt.help || !opt.out || (!opt.url && !opt.inventory)) { console.log(HELP); process.exit(opt.help ? 0 : 2) }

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
  const urls = await targets()
  const names = opt.viewports.split(',').map((s) => s.trim()).filter((s) => VIEWPORTS[s])
  await mkdir(opt.out, { recursive: true })
  const { chromium } = loadPlaywright()
  const browser = await chromium.launch()
  const manifest = []
  const local = (u) => /^(localhost|127\.0\.0\.1|\[::1\])$/.test(new URL(u).hostname)
  for (const [i, url] of urls.entries()) {
    if (i && !local(url)) await sleep(Number(opt.delay))
    const entry = { url, files: {} }
    for (const name of names) {
      const context = await browser.newContext({ ...VIEWPORTS[name], reducedMotion: 'reduce' })
      const page = await context.newPage()
      try {
        await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 })
        await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => {})
        // Scroll to the bottom and back so lazy images load before the capture.
        await page.evaluate(async () => {
          for (let y = 0; y < document.body.scrollHeight; y += innerHeight / 2) {
            scrollTo(0, y)
            await new Promise((r) => setTimeout(r, 120))
          }
          scrollTo(0, 0)
        })
        await page.waitForTimeout(500)
        const file = `${slugFromUrl(url)}__${name}.png`
        await page.screenshot({ path: path.join(opt.out, file), fullPage: !opt['no-full-page'], animations: 'disabled' })
        entry.files[name] = file
        console.log(`${name.padEnd(7)} ${url} -> ${file}`)
      } catch (e) {
        entry.files[name] = null
        console.warn(`${name.padEnd(7)} ${url} FAILED: ${e.message.split('\n')[0]}`)
      }
      await context.close()
    }
    manifest.push(entry)
  }
  await browser.close()
  await writeFile(path.join(opt.out, 'manifest.json'), JSON.stringify(manifest, null, 2))
  console.log(`Wrote ${manifest.length} pages x ${names.length} viewports to ${opt.out}`)
}

main().catch((e) => { console.error(e); process.exit(2) })
