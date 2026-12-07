#!/usr/bin/env node
// a11y.mjs: run axe-core against pages at mobile and desktop widths with the WCAG 2.2 A/AA
// rule set, plus two checks axe leaves out (focus visible on Tab, page usable at 200% text).
// Automated checks find roughly a third of WCAG issues; the rest is the manual list in
// references/accessibility.md.
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { parseArgs } from 'node:util'
import { loadPlaywright, resolveFromCwd, VIEWPORTS, mdTable, loadUrlMap, rebase } from './lib.mjs'

const HELP = `Usage: node a11y.mjs (--url <url> ... | --inventory <inventory.json>) --out <dir> [options]

Options
  --url <url>            Page to check (repeat for several)
  --inventory <file>     Check pages from a crawl.mjs inventory (status < 400)
  --base <url>           Rewrite inventory URLs onto this origin (check the new build)
  --map <csv>            old,new URL map used with --base for pages that moved
  --max <n>              Page limit (default: 10)
  --viewports <list>     Comma list of mobile,tablet,desktop (default: mobile,desktop)
  --out <dir>            Output folder for a11y-report.md and a11y.json
  -h, --help             Show this help

Needs Playwright and axe-core in the current folder: npm i -D playwright axe-core
Exit code 1 if any page has a critical or serious violation.`

const { values: opt } = parseArgs({
  options: {
    url: { type: 'string', multiple: true },
    inventory: { type: 'string' },
    base: { type: 'string' },
    map: { type: 'string' },
    max: { type: 'string', default: '10' },
    viewports: { type: 'string', default: 'mobile,desktop' },
    out: { type: 'string' },
    help: { type: 'boolean', short: 'h' },
  },
})
if (opt.help || !opt.out || (!opt.url && !opt.inventory)) { console.log(HELP); process.exit(opt.help ? 0 : 2) }

const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']

async function targets() {
  let urls = opt.url ?? []
  if (opt.inventory) {
    const inv = JSON.parse(await readFile(opt.inventory, 'utf8'))
    urls = urls.concat(inv.pages.filter((p) => p.status < 400).map((p) => p.url))
  }
  if (opt.base) { const map = await loadUrlMap(opt.map); urls = urls.map((u) => rebase(u, opt.base, map)) }
  return [...new Set(urls)].slice(0, Number(opt.max))
}

// Runs in the page: Tab through the first 25 stops and report those with no visible focus change.
async function focusCheck(page) {
  const missing = []
  for (let i = 0; i < 25; i++) {
    await page.keyboard.press('Tab')
    const r = await page.evaluate(() => {
      const el = document.activeElement
      if (!el || el === document.body) return null
      const cs = getComputedStyle(el)
      const visible = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none'
      const label = (el.getAttribute('aria-label') || el.innerText || el.getAttribute('name') || el.tagName).trim().slice(0, 40)
      return { visible, label: `${el.tagName.toLowerCase()} "${label}"` }
    })
    if (!r) break
    if (!r.visible) missing.push(r.label)
  }
  return [...new Set(missing)]
}

async function main() {
  let axePath
  try { axePath = resolveFromCwd('axe-core/axe.min.js') } catch {
    console.error('axe-core not found in this folder. Run: npm i -D axe-core'); process.exit(2)
  }
  await mkdir(opt.out, { recursive: true })
  const names = opt.viewports.split(',').map((s) => s.trim()).filter((s) => VIEWPORTS[s])
  const { chromium } = loadPlaywright()
  const browser = await chromium.launch()
  const results = []
  for (const url of await targets()) {
    for (const vp of names) {
      const context = await browser.newContext({ ...VIEWPORTS[vp], reducedMotion: 'reduce' })
      const page = await context.newPage()
      try {
        await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 })
        await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => {})
        await page.addScriptTag({ path: axePath })
        const axe = await page.evaluate(async (tags) => {
          const r = await window.axe.run(document, { runOnly: { type: 'tag', values: tags }, resultTypes: ['violations', 'incomplete'] })
          const slim = (v) => ({ id: v.id, impact: v.impact, help: v.help, helpUrl: v.helpUrl, nodes: v.nodes.length, targets: v.nodes.slice(0, 3).map((n) => n.target.join(' ')) })
          return { violations: r.violations.map(slim), incomplete: r.incomplete.map(slim) }
        }, TAGS)
        // 1.4.4 Resize text: double the root font size and look for horizontal overflow.
        const overflowAt200 = await page.evaluate(() => {
          document.documentElement.style.fontSize = '200%'
          const over = document.documentElement.scrollWidth > window.innerWidth + 1
          document.documentElement.style.fontSize = ''
          return over
        })
        const noFocus = vp === 'desktop' ? await focusCheck(page) : []
        results.push({ url, viewport: vp, ...axe, overflowAt200, noFocus })
        const bad = axe.violations.filter((v) => ['critical', 'serious'].includes(v.impact)).length
        console.log(`${vp.padEnd(7)} ${axe.violations.length} violations (${bad} critical/serious), ${axe.incomplete.length} to review  ${url}`)
      } catch (e) {
        console.warn(`${vp.padEnd(7)} FAILED ${url}: ${e.message.split('\n')[0]}`)
      }
      await context.close()
    }
  }
  await browser.close()

  const md = ['# Accessibility check (WCAG 2.2 A/AA, automated part)', '',
    `axe-core ${JSON.parse(await readFile(path.join(path.dirname(axePath), 'package.json'), 'utf8')).version}, tags ${TAGS.join(', ')}. ` +
    'Automated rules catch only part of WCAG; finish with the manual checklist.', '']
  const rows = results.map((r) => [new URL(r.url).pathname, r.viewport,
    r.violations.filter((v) => ['critical', 'serious'].includes(v.impact)).length, r.violations.length, r.incomplete.length,
    r.overflowAt200 ? 'overflows' : 'ok', r.viewport === 'desktop' ? (r.noFocus.length ? `${r.noFocus.length} without visible focus` : 'ok') : '-'])
  md.push(mdTable(['Page', 'Viewport', 'Critical/serious', 'All violations', 'Needs review', 'Text at 200%', 'Focus (Tab)'], rows), '')
  for (const r of results) {
    if (!r.violations.length && !r.noFocus.length && !r.overflowAt200) continue
    md.push(`## ${new URL(r.url).pathname} (${r.viewport})`, '')
    for (const v of r.violations) md.push(`- **${v.impact}** \`${v.id}\`: ${v.help} (${v.nodes} element(s), e.g. \`${v.targets[0] ?? ''}\`) ${v.helpUrl}`)
    if (r.overflowAt200) md.push('- Horizontal scroll appears when text is doubled (1.4.4 / 1.4.10).')
    for (const f of r.noFocus) md.push(`- No visible focus indicator: ${f} (2.4.7)`)
    md.push('')
  }
  await writeFile(path.join(opt.out, 'a11y-report.md'), md.join('\n'))
  await writeFile(path.join(opt.out, 'a11y.json'), JSON.stringify(results, null, 2))
  console.log(`\nWrote ${path.join(opt.out, 'a11y-report.md')}`)
  const fails = results.some((r) => r.violations.some((v) => ['critical', 'serious'].includes(v.impact)))
  process.exit(fails ? 1 : 0)
}

main().catch((e) => { console.error(e); process.exit(2) })
