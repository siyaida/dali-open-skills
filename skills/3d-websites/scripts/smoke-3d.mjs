#!/usr/bin/env node
// smoke-3d.mjs: headless QA for a page with a WebGL/WebGPU canvas.
// Checks, at three viewports: console errors, canvas present and not blank,
// JS weight, the reduced-motion still frame, and the no-3D fallback.
// Needs Node 20+ and Playwright installed in the CURRENT project:
//   npm i -D playwright && npx playwright install chromium
import { createRequire } from 'node:module'
import { mkdir, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { parseArgs } from 'node:util'

const HELP = `Usage: node smoke-3d.mjs --url <url> [options]

Options
  --url <url>          Page to test (e.g. http://localhost:4173 from "npm run preview")
  --out <dir>          Output folder for screenshots and report (default: qa-3d)
  --canvas <selector>  The 3D canvas (default: canvas)
  --content <selector> Element that must stay readable without 3D (default: h1)
  --wait <ms>          Settle time after load (default: 4000)
  -h, --help           Show this help

Exit code 0 = no FAIL rows, 1 = at least one FAIL, 2 = setup problem.
Headless Chromium renders WebGL in software and usually has no WebGPU, so treat
frame times as indicative only and repeat the visual checks on a real phone.`

const { values: opt } = parseArgs({
  options: {
    url: { type: 'string' },
    out: { type: 'string', default: 'qa-3d' },
    canvas: { type: 'string', default: 'canvas' },
    content: { type: 'string', default: 'h1' },
    wait: { type: 'string', default: '4000' },
    help: { type: 'boolean', short: 'h' },
  },
})
if (opt.help || !opt.url) {
  console.log(HELP)
  process.exit(opt.help ? 0 : 2)
}

function loadPlaywright() {
  const req = createRequire(path.join(process.cwd(), 'noop.js'))
  for (const name of ['playwright', '@playwright/test']) {
    try { return req(name) } catch { /* try next */ }
  }
  console.error('Playwright not found from this folder. Run: npm i -D playwright && npx playwright install chromium')
  process.exit(2)
}

const { chromium } = loadPlaywright()
const wait = Number(opt.wait)
const VIEWPORTS = [
  { name: 'mobile', viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  { name: 'tablet', viewport: { width: 820, height: 1180 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
  { name: 'desktop', viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 },
]
const rows = []
const add = (check, status, detail = '') => rows.push({ check, status, detail })

// Headless Chromium occasionally refuses a capture while the GPU process is busy; retry.
async function shot(page, options = {}) {
  for (let attempt = 1; ; attempt++) {
    try { return await page.screenshot(options) } catch (e) {
      if (attempt >= 3) throw e
      await page.waitForTimeout(750)
    }
  }
}

// Luminance spread of a PNG, computed inside the page (no image library needed).
async function pngSpread(page, buf) {
  return page.evaluate(async (b64) => {
    const img = new Image()
    img.src = `data:image/png;base64,${b64}`
    await img.decode()
    const c = document.createElement('canvas')
    c.width = Math.min(img.width, 400)
    c.height = Math.round((img.height / img.width) * c.width) || 1
    const ctx = c.getContext('2d')
    ctx.drawImage(img, 0, 0, c.width, c.height)
    const { data } = ctx.getImageData(0, 0, c.width, c.height)
    let sum = 0, sq = 0, n = 0
    for (let i = 0; i < data.length; i += 4) {
      const l = 0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2]
      sum += l; sq += l * l; n++
    }
    const mean = sum / n
    return Math.sqrt(Math.max(0, sq / n - mean * mean))
  }, buf.toString('base64'))
}

async function run(browser, vp, { reducedMotion = false, label = vp.name } = {}) {
  const context = await browser.newContext({ ...vp, reducedMotion: reducedMotion ? 'reduce' : 'no-preference' })
  const page = await context.newPage()
  const errors = []
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()) })
  page.on('pageerror', (e) => errors.push(String(e)))
  await page.goto(opt.url, { waitUntil: 'load' })
  await page.waitForTimeout(wait)
  await shot(page, { path: path.join(opt.out, `${label}.png`) })
  const facts = await page.evaluate(() => {
    const js = performance.getEntriesByType('resource')
      .filter((r) => r.initiatorType === 'script' || r.name.endsWith('.js'))
      .reduce((s, r) => s + (r.transferSize || r.encodedBodySize || 0), 0)
    return { jsKB: Math.round(js / 1024), htmlClass: document.documentElement.className }
  })
  const canvas = page.locator(opt.canvas).first()
  const hasCanvas = (await canvas.count()) > 0 && (await canvas.isVisible())
  let spread = null
  let draws = null
  let frames = null
  if (hasCanvas) {
    const box = await canvas.boundingBox()
    const clip = {
      x: Math.max(0, box.x), y: Math.max(0, box.y),
      width: Math.min(box.width, vp.viewport.width), height: Math.min(box.height, vp.viewport.height),
    }
    const shown = await shot(page, { clip })
    spread = await pngSpread(page, shown)
    if (reducedMotion) {
      await page.waitForTimeout(1200)
      frames = shown.equals(await shot(page, { clip })) ? 'identical' : 'different'
    }
    // Does the canvas add anything over the CSS behind it? Hide it and compare.
    await canvas.evaluate((el) => { el.dataset.smokeVis = el.style.visibility; el.style.visibility = 'hidden' })
    const hidden = await shot(page, { clip })
    await canvas.evaluate((el) => { el.style.visibility = el.dataset.smokeVis })
    draws = !shown.equals(hidden)
  }
  await context.close()
  return { errors, facts, hasCanvas, spread, draws, frames }
}

