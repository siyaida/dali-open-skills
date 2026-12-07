// 2 · fall — a pinned, scroll-scrubbed image sequence on a canvas (the drop falls and lands on linen).
// Frames load lazily and progressively (every 8th first, then the gaps), the 640-px set on small screens,
// and the poster <img> stays underneath until the first frame is drawn.
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { $, $$, env, data, clamp, watch } from '../lib/env.js';

export function initFall() {
  const section = $('#fall'), stage = $('.fall__stage'), canvas = $('.fall__canvas');
  const lines = $$('.fall__line', stage), caption = $('.fall__caption', stage);
  if (!env.motion || !data.frames) return;
  const g = canvas.getContext('2d');
  if (!g) { canvas.style.display = 'none'; return; }

  const F = data.frames, set = env.small ? F.s : F.l, N = set.count;
  const url = (i) => `${set.dir}/f_${String(i + 1).padStart(F.pad, '0')}.webp`;
  const frames = new Array(N).fill(null);
  let want = 0, drawn = -1, cw = 1, ch = 1, stage1 = false, stage2 = false, near = false;

  function size() {
    const dpr = env.dpr(1.25);
    cw = canvas.width = Math.round(stage.clientWidth * dpr); ch = canvas.height = Math.round(stage.clientHeight * dpr);
    drawn = -1; render();
  }
  function nearest(i) {
    if (frames[i]) return i;
    for (let d = 1; d < N; d++) { if (i - d >= 0 && frames[i - d]) return i - d; if (i + d < N && frames[i + d]) return i + d; }
    return -1;
  }
  function render() {
    const i = nearest(want);
    if (i < 0 || i === drawn) return;
    const img = frames[i], s = Math.max(cw / img.naturalWidth, ch / img.naturalHeight);
    const w = img.naturalWidth * s, h = img.naturalHeight * s;
    // on phones the drop sits off-centre (towards the end side) so the lines have clear air beside it
    const shift = env.small ? (env.rtl ? -1 : 1) * Math.min(0.18 * cw, (w - cw) / 2) : 0;
    g.drawImage(img, (cw - w) / 2 + shift, (ch - h) / 2, w, h);
    drawn = i;
  }
  function load(indices) {
    let k = 0;
    const next = () => {
      if (k >= indices.length) return;
      const i = indices[k++];
      if (frames[i]) { next(); return; }
      const img = new Image(); img.decoding = 'async';
      img.onload = () => { frames[i] = img; if (Math.abs(i - want) < 9) render(); next(); };
      img.onerror = next;
      img.src = url(i);
    };
    for (let c = 0; c < 6; c++) next();      // six at a time
  }
  const coarse = () => { if (stage1) return; stage1 = true; load([0, ...Array.from({ length: Math.ceil(N / 8) }, (_, j) => Math.min(N - 1, j * 8 + 8))]); };
  const full = () => {
    if (stage2) return; stage2 = true; coarse();
    const order = [];
    for (const step of [4, 2, 1]) for (let i = 0; i < N; i += step) if (!order.includes(i)) order.push(i);
    load(order);
  };
  // lazy: a first thin pass once the page has settled, everything as soon as the visitor starts to scroll
  // (the thin pass waits until the hero is loaded and playing, so it never competes with the hero film)
  // (a film that stalls can hold back `load` for ever in some browsers: 5 s is the latest it waits)
  const settled = new Promise((r) => { const go = () => setTimeout(r, 1500); if (document.readyState === 'complete') go(); else { window.addEventListener('load', go, { once: true }); setTimeout(r, 5000); } });
  watch(section, (vis) => { near = vis; if (vis) settled.then(coarse); }, '120%');
  window.addEventListener('scroll', function once() { if (window.scrollY > 40) { full(); window.removeEventListener('scroll', once); } }, { passive: true });
  if (window.scrollY > 40) full();

  new ResizeObserver(size).observe(stage);
  size();

  // ---- the three lines, in turn, then the caption
  gsap.set(lines, { autoAlpha: 0 });
  gsap.set(caption, { autoAlpha: 0 });
  const tl = gsap.timeline({
    defaults: { ease: 'power2.out' },
    scrollTrigger: {
      trigger: section, start: 'top top', end: '+=260%', pin: stage, scrub: true, anticipatePin: 1, invalidateOnRefresh: true,
      onUpdate(self) { want = Math.round(clamp((self.progress - 0.03) / 0.87) * (N - 1)); render(); },
    },
  });
  const inAt = [0.04, 0.34, 0.62], outAt = [0.27, 0.56, null];
  lines.forEach((l, i) => {
    tl.fromTo(l, { autoAlpha: 0, y: 34 }, { autoAlpha: 1, y: 0, duration: 0.09 }, inAt[i] ?? 0.62);
    if (outAt[i] != null) tl.to(l, { autoAlpha: 0, y: -26, duration: 0.07, ease: 'power2.in' }, outAt[i]);
  });
  tl.fromTo(caption, { autoAlpha: 0, y: 16 }, { autoAlpha: 1, y: 0, duration: 0.08 }, 0.8)
    .to({}, { duration: 0.001 }, 1);
  // the scene arrives out of the dark the hero left behind
  gsap.fromTo(stage, { opacity: 0.0 }, { opacity: 1, ease: 'none', scrollTrigger: { trigger: section, start: 'top 85%', end: 'top 15%', scrub: true } });
}
