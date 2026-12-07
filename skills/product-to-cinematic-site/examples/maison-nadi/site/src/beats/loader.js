// 0 · loader — the two arcs arrive from opposite sides and lock into the mark; the dew drop appears in the gap;
// the bilingual logo is set either side. Then the mark itself flies into the hero's mark (same shape, so the
// ivory arcs simply dissolve into windows on the silk). Shown once per session; never with reduced motion.
import gsap from 'gsap';
import { $, $$, env } from '../lib/env.js';
import { BOX } from '../lib/mark.js';

const root = document.documentElement;

export function runLoader({ onReveal }) {
  const el = $('#loader');
  const finish = () => { root.classList.add('loaded'); try { sessionStorage.setItem('site-seen', '1'); } catch { /* private mode */ } };
  if (!el || env.skipLoader || !env.motion || getComputedStyle(el).display === 'none') {
    finish(); onReveal(false);
    return Promise.resolve();
  }
  return new Promise((resolve) => {
    const markEl = $('.loader__mark', el);
    const upper = $('.mark__upper', el), lower = $('.mark__lower', el), drop = $('.mark__drop', el);
    const names = $$('.loader__name', el), rules = $$('.lockup__rule', el);
    const o = (b) => `${b.cx} ${b.cy}`;
    let fontsReady = false;
    const tl = gsap.timeline({ defaults: { ease: 'expo.out' } });
    (document.fonts?.ready || Promise.resolve()).then(() => { fontsReady = true; if (tl.paused()) tl.play(); });
    setTimeout(() => { fontsReady = true; if (tl.paused()) tl.play(); }, 1400);

    tl.fromTo(upper, { x: -760, y: -90, rotation: -34, svgOrigin: o(BOX.upper), opacity: 0 }, { x: 0, y: 0, rotation: 0, opacity: 1, duration: 1.05 }, 0.05)
      .fromTo(lower, { x: 760, y: 90, rotation: -34, svgOrigin: o(BOX.lower), opacity: 0 }, { x: 0, y: 0, rotation: 0, opacity: 1, duration: 1.05 }, 0.1)
      .fromTo(drop, { scale: 0, y: -70, svgOrigin: o(BOX.drop), opacity: 0 }, { scale: 1, y: 0, opacity: 1, duration: 0.7, ease: 'back.out(2.4)' }, 0.62)
      .addPause(0.7, () => { if (fontsReady) tl.play(); })
      .fromTo(names, { opacity: 0, x: (i) => (innerWidth > 820 ? (i ? 26 : -26) : 0), y: () => (innerWidth > 820 ? 0 : 14) }, { opacity: 1, x: 0, y: 0, duration: 0.9, stagger: 0.06 }, 0.72)
      .fromTo(rules, { scaleX: 0 }, { scaleX: 1, duration: 1.0, ease: 'expo.inOut' }, 0.7)
      .addLabel('exit', 1.62)
      .to(names, { opacity: 0, duration: 0.4, ease: 'power2.in' }, 'exit')
      .add(() => {
        // FLIP: the loader's mark travels to exactly where the hero's mark sits
        const to = $('.drop__s')?.getBoundingClientRect(), from = markEl.getBoundingClientRect();
        if (!to || !to.height) return;
        gsap.to(markEl, { x: to.left + to.width / 2 - (from.left + from.width / 2), y: to.top + to.height / 2 - (from.top + from.height / 2), scale: to.height / from.height, duration: 1.15, ease: 'expo.inOut' });
      }, 'exit')
      .add(() => onReveal(true), 'exit+=0.55')
      .to(el, { backgroundColor: 'rgba(20,14,11,0)', duration: 0.75, ease: 'power2.inOut' }, 'exit+=0.5')
      .to([upper, lower], { opacity: 0, duration: 0.6, ease: 'power2.inOut' }, 'exit+=0.9')
      .to(drop, { opacity: 0, duration: 0.25 }, 'exit+=1.3')
      .add(() => { finish(); resolve(); }, 'exit+=1.56');
  });
}
