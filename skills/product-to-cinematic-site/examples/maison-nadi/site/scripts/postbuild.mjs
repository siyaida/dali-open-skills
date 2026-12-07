// postbuild.mjs — tidy dist/ and fail loudly if a page is missing something it must have.
import fs from 'node:fs';
import path from 'node:path';
import { OUT } from './paths.mjs';
import { FORM } from '../src/template.mjs';

const dist = OUT.dist;
let failed = false;
const fail = (m) => { console.error('[postbuild] FAIL', m); failed = true; };

// 1. build leftovers that must not ship: placeholder sources, sidecar markers, frame extraction cache
(function clean(dir) {
  for (const f of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, f.name);
    if (f.isDirectory()) { if (f.name === '_extract') fs.rmSync(p, { recursive: true, force: true }); else clean(p); }
    else if (/^_ph-|^\..*\.placeholder$|^\.og-composed$|^\.basis$/.test(f.name)) fs.rmSync(p);
  }
})(path.join(dist, 'assets'));

// 2. every page exists, is noindex, carries its copy and the form, and only points at files that exist
const pages = { 'index.html': 'ar', 'ar/index.html': 'ar', 'en/index.html': 'en', 'fr/index.html': 'fr' };
for (const [file, lang] of Object.entries(pages)) {
  const p = path.join(dist, file);
  if (!fs.existsSync(p)) { fail(`${file} missing`); continue; }
  const html = fs.readFileSync(p, 'utf8');
  if (!new RegExp(`<html lang="${lang}" dir="${lang === 'ar' ? 'rtl' : 'ltr'}"`).test(html)) fail(`${file}: wrong lang/dir`);
  if (!/name="robots" content="noindex,nofollow"/.test(html)) fail(`${file}: noindex missing`);
  if (!new RegExp(`<form[^>]+name="${FORM}"[^>]+data-netlify="true"`).test(html)) fail(`${file}: Netlify form "${FORM}" missing`);
  for (const id of ['drop', 'fall', 'fibre', 'range', 'wardrobe', 'gulf', 'house', 'play', 'close']) if (!html.includes(`id="${id}"`)) fail(`${file}: beat ${id} missing`);
  const refs = [...html.matchAll(/(?:src|href|poster|data-webm|data-mp4)="(\/[^"#?]+\.[a-z0-9]+)"/g)].map((m) => m[1]);
  for (const s of html.matchAll(/srcset="([^"]+)"/g)) for (const part of s[1].split(',')) refs.push(part.trim().split(/\s+/)[0]);
  for (const r of new Set(refs)) if (r.startsWith('/') && !fs.existsSync(path.join(dist, r))) fail(`${file}: missing file ${r}`);
  console.log(`[postbuild] ${file.padEnd(14)} ${(html.length / 1024).toFixed(0)} kB, ${new Set(refs).size} local references ok`);
}
// 3. the 404 page (Netlify serves it for any missing path) and the Open Graph image
{
  const nf = path.join(dist, '404.html');
  if (!fs.existsSync(nf)) fail('404.html missing');
  else if (!/name="robots" content="noindex,nofollow"/.test(fs.readFileSync(nf, 'utf8'))) fail('404.html: noindex missing');
  if (!fs.existsSync(path.join(dist, 'assets', 'og.jpg'))) fail('assets/og.jpg missing');
  if (/rel="canonical"/.test(fs.readFileSync(path.join(dist, 'en', 'index.html'), 'utf8'))) fail('a canonical link is present (the page is noindex: none wanted)');
  console.log('[postbuild] 404.html, og.jpg ok; no canonical');
}
const size = (dir) => fs.readdirSync(dir, { withFileTypes: true }).reduce((n, f) => n + (f.isDirectory() ? size(path.join(dir, f.name)) : fs.statSync(path.join(dir, f.name)).size), 0);
for (const d of ['_v', 'assets']) if (fs.existsSync(path.join(dist, d))) console.log(`[postbuild] dist/${d}: ${(size(path.join(dist, d)) / 1048576).toFixed(1)} MB`);
const info = JSON.parse(fs.readFileSync(path.join(OUT.data, 'render.gen.json'), 'utf8'));
console.log(`[postbuild] copy: ${Object.entries(info.copy).map(([k, v]) => `${k}=${v}`).join(' · ')}`);
console.log(`[postbuild] placeholders: ${info.placeholders.length ? info.placeholders.join(', ') : 'none'}`);
if (failed) process.exit(1);
