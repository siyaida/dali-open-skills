#!/usr/bin/env node
// predeploy-check.mjs: inspect the exact folder you are about to upload.
// The Netlify CLI uploads everything in --dir and does not read .gitignore, so a
// .env, a scrape dump or QA screenshots in that folder go live. Run this first.
import { readdir, readFile, stat } from 'node:fs/promises'
import path from 'node:path'
import { parseArgs } from 'node:util'

const HELP = `Usage: node predeploy-check.mjs --dir <publish-dir> [--max-file-mb 15]

Fails (exit 1) on secrets, VCS folders, dependency folders, scrape and QA artefacts,
and files above the size limit. Warns on source maps, OS junk and image placeholders
left in the pages.`

const { values: opt } = parseArgs({
  options: { dir: { type: 'string' }, 'max-file-mb': { type: 'string', default: '15' }, help: { type: 'boolean', short: 'h' } },
})
if (opt.help || !opt.dir) { console.log(HELP); process.exit(opt.help ? 0 : 2) }

const FAIL_PATHS = [
  [/(^|\/)\.env(\.|$)/i, 'environment file'],
  [/\.(pem|key|p12|pfx)$/i, 'private key or certificate'],
  [/(^|\/)id_(rsa|ed25519|ecdsa)/i, 'SSH key'],
  [/(^|\/)\.git(\/|$)/, '.git folder'],
  [/(^|\/)node_modules\//, 'node_modules'],
  [/(^|\/)\.netlify\//, '.netlify state folder'],
  [/(^|\/)(inventory|brand)\.json$/i, 'scrape output'],
  [/(^|\/)assets\.csv$/i, 'scrape asset list'],
  [/(^|\/)(redesign|evidence|qa-[^/]*|shots|lighthouse)\//i, 'evidence or QA folder'],
  [/__run\d+\.json$/i, 'Lighthouse report'],
  [/\.(log|sqlite|db)$/i, 'log or database'],
  [/(^|\/)(\.claude|\.vscode|\.idea)\//, 'editor or agent folder'],
]
const WARN_PATHS = [
  [/\.map$/i, 'source map (exposes original source)'],
  [/(^|\/)(\.DS_Store|Thumbs\.db)$/i, 'OS junk'],
]
const SECRET_PATTERNS = [
  [/-----BEGIN (RSA |EC |OPENSSH |)PRIVATE KEY-----/, 'private key block'],
  [/\bAKIA[0-9A-Z]{16}\b/, 'AWS access key id'],
  [/\bsk-[A-Za-z0-9_-]{20,}/, 'API secret key (sk-...)'],
  [/\bgh[pousr]_[A-Za-z0-9]{30,}/, 'GitHub token'],
  [/\bxox[abprs]-[A-Za-z0-9-]{10,}/, 'Slack token'],
  [/\bnf[pc]_[A-Za-z0-9]{30,}/, 'Netlify token'],
]
const TEXT = /\.(html?|js|mjs|cjs|css|json|txt|xml|svg|md|toml|ya?ml|webmanifest)$/i

async function main() {
  const root = path.resolve(opt.dir)
  const limit = Number(opt['max-file-mb']) * 1024 * 1024
  const fails = []
  const warns = []
  let files = 0
  let bytes = 0
  let placeholders = 0
  async function walk(dir) {
    for (const e of await readdir(dir, { withFileTypes: true })) {
      const full = path.join(dir, e.name)
      const rel = path.relative(root, full).split(path.sep).join('/') + (e.isDirectory() ? '/' : '')
      if (e.isDirectory()) {
        const hit = FAIL_PATHS.find(([re]) => re.test(rel))
        if (hit) { fails.push(`${rel}  (${hit[1]})`); continue }
        await walk(full)
        continue
      }
      const s = await stat(full)
      files++
      bytes += s.size
      for (const [re, why] of FAIL_PATHS) if (re.test(rel)) fails.push(`${rel}  (${why})`)
      for (const [re, why] of WARN_PATHS) if (re.test(rel)) warns.push(`${rel}  (${why})`)
      if (s.size > limit) fails.push(`${rel}  (${(s.size / 1048576).toFixed(1)} MB, above ${opt['max-file-mb']} MB)`)
      if (TEXT.test(rel) && s.size < 2 * 1048576) {
        const text = await readFile(full, 'utf8')
        for (const [re, why] of SECRET_PATTERNS) if (re.test(text)) fails.push(`${rel}  (contains a ${why})`)
        if (/\.html?$/i.test(rel)) placeholders += (text.match(/data-placeholder/g) ?? []).length
      }
    }
  }
  await walk(root)
  console.log(`Checked ${files} files, ${(bytes / 1048576).toFixed(1)} MB in ${opt.dir}`)
  if (placeholders) warns.push(`${placeholders} image placeholder(s) still in the pages (fine for a preview, not for launch)`)
  for (const w of warns) console.log(`WARN  ${w}`)
  for (const f of fails) console.log(`FAIL  ${f}`)
  console.log(fails.length ? `\n${fails.length} problem(s). Do not deploy this folder.` : '\nOK to upload (still read the file list once).')
  process.exit(fails.length ? 1 : 0)
}

main().catch((e) => { console.error(e); process.exit(2) })
