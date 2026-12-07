// The page colour itself eases night → ivory → dusk → night. One function owns it (several scrubbed tweens
// on the same property would fight on refresh): each boundary gives a scroll range, colours are mixed in order.
import gsap from 'gsap';
import { clamp } from './env.js';

const THEMES = {
  night: { page: '#140E0B', ui: '#F4ECDF' },
  day: { page: '#F4ECDF', ui: '#2B1E16' },
  dusk: { page: '#1E1410', ui: '#F4ECDF' },
};
const boundaries = [];   // { range: () => [startPx, endPx], to: 'day', s, e }
let last = '';

/** `range` returns the scroll positions between which the page turns into theme `to` */
export function addBoundary(range, to) { boundaries.push({ range, to, s: 0, e: 1 }); }

export function refreshTheme() {
  for (const b of boundaries) { const [s, e] = b.range(); b.s = s; b.e = Math.max(s + 1, e); }
  boundaries.sort((a, b) => a.s - b.s);
  updateTheme(true);
}

export function updateTheme(force) {
  const y = window.scrollY;
  let page = THEMES.night.page, ui = THEMES.night.ui, mode = 'night';
  for (const b of boundaries) {
    const t = clamp((y - b.s) / (b.e - b.s));
    if (t <= 0) continue;
    const T = THEMES[b.to];
    page = t >= 1 ? T.page : gsap.utils.interpolate(page, T.page, t);
    ui = t >= 1 ? T.ui : gsap.utils.interpolate(ui, T.ui, t);
    if (t > 0.5) mode = b.to;
  }
  const key = page + ui;
  if (!force && key === last) return;
  last = key;
  const st = document.documentElement.style;
  st.setProperty('--page', page);
  st.setProperty('--ui', ui);
  if (document.documentElement.dataset.light !== mode) document.documentElement.dataset.light = mode;
}
