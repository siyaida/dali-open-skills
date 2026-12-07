// The rose thread: a hanging thread at the side of the page, drawn by the scroll, with a knot per beat.
// A small dew drop travels down it (the hero of the story); the thread sways with scroll velocity.
// It is also the beat index (01–09): knots are links, the current number rides beside the drop.
import { $, $$, clamp, lerp, env } from './env.js';
import { docTop, velocity } from './scroll.js';

const TOP = 0.2, BOTTOM = 0.8, TAIL = 0.93;     // knot 0 at 20% of the viewport, knot 8 at 80%
let el, track, line, knots, dropEl, nowEl, nowB;
let starts = [], maxScroll = 1, W = 44, H = 800, n = 9;
let amp = 0, ampV = 0, phase = 0, current = -1, lastP = -1, lastAmp = 1;

const yOf = (p) => (p <= n - 1 ? lerp(TOP, BOTTOM, p / (n - 1)) : lerp(BOTTOM, TAIL, clamp(p - (n - 1)))) * H;
const xOf = (y) => W / 2 + amp * Math.sin(Math.PI * y / H) * Math.sin(2.4 * Math.PI * y / H + phase);

export function initThread() {
  el = $('#thread'); if (!el) return;
  track = $('.thread__track', el); line = $('.thread__line', el); knots = $$('.thread__knot', el);
  dropEl = $('.thread__drop', el); nowEl = $('.thread__now', el); nowB = $('b', nowEl);
  n = knots.length;
  line.setAttribute('pathLength', '1');
  measureThread();
}

export function measureThread() {
  if (!el) return;
  W = el.clientWidth; H = el.clientHeight || innerHeight;
  starts = knots.map((k) => docTop(document.querySelector(k.getAttribute('href'))));
  maxScroll = Math.max(1, document.documentElement.scrollHeight - innerHeight);
  lastP = -1;
  updateThread(0, true);
}

/** progress in beats: 0 at the top of the page, i when beat i reaches the reading line, n at the very end */
function progress() {
  const y = window.scrollY, ref = y + innerHeight * 0.45;
  if (y <= 0) return 0;
  let i = 0;
  while (i < n - 1 && ref >= starts[i + 1]) i++;
  const s = i === 0 ? innerHeight * 0.45 : starts[i], e = i < n - 1 ? starts[i + 1] : maxScroll + innerHeight * 0.45;
  return clamp(i + clamp((ref - s) / Math.max(1, e - s)), 0, n);
}

export function updateThread(dt = 0.016, force = false) {
  if (!el) return;
  const p = progress();
  // the thread swings when the page moves, and settles like a hanging thread (a damped spring)
  if (env.motion) {
    const target = clamp(velocity() * 0.16, -7, 7);
    ampV += ((target - amp) * 60 - ampV * 9) * dt; amp += ampV * dt;
    phase += dt * 1.4;
  }
  const still = Math.abs(amp) < 0.03 && Math.abs(lastAmp) < 0.03;
  if (!force && still && Math.abs(p - lastP) < 0.0005) return;
  lastAmp = amp;

  if (!still || force || lastP < 0) {
    let d = '';
    for (let i = 0; i <= 26; i++) { const y = (i / 26) * H; d += `${i ? 'L' : 'M'}${xOf(y).toFixed(2)} ${y.toFixed(1)}`; }
    track.setAttribute('d', d); line.setAttribute('d', d);
    knots.forEach((k, i) => { const y = yOf(i); k.style.transform = `translate(${(xOf(y) - W / 2).toFixed(2)}px, ${y.toFixed(1)}px)`; });
  }
  const y = yOf(p);
  line.style.strokeDasharray = `${(y / H).toFixed(4)} 1`;
  dropEl.style.transform = `translate(${(xOf(y) - W / 2).toFixed(2)}px, ${y.toFixed(1)}px)`;
  nowEl.style.transform = `translateY(${y.toFixed(1)}px)`;
  const idx = Math.min(n - 1, Math.floor(p + 0.0001));
  if (idx !== current) {
    current = idx;
    nowB.textContent = String(idx + 1).padStart(2, '0');
    knots.forEach((k, i) => {
      k.classList.toggle('is-now', i === idx);
      k.classList.toggle('is-past', i < idx);
      k.setAttribute('aria-current', i === idx ? 'true' : 'false');
    });
    document.documentElement.dataset.beat = knots[idx].getAttribute('href').slice(1);
  }
  lastP = p;
}
