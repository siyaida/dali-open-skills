// Lenis smooth scroll wired into GSAP's ticker and ScrollTrigger (one clock for everything).
import Lenis from 'lenis';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { env } from './env.js';

gsap.registerPlugin(ScrollTrigger);
ScrollTrigger.config({ ignoreMobileResize: true });

export let lenis = null;

export function initScroll() {
  if (env.motion) {
    lenis = new Lenis({ lerp: 0.105, wheelMultiplier: 1, touchMultiplier: 1.4, smoothWheel: true, syncTouch: false, autoRaf: false });
    lenis.on('scroll', ScrollTrigger.update);
    gsap.ticker.add((t) => lenis.raf(t * 1000));
    gsap.ticker.lagSmoothing(0);
  }
  // in-page links (beat index, cue, back to top) travel with the same easing
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href^="#"]');
    if (!a) return;
    const target = document.querySelector(a.getAttribute('href'));
    if (!target) return;
    e.preventDefault();
    scrollToEl(target);
    if (target.id) history.replaceState(null, '', `#${target.id}`);
  });
  return lenis;
}

export function docTop(el) {
  // sections are never pinned themselves (their inner stage is), so their box is a reliable anchor
  return el.getBoundingClientRect().top + window.scrollY;
}
export function scrollToEl(el, immediate = false) {
  const y = Math.max(0, docTop(el) + (el.id === 'drop' ? 0 : 1));
  if (lenis) lenis.scrollTo(y, { immediate, duration: immediate ? 0 : Math.min(2.4, 1 + Math.abs(y - window.scrollY) / 6000), easing: (t) => 1 - Math.pow(1 - t, 4), force: true });
  else window.scrollTo({ top: y, behavior: immediate || env.reduced ? 'auto' : 'smooth' });
}
export const velocity = () => (lenis ? lenis.velocity : 0);
export { gsap, ScrollTrigger };
