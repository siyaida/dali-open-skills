#!/usr/bin/env node
// crawl.mjs: polite, robots-aware crawl of an existing site with a real browser.
// Writes an inventory (URLs, metadata, structured data, headings, links, images),
// page text as Markdown, an asset list with rights status, and brand hints.
import { mkdir, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { parseArgs } from 'node:util'
import { createHash } from 'node:crypto'
import {
  loadPlaywright, normalizeUrl, slugFromUrl, sleep, parseRobots, groupFor, isAllowed,
} from './lib.mjs'

const HELP = `Usage: node crawl.mjs --url <https://site> [options]

Options
  --url <url>          Start page (required). Only this origin is crawled.
  --out <dir>          Output folder (default: redesign/source)
  --max-pages <n>      Page limit (default: 25)
  --delay <ms>         Minimum pause between requests (default: 1500). A larger
                       robots.txt Crawl-delay wins.
  --contact <text>     Contact URL or email added to the User-Agent (recommended)
  --download-assets    Also download images (only for a site you own or have rights to)
  --ignore-robots      Skip robots.txt rules. Only with the site owner's written
                       permission; recorded in the inventory.
  --timeout <ms>       Navigation timeout (default: 30000)
  --dry-run            Read robots.txt and the sitemaps only, print the crawl plan,
                       open no pages and write nothing
  -h, --help           Show this help

Outputs (in --out): inventory.json, pages/<slug>.md, assets.csv, brand.json
Needs Playwright in the current folder: npm i -D playwright && npx playwright install chromium`

const { values: opt } = parseArgs({
  options: {
    url: { type: 'string' },
    out: { type: 'string', default: 'redesign/source' },
    'max-pages': { type: 'string', default: '25' },
    delay: { type: 'string', default: '1500' },
    contact: { type: 'string' },
    'download-assets': { type: 'boolean', default: false },
    'ignore-robots': { type: 'boolean', default: false },
    timeout: { type: 'string', default: '30000' },
    'dry-run': { type: 'boolean', default: false },
    help: { type: 'boolean', short: 'h' },
  },
})
if (opt.help || !opt.url) { console.log(HELP); process.exit(opt.help ? 0 : 2) }

const TOKEN = 'site-redesign-audit'
const start = normalizeUrl(opt.url)
if (!start) { console.error('Not an http(s) URL:', opt.url); process.exit(2) }
const origin = new URL(start).origin
const maxPages = Number(opt['max-pages'])
const timeout = Number(opt.timeout)
const ASSET_EXT = /\.(pdf|docx?|xlsx?|pptx?|zip|jpe?g|png|gif|webp|avif|svg|ico|mp4|webm|mov|mp3)$/i

async function fetchText(url, ua) {
  const res = await fetch(url, { headers: { 'user-agent': ua }, redirect: 'follow' })
  return { status: res.status, text: res.ok ? await res.text() : '' }
}

// Runs inside the page.
function extractPage() {
  const q = (s) => document.querySelector(s)
  const meta = (n) => q(`meta[name="${n}" i]`)?.content ?? null
  const prop = (n) => q(`meta[property="${n}" i]`)?.content ?? null
  const jsonld = [...document.querySelectorAll('script[type="application/ld+json"]')].map((s) => {
    try { return JSON.parse(s.textContent) } catch { return { _invalid: true } }
  })
  const types = new Set()
  const walk = (n) => {
    if (Array.isArray(n)) return n.forEach(walk)
    if (n && typeof n === 'object') {
      if (n['@type']) [].concat(n['@type']).forEach((t) => types.add(t))
      if (n['@graph']) walk(n['@graph'])
    }
  }
  walk(jsonld)
  const headings = [...document.querySelectorAll('h1,h2,h3')]
    .map((h) => ({ level: Number(h.tagName[1]), text: h.innerText.trim().replace(/\s+/g, ' ').slice(0, 200) }))
    .filter((h) => h.text)
  const bg = []
  for (const el of [...document.querySelectorAll('body *')].slice(0, 3000)) {
    const b = getComputedStyle(el).backgroundImage
    const m = b && b !== 'none' && b.match(/url\(["']?([^"')]+)["']?\)/)
    if (m) bg.push(new URL(m[1], location.href).href)
  }
  const main = q('main') || document.body
  const text = main.innerText.replace(/\n{3,}/g, '\n\n').trim()
  return {
    title: document.title || null,
    description: meta('description'),
    robotsMeta: meta('robots'),
    canonical: q('link[rel="canonical"]')?.href ?? null,
    lang: document.documentElement.lang || null,
    og: { title: prop('og:title'), description: prop('og:description'), image: prop('og:image'), type: prop('og:type') },
    hreflang: [...document.querySelectorAll('link[rel="alternate"][hreflang]')].map((l) => ({ lang: l.hreflang, href: l.href })),
    h1: headings.filter((h) => h.level === 1).map((h) => h.text),
    headings,
    jsonldTypes: [...types],
    jsonld,
    links: [...document.querySelectorAll('a[href]')].map((a) => ({ href: a.href, text: a.innerText.trim().slice(0, 100) })),
    images: [...document.images].map((i) => ({ src: i.currentSrc || i.src, alt: i.getAttribute('alt'), width: i.naturalWidth, height: i.naturalHeight })),
    backgroundImages: [...new Set(bg)],
    forms: [...document.forms].map((f) => ({ action: f.getAttribute('action'), method: f.method, fields: [...f.elements].map((e) => e.name).filter(Boolean) })),
    wordCount: text.split(/\s+/).filter(Boolean).length,
    text: text.slice(0, 30000),
  }
}

// Runs inside the page: colours weighted by painted area, fonts, logo candidates.
function extractBrand() {
  const hex = (c) => {
    const m = c && c.match(/rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?/)
    if (!m || (m[4] !== undefined && Number(m[4]) < 0.5)) return null
    return '#' + [m[1], m[2], m[3]].map((v) => Math.round(Number(v)).toString(16).padStart(2, '0')).join('').toUpperCase()
  }
  const counts = {}
  const add = (c, w) => { const h = hex(c); if (h) counts[h] = (counts[h] || 0) + w }
  for (const el of [...document.querySelectorAll('body, body *')].slice(0, 2500)) {
    const r = el.getBoundingClientRect()
    if (!r.width || !r.height) continue
    const cs = getComputedStyle(el)
    add(cs.backgroundColor, Math.min(r.width * r.height, 250000) / 1000)
    if (el.childNodes.length && el.innerText?.trim()) add(cs.color, 2)
    if (parseFloat(cs.borderTopWidth) > 0) add(cs.borderTopColor, 0.5)
  }
  const font = (s) => { const el = document.querySelector(s); return el ? getComputedStyle(el).fontFamily : null }
  const cssVars = {}
  for (const sheet of [...document.styleSheets]) {
    let rules = []
    try { rules = [...sheet.cssRules] } catch { continue } // cross-origin sheet
    for (const rule of rules) {
      if (rule.selectorText === ':root' && rule.style) {
        for (const name of rule.style) if (name.startsWith('--')) cssVars[name] = rule.style.getPropertyValue(name).trim()
      }
    }
  }
  const logoImgs = [...document.querySelectorAll('header img, [class*="logo" i] img, img[alt*="logo" i], img[src*="logo" i]')]
    .map((i) => i.currentSrc || i.src)
  return {
    colors: Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 16).map(([color, weight]) => ({ color, weight: Math.round(weight) })),
    fonts: { body: font('body'), h1: font('h1'), h2: font('h2'), button: font('button, .button, .btn'), nav: font('nav a') },
    logoCandidates: [...new Set(logoImgs)],
    inlineSvgLogo: Boolean(document.querySelector('header svg, [class*="logo" i] svg')),
    favicons: [...document.querySelectorAll('link[rel*="icon" i]')].map((l) => l.href),
    themeColor: document.querySelector('meta[name="theme-color"]')?.content ?? null,
    cssVariables: cssVars,
  }
}

