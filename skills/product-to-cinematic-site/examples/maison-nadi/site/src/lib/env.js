// What this visitor's browser allows. Query switches are for QA only: ?motion=0  ?webgl=0  ?loader=0
const q = new URLSearchParams(location.search);
const root = document.documentElement;

function hasWebGL() {
  if (q.get('webgl') === '0') return false;
  try {
    const c = document.createElement('canvas');
    return !!(c.getContext('webgl2') || c.getContext('webgl'));
  } catch { return false; }
}

export const env = {
  lang: root.lang || 'en',
  rtl: root.dir === 'rtl',
  reduced: matchMedia('(prefers-reduced-motion: reduce)').matches || q.get('motion') === '0',
  fine: matchMedia('(hover: hover) and (pointer: fine)').matches,
  webgl: hasWebGL(),
  skipLoader: q.get('loader') === '0' || root.classList.contains('seen'),
  qa: q.get('qa') === '1',            // screenshot runs on a software renderer: let animations keep real time at low frame rates
  get small() { return innerWidth <= 720; },
  get portrait() { return innerWidth <= 900 || innerWidth / innerHeight <= 1; },
  dpr(max = 2) { return Math.min(window.devicePixelRatio || 1, max); },
};
env.motion = !env.reduced;

export const data = (() => {
  try { return JSON.parse(document.getElementById('site-data').textContent); } catch { return {}; }
})();

export const $ = (sel, el = document) => el.querySelector(sel);
export const $$ = (sel, el = document) => Array.from(el.querySelectorAll(sel));
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
export const hexToRgb = (hex) => { const n = parseInt(hex.replace('#', ''), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };

/** run cb(isVisible) when el enters / leaves the viewport (with a margin) */
export function watch(el, cb, margin = '10%') {
  if (!('IntersectionObserver' in window)) { cb(true); return { disconnect() {} }; }
  const io = new IntersectionObserver((es) => { for (const e of es) cb(e.isIntersecting); }, { rootMargin: `${margin} 0px ${margin} 0px` });
  io.observe(el);
  return io;
}

/** a rAF loop that only runs while `active` — used by every canvas so nothing renders off-screen */
export function loop(fn) {
  let id = 0, on = false, last = 0;
  const tick = (t) => { if (!on) return; const dt = Math.max(0, Math.min(env.qa ? 0.4 : 0.05, (t - last) / 1000)); last = t; fn(t / 1000, dt); id = requestAnimationFrame(tick); };
  return {
    start() { if (on) return; on = true; last = performance.now(); id = requestAnimationFrame(tick); },
    stop() { on = false; cancelAnimationFrame(id); },
    get running() { return on; },
  };
}
