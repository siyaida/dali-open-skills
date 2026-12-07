// 1 · drop (hero) — the silk film is visible only THROUGH the mark. A 2D canvas clips the film with the two
// arc paths (Path2D on the exact mark data), so each arc is a window that can move on its own. On the first
// scroll the arcs part like curtains and the dew drop detaches and falls out of the frame, into the next beat.
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { $, $$, env, loop, watch, clamp } from '../lib/env.js';
import { VB, BOX, path2d } from '../lib/mark.js';
import { arm } from '../lib/media.js';
import { playHeld } from '../lib/reveal.js';

export function initDrop() {
  const section = $('#drop'), stage = $('.drop__stage'), sBox = $('.drop__s');
  const canvas = $('.drop__canvas'), video = $('.drop__video'), poster = $('.drop__poster');
  const dew = $('.drop__dew-shape'), copy = $('.drop__copy'), cue = $('.drop__cue'), h1 = $('#drop-h');
  const soft = [$('.eyebrow', copy), $('.lede', copy), cue];

  if (!env.motion) return { enter() {} };
  const g = canvas.getContext('2d');
  if (!g) return { enter() { playHeld(h1); } };
  document.documentElement.classList.add('hero-canvas');

  const arcs = [{ id: 'upper', sgn: -1, box: BOX.upper, path: path2d('upper') }, { id: 'lower', sgn: 1, box: BOX.lower, path: path2d('lower') }];
  const st = { part: 0, film: 0, breathe: 1 };       // part: 0 locked → 1 parted; film: how much silk shows
  const ptr = { x: 0, y: 0, tx: 0, ty: 0 };
  const side = env.rtl ? -1 : 1;
  let W = 1, H = 1, dpr = 1, S = { x: 0, y: 0, w: 1, h: 1 }, visible = true;

  // the soft inner shadow along the edge of each window, rendered once per size into an offscreen canvas (a smooth
  // falloff made of many faint strokes, which would be too costly to redraw every frame) and blitted in draw()
  const PAD = 60;
  function bakeShade(hk) {
    const b = hk.box, res = Math.min(2.4, (S.h / VB.h) * dpr * 1.42);
    const c = document.createElement('canvas');
    c.width = Math.max(2, Math.round((b.w + PAD * 2) * res)); c.height = Math.max(2, Math.round((b.h + PAD * 2) * res));
    const x = c.getContext('2d'); if (!x) return null;
    x.setTransform(res, 0, 0, res, (PAD - b.x) * res, (PAD - b.y) * res);
    x.clip(hk.path);
    x.lineJoin = 'round'; x.strokeStyle = 'rgba(20,14,11,.062)';
    for (const w of [96, 82, 70, 59, 49, 40, 32, 25, 19, 14, 9, 5]) { x.lineWidth = w; x.stroke(hk.path); }
    return c;
  }
  function measure() {
    dpr = env.dpr(env.small ? 2 : 1.6);
    W = stage.clientWidth; H = stage.clientHeight;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    S = { x: sBox.offsetLeft, y: sBox.offsetTop, w: sBox.offsetWidth, h: sBox.offsetHeight };
    for (const hk of arcs) hk.shade = bakeShade(hk);
  }

  function draw(t) {
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, W, H);
    const k = S.h / VB.h, e = st.part;
    const src = video && video.readyState >= 2 && video.videoWidth ? video : (poster && poster.complete && poster.naturalWidth ? poster : null);
    const sw = src ? (src.videoWidth || src.naturalWidth) : 16, sh = src ? (src.videoHeight || src.naturalHeight) : 9;
    // the film is fixed to the stage (the arcs are windows sliding over it), centred on the mark and large enough to cover everything
    const fw = Math.max(W * 1.6, H * 1.3 * (sw / sh), S.w * 2.7), fh = fw * (sh / sw);
    const fx = S.x + S.w / 2 + ptr.x * 16 - e * side * 40 - fw / 2;
    const fy = S.y + S.h / 2 + ptr.y * 10 + Math.sin(t * 0.21) * 8 - fh / 2;
    const float = Math.sin(t * 0.6) * 2.2 * st.breathe * (1 - e);

    for (const hk of arcs) {
      const dx = hk.sgn * side * e * W * 0.34, dy = hk.sgn * (e * H * 0.2 + float);
      const rot = hk.sgn * side * e * -0.3, sc = 1 + e * 0.42;
      const hx = (hk.box.cx - VB.x) * k, hy = (hk.box.cy - VB.y) * k;
      g.save();
      g.translate(S.x + dx + hx, S.y + dy + hy); g.rotate(rot); g.scale(sc, sc); g.translate(-hx, -hy);
      g.scale(k, k); g.translate(-VB.x, -VB.y);
      const m = g.getTransform();
      g.clip(hk.path);
      g.fillStyle = '#24180F'; g.fillRect(VB.x - 300, VB.y - 300, VB.w + 600, VB.h + 600);
      if (src && st.film > 0.001) {
        g.setTransform(dpr, 0, 0, dpr, 0, 0);
        g.globalAlpha = st.film;
        g.drawImage(src, fx, fy, fw, fh);
        g.globalAlpha = 1;
        g.setTransform(m);
      }
      // volume: the edge of the window falls softly into shadow, then catches a hair of rose light
      g.lineJoin = 'round';
      if (hk.shade) g.drawImage(hk.shade, hk.box.x - PAD, hk.box.y - PAD, hk.box.w + PAD * 2, hk.box.h + PAD * 2);
      const rim = g.createLinearGradient(VB.x, VB.y, VB.x + VB.w, VB.y + VB.h);
      rim.addColorStop(0, 'rgba(244,236,223,.85)'); rim.addColorStop(0.45, 'rgba(230,189,181,.28)'); rim.addColorStop(1, 'rgba(201,145,138,.6)');
      g.strokeStyle = rim; g.lineWidth = 2.6 / (k * sc); g.stroke(hk.path);
      g.restore();
    }

    // the thread the drop leaves behind as it falls
    const fallen = Number(gsap.getProperty(dew, 'y')) || 0;
    if (fallen > 2) {
      const x = S.x + (BOX.drop.cx - VB.x) * k, y0 = S.y + (BOX.drop.y - VB.y) * k, y1 = y0 + fallen * k;
      const grad = g.createLinearGradient(0, y0, 0, y1);
      grad.addColorStop(0, 'rgba(201,145,138,0)'); grad.addColorStop(1, 'rgba(230,189,181,.85)');
      g.strokeStyle = grad; g.lineWidth = 1; g.beginPath(); g.moveTo(x, y0); g.lineTo(x, y1); g.stroke();
    }
  }

  const raf = loop((t, dt) => {
    ptr.x += (ptr.tx - ptr.x) * Math.min(1, dt * 3); ptr.y += (ptr.ty - ptr.y) * Math.min(1, dt * 3);
    draw(t);
  });

  measure();
  draw(0);
  new ResizeObserver(() => { measure(); draw(performance.now() / 1000); }).observe(stage);
  if (env.fine) window.addEventListener('pointermove', (e) => { ptr.tx = (e.clientX / innerWidth) * 2 - 1; ptr.ty = (e.clientY / innerHeight) * 2 - 1; }, { passive: true });

  // the film: attach now (it is the first thing seen), play only while the hero is on screen
  if (video) { arm(video); video.addEventListener('loadeddata', () => draw(performance.now() / 1000), { once: true }); }
  watch(section, (vis) => {
    visible = vis;
    if (vis) { raf.start(); if (video) { const p = video.play(); if (p) p.catch(() => {}); } }
    else { raf.stop(); if (video && !video.paused) video.pause(); }
  }, '5%');

  // hidden until the loader hands over
  gsap.set(soft, { autoAlpha: 0, y: 18 });

  // ---- scroll: arcs part, copy leaves, the drop falls
  const k0 = () => S.h / VB.h;
  const fallUnits = () => (H - (S.y + (BOX.drop.y - VB.y) * k0()) + 80) / k0();
  const tl = gsap.timeline({
    defaults: { ease: 'none' },
    scrollTrigger: { trigger: section, start: 'top top', end: '+=115%', pin: stage, scrub: true, anticipatePin: 1, invalidateOnRefresh: true },
  });
  tl.to(st, { part: 1, duration: 1, ease: 'power2.inOut' }, 0)
    .to(copy, { autoAlpha: 0, yPercent: -18, duration: 0.42, ease: 'power1.in' }, 0.02)
    // fromTo: the cue is hidden until the loader hands over, so a plain .to() would record 0 and never bring it back
    .fromTo(cue, { autoAlpha: 1 }, { autoAlpha: 0, duration: 0.12, immediateRender: false }, 0.002)
    .to(dew, { y: fallUnits, scaleY: 1.45, svgOrigin: `${BOX.drop.cx} ${BOX.drop.y}`, duration: 0.62, ease: 'power2.in' }, 0.2)
    // the parted arcs stay on stage until the fall beat rises under them, so no empty night frame opens between the two
    .to(canvas, { opacity: 0, duration: 0.14, ease: 'power1.in' }, 0.86);

  return {
    /** called by the loader when it hands the mark over (or at once when there is no loader) */
    enter(fromLoader) {
      playHeld(h1);
      gsap.to(st, { film: 1, duration: fromLoader ? 1.8 : 1.2, ease: 'power2.out', delay: fromLoader ? 0.25 : 0 });
      gsap.to(soft, { autoAlpha: 1, y: 0, duration: 1.2, ease: 'expo.out', stagger: 0.12, delay: fromLoader ? 0.55 : 0.2 });
      if (fromLoader) gsap.from(dew, { opacity: 0, duration: 0.3, delay: 0.75 });
    },
    get visible() { return visible; },
  };
}