function toMarkdown(page) {
  const lines = [`# ${page.title ?? page.url}`, '', `- URL: ${page.url}`]
  if (page.finalUrl !== page.url) lines.push(`- Redirected to: ${page.finalUrl}`)
  lines.push(`- Description: ${page.description ?? '(none)'}`, `- Words: ${page.wordCount}`, '', '## Outline', '')
  for (const h of page.headings) lines.push(`${'  '.repeat(h.level - 1)}- H${h.level}: ${h.text}`)
  lines.push('', '## Text', '', page.text, '')
  return lines.join('\n')
}

async function main() {
  const outDir = path.resolve(opt.out)
  const { chromium } = loadPlaywright()
  const browser = await chromium.launch()
  const probe = await browser.newPage()
  const ua = `${await probe.evaluate(() => navigator.userAgent)} ${TOKEN}/2.0${opt.contact ? ` (+${opt.contact})` : ''}`
  await probe.close()

  // robots.txt
  let robots = { groups: [], sitemaps: [] }
  let robotsStatus = 'missing'
  try {
    const r = await fetchText(`${origin}/robots.txt`, ua)
    if (r.status >= 200 && r.status < 300) { robots = parseRobots(r.text); robotsStatus = 'ok' }
    else if (r.status >= 500) robotsStatus = 'unreachable'
    else robotsStatus = `http-${r.status}`
  } catch { robotsStatus = 'unreachable' }
  if (robotsStatus === 'unreachable' && !opt['ignore-robots']) {
    console.error('robots.txt is unreachable (5xx or network error). RFC 9309 says treat that as "disallow all". Stopping.')
    await browser.close()
    process.exit(1)
  }
  const group = opt['ignore-robots'] ? { rules: [], crawlDelay: null } : groupFor(robots, TOKEN)
  const delay = Math.max(Number(opt.delay), (group.crawlDelay ?? 0) * 1000)
  if (opt['ignore-robots']) console.warn('WARNING: robots.txt ignored on request. Only do this with the owner\'s written permission.')
  console.log(`robots.txt: ${robotsStatus}; ${group.rules.length} rules apply; delay ${delay} ms`)

  // Sitemaps: the fullest list of URLs that need a home (or a redirect) on the new site.
  const sitemapUrls = new Set()
  const sitemapQueue = robots.sitemaps.length ? [...robots.sitemaps] : [`${origin}/sitemap.xml`]
  for (let i = 0; i < sitemapQueue.length && i < 10; i++) {
    try {
      await sleep(delay)
      const { status, text } = await fetchText(sitemapQueue[i], ua)
      if (status !== 200) continue
      const locs = [...text.matchAll(/<loc>\s*([^<\s]+)\s*<\/loc>/gi)].map((m) => m[1].replace(/&amp;/g, '&'))
      if (/<sitemapindex/i.test(text)) sitemapQueue.push(...locs)
      else locs.forEach((l) => { const n = normalizeUrl(l); if (n && new URL(n).origin === origin) sitemapUrls.add(n) })
    } catch { /* ignore a broken sitemap */ }
  }

  if (opt['dry-run']) {
    const candidates = [...new Set([start, ...sitemapUrls])]
    const allowed = candidates.filter((u) => isAllowed(group, u))
    const planned = Math.min(maxPages, allowed.length)
    console.log(`
Dry run. User-Agent: ${ua}`)
    console.log(`Known URLs: ${candidates.length} (start page + sitemap); allowed by robots.txt: ${allowed.length}`)
    for (const u of candidates.filter((x) => !allowed.includes(x))) console.log(`  disallowed: ${u}`)
    console.log(`Would crawl up to ${maxPages} pages (links found on pages add more), at least ${planned} x ${delay} ms = ~${Math.ceil((planned * delay) / 1000)} s.`)
    console.log(`Would write ${path.relative(process.cwd(), outDir) || '.'}/{inventory.json, assets.csv, brand.json, pages/}. Nothing written.`)
    await browser.close()
    return
  }
  await mkdir(path.join(outDir, 'pages'), { recursive: true })

  const context = await browser.newContext({ userAgent: ua, viewport: { width: 1440, height: 900 } })
  const page = await context.newPage()
  const queue = [start, ...sitemapUrls]
  const seen = new Set()
  const pages = []
  const skipped = []
  const assets = new Map() // url -> { type, foundOn:Set, alt, width, height }
  const brandSamples = []
  const addAsset = (url, type, foundOn, extra = {}) => {
    const n = normalizeUrl(url)
    if (!n) return
    const a = assets.get(n) ?? { type, foundOn: new Set(), ...extra }
    a.foundOn.add(foundOn)
    assets.set(n, a)
  }

  while (queue.length && pages.length < maxPages) {
    const url = queue.shift()
    if (seen.has(url)) continue
    seen.add(url)
    if (!isAllowed(group, url)) { skipped.push({ url, reason: 'robots.txt' }); continue }
    if (ASSET_EXT.test(new URL(url).pathname)) { addAsset(url, 'file', '(sitemap or link)'); continue }

    if (pages.length) await sleep(delay)
    let response
    try {
      response = await page.goto(url, { waitUntil: 'domcontentloaded', timeout })
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => {})
    } catch (e) {
      skipped.push({ url, reason: `navigation failed: ${e.message.split('\n')[0]}` })
      continue
    }
    const status = response?.status() ?? 0
    const contentType = response?.headers()['content-type'] ?? ''
    if (!contentType.includes('html')) { addAsset(url, 'file', '(direct)'); continue }
    const data = await page.evaluate(extractPage)
    const record = { url, finalUrl: page.url(), status, ...data }
    pages.push(record)
    if (brandSamples.length < 5 && status < 400) brandSamples.push(await page.evaluate(extractBrand))
    await writeFile(path.join(outDir, 'pages', `${slugFromUrl(url)}.md`), toMarkdown(record))
    console.log(`[${pages.length}/${maxPages}] ${status} ${url}`)

    for (const img of data.images) if (img.src) addAsset(img.src, 'image', url, { alt: img.alt, width: img.width, height: img.height })
    for (const b of data.backgroundImages) addAsset(b, 'background-image', url)
    if (data.og.image) addAsset(data.og.image, 'og-image', url)
    for (const link of data.links) {
      const n = normalizeUrl(link.href, url)
      if (!n || new URL(n).origin !== origin) continue
      if (ASSET_EXT.test(new URL(n).pathname)) addAsset(n, 'file', url)
      else if (!seen.has(n)) queue.push(n)
    }
  }

  // Brand hints: merge colour weights across sampled pages.
  const colorTotals = {}
  for (const s of brandSamples) for (const c of s.colors) colorTotals[c.color] = (colorTotals[c.color] || 0) + c.weight
  const brand = {
    note: 'Hints only. Confirm colours and fonts against the brand guide or the site CSS before using them.',
    colors: Object.entries(colorTotals).sort((a, b) => b[1] - a[1]).slice(0, 16).map(([color, weight]) => ({ color, weight })),
    fonts: brandSamples[0]?.fonts ?? {},
    logoCandidates: [...new Set(brandSamples.flatMap((s) => s.logoCandidates))],
    inlineSvgLogo: brandSamples.some((s) => s.inlineSvgLogo),
    favicons: [...new Set(brandSamples.flatMap((s) => s.favicons))],
    themeColor: brandSamples.find((s) => s.themeColor)?.themeColor ?? null,
    cssVariables: Object.assign({}, ...brandSamples.map((s) => s.cssVariables)),
  }

  // Optional downloads, same politeness rules.
  let downloaded = 0
  if (opt['download-assets']) {
    await mkdir(path.join(outDir, 'assets', 'original'), { recursive: true })
    for (const [url, a] of assets) {
      if (a.type === 'file' || !isAllowed(group, url)) continue
      try {
        await sleep(delay)
        const res = await fetch(url, { headers: { 'user-agent': ua } })
        if (!res.ok) continue
        const name = `${createHash('sha1').update(url).digest('hex').slice(0, 8)}-${path.basename(new URL(url).pathname).slice(-60) || 'asset'}`
        await writeFile(path.join(outDir, 'assets', 'original', name), Buffer.from(await res.arrayBuffer()))
        a.downloaded = `assets/original/${name}`
        downloaded++
      } catch { /* skip */ }
    }
  }

  const crawled = new Set(pages.map((p) => p.url))
  const inventory = {
    source: start,
    crawledAt: new Date().toISOString(),
    userAgent: ua,
    robots: { status: robotsStatus, ignored: opt['ignore-robots'], rulesApplied: group.rules, crawlDelaySeconds: group.crawlDelay, sitemaps: robots.sitemaps },
    limits: { maxPages, delayMs: delay },
    pages: pages.map(({ text, ...rest }) => rest),
    skipped,
    sitemapUrls: [...sitemapUrls],
    notCrawled: [...sitemapUrls].filter((u) => !crawled.has(u) && !skipped.some((s) => s.url === u)),
  }
  const csvCell = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`
  const csv = ['url,type,found_on,alt,width,height,downloaded,rights,replacement']
  for (const [url, a] of assets) {
    csv.push([url, a.type, [...a.foundOn].slice(0, 3).join(' '), a.alt, a.width, a.height, a.downloaded, 'UNKNOWN', ''].map(csvCell).join(','))
  }
  await writeFile(path.join(outDir, 'inventory.json'), JSON.stringify(inventory, null, 2))
  await writeFile(path.join(outDir, 'assets.csv'), csv.join('\n') + '\n')
  await writeFile(path.join(outDir, 'brand.json'), JSON.stringify(brand, null, 2))
  await browser.close()
  console.log(`\nDone: ${pages.length} pages, ${skipped.length} skipped, ${assets.size} assets listed${opt['download-assets'] ? `, ${downloaded} downloaded` : ''}, ${inventory.notCrawled.length} sitemap URLs not crawled.`)
  console.log(`Wrote ${path.relative(process.cwd(), outDir) || '.'}/{inventory.json, assets.csv, brand.json, pages/}`)
  console.log('Every asset starts with rights=UNKNOWN. Fill the rights column before any asset is reused.')
}

main().catch((e) => { console.error(e); process.exit(2) })
