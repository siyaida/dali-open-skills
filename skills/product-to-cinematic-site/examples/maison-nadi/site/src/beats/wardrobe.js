// 5 · wardrobe — one cloth swatch per scent. Choosing one re-dresses the large mark: a shader shows the
// tinted cloth texture through the mark (mask drawn from the exact paths), with a ripple that starts on the
// side the swatch hangs and carries the new cloth across. Tints and cloths live in src/data/scents.js.
// Without WebGL (or with reduced motion) the mark is a CSS mask over the same tinted texture.
import gsap from 'gsap';
import { $, $$, env, data, loop, watch, clamp, hexToRgb } from '../lib/env.js';
import { createQuad, loadImage } from '../lib/glquad.js';
import { markMaskCanvas } from '../lib/mark.js';

const FRAG = `
precision highp float;
varying vec2 vUv;
uniform sampler2D uMask, uTexA, uTexB;
uniform vec3 uTintA, uTintB; uniform float uSheenA, uSheenB;
uniform float uMix, uTime, uAspect; uniform vec2 uOrigin;
void main(){
  vec2 a = vec2(vUv.x*uAspect, vUv.y), o = vec2(uOrigin.x*uAspect, uOrigin.y);
  float d = distance(a,o);
  float band = d - (uMix*2.0 - 0.3);                             // the travelling front of the ripple
  float life = sin(clamp(uMix,0.,1.)*3.14159);
  float wave = sin(band*24.0)*exp(-band*band*16.0)*life;
  float m = smoothstep(0.09, -0.09, band);                        // 1 = already wearing the new cloth
  // slow folds, so the cloth is never a flat fill
  float f1 = sin(a.x*6.6 + sin(a.y*3.7+uTime*.33)*1.25 + uTime*.21);
  float f2 = sin(a.y*5.2 - a.x*2.9 + uTime*.17);
  float fold = f1*.62 + f2*.38;
  vec2 dir = normalize(a-o+1e-4);
  vec2 disp = dir*wave*0.03 + vec2(cos(a.x*6.6+uTime*.21), sin(a.y*5.2))*fold*0.004;
  vec2 tuv = (a+disp)*2.3;
  vec3 ca = texture2D(uTexA, tuv).rgb*uTintA, cb = texture2D(uTexB, tuv).rgb*uTintB;
  vec3 col = mix(ca, cb, m)/0.80;                                 // the grey textures sit near 0.8: keep the tint true
  vec3 mk = texture2D(uMask, vUv + disp*0.3).rgb;
  float light = 0.93 + fold*0.075 + wave*0.5;
  light *= mix(0.70, 1.05, smoothstep(0.30, 0.96, mk.b));         // padded edge: darker towards the outline
  float sheen = mix(uSheenA,uSheenB,m)*pow(max(0.,fold*.5+.5),5.0)*0.22;
  col = col*light + sheen + wave*0.06;
  float alpha = smoothstep(0.42, 0.58, mk.r);
  gl_FragColor = vec4(col*alpha, alpha);
}`;
const SHEEN = { satin: 1, cotton: 0.15, linen: 0.1, velvet: 0.45 };

