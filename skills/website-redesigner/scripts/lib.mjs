// Shared helpers for the website-redesigner scripts. Node 20+, no dependencies.
import { createRequire } from 'node:module'
import { readFile } from 'node:fs/promises'
import path from 'node:path'

export const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

// Resolve a package from the CURRENT project (where the user ran npm install),
// not from the skill folder.
export function requireFromCwd(name) {
  const req = createRequire(path.join(process.cwd(), 'noop.js'))
  return req(name)
}

export function resolveFromCwd(name) {
  const req = createRequire(path.join(process.cwd(), 'noop.js'))
  return req.resolve(name)
}

export function loadPlaywright() {
  for (const name of ['playwright', '@playwright/test']) {
    try { return requireFromCwd(name) } catch { /* try next */ }
  }
  console.error('Playwright not found in this folder. Run: npm i -D playwright && npx playwright install chromium')
  process.exit(2)
}

export const VIEWPORTS = {
  mobile: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
  tablet: { viewport: { width: 768, height: 1024 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 },
}

const TRACKING = /^(utm_|fbclid$|gclid$|mc_cid$|mc_eid$|_hs)/i

// Absolute URL without hash and tracking parameters, or null if not http(s).
export function normalizeUrl(href, base) {
  let u
  try { u = new URL(href, base) } catch { return null }
  if (!/^https?:$/.test(u.protocol)) return null
  u.hash = ''
  for (const key of [...u.searchParams.keys()]) if (TRACKING.test(key)) u.searchParams.delete(key)
  u.hostname = u.hostname.toLowerCase()
  return u.toString()
}

// Path used to match an old page with its new counterpart:
// "/services.html", "/services/" and "/services" all become "/services".
export function matchKey(urlOrPath) {
  let p
  try { p = new URL(urlOrPath, 'http://x.invalid').pathname } catch { p = String(urlOrPath) }
  try { p = decodeURI(p) } catch { /* keep encoded */ }
  p = p.toLowerCase()
  p = p.replace(/\/index\.(html?|php|aspx?)$/, '/').replace(/\.(html?|php|aspx?)$/, '')
  if (p.length > 1) p = p.replace(/\/+$/, '')
  return p || '/'
}

export function slugFromUrl(u) {
  const url = new URL(u)
  const base = (url.pathname.replace(/\/+$/, '') || '/index').replace(/^\//, '')
  const q = url.search ? `-q-${url.search.slice(1)}` : ''
  return (`${base}${q}`.replace(/[^a-z0-9]+/gi, '-').replace(/^-+|-+$/g, '').toLowerCase() || 'index').slice(0, 120)
}

// ---- robots.txt (RFC 9309: groups, longest match wins, allow wins ties) ----

export function parseRobots(text) {
  const groups = []
  const sitemaps = []
  let current = null
  let lastWasAgent = false
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.replace(/#.*$/, '').trim()
    if (!line) continue
    const idx = line.indexOf(':')
    if (idx < 0) continue
    const key = line.slice(0, idx).trim().toLowerCase()
    const value = line.slice(idx + 1).trim()
    if (key === 'sitemap') { sitemaps.push(value); continue }
    if (key === 'user-agent') {
      if (!current || !lastWasAgent) { current = { agents: [], rules: [], crawlDelay: null }; groups.push(current) }
      current.agents.push(value.toLowerCase())
      lastWasAgent = true
      continue
    }
    lastWasAgent = false
    if (!current) continue
    if (key === 'allow' || key === 'disallow') {
      if (value) current.rules.push({ allow: key === 'allow', path: value })
    } else if (key === 'crawl-delay') {
      const n = Number(value)
      if (Number.isFinite(n)) current.crawlDelay = n
    }
  }
  return { groups, sitemaps }
}

export function groupFor(robots, token) {
  const t = token.toLowerCase()
  const named = robots.groups.filter((g) => g.agents.some((a) => a !== '*' && t.includes(a)))
  if (named.length) return mergeGroups(named)
  const star = robots.groups.filter((g) => g.agents.includes('*'))
  return star.length ? mergeGroups(star) : { rules: [], crawlDelay: null }
}

function mergeGroups(groups) {
  return {
    rules: groups.flatMap((g) => g.rules),
    crawlDelay: groups.map((g) => g.crawlDelay).find((d) => d != null) ?? null,
  }
}

function ruleRegex(pattern) {
  const anchored = pattern.endsWith('$')
  const body = (anchored ? pattern.slice(0, -1) : pattern)
    .split('*').map((s) => s.replace(/[.+?^${}()|[\]\\]/g, '\\$&')).join('.*')
  return new RegExp(`^${body}${anchored ? '$' : ''}`)
}

export function isAllowed(group, urlString) {
  const u = new URL(urlString)
  const target = u.pathname + u.search
  let best = null
  for (const rule of group.rules) {
    if (!ruleRegex(rule.path).test(target)) continue
    const len = rule.path.length
    if (!best || len > best.len || (len === best.len && rule.allow)) best = { len, allow: rule.allow }
  }
  return best ? best.allow : true
}

export function mdTable(headers, rows) {
  const esc = (v) => String(v ?? '').replace(/\|/g, '/').replace(/\n/g, ' ')
  return [
    `| ${headers.join(' | ')} |`,
    `|${headers.map(() => '---').join('|')}|`,
    ...rows.map((r) => `| ${r.map(esc).join(' | ')} |`),
  ].join('\n')
}

// url-map.csv: header row, then "old,new" per line (paths or full URLs).
// Returns Map(matchKey(old) -> new path as written).
export async function loadUrlMap(file) {
  const map = new Map()
  if (!file) return map
  for (const line of (await readFile(file, 'utf8')).split(/\r?\n/).slice(1)) {
    const [from, to] = line.split(',').map((s) => s?.trim())
    if (from && to && !from.startsWith('#')) map.set(matchKey(from), to)
  }
  return map
}

// Point an old-site URL at the new origin, following the URL map when the path changed.
export function rebase(url, base, map) {
  const u = new URL(url)
  const target = map.get(matchKey(u.pathname)) ?? u.pathname + u.search
  return new URL(target, base).toString()
}
