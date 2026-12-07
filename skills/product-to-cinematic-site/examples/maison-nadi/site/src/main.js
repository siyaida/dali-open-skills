// Maison Nadi — "Linen remembers" (example). Boot order: environment → scroll → beats (in page order, so the pinned
// ranges stack correctly) → the fixed chrome (thread, pointer drop, page colour) → loader → hero entrance.
import { env, $$ } from './lib/env.js';
import { initScroll, lenis, gsap, ScrollTrigger, docTop, scrollToEl } from './lib/scroll.js';
import { initReveals } from './lib/reveal.js';
import { initThread, measureThread, updateThread } from './lib/thread.js';
import { initCursor } from './lib/cursor.js';
import { refreshTheme, updateTheme } from './lib/theme.js';
import { fitLockups } from './lib/lockup.js';
import { initMedia } from './lib/media.js';
import { runLoader } from './beats/loader.js';
import { initDrop } from './beats/drop.js';
import { initFall } from './beats/fall.js';
import { initFibre } from './beats/fibre.js';
import { initRange } from './beats/range.js';
import { initWardrobe } from './beats/wardrobe.js';
import { initGulf } from './beats/gulf.js';
import { initHouse } from './beats/house.js';
import { initPlay } from './beats/play.js';
import { initClose } from './beats/close.js';

const root = document.documentElement;
root.classList.toggle('motion', env.motion);
root.classList.toggle('reduced', !env.motion);
root.classList.add(env.webgl ? 'webgl' : 'no-webgl');

// the language switch always wins: remember a manual choice (the inline script in <head> honours it)
for (const a of $$('.langs a[data-lang]')) a.addEventListener('click', () => { try { localStorage.setItem('site-lang', a.dataset.lang); } catch { /* private mode */ } });

if (env.motion && !location.hash) { try { history.scrollRestoration = 'manual'; } catch { /* old browsers */ } window.scrollTo(0, 0); }

initScroll();
if (lenis) lenis.stop();
fitLockups();

const safely = (name, fn) => { try { return fn(); } catch (e) { console.error(`[site] ${name} failed; the static version of that beat stays`, e); return null; } };
const hero = safely('drop', initDrop) || { enter() {} };
safely('fall', initFall);
safely('fibre', initFibre);
safely('range', initRange);
safely('wardrobe', initWardrobe);
safely('gulf', initGulf);
safely('house', initHouse);
safely('play', initPlay);
safely('close', initClose);
if (env.motion) safely('reveals', initReveals);
safely('media', () => initMedia($$('.drop__video, .chapter__video, .house__video')));
safely('thread', initThread);
safely('cursor', initCursor);

// the veil under the fixed header is only needed where copy scrolls past the logo; over the full-bleed beats
// (film, weave, linen, the Gulf chapters) it would read as a band across the picture, so it lifts there
// (the Gulf chapters keep a lighter veil: their bright walls and curtains would otherwise swallow the header's ivory)
const VEIL_FREE = new Set(['drop', 'fall', 'fibre', 'range']);
let spans = [], under = '';
const measureSpans = () => { spans = $$('main > .beat').map((s) => { const top = docTop(s); return { id: s.id, top, bottom: top + s.offsetHeight }; }); };
const updateVeil = () => {
  const y = window.scrollY + 40, s = spans.find((b) => y >= b.top && y < b.bottom), id = s ? s.id : 'foot';
  if (id !== under) { under = id; root.classList.toggle('veil-off', VEIL_FREE.has(id)); root.classList.toggle('veil-soft', id === 'gulf'); }
};

ScrollTrigger.addEventListener('refresh', () => { measureThread(); refreshTheme(); measureSpans(); under = ''; updateVeil(); });
ScrollTrigger.sort();
ScrollTrigger.refresh();
if (env.motion) gsap.ticker.add((t, dms) => { updateThread(Math.min(0.05, dms / 1000)); updateTheme(); updateVeil(); });
else {
  const onScroll = () => { updateThread(0.016); updateTheme(); };
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', () => { measureThread(); refreshTheme(); });
  window.addEventListener('load', () => { measureThread(); refreshTheme(); });
}

// fonts change line breaks and heights: re-fit the lockups and re-measure every pinned range once they are in
(document.fonts?.ready || Promise.resolve()).then(() => { fitLockups(); ScrollTrigger.refresh(); });
window.addEventListener('load', () => ScrollTrigger.refresh());

const start = () => { if (lenis) lenis.start(); };
setTimeout(start, 6500);     // whatever happens, the page scrolls
runLoader({ onReveal: (fromLoader) => { hero.enter(fromLoader); start(); } }).then(() => {
  start();
  if (location.hash) { const t = document.querySelector(location.hash); if (t) scrollToEl(t, true); }
});

// QA arc (used by the screenshot script): jump to a beat at a given progress through its pinned range
window.__site = {
  env, lenis, ScrollTrigger,
  goto(id, p = 0) {
    const el = document.getElementById(id); if (!el) return -1;
    const st = ScrollTrigger.getAll().find((s) => s.trigger === el && s.pin);
    const y = Math.round(st ? st.start + (st.end - st.start) * p : docTop(el) + Math.max(0, el.offsetHeight - innerHeight) * p);
    if (lenis) lenis.scrollTo(y, { immediate: true, force: true }); else window.scrollTo(0, y);
    ScrollTrigger.update();
    return y;
  },
};
