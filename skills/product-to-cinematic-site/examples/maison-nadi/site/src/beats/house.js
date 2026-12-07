// 7 · house — the proposal. The house is not built yet, so the mark is only drawn: a rose thread traces the
// outline of the two arcs as the visitor scrolls, and the drop arrives last. If the optional film
// `silk-reveal` was accepted by the asset step it plays in an arch beside the outline.
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { $, $$, env, watch } from '../lib/env.js';
import { BOX } from '../lib/mark.js';
import { arm, pause } from '../lib/media.js';

export function initHouse() {
  const section = $('#house'), visual = $('.house__visual', section);
  if (!env.motion || !visual) return;
  const lines = $$('.house__line', visual), drop = $('.house__dropline', visual);
  const len = (id) => { try { return document.getElementById(id).getTotalLength(); } catch { return 2600; } };
  const L = [len('m-upper'), len('m-lower')];
  lines.forEach((l, i) => gsap.set(l, { strokeDasharray: L[i], strokeDashoffset: L[i] * (i ? -1 : 1) }));
  gsap.set(drop, { scale: 0, svgOrigin: `${BOX.drop.cx} ${BOX.drop.cy}` });
  gsap.timeline({ defaults: { ease: 'none' }, scrollTrigger: { trigger: visual, start: 'top 82%', end: 'center 42%', scrub: 0.6 } })
    .to(lines[0], { strokeDashoffset: 0, duration: 1 }, 0)
    .to(lines[1], { strokeDashoffset: 0, duration: 1 }, 0.08)
    .to(drop, { scale: 1, duration: 0.25, ease: 'back.out(2)' }, 0.86);

  // the pillars' rules are drawn like threads
  $$('.pillar', section).forEach((p, i) => {
    gsap.fromTo(p, { '--rule': 0 }, { '--rule': 1, duration: 1.4, ease: 'expo.out', delay: i * 0.1, scrollTrigger: { trigger: p, start: 'top 90%', once: true } });
  });

  // without the film: the veiled sculpture opens in its arch like a curtain lifting, then a slow push-in
  const arch = $('.house__arch--still', section), img = arch && $('img', arch);
  if (arch && img) {
    const shape = (t) => `inset(${t}% 0% 0% 0% round 999px 999px 3px 3px)`;
    gsap.fromTo(arch, { clipPath: shape(100) }, { clipPath: shape(0), duration: 1.6, ease: 'expo.out', scrollTrigger: { trigger: arch, start: 'top 88%', once: true } });
    gsap.fromTo(img, { scale: 1.24, yPercent: 5 }, { scale: 1.02, yPercent: -2, ease: 'none', scrollTrigger: { trigger: arch, start: 'top bottom', end: 'bottom top', scrub: 0.8 } });
  }

  const video = $('.house__video', section);
  if (video) {
    arm(video);
    watch(visual, (vis) => {
      if (vis) { try { video.currentTime = 0; } catch { /* not ready */ } const p = video.play(); if (p) p.catch(() => {}); }
      else pause(video);
    }, '-15%');
  }
}
