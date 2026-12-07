// 6 · gulf — full-bleed chapters. Each new chapter is drawn over the last like a cloth pulled across:
// a large, soft-edged, curved mask (a circle far wider than the screen) sweeps over, with a sheen riding
// its leading edge. The opening chapter is the linen-breeze film. In Arabic the cloth comes from the left.
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { $, $$, env, clamp, smooth } from '../lib/env.js';
import { arm, play, pause } from '../lib/media.js';
import { addBoundary } from '../lib/theme.js';
import { docTop } from '../lib/scroll.js';

export function initGulf() {
  const section = $('#gulf'), stage = $('.gulf__stage'), sheen = $('.gulf__sheen', stage);
  const chapters = $$('.chapter', stage).map((el) => ({ el, media: $('.chapter__media', el), text: $$('.chapter__text > *', el), w: -1, on: null }));
  const video = $('.chapter__video', stage);

  // the opening chapter (the linen film) is still daylight; dusk falls with the first cloth-wipe
  addBoundary(() => {
    const t = ScrollTrigger.getAll().find((s) => s.trigger === section && s.pin);
    if (t) { const len = (t.end - t.start) / (chapters.length - 1); return [t.start + len * 0.22, t.start + len * 0.78]; }
    const top = docTop(chapters[1].el); return [top - innerHeight * 0.5, top - innerHeight * 0.35];
  }, 'dusk');
  addBoundary(() => { const top = docTop($('#house')); return [top - innerHeight * 0.6, top - innerHeight * 0.1]; }, 'night');
  if (!env.motion) return;

  const n = chapters.length, side = env.rtl ? -1 : 1;
  let W = 1, H = 1, R = 1, soft = 1, extra = 0, active = -1, armed = false, index = 0, lastSeg = 0, pin = null;

  function measure() {
    W = stage.clientWidth; H = stage.clientHeight;
    R = Math.max(W, H) * 1.7; soft = Math.max(W, H) * 0.11;
    extra = R - Math.sqrt(Math.max(0, R * R - (H / 2) * (H / 2)));
    chapters.forEach((c) => { c.w = -1; });
  }
  const maskFor = (edge) => {
    const cx = side > 0 ? edge - R : W - edge + R;
    return `radial-gradient(circle ${R.toFixed(0)}px at ${cx.toFixed(1)}px 50%, #000 ${(R - soft).toFixed(0)}px, transparent ${R.toFixed(0)}px)`;
  };

  function setText(i) {
    if (i === active) return;
    const prev = active; active = i;
    chapters.forEach((c, k) => {
      if (k === i) gsap.fromTo(c.text, { autoAlpha: 0, y: 46 }, { autoAlpha: 1, y: 0, duration: 1.25, ease: 'expo.out', stagger: 0.09, delay: prev < 0 ? 0 : 0.12, overwrite: true });
      else gsap.to(c.text, { autoAlpha: 0, y: k < i ? -30 : 30, duration: 0.4, ease: 'power2.in', overwrite: true });
    });
  }

  function update(p) {
    const seg = p * (n - 1);
    let edgeNow = -1, sheenAmt = 0;
    chapters.forEach((c, k) => {
      // w: how far chapter k has been drawn over the previous one (the wipe takes the middle of each segment)
      const w = k === 0 ? 1 : smooth(0.16, 0.84, seg - (k - 1));
      if (Math.abs(w - c.w) > 0.0005) {
        c.w = w;
        if (k > 0) {
          const state = w <= 0 ? 'off' : w >= 1 ? 'full' : 'part';
          if (state !== c.on) { c.on = state; c.el.style.visibility = state === 'off' ? 'hidden' : 'visible'; if (state !== 'part') { c.el.style.maskImage = c.el.style.webkitMaskImage = 'none'; } }
          if (state === 'part') { const m = maskFor(w * (W + extra + soft)); c.el.style.webkitMaskImage = m; c.el.style.maskImage = m; }
        }
      }
      if (k > 0 && w > 0 && w < 1) { edgeNow = w * (W + extra + soft); sheenAmt = Math.sin(Math.PI * w); }
      // slow push-in while a chapter is on stage
      const life = clamp(seg - (k - 1), 0, 2) / 2;
      c.media.style.transform = `scale(${(1.14 - life * 0.12).toFixed(4)})`;
    });
    if (sheen) {
      if (sheenAmt > 0.01) {
        const cx = side > 0 ? edgeNow - R : W - edgeNow + R;
        sheen.style.background = `radial-gradient(circle ${R.toFixed(0)}px at ${cx.toFixed(1)}px 50%, rgba(244,236,223,0) ${(R - soft * 2.4).toFixed(0)}px, rgba(244,236,223,.10) ${(R - soft * 1.2).toFixed(0)}px, rgba(230,189,181,.30) ${(R - soft * 0.35).toFixed(0)}px, rgba(230,189,181,0) ${(R + 2).toFixed(0)}px)`;
        sheen.style.opacity = sheenAmt.toFixed(3);
      } else sheen.style.opacity = '0';
    }
    index = clamp(Math.round(seg + 0.02), 0, n - 1);
    if (armed) setText(index);
    lastSeg = seg;
    if (video && pin) syncFilm();
  }
  function syncFilm() { if (pin && pin.isActive && lastSeg < 1.1) play(video); else pause(video); }

  gsap.set(chapters.flatMap((c) => c.text), { autoAlpha: 0 });
  measure();
  new ResizeObserver(() => { measure(); const t = ScrollTrigger.getAll().find((s) => s.trigger === section && s.pin); update(t ? t.progress : 0); }).observe(stage);
  // the film is attached (and loaded whole: it is small) only when the beat is a screen away; it plays only
  // while the pin is active and the first chapter is on stage. ScrollTrigger owns all of it, so pin refreshes
  // cannot leave it in a wrong state.
  if (video) {
    const load = () => { arm(video); video.preload = 'auto'; };
    ScrollTrigger.create({ trigger: section, start: 'top bottom+=100%', end: 'bottom top', onEnter: load, onEnterBack: load, onLeave: () => pause(video), onLeaveBack: () => pause(video) });
  }
  pin = ScrollTrigger.create({
    trigger: section, start: 'top top', end: () => `+=${(n - 1) * 105}%`, pin: stage, scrub: true, anticipatePin: 1, invalidateOnRefresh: true,
    onUpdate: (self) => update(self.progress),
    // a refresh toggles the pin off and on again: settle the film one frame later, from the final state
    onRefresh: (self) => { update(self.progress); if (video) requestAnimationFrame(syncFilm); },
    onToggle: (self) => { if (!self.isActive && video) pause(video); },
  });
  // the first chapter's words wait until the beat is really on screen
  ScrollTrigger.create({
    trigger: section, start: 'top 55%',
    onEnter: () => { armed = true; setText(index); },
    onLeaveBack: () => { armed = false; active = -1; gsap.to(chapters.flatMap((c) => c.text), { autoAlpha: 0, duration: 0.3, overwrite: true }); },
  });
  update(0);
}