async function main() {
  await mkdir(opt.out, { recursive: true })
  const browser = await chromium.launch()
  for (const vp of VIEWPORTS) {
    const r = await run(browser, vp)
    add(`${vp.name}: console errors`, r.errors.length ? 'FAIL' : 'PASS', r.errors.slice(0, 3).join(' | '))
    if (!r.hasCanvas) add(`${vp.name}: canvas`, 'WARN', `no visible "${opt.canvas}" (fallback active?) html class="${r.facts.htmlClass}"`)
    else {
      add(`${vp.name}: canvas draws something`, r.draws ? 'PASS' : 'FAIL', r.draws ? '' : 'region looks the same with the canvas hidden')
      add(`${vp.name}: region not flat`, r.spread > 2 ? 'PASS' : 'WARN', `luminance spread ${r.spread.toFixed(1)}`)
    }
    add(`${vp.name}: JS transferred`, 'INFO', `${r.facts.jsKB} KB`)
  }

  const rm = await run(browser, VIEWPORTS[2], { reducedMotion: true, label: 'desktop-reduced-motion' })
  if (!rm.hasCanvas) add('reduced motion: canvas', 'INFO', 'no visible canvas (static fallback used)')
  else add('reduced motion: canvas holds still', rm.frames === 'identical' ? 'PASS' : 'WARN', `two frames 1.2 s apart are ${rm.frames}`)
  add('reduced motion: console errors', rm.errors.length ? 'FAIL' : 'PASS', rm.errors.slice(0, 3).join(' | '))
  await browser.close()

  // No 3D at all: WebGL and WebGPU switched off. Content must still be readable.
  const no3d = await chromium.launch({ args: ['--disable-3d-apis', '--disable-gpu'] })
  const ctx = await no3d.newContext(VIEWPORTS[0])
  const page = await ctx.newPage()
  const errs = []
  page.on('pageerror', (e) => errs.push(String(e)))
  await page.goto(opt.url, { waitUntil: 'load' })
  await page.waitForTimeout(wait)
  await shot(page, { path: path.join(opt.out, 'mobile-no-3d.png') })
  const content = page.locator(opt.content).first()
  const readable = (await content.count()) > 0 && (await content.isVisible()) && (await content.innerText()).trim().length > 0
  add('no 3D: content readable', readable ? 'PASS' : 'FAIL', `selector "${opt.content}"`)
  add('no 3D: uncaught exceptions', errs.length ? 'FAIL' : 'PASS', errs.slice(0, 3).join(' | '))
  await no3d.close()

  const md = ['| Check | Status | Detail |', '|---|---|---|', ...rows.map((r) => `| ${r.check} | ${r.status} | ${r.detail.replace(/\|/g, '/')} |`)].join('\n')
  await writeFile(path.join(opt.out, 'report.md'), `# 3D smoke test\n\nURL: ${opt.url}\n\n${md}\n`)
  await writeFile(path.join(opt.out, 'report.json'), JSON.stringify({ url: opt.url, rows }, null, 2))
  console.log(md)
  process.exit(rows.some((r) => r.status === 'FAIL') ? 1 : 0)
}

main().catch((e) => {
  console.error(e)
  process.exit(2)
})
