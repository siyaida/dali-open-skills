// 4 · range — the page is in daylight. A pinned horizontal travel through the three gestures and the two
// companions, with the maker's real packshots (labelled placeholders in this example) on ivory arches. In Arabic the travel runs right-to-left.
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { $, $$, env, clamp } from '../lib/env.js';

export function initRange() {
  const section = $('#range'), stage = $('.range__stage'), track = $('.range__track');
  const bg = $('.range__bg img', stage), meter = $('.range__meter i', stage);
  const panels = $$('.range__panel', track).map((el) => ({
    el, pack: $$('.pack__img', el), parts: $$('.gesture__text > *, .companions__title, .companion > :not(.pack), .range__credit', el), packs: $$('.pack', el), shown: false,
  }));
  panels[0].shown = true;
  if (!env.motion) return;
  const dir = env.rtl ? 1 : -1;
  const dist = () => Math.max(0, track.scrollWidth - stage.clientWidth);

  // everything after the intro waits off-stage until its panel arrives
  for (const p of panels.slice(1)) {
    gsap.set(p.parts, { autoAlpha: 0, y: 30 });
    gsap.set(p.packs, { clipPath: 'inset(100% 0% 0% 0% round 999px 999px 4px 4px)' });
    gsap.set(p.pack, { yPercent: 14, scale: 1.08 });
  }
  const show = (p) => {
    if (p.shown) return; p.shown = true;
    gsap.to(p.packs, { clipPath: 'inset(0% 0% 0% 0% round 999px 999px 4px 4px)', duration: 1.5, ease: 'expo.out', stagger: 0.14 });
    gsap.to(p.pack, { yPercent: 0, scale: 1, duration: 1.7, ease: 'expo.out', stagger: 0.14 });
    gsap.to(p.parts, { autoAlpha: 1, y: 0, duration: 1.1, ease: 'expo.out', stagger: 0.07, delay: 0.15 });
  };

  function update(progress) {
    const vw = stage.clientWidth;
    for (const p of panels) {
      const r = p.el.getBoundingClientRect();
      // t: -1 when the panel's centre is one viewport before the centre of the screen, 0 at centre, 1 after
      const t = clamp(((r.left + r.width / 2) - vw / 2) / vw, -1.5, 1.5);
      if (!p.shown && r.left < vw * 0.78 && r.right > vw * 0.22) show(p);
      for (const img of p.pack) img.style.translate = `${(t * 4).toFixed(2)}vw 0`;   // foreground parallax: the bottle travels a little faster than its arch
    }
    if (meter) meter.style.transform = `scaleX(${progress.toFixed(4)})`;
    if (bg) bg.style.transform = `translate3d(${(dir * progress * 18).toFixed(2)}%,0,0)`;
  }

  gsap.to(track, {
    x: () => dir * dist(),   // LTR: -dist, RTL: +dist
    ease: 'none',
    scrollTrigger: {
      trigger: section, start: 'top top', end: () => `+=${Math.max(dist(), innerHeight)}`, pin: stage, scrub: true, anticipatePin: 1, invalidateOnRefresh: true,
      onUpdate: (self) => update(self.progress), onRefresh: (self) => update(self.progress),
    },
  });
}