export function initWardrobe() {
  const section = $('#wardrobe'), box = $('.wardrobe__s'), cssCloth = $('.wardrobe__cloth'), canvas = $('.wardrobe__canvas');
  const swatches = $$('.swatch', section), count = $('.wardrobe__count b', section);
  const nameEl = $('.wardrobe__name span', section), moodEl = $('.wardrobe__mood span', section);
  const scents = data.scents || [];
  if (!swatches.length) return;
  let current = 0, quad = null, textures = {}, mixT = null;
  const u = { mix: 1 };

  // ---- label
  function label(i, animate) {
    const b = swatches[i], name = $('.swatch__name', b).textContent, mood = b.dataset.mood || '';
    count.textContent = String(i + 1).padStart(2, '0');
    if (!animate) { nameEl.textContent = name; moodEl.textContent = mood; return; }
    gsap.killTweensOf([nameEl, moodEl]);
    gsap.to([nameEl, moodEl], {
      yPercent: -110, duration: 0.32, ease: 'power2.in', stagger: 0.04,
      onComplete() {
        nameEl.textContent = name; moodEl.textContent = mood;
        gsap.fromTo([nameEl, moodEl], { yPercent: 110 }, { yPercent: 0, duration: 0.9, ease: 'expo.out', stagger: 0.07 });
      },
    });
  }

  // ---- choose
  function choose(i, from) {
    if (i === current) return;
    const prev = current; current = i;
    swatches.forEach((b, k) => { b.classList.toggle('is-on', k === i); b.setAttribute('aria-pressed', k === i ? 'true' : 'false'); });
    label(i, env.motion);
    const s = scents[i] || {};
    // CSS version (also the fallback)
    box.style.setProperty('--tint', s.tint); box.style.setProperty('--tex', `url('${data.cloth[s.cloth]}')`);
    if (!quad) return;
    // ripple origin: the side of the mark nearest to the swatch that was touched
    const r = box.getBoundingClientRect(), f = (from || swatches[i]).getBoundingClientRect();
    const ox = clamp((f.left + f.width / 2 - r.left) / r.width, -0.25, 1.25), oy = clamp(1 - (f.top + f.height / 2 - r.top) / r.height, -0.15, 1.15);
    if (mixT) mixT.kill();
    const p = scents[prev] || s;
    setSide('A', p);
    setSide('B', s);
    quad.set('uOrigin', [ox, oy]);
    u.mix = 0;
    mixT = gsap.to(u, { mix: 1, duration: 1.5, ease: 'power2.out', onComplete() { setSide('A', s); u.mix = 1; mixT = null; } });
  }
  function setSide(side, s) {
    if (!quad || !s) return;
    if (textures[s.cloth]) quad.bind(`cloth-${s.cloth}`, `uTex${side}`);
    quad.set(`uTint${side}`, hexToRgb(s.tint));
    quad.set(`uSheen${side}`, SHEEN[s.cloth] ?? 0.2);
  }

  swatches.forEach((b, i) => {
    b.addEventListener('click', () => choose(i, b));
    b.addEventListener('focus', () => { if (b.matches(':focus-visible')) choose(i, b); });
    b.addEventListener('pointerenter', (e) => { if (e.pointerType === 'mouse') choose(i, b); });
  });
  // arrow keys walk the rail
  $('.wardrobe__rail', section).addEventListener('keydown', (e) => {
    const step = { ArrowRight: env.rtl ? -1 : 1, ArrowLeft: env.rtl ? 1 : -1, ArrowDown: 5, ArrowUp: -5 }[e.key];
    if (!step) return;
    const i = swatches.indexOf(document.activeElement); if (i < 0) return;
    const n = clamp(i + step, 0, swatches.length - 1);
    e.preventDefault(); swatches[n].focus();
  });

  // the large cloth texture behind the mark is only fetched when the beat comes near (CSS holds it back under html.js)
  let near = null;
  near = watch(section, (vis) => { if (vis) { box.classList.add('is-near'); near?.disconnect(); } }, '80%');

  // ---- the shader version
  if (!env.webgl || !env.motion) return;
  let booted = false;
  watch(section, (vis) => { if (vis && !booted) { booted = true; boot(); } if (raf) vis ? raf.start() : raf.stop(); }, '40%');
  let raf = null;

  async function boot() {
    try {
      const kinds = [...new Set(scents.map((s) => s.cloth))];
      const imgs = await Promise.all(kinds.map((k) => loadImage(data.cloth[k])));
      quad = createQuad(canvas, FRAG, { alpha: true });
      if (!quad) return;
      quad.texture('uMask', markMaskCanvas(1024));
      kinds.forEach((k, j) => { textures[k] = quad.texture(`cloth-${k}`, imgs[j], { repeat: true, mirror: true }) || true; });
      const size = () => { const d = env.dpr(2); quad.resize(Math.round(box.clientWidth * d), Math.round(box.clientHeight * d)); quad.set('uAspect', box.clientWidth / box.clientHeight); };
      new ResizeObserver(size).observe(box); size();
      const s = scents[current];
      setSide('A', s); setSide('B', s); quad.set('uOrigin', [0.5, 0.5]);
      raf = loop((t) => { quad.set('uTime', t % 900); quad.set('uMix', u.mix); quad.draw(); });
      raf.start();
      requestAnimationFrame(() => document.documentElement.classList.add('wardrobe-gl'));
    } catch (err) { console.warn('[wardrobe] shader off, CSS cloth stays', err); quad = null; }
  }
  void cssCloth;
}
