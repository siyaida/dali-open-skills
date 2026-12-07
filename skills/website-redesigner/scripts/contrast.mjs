#!/usr/bin/env node
// contrast.mjs: WCAG 2.x contrast ratios for colour pairs or a whole palette.
// No dependencies, nothing fetched.
import { parseArgs } from 'node:util'

const HELP = `Usage:
  node contrast.mjs <foreground> <background>           One pair, e.g. "#E8732A" "#FFFFFF"
  node contrast.mjs --palette name=#hex,name=#hex,...    Every text/background pairing

Hex colours as #RGB or #RRGGBB. Thresholds (WCAG 2.2 AA):
  4.5  body text          3.0  large text (24 px, or 18.66 px bold), icons, control borders
  -h, --help  Show this help`

const { values: opt, positionals } = parseArgs({
  allowPositionals: true,
  options: { palette: { type: 'string' }, help: { type: 'boolean', short: 'h' } },
})
if (opt.help || (!opt.palette && positionals.length !== 2)) { console.log(HELP); process.exit(opt.help ? 0 : 2) }

function parseHex(h) {
  const m = String(h).trim().match(/^#?([0-9a-f]{3}|[0-9a-f]{6})$/i)
  if (!m) { console.error(`Not a hex colour: ${h}`); process.exit(2) }
  const s = m[1].length === 3 ? [...m[1]].map((c) => c + c).join('') : m[1]
  return [0, 2, 4].map((i) => parseInt(s.slice(i, i + 2), 16) / 255)
}
const luminance = (hex) => {
  const [r, g, b] = parseHex(hex).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}
export const ratio = (a, b) => {
  const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p)
  return (x + 0.05) / (y + 0.05)
}
const verdict = (r) => (r >= 4.5 ? 'AA text' : r >= 3 ? 'large text / UI only' : 'FAIL')

if (opt.palette) {
  const colours = opt.palette.split(',').map((p) => p.split('=').map((s) => s.trim()))
  const rows = []
  for (const [fn, fg] of colours) for (const [bn, bg] of colours) if (fn !== bn) rows.push([fn, fg, bn, bg, ratio(fg, bg)])
  rows.sort((a, b) => b[4] - a[4])
  console.log('| Colour | Colour | Ratio | Use (either way round) |\n|---|---|---|---|')
  const seen = new Set()
  for (const [fn, fg, bn, bg, r] of rows) {
    const key = [fn, bn].sort().join('|')
    if (seen.has(key)) continue // ratio is symmetric; show each pair once
    seen.add(key)
    console.log(`| ${fn} ${fg} | ${bn} ${bg} | ${r.toFixed(2)} | ${verdict(r)} |`)
  }
} else {
  const r = ratio(positionals[0], positionals[1])
  console.log(`${positionals[0]} on ${positionals[1]}: ${r.toFixed(2)}:1 (${verdict(r)})`)
  process.exit(r >= 4.5 ? 0 : 1)
}
