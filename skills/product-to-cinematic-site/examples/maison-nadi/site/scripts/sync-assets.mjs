// sync-assets.mjs
// Copies whatever exists in 03-assets (stills, video, frame sequence, real product photos) and 01-brand
// into site/public/assets, optimised, and writes a labelled placeholder for everything that is not there
// yet. Safe to re-run at any time: real media replaces placeholders, unchanged files are skipped.
//
//   node scripts/sync-assets.mjs            normal run
//   node scripts/sync-assets.mjs --force    rebuild every output
//
// Output manifest: src/data/assets.gen.json (read by the template and by the beats).

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import sharp from 'sharp';
import { ROOT, SRC, OUT } from './paths.mjs';

const FORCE = process.argv.includes('--force');
const log = (...a) => console.log('[sync]', ...a);
const exists = (p) => fs.existsSync(p);
const mkdir = (p) => fs.mkdirSync(p, { recursive: true });
const mtime = (p) => (exists(p) ? fs.statSync(p).mtimeMs : 0);
const fresh = (out, src) => !FORCE && exists(out) && fs.statSync(out).size > 0 && mtime(out) >= mtime(src);
const list = (dir) => (exists(dir) ? fs.readdirSync(dir) : []);
const hasFfmpeg = spawnSync('ffmpeg', ['-version'], { stdio: 'ignore' }).status === 0;
const ffmpeg = (args) => spawnSync('ffmpeg', ['-y', '-loglevel', 'error', ...args], { stdio: 'inherit' }).status === 0;

const C = { night: '#140E0B', ink: '#2B1E16', oud: '#4A3426', ember: '#8A5446', rose: '#C9918A', roseSoft: '#E6BDB5', ivory: '#F4ECDF', linen: '#E9DCC7', musk: '#A9968C' };

// mark-paths.json as trace_mark.py writes it ({viewBox, paths}) or a flat {id: d}; the site needs three
// pieces named upper, lower and drop (rename them in 01-brand, never redraw them)
const markFile = JSON.parse(fs.readFileSync(path.join(SRC.brand, 'mark-paths.json'), 'utf8'));
const mark = markFile.paths || markFile;
for (const id of ['upper', 'lower', 'drop']) if (!mark[id]) { console.error(`[sync] 01-brand/mark-paths.json has no piece "${id}" (pieces: ${Object.keys(mark).join(', ')})`); process.exit(1); }
const tokens = JSON.parse(fs.readFileSync(path.join(SRC.brand, 'tokens.json'), 'utf8'));
const vbRaw = tokens.mark?.viewBox || markFile.viewBox || [0, 0, 1000, 1000];
const VB = (Array.isArray(vbRaw) ? vbRaw : String(vbRaw).split(/[\s,]+/)).map(Number);
const VIEWBOX = VB.join(' ');
/** bounding box of one piece, from its absolute coordinates (trace_mark.py writes absolute M/C/Z only) */
function bbox(d) {
  const n = (d.match(/-?\d*\.?\d+(?:e-?\d+)?/gi) || []).map(Number);
  const xs = n.filter((_, i) => i % 2 === 0), ys = n.filter((_, i) => i % 2 === 1);
  const r = (v) => Math.round(v * 10) / 10;
  const x = Math.min(...xs), y = Math.min(...ys), w = Math.max(...xs) - x, h = Math.max(...ys) - y;
  return { x: r(x), y: r(y), w: r(w), h: r(h), cx: r(x + w / 2), cy: r(y + h / 2) };
}
const BOX = Object.fromEntries(['upper', 'lower', 'drop'].map((id) => [id, bbox(mark[id])]));

const manifest = { generated: new Date().toISOString(), stills: {}, video: {}, frames: {}, products: {}, placeholders: [], notes: [] };
const marker = (dir, key, isPlaceholder) => {
  // a tiny sidecar so a later run knows a file on disk is a placeholder and must be replaced by real media
  const p = path.join(dir, `.${key}.placeholder`);
  if (isPlaceholder) fs.writeFileSync(p, 'placeholder'); else if (exists(p)) fs.rmSync(p);
};
const wasPlaceholder = (dir, key) => exists(path.join(dir, `.${key}.placeholder`));

// ---------------------------------------------------------------------------------------------------
// 1. brand
// ---------------------------------------------------------------------------------------------------
function syncBrand() {
  mkdir(OUT.data);
  mkdir(path.join(OUT.assets, 'brand'));
  // the geometry the scripts need (viewBox and the box of each piece), measured here so nothing is hard-coded
  const pad = Math.max(BOX.drop.w, BOX.drop.h) * 0.06;
  fs.writeFileSync(path.join(OUT.data, 'mark.gen.json'), JSON.stringify({
    viewBox: { x: VB[0], y: VB[1], w: VB[2], h: VB[3] }, box: BOX,
    dropViewBox: [BOX.drop.x - pad, BOX.drop.y - pad, BOX.drop.w + 2 * pad, BOX.drop.h + 2 * pad].map((v) => Math.round(v)).join(' '),
  }, null, 1));
  if (exists(path.join(SRC.brand, 'favicon.svg'))) fs.copyFileSync(path.join(SRC.brand, 'favicon.svg'), path.join(OUT.pub, 'favicon.svg'));
  // CSS mask of the two arcs (the "window" in the mark). Same path data, nothing redrawn.
  const arcs = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${VIEWBOX}"><path d="${mark.upper}"/><path d="${mark.lower}"/></svg>`;
  fs.writeFileSync(path.join(OUT.assets, 'brand', 'arcs-mask.svg'), arcs);
  const drop = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${VIEWBOX}"><path d="${mark.drop}"/></svg>`;
  fs.writeFileSync(path.join(OUT.assets, 'brand', 'drop-mask.svg'), drop);
  // outlined lockups, if the brand agent has delivered them
  // only the ivory versions: every place the site shows an outlined lockup is on night (the ink ones stay in 01-brand)
  const lockups = list(SRC.brand).filter((f) => /^lockup-.*ivory.*\.svg$/i.test(f));
  for (const f of list(path.join(OUT.assets, 'brand'))) if (/^lockup-.*\.svg$/i.test(f) && !lockups.includes(f)) fs.rmSync(path.join(OUT.assets, 'brand', f));
  for (const f of lockups) fs.copyFileSync(path.join(SRC.brand, f), path.join(OUT.assets, 'brand', f));
  manifest.lockups = lockups;
  manifest.lockupDims = Object.fromEntries(lockups.map((f) => {
    const vb = (fs.readFileSync(path.join(SRC.brand, f), 'utf8').match(/viewBox="([^"]+)"/) || [])[1];
    const n = vb ? vb.split(/[\s,]+/).map(Number) : [0, 0, 2000, 540];
    return [f, [Math.round(n[2]), Math.round(n[3])]];
  }));
  log(`brand: mark paths, tokens, favicon, masks${lockups.length ? `, ${lockups.length} lockup svg` : ''}`);
}

