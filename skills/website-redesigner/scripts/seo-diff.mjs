#!/usr/bin/env node
// seo-diff.mjs: compare the old site's inventory with the new static build.
// Finds old URLs with no new home, writes Netlify _redirects lines for moved pages,
// and flags lost titles, descriptions, H1s, canonicals, structured data and noindex.
import { readdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { parseArgs } from 'node:util'
import { matchKey, mdTable, loadUrlMap } from './lib.mjs'

const HELP = `Usage: node seo-diff.mjs --before <inventory.json> --after <dist-dir> [options]

  --before <file>      inventory.json from crawl.mjs (the current site)
  --after <dir>        The new site's build output (static HTML, e.g. dist/)
  --map <csv>          old,new path pairs for pages you moved or merged (header row required)
  --out <file>         Markdown report (default: seo-report.md)
  --redirects <file>   Netlify _redirects lines to review and copy (default: _redirects.suggested)
  -h, --help           Show this help

Exit code 1 if an old URL has no new home and no mapping, or a page is noindex.`

const { values: opt } = parseArgs({
  options: {
    before: { type: 'string' }, after: { type: 'string' }, map: { type: 'string' },
    out: { type: 'string', default: 'seo-report.md' },
    redirects: { type: 'string', default: '_redirects.suggested' },
    help: { type: 'boolean', short: 'h' },
  },
})
if (opt.help || !opt.before || !opt.after) { console.log(HELP); process.exit(opt.help ? 0 : 2) }

// A few common schema.org subtypes, so "LocalBusiness -> GeneralContractor" is not reported as a loss.
const SUBTYPES = {
  Organization: ['LocalBusiness', 'Corporation', 'NGO', 'EducationalOrganization', 'GeneralContractor', 'ProfessionalService', 'Store', 'Restaurant', 'MedicalBusiness'],
  LocalBusiness: ['GeneralContractor', 'HomeAndConstructionBusiness', 'HousePainter', 'Electrician', 'Plumber', 'RoofingContractor',
    'ProfessionalService', 'LegalService', 'Attorney', 'AccountingService', 'Store', 'FoodEstablishment', 'Restaurant', 'Cafe',
    'MedicalBusiness', 'Dentist', 'HealthAndBeautyBusiness', 'LodgingBusiness', 'Hotel', 'AutomotiveBusiness', 'RealEstateAgent'],
  HomeAndConstructionBusiness: ['GeneralContractor', 'HousePainter', 'Electrician', 'Plumber', 'RoofingContractor', 'Locksmith', 'MovingCompany', 'HVACBusiness'],
  CreativeWork: ['Article', 'BlogPosting', 'NewsArticle', 'WebPage'],
  Article: ['BlogPosting', 'NewsArticle', 'TechArticle'],
  WebPage: ['AboutPage', 'ContactPage', 'CollectionPage', 'ItemPage', 'FAQPage'],
}

const decode = (s) => s.replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>')
const strip = (s) => decode(s.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim())

function attr(tag, name) {
  const m = tag.match(new RegExp(`\\b${name}\\s*=\\s*("([^"]*)"|'([^']*)'|([^\\s>]+))`, 'i'))
  return m ? decode(m[2] ?? m[3] ?? m[4] ?? '') : null
}
function metaContent(html, name) {
  for (const tag of html.match(/<meta\b[^>]*>/gi) ?? []) {
    if ((attr(tag, 'name') ?? attr(tag, 'property') ?? '').toLowerCase() === name) return attr(tag, 'content')
  }
  return null
}

function parseHtml(html) {
  const types = new Set()
  for (const m of html.matchAll(/<script\b[^>]*type\s*=\s*["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/gi)) {
    try {
      const walk = (n) => {
        if (Array.isArray(n)) return n.forEach(walk)
        if (n && typeof n === 'object') { if (n['@type']) [].concat(n['@type']).forEach((t) => types.add(t)); if (n['@graph']) walk(n['@graph']) }
      }
      walk(JSON.parse(m[1]))
    } catch { types.add('(invalid JSON-LD)') }
  }
  const canonicalTag = (html.match(/<link\b[^>]*rel\s*=\s*["']?canonical["']?[^>]*>/i) ?? [])[0]
  return {
    title: strip((html.match(/<title[^>]*>([\s\S]*?)<\/title>/i) ?? [])[1] ?? '') || null,
    description: metaContent(html, 'description'),
    robotsMeta: metaContent(html, 'robots'),
    canonical: canonicalTag ? attr(canonicalTag, 'href') : null,
    lang: attr((html.match(/<html\b[^>]*>/i) ?? [''])[0], 'lang'),
    h1: [...html.matchAll(/<h1\b[^>]*>([\s\S]*?)<\/h1>/gi)].map((m) => strip(m[1])),
    jsonldTypes: [...types],
  }
}

async function walkDist(dir) {
  const out = new Map() // url path -> parsed page
  async function walk(d) {
    for (const e of await readdir(d, { withFileTypes: true })) {
      const full = path.join(d, e.name)
      if (e.isDirectory()) { await walk(full); continue }
      if (!e.name.endsWith('.html')) continue
      let rel = '/' + path.relative(dir, full).split(path.sep).join('/')
      if (/^\/404(\.html|\/index\.html)$/.test(rel)) continue
      rel = rel.replace(/\/index\.html$/, '/').replace(/\.html$/, '')
      out.set(rel, parseHtml(await readFile(full, 'utf8')))
    }
  }
  await walk(dir)
  return out
}

async function main() {
  const inv = JSON.parse(await readFile(opt.before, 'utf8'))
  const after = await walkDist(opt.after)
  const afterByKey = new Map([...after.keys()].map((p) => [matchKey(p), p]))
  const map = await loadUrlMap(opt.map)

  const oldPages = new Map() // old path -> page data (or null if only in the sitemap)
  for (const p of inv.pages) if (p.status < 400) oldPages.set(new URL(p.url).pathname + new URL(p.url).search, p)
  for (const u of inv.sitemapUrls ?? []) { const x = new URL(u); const k = x.pathname + x.search; if (!oldPages.has(k)) oldPages.set(k, null) }

  const rows = []
  const issues = []
  const redirects = []
  let fails = 0
  for (const [oldPath, old] of oldPages) {
    const key = matchKey(oldPath)
    let target = null
    let how = ''
    if (map.has(key)) { target = map.get(key); how = 'mapped' }
    else if (afterByKey.has(key)) { target = afterByKey.get(key); how = 'same path' }
    if (!target) {
      fails++
      rows.push([oldPath, '-', 'MISSING', 'Add a page, map it in url-map.csv, or decide on a 410'])
      continue
    }
    const samePath = target === oldPath || (oldPath.endsWith('/') ? oldPath : oldPath + '/') === target
    if (!samePath) redirects.push(`${oldPath}  ${target}  301`)
    const neu = after.get(target) ?? after.get(afterByKey.get(matchKey(target))) ?? null
    const notes = []
    if (!neu) notes.push('target not in build')
    else {
      if (!neu.title) notes.push('no <title>')
      if (!neu.description) notes.push('no meta description')
      if (neu.h1.length !== 1) notes.push(`${neu.h1.length} H1`)
      if (!neu.canonical) notes.push('no canonical')
      if (/noindex/i.test(neu.robotsMeta ?? '')) { notes.push('NOINDEX'); fails++ }
      if (!neu.lang) notes.push('no html lang')
      const lost = (old?.jsonldTypes ?? []).filter((t) => !neu.jsonldTypes.includes(t))
      const narrowed = lost.filter((t) => (SUBTYPES[t] ?? []).some((s) => neu.jsonldTypes.includes(s)))
      const gone = lost.filter((t) => !narrowed.includes(t))
      if (gone.length) notes.push(`structured data lost: ${gone.join(', ')}`)
      if (narrowed.length) notes.push(`structured data narrowed: ${narrowed.join(', ')} -> subtype (fine; check required fields)`)
      if (old?.title && neu.title && old.title !== neu.title) issues.push([oldPath, 'title changed', old.title, neu.title])
      if (old?.description && neu.description && old.description !== neu.description) issues.push([oldPath, 'description changed', old.description, neu.description])
    }
    rows.push([oldPath, target, samePath ? 'kept' : `moved (${how}), 301`, notes.join('; ') || 'ok'])
  }
  const newOnly = [...after.keys()].filter((p) => ![...oldPages.keys()].some((o) => matchKey(o) === matchKey(p)) && ![...map.values()].includes(p))

  const md = [
    '# SEO preservation check', '',
    `Old site: ${inv.source} (${oldPages.size} URLs incl. sitemap) · New build: ${opt.after} (${after.size} pages)`, '',
    `- Kept at the same URL: ${rows.filter((r) => r[2] === 'kept').length}`,
    `- Moved with a 301: ${redirects.length}`,
    `- Missing (no page, no mapping): ${rows.filter((r) => r[2] === 'MISSING').length}`, '',
    '## Every old URL', '', mdTable(['Old URL', 'New URL', 'Status', 'Checks on the new page'], rows), '',
  ]
  if (issues.length) md.push('## Changed titles and descriptions (review: intended?)', '', mdTable(['Old URL', 'What', 'Before', 'After'], issues), '')
  if (newOnly.length) md.push('## New pages (not on the old site)', '', ...newOnly.map((p) => `- ${p}`), '')
  md.push('## Suggested _redirects', '', '```', ...(redirects.length ? redirects : ['# none needed']), '```', '')

  await writeFile(opt.out, md.join('\n'))
  await writeFile(opt.redirects, `# Review before copying into public/_redirects\n${redirects.join('\n')}\n`)
  console.log(md.slice(0, 8).join('\n'))
  console.log(`\nWrote ${opt.out} and ${opt.redirects}`)
  process.exit(fails ? 1 : 0)
}

main().catch((e) => { console.error(e); process.exit(2) })
