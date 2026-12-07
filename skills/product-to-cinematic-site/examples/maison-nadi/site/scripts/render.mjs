// render.mjs — one template, three languages, four HTML entries (plus 404.html).
//   index.html (ar)   ar/index.html   en/index.html   fr/index.html     (generated; Vite builds them into dist/)
// Copy source switch: 02-copy/copy.<lang>.json when it exists and parses, otherwise copy.skeleton.json.
// A final file is merged over the skeleton key by key, so a missing key never breaks the page.
// Arabic placeholder: until copy.ar.json exists the skeleton text is used but the page is still dir="rtl".
import fs from 'node:fs';
import path from 'node:path';
import { SITE, SRC, OUT, LANGS } from './paths.mjs';
import { renderPage, render404 } from '../src/template.mjs';
import { SCENTS } from '../src/data/scents.js';

const log = (...a) => console.log('[render]', ...a);
const readJson = (p) => JSON.parse(fs.readFileSync(p, 'utf8').replace(/^﻿/, ''));

const assetsFile = path.join(OUT.data, 'assets.gen.json');
if (!fs.existsSync(assetsFile)) { console.error('[render] src/data/assets.gen.json is missing: run `npm run sync` first.'); process.exit(1); }
const assets = readJson(assetsFile);
const tokens = readJson(path.join(SRC.brand, 'tokens.json'));
const markFile = readJson(path.join(SRC.brand, 'mark-paths.json'));
const paths = markFile.paths || markFile;                          // trace_mark.py format or a flat {id: d}
const geo = readJson(path.join(OUT.data, 'mark.gen.json'));        // measured by sync-assets.mjs
const skeleton = readJson(path.join(SRC.copy, 'copy.skeleton.json'));

function merge(base, over, trail = '') {
  // arrays: keep the skeleton's length (the contract), take each item from the final file when present
  if (Array.isArray(base)) {
    if (!Array.isArray(over)) return base;
    if (over.length !== base.length) warnings.push(`${trail}: array length ${over.length}, skeleton has ${base.length}`);
    return base.map((b, i) => (over[i] === undefined ? b : merge(b, over[i], `${trail}[${i}]`)));
  }
  if (base && typeof base === 'object') {
    if (!over || typeof over !== 'object') return base;
    const out = {};
    for (const k of Object.keys(base)) out[k] = over[k] === undefined ? base[k] : merge(base[k], over[k], trail ? `${trail}.${k}` : k);
    return out;
  }
  return over === undefined || over === null || over === '' ? base : over;
}
let warnings = [];

function loadCopy(lang) {
  const file = path.join(SRC.copy, `copy.${lang}.json`);
  warnings = [];
  if (fs.existsSync(file)) {
    try { return { copy: merge(skeleton, readJson(file)), source: `copy.${lang}.json`, warnings }; }
    catch (e) { return { copy: skeleton, source: `copy.skeleton.json (copy.${lang}.json did not parse: ${e.message})`, warnings }; }
  }
  return { copy: skeleton, source: 'copy.skeleton.json (placeholder English)', warnings };
}

// fonts to preload per language (Vite rewrites these to hashed files; the same files are named in fonts.css)
const FONT = {
  frauncesN: '/node_modules/@fontsource-variable/fraunces/files/fraunces-latin-opsz-normal.woff2',
  frauncesI: '/node_modules/@fontsource-variable/fraunces/files/fraunces-latin-opsz-italic.woff2',
  readexLat: '/node_modules/@fontsource-variable/readex-pro/files/readex-pro-latin-wght-normal.woff2',
  readexAr: '/node_modules/@fontsource-variable/readex-pro/files/readex-pro-arabic-wght-normal.woff2',
  plexAr: '/node_modules/@fontsource/ibm-plex-sans-arabic/files/ibm-plex-sans-arabic-arabic-400-normal.woff2',
};
const preloads = { ar: [FONT.readexAr, FONT.plexAr, FONT.readexLat], en: [FONT.frauncesN, FONT.frauncesI, FONT.readexLat], fr: [FONT.frauncesN, FONT.frauncesI, FONT.readexLat] };

// absolute URL for hreflang / Open Graph: SITE_URL wins, then Netlify's own URL during a Netlify build; else root-relative
const siteUrl = (process.env.SITE_URL || (process.env.NETLIFY ? process.env.URL : '') || '').trim();
if (siteUrl) log(`site URL for hreflang and Open Graph: ${siteUrl}`);
const report = {};
for (const lang of LANGS) {
  const { copy, source, warnings: w } = loadCopy(lang);
  const dir = lang === 'ar' ? 'rtl' : 'ltr';
  const html = renderPage({ lang, dir, copy, assets, tokens, scents: SCENTS, paths, geo, fontPreloads: preloads[lang], siteUrl });
  const outs = lang === 'ar' ? [path.join(SITE, 'index.html'), path.join(SITE, 'ar', 'index.html')] : [path.join(SITE, lang, 'index.html')];
  for (const o of outs) { fs.mkdirSync(path.dirname(o), { recursive: true }); fs.writeFileSync(o, html); }
  report[lang] = source;
  log(`${lang}: ${source} → ${outs.map((o) => path.relative(SITE, o).replace(/\\/g, '/')).join(', ')} (${(html.length / 1024).toFixed(0)} kB)`);
  for (const m of w) log(`  warning ${lang}: ${m}`);
}
// the 404 page (all three languages on one page; Netlify serves /404.html for any missing path)
fs.writeFileSync(path.join(SITE, '404.html'), render404({ tokens, paths, geo, fontPreloads: [FONT.readexLat, FONT.readexAr, FONT.frauncesN] }));
log('404: 404.html (ar · en · fr)');
fs.writeFileSync(path.join(OUT.data, 'render.gen.json'), JSON.stringify({ rendered: new Date().toISOString(), copy: report, placeholders: assets.placeholders }, null, 1));