// ---------------------------------------------------------------------------------------------------
// 2. placeholders (labelled, in the palette, so layouts can be judged before the real media lands)
// ---------------------------------------------------------------------------------------------------
function placeholderSvg(id, w, h, mood = 'night', extra = '') {
  const night = mood === 'night';
  const a = night ? C.night : C.ivory, b = night ? C.oud : C.linen, fg = night ? C.roseSoft : '#7a6a58';
  const fs_ = Math.round(Math.min(w, h) * 0.035);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
  <defs>
    <radialGradient id="g" cx="62%" cy="38%" r="75%"><stop offset="0" stop-color="${b}"/><stop offset="1" stop-color="${a}"/></radialGradient>
    <radialGradient id="l" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="${night ? C.rose : '#fff'}" stop-opacity="${night ? 0.28 : 0.7}"/><stop offset="1" stop-color="${night ? C.rose : '#fff'}" stop-opacity="0"/></radialGradient>
    <linearGradient id="s" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${night ? C.ivory : '#fff'}" stop-opacity="${night ? 0.5 : 0.9}"/><stop offset="1" stop-color="${night ? C.rose : C.linen}" stop-opacity="0.05"/></linearGradient>
  </defs>
  <rect width="${w}" height="${h}" fill="url(#g)"/>
  <ellipse cx="${w * 0.66}" cy="${h * 0.36}" rx="${w * 0.42}" ry="${h * 0.5}" fill="url(#l)"/>
  <path d="M${-w * 0.1} ${h * 0.72} C ${w * 0.2} ${h * 0.3}, ${w * 0.45} ${h * 0.95}, ${w * 0.7} ${h * 0.45} S ${w * 1.05} ${h * 0.2}, ${w * 1.1} ${h * 0.5} L ${w * 1.1} ${h * 0.75} C ${w * 0.85} ${h * 0.5}, ${w * 0.6} ${h * 1.05}, ${w * 0.35} ${h * 0.7} S ${w * 0.05} ${h * 0.75}, ${-w * 0.1} ${h * 0.95} Z" fill="url(#s)" opacity="${night ? 0.55 : 0.8}"/>
  ${extra}
  <text x="${w * 0.04}" y="${h - fs_ * 1.4}" font-family="Arial, Helvetica, sans-serif" font-size="${fs_}" fill="${fg}" opacity="0.75" letter-spacing="${fs_ * 0.12}">PLACEHOLDER · ${id}</text>
</svg>`;
}

// tileable value noise for the procedural cloth placeholders
function makeNoise(seed) {
  const rnd = (x, y) => { const h = crypto.createHash('md5').update(`${seed}:${x}:${y}`).digest(); return h[0] / 255; };
  const cache = new Map();
  const at = (x, y, period) => {
    const k = `${((x % period) + period) % period},${((y % period) + period) % period}`;
    let v = cache.get(k); if (v === undefined) { v = rnd(k, period); cache.set(k, v); } return v;
  };
  return (x, y, period) => {
    const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
    const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
    const a = at(xi, yi, period), b = at(xi + 1, yi, period), c = at(xi, yi + 1, period), d = at(xi + 1, yi + 1, period);
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
  };
}

async function clothPlaceholder(kind, size, out) {
  const n = makeNoise(kind);
  const buf = Buffer.alloc(size * size);
  const TAU = Math.PI * 2;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      let v = 0.78;
      if (kind === 'linen' || kind === 'cotton') {
        const pitch = kind === 'linen' ? 8 : 4; // px per thread, divides the tile size
        const tx = x / pitch, ty = y / pitch;
        const ix = Math.floor(tx), iy = Math.floor(ty);
        const fx = tx - ix - 0.5, fy = ty - iy - 0.5;
        const over = (ix + iy) % 2 === 0; // plain weave
        const warpSlub = n(ix * 0.9, y / 90, size / pitch) * 0.5 + 0.75;
        const weftSlub = n(x / 90, iy * 0.9 + 50, size / pitch) * 0.5 + 0.75;
        const warp = Math.cos(fx * Math.PI) * warpSlub;
        const weft = Math.cos(fy * Math.PI) * weftSlub;
        const top = over ? warp * (0.55 + 0.45 * Math.cos(fy * Math.PI)) : weft * (0.55 + 0.45 * Math.cos(fx * Math.PI));
        const fibre = n(x / 1.6, y / 1.6, size) - 0.5;
        const broad = n(x / 64, y / 64, 16) - 0.5;
        v = (kind === 'linen' ? 0.62 : 0.7) + top * (kind === 'linen' ? 0.22 : 0.14) + fibre * 0.07 + broad * 0.05;
      } else if (kind === 'satin') {
        const d = (x + y * 3) / 3; // fine diagonal floats
        const rib = Math.sin((d / 4) * TAU) * 0.035;
        const sheen = (n(x / 180, y / 60, 4) - 0.5) * 0.12 + (n(x / 60, y / 220, 8) - 0.5) * 0.06;
        const fibre = (n(x / 1.3, y / 4, size) - 0.5) * 0.04;
        v = 0.8 + rib + sheen + fibre;
      } else if (kind === 'velvet') {
        const pile = (n(x / 1.2, y / 1.2, size) - 0.5) * 0.2;
        const nap = (n(x / 90, y / 70, 8) - 0.5) * 0.2 + (n(x / 26, y / 30, 32) - 0.5) * 0.08;
        v = 0.7 + pile + nap;
      }
      buf[y * size + x] = Math.max(0, Math.min(255, Math.round(v * 255)));
    }
  }
  await sharp(buf, { raw: { width: size, height: size, channels: 1 } }).toColourspace('srgb').jpeg({ quality: 92 }).toFile(out);
}

// ---------------------------------------------------------------------------------------------------
// 3. stills
// ---------------------------------------------------------------------------------------------------
const STILLS = [
  // key, source id, wanted orientation (l landscape / p portrait / s square), mood for the placeholder, widths
  { key: 'silk-night', id: 'silk-night', o: 'l', mood: 'night' },
  { key: 'drop-start', id: 'drop-start', o: 'l', mood: 'night' },
  { key: 'weave-macro', id: 'weave-macro', o: 'l', mood: 'night' },
  { key: 'linen-day', id: 'linen-day', o: 'l', mood: 'day' },
  { key: 'thobe-l', id: 'thobe', o: 'l', mood: 'night' },
  { key: 'thobe-p', id: 'thobe', o: 'p', mood: 'night' },
  { key: 'abaya-l', id: 'abaya', o: 'l', mood: 'night' },
  { key: 'abaya-p', id: 'abaya', o: 'p', mood: 'night' },
  { key: 'majlis', id: 'majlis', o: 'l', mood: 'night' },
  { key: 'guest-bed', id: 'guest-bed', o: 'l', mood: 'night' },
  { key: 'mark-embroidered', id: 'mark-embroidered', o: 's', mood: 'day' },
  { key: 'mark-jacquard', id: 'mark-jacquard', o: 's', mood: 'night' },
  { key: 'mark-satin', id: 'mark-satin', o: 's', mood: 'night' },
  { key: 'mark-covered', id: 'mark-covered', o: 's', mood: 'night', optional: true },
  { key: 'cloth-linen', id: 'cloth-linen', o: 's', cloth: 'linen' },
  { key: 'cloth-satin', id: 'cloth-satin', o: 's', cloth: 'satin' },
  { key: 'cloth-velvet', id: 'cloth-velvet', o: 's', cloth: 'velvet' },
  { key: 'cloth-cotton', id: 'cloth-cotton', o: 's', cloth: 'cotton' },
];
const DIM = { l: [2400, 1350], p: [1600, 2000], s: [1600, 1600] };
const WIDTHS = { l: [800, 1600, 2400], p: [640, 1200], s: [480, 960] };
const CLOTH_WIDTHS = [256, 1024];

async function findStillSources(id) {
  // tolerant matching: <id>.jpg, <id>-16x9.jpg, <id>_4x5.png, <id>-2400.jpg, <id>.webp … (never another id that merely starts the same)
  const others = STILLS.map((s) => s.id).filter((o) => o !== id && o.startsWith(id));
  const out = [];
  for (const f of list(SRC.stills)) {
    const m = f.match(/^(.*)\.(jpe?g|png|webp)$/i); if (!m) continue;
    const base = m[1].toLowerCase();
    if (!(base === id || base.startsWith(id + '-') || base.startsWith(id + '_') || base.startsWith(id + '.') || base.startsWith(id + '@'))) continue;
    if (others.some((o) => base === o || base.startsWith(o + '-') || base.startsWith(o + '_'))) continue;
    try {
      const meta = await sharp(path.join(SRC.stills, f)).metadata();
      out.push({ file: path.join(SRC.stills, f), w: meta.width, h: meta.height, area: meta.width * meta.height, ratio: meta.width / meta.height });
    } catch { /* unreadable: ignore */ }
  }
  return out.sort((a, b) => b.area - a.area);
}

async function syncStills() {
  const dir = path.join(OUT.assets, 'stills'); mkdir(dir);
  for (const s of STILLS) {
    const cands = await findStillSources(s.id);
    const wantPortrait = s.o === 'p';
    let src = cands.find((c) => (s.o === 's' ? true : wantPortrait ? c.ratio < 0.95 : c.ratio > 1.05)) || cands[0];
    const [dw, dh] = DIM[s.o];
    const widths = s.cloth ? CLOTH_WIDTHS : WIDTHS[s.o];
    let real = !!src, input, srcW, srcH, crop = null;

    if (!real && s.optional) { manifest.stills[s.key] = null; continue; }

    if (real) {
      input = src.file; srcW = src.w; srcH = src.h;
      // wrong orientation only available: cover-crop it to the wanted ratio
      const wantRatio = dw / dh;
      if (s.o !== 's' && Math.abs(src.ratio - wantRatio) > 0.25) {
        const cw = Math.round(Math.min(srcW, srcH * wantRatio)), ch = Math.round(Math.min(srcH, srcW / wantRatio));
        crop = { left: Math.round((srcW - cw) / 2), top: Math.round((srcH - ch) / 2), width: cw, height: ch };
        srcW = cw; srcH = ch;
        manifest.notes.push(`${s.key}: no ${wantPortrait ? 'portrait' : 'landscape'} source, centre-cropped from ${path.basename(src.file)}`);
      }
    } else {
      // placeholder source kept in _work-like cache inside public (so it has an mtime to compare with)
      input = path.join(dir, `_ph-${s.key}.${s.cloth ? 'jpg' : 'png'}`);
      if (FORCE || !exists(input)) {
        if (s.cloth) await clothPlaceholder(s.cloth, 1024, input);
        else {
          const isMark = s.key.startsWith('mark-');
          const k = (dh * 0.6) / VB[3];
          const extra = isMark ? `<g transform="translate(${dw * 0.5 - VB[2] * k / 2} ${dh * 0.2}) scale(${k}) translate(${-VB[0]} ${-VB[1]})" opacity="0.9"><path d="${mark.upper}" fill="${s.mood === 'night' ? C.ivory : C.ink}"/><path d="${mark.lower}" fill="${s.mood === 'night' ? C.linen : C.ink}"/><path d="${mark.drop}" fill="${C.rose}"/></g>` : '';
          await sharp(Buffer.from(placeholderSvg(s.key, dw, dh, s.mood, extra))).png().toFile(input);
        }
      }
      const meta = await sharp(input).metadata(); srcW = meta.width; srcH = meta.height;
      manifest.placeholders.push(`stills/${s.key}`);
    }

    const flipped = wasPlaceholder(dir, s.key) !== !real; // state changed since last run → rebuild
    const made = [];
    for (const w of widths) {
      if (w > srcW * 1.15 && made.length) continue; // do not upscale beyond the source (keep at least one)
      const tw = Math.min(w, srcW);
      const out = path.join(dir, `${s.key}-${w}.webp`);
      if (flipped || !fresh(out, input)) {
        let img = sharp(input).rotate();
        if (crop) img = img.extract(crop);
        await img.resize({ width: tw }).webp({ quality: s.cloth ? 72 : w >= 1600 ? 78 : 76, effort: 5 }).toFile(out);
      }
      made.push(w);
    }
    marker(dir, s.key, !real);
    const first = await sharp(path.join(dir, `${s.key}-${made[made.length - 1]}.webp`)).metadata();
    manifest.stills[s.key] = { real, base: `/assets/stills/${s.key}`, widths: made, w: first.width, h: first.height, source: real ? path.relative(ROOT, src.file).replace(/\\/g, '/') : null };
  }
  const real = Object.values(manifest.stills).filter((s) => s && s.real).length;
  log(`stills: ${real} real, ${Object.values(manifest.stills).filter((s) => s && !s.real).length} placeholder`);
}

// ---------------------------------------------------------------------------------------------------
// 4. films
// ---------------------------------------------------------------------------------------------------
const VIDEOS = [
  { id: 'silk-flow', still: 'silk-night', mood: 'night' },
  { id: 'linen-breeze', still: null, standIn: 'linen-day', mood: 'night' },
  { id: 'silk-reveal', still: 'mark-covered', mood: 'night', optional: true },
];

// the newest real still for an id (the full-size jpg the asset step delivers), or null
function realStill(id) {
  if (!id) return null;
  const f = ['jpg', 'jpeg', 'png', 'webp'].map((e) => path.join(SRC.stills, `${id}.${e}`)).find(exists);
  return f || null;
}
const labelSvg = (text, w, h) => `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><text x="${w * 0.03}" y="${h * 0.955}" font-family="Arial, Helvetica, sans-serif" font-size="${Math.round(h * 0.026)}" fill="${C.roseSoft}" opacity="0.8" letter-spacing="2">PLACEHOLDER · ${text}</text></svg>`;
/** a placeholder frame for a film: the real still it starts from (labelled) when it exists, else a drawn stand-in */
async function filmStandIn(v, w, h) {
  const src = realStill(v.still) || realStill(v.standIn);
  if (!src) return { buf: await sharp(Buffer.from(placeholderSvg(v.id, w, h, v.mood))).png().toBuffer(), src: null };
  const buf = await sharp(src).resize(w, h, { fit: 'cover' }).composite([{ input: Buffer.from(labelSvg(`${v.id} (still, the film is not delivered yet)`, w, h)) }]).png().toBuffer();
  return { buf, src };
}

async function syncVideo() {
  const dir = path.join(OUT.assets, 'video'); mkdir(dir);
  const probe = (file) => {
    if (!hasFfmpeg) return null;
    const r = spawnSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', file], { encoding: 'utf8' });
    const m = (r.stdout || '').trim().match(/^(\d+),(\d+)/); return m ? { w: +m[1], h: +m[2] } : null;
  };
  for (const v of VIDEOS) {
    // delivered as <id>.mp4 / <id>.webm, or in sizes: <id>-1920.mp4, <id>-1280.webm …
    const found = list(SRC.video).map((f) => { const m = f.match(new RegExp(`^${v.id}(?:-(\\d{3,4}))?\\.(mp4|webm)$`, 'i')); return m ? { file: f, width: m[1] ? +m[1] : 0, ext: m[2].toLowerCase() } : null; }).filter(Boolean);
    const real = found.length > 0;
    if (!real && v.optional) { manifest.video[v.id] = null; continue; }
    const entry = { real, mp4: null, webm: null, small: { mp4: null, webm: null }, poster: `/assets/video/${v.id}-poster.webp`, w: 1280, h: 720 };
    const posterOut = path.join(dir, `${v.id}-poster.webp`);
    const flipped = wasPlaceholder(dir, v.id) !== !real;

    if (real) {
      // a leftover placeholder must not be served beside the real film
      if (flipped) for (const f of list(dir)) if (new RegExp(`^${v.id}(-\\d+)?\\.(mp4|webm)$`).test(f)) fs.rmSync(path.join(dir, f));
      const sizes = [...new Set(found.map((f) => f.width))].sort((x, y) => y - x);      // largest first; 0 = unsized
      const large = sizes[0], small = sizes.length > 1 ? sizes[sizes.length - 1] : null;
      for (const f of found) {
        if (f.width !== large && f.width !== small) continue;
        const out = path.join(dir, f.file), src = path.join(SRC.video, f.file);
        if (flipped || !fresh(out, src)) fs.copyFileSync(src, out);
        if (f.width === large) entry[f.ext] = `/assets/video/${f.file}`; else entry.small[f.ext] = `/assets/video/${f.file}`;
      }
      const anySrc = path.join(SRC.video, (found.find((f) => f.width === large && f.ext === 'mp4') || found.find((f) => f.width === large)).file);
      const delivered = list(SRC.video).find((f) => new RegExp(`^(${v.id}[-_.]?poster|poster[-_]${v.id})\\.(jpe?g|png|webp)$`, 'i').test(f));
      if (flipped || !fresh(posterOut, delivered ? path.join(SRC.video, delivered) : anySrc)) {
        if (delivered) await sharp(path.join(SRC.video, delivered)).resize({ width: 1600, withoutEnlargement: true }).webp({ quality: 78 }).toFile(posterOut);
        else if (hasFfmpeg) {
          const tmp = path.join(dir, `_${v.id}-f0.png`);
          if (ffmpeg(['-i', anySrc, '-frames:v', '1', tmp]) && exists(tmp)) { await sharp(tmp).webp({ quality: 78 }).toFile(posterOut); fs.rmSync(tmp); }
        }
      }
      const dim = probe(anySrc); if (dim) { entry.w = dim.w; entry.h = dim.h; }
    } else {
      manifest.placeholders.push(`video/${v.id}`);
      const png = path.join(dir, `_ph-${v.id}.png`);
      const basis = realStill(v.still) || realStill(v.standIn);
      if (FORCE || !exists(png) || (basis && mtime(basis) > mtime(png))) fs.writeFileSync(png, (await filmStandIn(v, 1600, 900)).buf);
      if (flipped || !fresh(posterOut, png)) await sharp(png).webp({ quality: 76 }).toFile(posterOut);
      if (hasFfmpeg) {
        // a slow drifting zoom, so "it moves" can be checked before the real film lands
        const vf = "scale=1600:900,zoompan=z='1.07+0.05*sin(2*PI*on/144)':x='iw/2-(iw/zoom/2)+30*sin(2*PI*on/144)':y='ih/2-(ih/zoom/2)':d=1:s=1280x720:fps=24";
        const o4 = path.join(dir, `${v.id}.mp4`), ow = path.join(dir, `${v.id}.webm`);
        if (flipped || !fresh(o4, png)) ffmpeg(['-loop', '1', '-i', png, '-t', '6', '-vf', vf, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '30', '-movflags', '+faststart', '-an', o4]);
        if (flipped || !fresh(ow, png)) ffmpeg(['-loop', '1', '-i', png, '-t', '6', '-vf', vf, '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuv420p', '-b:v', '0', '-crf', '40', '-an', ow]);
        for (const o of [o4, ow]) if (exists(o) && fs.statSync(o).size < 1000) fs.rmSync(o);   // a failed encode must not be served
        if (exists(o4)) entry.mp4 = `/assets/video/${v.id}.mp4`;
        if (exists(ow)) entry.webm = `/assets/video/${v.id}.webm`;
      }
    }
    if (!exists(posterOut)) {
      // last resort so the markup never points at a missing file
      const st = v.still && manifest.stills[v.still];
      const from = st ? path.join(OUT.assets, 'stills', `${v.still}-${st.widths[st.widths.length - 1]}.webp`) : null;
      if (from && exists(from)) fs.copyFileSync(from, posterOut);
      else await sharp(Buffer.from(placeholderSvg(v.id, 1280, 720, v.mood))).webp({ quality: 76 }).toFile(posterOut);
    }
    marker(dir, v.id, !real);
    manifest.video[v.id] = entry;
  }
  log(`video: ${Object.entries(manifest.video).map(([k, v]) => `${k}=${v ? (v.real ? `real${v.small.mp4 || v.small.webm ? ' (2 sizes)' : ''}` : 'placeholder') : 'absent'}`).join(', ')}`);
}

// ---------------------------------------------------------------------------------------------------
// 5. the scroll-scrubbed frame sequence (drop-fall)
// ---------------------------------------------------------------------------------------------------
function placeholderFrameSvg(i, n, w, h) {
  const t = (i - 1) / (n - 1);
  const fall = Math.min(1, t / 0.5); const y = h * (0.16 + 0.44 * fall * fall);
  const ring = Math.max(0, (t - 0.5) / 0.5); const ease = 1 - Math.pow(1 - ring, 3);
  const dropScale = (h * 0.12) / BOX.drop.h * (ring > 0 ? Math.max(0, 1 - ring * 4) : 1);
  const lines = Array.from({ length: 26 }, (_, k) => `<line x1="0" x2="${w}" y1="${h * (0.62 + k * 0.016)}" y2="${h * (0.62 + k * 0.016)}" stroke="${C.musk}" stroke-opacity="${0.1 + (k % 2) * 0.06}" stroke-width="1"/>`).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
  <defs><radialGradient id="g" cx="50%" cy="40%" r="80%"><stop offset="0" stop-color="${C.oud}"/><stop offset="1" stop-color="${C.night}"/></radialGradient>
  <linearGradient id="c" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5b5046"/><stop offset="1" stop-color="#1c1513"/></linearGradient>
  <radialGradient id="m" cx="50%" cy="50%" r="50%"><stop offset="0.55" stop-color="${C.roseSoft}" stop-opacity="0"/><stop offset="0.85" stop-color="${C.roseSoft}" stop-opacity="${0.5 * (1 - ease)}"/><stop offset="1" stop-color="${C.roseSoft}" stop-opacity="0"/></radialGradient></defs>
  <rect width="${w}" height="${h}" fill="url(#g)"/>
  <rect y="${h * 0.6}" width="${w}" height="${h * 0.4}" fill="url(#c)"/>${lines}
  ${ring > 0 ? `<ellipse cx="${w / 2}" cy="${h * 0.66}" rx="${w * 0.42 * ease}" ry="${h * 0.12 * ease}" fill="url(#m)"/>` : ''}
  ${dropScale > 0.001 ? `<g transform="translate(${w / 2} ${y}) scale(${dropScale}) translate(${-BOX.drop.cx} ${-BOX.drop.cy})"><path d="${mark.drop}" fill="${C.rose}"/></g>` : ''}
  <text x="${w * 0.03}" y="${h * 0.95}" font-family="Arial, Helvetica, sans-serif" font-size="${h * 0.03}" fill="${C.roseSoft}" opacity="0.7">PLACEHOLDER · drop-fall · f_${String(i).padStart(3, '0')}</text>
</svg>`;
}

