// Headlines revealed by line behind a mask (the line rises like cloth pulled over an edge), and a generic
// rise for the smaller parts. Nothing is hidden in CSS: without this module the page is simply all there.
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SplitText } from 'gsap/SplitText';
import { $$ } from './env.js';

gsap.registerPlugin(SplitText);
const held = new Map(); // element → play() for headlines whose beat decides the moment (the hero)

export function initReveals() {
  for (const el of $$('[data-split]')) {
    const manual = !!el.closest('.drop');
    let played = false, tween = null;
    const play = () => { played = true; if (tween) tween.play(); };
    SplitText.create(el, {
      type: 'lines', mask: 'lines', linesClass: 'ln', autoSplit: true,
      // keep the no-break spaces the template puts after short words (the default collapses them into spaces)
      reduceWhiteSpace: false,
      onSplit(self) {
        // re-created whenever the lines re-flow (fonts, resize): keep the state it had
        const done = tween && tween.progress() === 1;
        tween = gsap.from(self.lines, { yPercent: 118, rotate: 2.2, transformOrigin: '0% 100%', duration: 1.35, ease: 'expo.out', stagger: 0.11, paused: !played });
        if (done) tween.progress(1);
        return tween;
      },
    });
    if (manual) held.set(el, play);
    else ScrollTrigger.create({ trigger: el, start: 'top 84%', once: true, onEnter: play });
  }
  // opacity only, never visibility: a part still waiting for its reveal (the form, the pillars) must stay in the
  // tab order and in the accessibility tree; keyboard focus reaching it reveals it at once
  const items = $$('[data-reveal]');
  gsap.set(items, { opacity: 0, y: 26 });
  ScrollTrigger.batch(items, { start: 'top 90%', once: true, onEnter: (batch) => gsap.to(batch, { opacity: 1, y: 0, duration: 1.1, ease: 'expo.out', stagger: 0.09, overwrite: true }) });
  document.addEventListener('focusin', (e) => {
    const el = e.target.closest && e.target.closest('[data-reveal]');
    if (el && Number(gsap.getProperty(el, 'opacity')) < 1) gsap.to(el, { opacity: 1, y: 0, duration: 0.6, ease: 'expo.out', overwrite: true });
  });
}
export const playHeld = (el) => { const f = held.get(el); if (f) f(); };
