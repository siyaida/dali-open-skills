// The Latin lockup: the baseline is tracked out until it is exactly as wide as the name (as in the outlined
// lockup files in 01-brand). Without JS it simply sits at 0.5em tracking.
import { $$ } from './env.js';

export function fitLockups() {
  for (const box of $$('.lockup--lat .lockup__text, .loader__name--lat')) {
    const name = box.querySelector('.lockup__name'), base = box.querySelector('.lockup__base');
    if (!name || !base || !name.offsetWidth) continue;
    Object.assign(base.style, { letterSpacing: '0px', marginInlineEnd: '0px', width: 'auto', minWidth: '0', display: 'inline-block', alignSelf: 'flex-start' });
    const fs = parseFloat(getComputedStyle(name).fontSize);
    const target = name.getBoundingClientRect().width - fs * 0.32;   // the name's visible width (minus trailing tracking)
    const natural = base.getBoundingClientRect().width;
    const gaps = Math.max(1, base.textContent.length - 1);
    const ls = Math.max(0, (target - natural) / gaps);
    Object.assign(base.style, { display: '', width: '', minWidth: '', alignSelf: '' });
    base.style.letterSpacing = `${ls.toFixed(3)}px`;
    base.style.marginInlineEnd = `${(-ls).toFixed(3)}px`;
  }
}