async function syncFrames() {
  const id = 'drop-fall';
  const outL = path.join(OUT.assets, 'frames', id, 'l'), outS = path.join(OUT.assets, 'frames', id, 's');
  mkdir(outL); mkdir(outS);
  const base = path.join(OUT.assets, 'frames', id);
  const isFrame = (f) => /^f_?\d+\.(webp|jpe?g|png)$/i.test(f);
  const numOf = (f) => parseInt(f.match(/\d+/)[0], 10);
  const framesIn = (d) => list(d).filter(isFrame).sort((a, b) => numOf(a) - numOf(b));
  // delivered: video/drop-fall/ (1280×720) and, for phones, video/drop-fall-sm/ (640×360; it may hold fewer frames)
  const srcL = path.join(SRC.video, id);
  const srcS = [`${id}-sm`, `${id}-s`, `${id}-small`, `${id}-phone`, `${id}-640`].map((d) => path.join(SRC.video, d)).find((d) => framesIn(d).length >= 12);
  let frames = framesIn(srcL), from = srcL, real = frames.length >= 12;
  const mp4 = [path.join(SRC.video, `${id}.mp4`), path.join(SRC.video, `${id}.webm`)].find(exists);

  if (!real && mp4 && hasFfmpeg) {
    // the film exists but nobody exported frames: cut 120 evenly spaced ones ourselves
    const tmp = path.join(base, '_extract'); mkdir(tmp);
    const probe = spawnSync('ffprobe', ['-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_frames', '-of', 'csv=p=0', mp4], { encoding: 'utf8' });
    const total = parseInt((probe.stdout || '').trim(), 10) || 120;
    const step = Math.max(1, total / 120);
    if (FORCE || list(tmp).length < 12 || mtime(path.join(tmp, list(tmp)[0] || 'x')) < mtime(mp4)) {
      for (const f of list(tmp)) fs.rmSync(path.join(tmp, f));
      ffmpeg(['-i', mp4, '-vf', `select='lt(mod(n\\,${step.toFixed(4)})\\,1)',scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720`, '-vsync', 'vfr', '-frames:v', '120', path.join(tmp, 'f_%03d.png')]);
    }
    frames = framesIn(tmp); from = tmp; real = frames.length >= 12;
    if (real) manifest.notes.push(`frames/${id}: cut from ${path.basename(mp4)} (${frames.length} frames)`);
  }

  const flipped = wasPlaceholder(base, id) !== !real;
  let count, countS;
  /** copy a delivered frame untouched when it already is a webp of the right size, otherwise re-encode it */
  const put = async (src, out, w, h, q) => {
    if (!flipped && fresh(out, src)) return;
    const meta = await sharp(src).metadata();
    if (meta.format === 'webp' && meta.width === w && meta.height === h) fs.copyFileSync(src, out);
    else await sharp(src).resize(w, h, { fit: 'cover' }).webp({ quality: q, effort: 4 }).toFile(out);
  };
  if (real) {
    count = frames.length;
    for (let i = 0; i < count; i++) await put(path.join(from, frames[i]), path.join(outL, `f_${String(i + 1).padStart(3, '0')}.webp`), 1280, 720, 72);
    const small = srcS ? framesIn(srcS) : null;
    if (small) { countS = small.length; for (let i = 0; i < countS; i++) await put(path.join(srcS, small[i]), path.join(outS, `f_${String(i + 1).padStart(3, '0')}.webp`), 640, 360, 62); }
    else { countS = count; for (let i = 0; i < count; i++) await put(path.join(from, frames[i]), path.join(outS, `f_${String(i + 1).padStart(3, '0')}.webp`), 640, 360, 62); }
  } else {
    count = countS = 120;
    manifest.placeholders.push(`frames/${id}`);
    const first = realStill('drop-start');
    const stamp = path.join(base, '.basis');
    const basis = first ? `still:${mtime(first)}` : 'drawn';
    const stale = flipped || FORCE || !exists(stamp) || fs.readFileSync(stamp, 'utf8') !== basis;
    const baseL = first ? await sharp(first).resize(1280, 720, { fit: 'cover' }).toBuffer() : null;
    const baseS = first ? await sharp(first).resize(640, 360, { fit: 'cover' }).toBuffer() : null;
    const ringSvg = (i, w, h) => {
      const t = (i - 1) / (count - 1), r = Math.max(0, (t - 0.45) / 0.55), e = 1 - Math.pow(1 - r, 3);
      return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><defs><radialGradient id="m" cx="50%" cy="50%" r="50%"><stop offset="0.5" stop-color="#fff6e0" stop-opacity="0"/><stop offset="0.86" stop-color="#fff6e0" stop-opacity="${(0.55 * (1 - e)).toFixed(3)}"/><stop offset="1" stop-color="#fff6e0" stop-opacity="0"/></radialGradient></defs>
      ${r > 0 ? `<ellipse cx="${w / 2}" cy="${h * 0.7}" rx="${(w * 0.46 * e).toFixed(1)}" ry="${(h * 0.2 * e).toFixed(1)}" fill="url(#m)"/>` : ''}
      <text x="${w * 0.03}" y="${h * 0.955}" font-family="Arial, Helvetica, sans-serif" font-size="${Math.round(h * 0.026)}" fill="${C.roseSoft}" opacity="0.8">PLACEHOLDER · drop-fall · f_${String(i).padStart(3, '0')} (still, the film is not delivered yet)</text></svg>`;
    };
    for (let i = 1; i <= count; i++) {
      const name = `f_${String(i).padStart(3, '0')}.webp`;
      const oL = path.join(outL, name), oS = path.join(outS, name);
      if (stale || !exists(oL)) {
        if (baseL) await sharp(baseL).composite([{ input: Buffer.from(ringSvg(i, 1280, 720)) }]).webp({ quality: 64 }).toFile(oL);
        else await sharp(Buffer.from(placeholderFrameSvg(i, count, 1280, 720))).webp({ quality: 60 }).toFile(oL);
      }
      if (stale || !exists(oS)) {
        if (baseS) await sharp(baseS).composite([{ input: Buffer.from(ringSvg(i, 640, 360)) }]).webp({ quality: 58 }).toFile(oS);
        else await sharp(Buffer.from(placeholderFrameSvg(i, count, 640, 360))).webp({ quality: 55 }).toFile(oS);
      }
    }
    fs.writeFileSync(stamp, basis);
  }
  // drop frames left over from a longer previous sequence
  for (const [d, n] of [[outL, count], [outS, countS]]) for (const f of list(d)) { if (isFrame(f) && numOf(f) > n) fs.rmSync(path.join(d, f)); }
  marker(base, id, !real);
  manifest.frames[id] = { real, count, pad: 3, l: { dir: `/assets/frames/${id}/l`, w: 1280, h: 720, count }, s: { dir: `/assets/frames/${id}/s`, w: 640, h: 360, count: countS }, poster: `/assets/frames/${id}/l/f_001.webp` };
  log(`frames: ${id} ${real ? 'real' : 'placeholder'} × ${count} (phone set × ${countS})`);
}

// ---------------------------------------------------------------------------------------------------
// 6. real product photographs (the maker's own packshots; NEVER generated by AI)
// ---------------------------------------------------------------------------------------------------
// A photo is found by its key: 03-assets/products-source/<key>*.jpg|png|webp or product-<key>*.* (first match
// wins, so name the preferred shot <key>.jpg). A missing photo becomes a labelled white card, never an AI image.
const PRODUCTS = [
  { key: 'wash', label: 'Eau de linge 500 ml' },
  { key: 'mist', label: 'Brume de tissu 200 ml' },
  { key: 'dose', label: 'Dose 25 ml' },
  { key: 'sachet', label: "Sachets d'armoire" },
  { key: 'gift', label: 'Coffret' },
];
const productSource = (key) => list(SRC.products).filter((f) => /\.(jpe?g|png|webp)$/i.test(f))
  .find((f) => { const b = f.toLowerCase(); return b.startsWith(`${key}.`) || b.startsWith(`${key}-`) || b.startsWith(`product-${key}`); });
const productPlaceholder = (key, label) => `<svg xmlns="http://www.w3.org/2000/svg" width="900" height="1200" viewBox="0 0 900 1200">
  <rect width="900" height="1200" fill="#ffffff"/>
  <rect x="300" y="330" width="300" height="560" rx="46" fill="none" stroke="#cdbfb2" stroke-width="4" stroke-dasharray="14 12"/>
  <text x="450" y="960" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="30" fill="#8d7e72" letter-spacing="3">PLACEHOLDER · ${key}</text>
  <text x="450" y="1004" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="24" fill="#a3958a">${label.replace(/&/g, '&amp;').replace(/'/g, '&#39;')}</text>
  <text x="450" y="1042" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="20" fill="#b3a69b">the maker's own photo goes here</text>
</svg>`;

async function syncProducts() {
  const dir = path.join(OUT.assets, 'products'); mkdir(dir);
  for (const p of PRODUCTS) {
    const found = productSource(p.key);
    if (!found) {
      const out9 = path.join(dir, `${p.key}-900.webp`), out4 = path.join(dir, `${p.key}-450.webp`);
      if (FORCE || !wasPlaceholder(dir, p.key) || !exists(out9) || !exists(out4)) {
        const png = await sharp(Buffer.from(productPlaceholder(p.key, p.label))).png().toBuffer();
        await sharp(png).webp({ quality: 80 }).toFile(out9);
        await sharp(png).resize(450, 600).webp({ quality: 80 }).toFile(out4);
      }
      marker(dir, p.key, true);
      manifest.placeholders.push(`products/${p.key}`);
      manifest.products[p.key] = { base: `/assets/products/${p.key}`, widths: [900, 450], w: 900, h: 1200, alpha: false, source: null, placeholder: true };
      continue;
    }
    const file = path.join(SRC.products, found);
    const flipped = wasPlaceholder(dir, p.key);
    marker(dir, p.key, false);
    const meta = await sharp(file).metadata();
    const { data, info } = await sharp(file).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
    // does the file carry a real cut-out (transparent corners)?
    const px = (x, y) => { const i = (y * info.width + x) * 4; return [data[i], data[i + 1], data[i + 2], data[i + 3]]; };
    const corners = [px(2, 2), px(info.width - 3, 2), px(2, info.height - 3), px(info.width - 3, info.height - 3), px(info.width >> 1, 2)];
    const alpha = meta.hasAlpha && corners.every((c) => c[3] < 20);
    let img;
    if (alpha) {
      img = sharp(file).trim({ threshold: 2 });
    } else {
      // white or light studio background: lift it to pure white so the photo can sit on linen with multiply blending
      const lows = corners.map((c) => Math.min(c[0], c[1], c[2]));
      const white = Math.max(215, Math.min(...lows) - 3);
      const gain = 255 / white;
      img = sharp(await sharp(file).flatten({ background: '#fff' }).linear(gain, 0).toBuffer()).trim({ background: '#fff', threshold: 14 });
    }
    const trimmed = await img.toBuffer({ resolveWithObject: true });
    const bg = alpha ? { r: 0, g: 0, b: 0, alpha: 0 } : { r: 255, g: 255, b: 255, alpha: 1 };
    const sizes = [[900, 1200], [450, 600]]; const made = [];
    for (const [w, h] of sizes) {
      const out = path.join(dir, `${p.key}-${w}.webp`);
      if (FORCE || flipped || !fresh(out, file)) {
        await sharp(trimmed.data).resize(Math.round(w * 0.86), Math.round(h * 0.9), { fit: 'inside', withoutEnlargement: false })
          .extend({ top: 0, bottom: 0, left: 0, right: 0, background: bg }).toBuffer()
          .then((b) => sharp(b).resize(w, h, { fit: 'contain', background: bg }).webp({ quality: 86, alphaQuality: 90, effort: 5 }).toFile(out));
      }
      made.push(w);
    }
    manifest.products[p.key] = { base: `/assets/products/${p.key}`, widths: made, w: 900, h: 1200, alpha, source: path.basename(file) };
  }
  log(`products: ${Object.entries(manifest.products).map(([k, v]) => `${k}${v.placeholder ? ' (placeholder)' : v.alpha ? ' (cut-out)' : ' (multiply)'}`).join(', ')}`);
}

// ---------------------------------------------------------------------------------------------------
// 7. grain tile and Open Graph image
// ---------------------------------------------------------------------------------------------------
async function syncGrain() {
  const out = path.join(OUT.assets, 'grain.png');
  if (!FORCE && exists(out)) return;
  const s = 220; const buf = Buffer.alloc(s * s * 4);
  for (let i = 0; i < s * s; i++) { const v = Math.floor(Math.random() * 255); buf[i * 4] = buf[i * 4 + 1] = buf[i * 4 + 2] = v; buf[i * 4 + 3] = 255; }
  await sharp(buf, { raw: { width: s, height: s, channels: 4 } }).png({ compressionLevel: 9, palette: true, colours: 32 }).toFile(out);
}

async function syncOg() {
  const out = path.join(OUT.assets, 'og.jpg');
  // 1. an image the brand agent delivered  2. one composed with the real fonts by scripts/make-og.py (kept)
  // 3. outlined bilingual lockup on night   4. the mark alone
  const delivered = list(SRC.brand).find((f) => /^og[-_]?image.*\.(jpe?g|png)$/i.test(f));
  if (delivered) { await sharp(path.join(SRC.brand, delivered)).resize(1200, 630, { fit: 'cover' }).jpeg({ quality: 86 }).toFile(out); manifest.og = 'brand file'; return; }
  if (exists(out) && exists(path.join(OUT.assets, '.og-composed'))) { manifest.og = 'composed in Chromium with the real fonts (scripts/make-og.py)'; return; }
  const lock = list(SRC.brand).find((f) => /^lockup-bilingual.*(ivory|night|light|reverse).*\.svg$/i.test(f)) || list(SRC.brand).find((f) => /^lockup-bilingual.*\.svg$/i.test(f));
  const bg = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630"><defs><radialGradient id="g" cx="50%" cy="45%" r="75%"><stop offset="0" stop-color="${C.oud}"/><stop offset="1" stop-color="${C.night}"/></radialGradient></defs><rect width="1200" height="630" fill="url(#g)"/></svg>`;
  let overlay;
  if (lock) { overlay = await sharp(path.join(SRC.brand, lock), { density: 300 }).resize(940, 380, { fit: 'inside' }).png().toBuffer(); manifest.og = `outlined lockup ${lock}`; }
  else {
    const m = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${VIEWBOX}" width="${Math.round(400 * VB[2] / VB[3])}" height="400"><path d="${mark.upper}" fill="${C.ivory}"/><path d="${mark.lower}" fill="${C.linen}"/><path d="${mark.drop}" fill="${C.rose}"/></svg>`;
    overlay = await sharp(Buffer.from(m)).png().toBuffer(); manifest.og = 'mark only (fallback)';
  }
  await sharp(Buffer.from(bg)).composite([{ input: overlay, gravity: 'centre' }]).jpeg({ quality: 88 }).toFile(out);
}

// ---------------------------------------------------------------------------------------------------
mkdir(OUT.assets);
syncBrand();
await syncStills();
await syncVideo();
await syncFrames();
await syncProducts();
await syncGrain();
await syncOg();
// the asset agent's own manifest carries alt text and credits: keep a copy beside ours if it exists
if (exists(SRC.manifest)) { try { manifest.source_manifest = JSON.parse(fs.readFileSync(SRC.manifest, 'utf8')); } catch { manifest.notes.push('03-assets/manifest.json exists but is not valid JSON'); } }
fs.writeFileSync(path.join(OUT.data, 'assets.gen.json'), JSON.stringify(manifest, null, 1));
log(`manifest → src/data/assets.gen.json · placeholders: ${manifest.placeholders.length ? manifest.placeholders.join(', ') : 'none'}`);
if (manifest.notes.length) log('notes:\n  - ' + manifest.notes.join('\n  - '));
