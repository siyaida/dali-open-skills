// A small dew drop follows the pointer on desktop and swells over anything interactive.
import gsap from 'gsap';
import { $, env } from './env.js';

export function initCursor() {
  const el = $('#pointer');
  if (!el || !env.motion || !env.fine) return;
  const x = gsap.quickTo(el, 'x', { duration: 0.55, ease: 'power3.out' });
  const y = gsap.quickTo(el, 'y', { duration: 0.55, ease: 'power3.out' });
  let shown = false;
  window.addEventListener('pointermove', (e) => {
    if (e.pointerType && e.pointerType !== 'mouse') return;
    if (!shown) { shown = true; gsap.set(el, { x: e.clientX, y: e.clientY }); gsap.to(el, { opacity: 1, duration: 0.5 }); }
    x(e.clientX); y(e.clientY);
    const field = e.target.closest?.('input,textarea');
    const over = e.target.closest?.('a,button,label,[data-pointer],.play__canvas');
    el.classList.toggle('is-over', !!over && !field);
    el.style.visibility = field ? 'hidden' : '';
  }, { passive: true });
  window.addEventListener('pointerdown', () => el.classList.add('is-down'));
  window.addEventListener('pointerup', () => el.classList.remove('is-down'));
  document.addEventListener('mouseleave', () => { shown = false; gsap.to(el, { opacity: 0, duration: 0.3 }); });
}
