// 9 · close — the arcs close around the drop again, the last line, and the form (Netlify Forms).
// The form is plain HTML that posts on its own without JavaScript; here it is sent with fetch so the
// visitor stays on the page and reads the success or error line from the copy.
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { $, env, data } from '../lib/env.js';
import { BOX } from '../lib/mark.js';

export function initClose() {
  const section = $('#close');
  const form = $('form.form', section), status = $('.form__status', form), btn = $('.btn', form), btnLabel = $('.btn__label', form);
  const F = data.form || {};

  if (form) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (form.classList.contains('is-sending')) return;
      if (!form.reportValidity()) return;
      form.classList.add('is-sending'); btn.disabled = true;
      status.classList.remove('is-error'); status.textContent = '';
      if (btnLabel) btnLabel.textContent = F.sending || '…';
      try {
        const body = new URLSearchParams(new FormData(form)).toString();
        // post to this page's own path: "/" carries the language redirect and must not be used as the target
        const res = await fetch(location.pathname, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        form.classList.add('is-sent');
        status.textContent = F.success || '';
        form.reset();
      } catch (err) {
        status.classList.add('is-error');
        status.textContent = F.error || '';
        btn.disabled = false;
        if (btnLabel) btnLabel.textContent = F.submit || '';
      } finally {
        form.classList.remove('is-sending');
      }
    });
  }

  if (!env.motion) return;
  const upper = $('.close__mark .mark__upper', section), lower = $('.close__mark .mark__lower', section), drop = $('.close__mark .mark__drop', section);
  const o = (b) => `${b.cx} ${b.cy}`;
  gsap.timeline({ defaults: { ease: 'power2.out' }, scrollTrigger: { trigger: section, start: 'top 78%', end: 'top 12%', scrub: 0.5 } })
    .fromTo(upper, { x: -330, y: -110, rotation: -24, svgOrigin: o(BOX.upper) }, { x: 0, y: 0, rotation: 0, duration: 1 }, 0)
    .fromTo(lower, { x: 330, y: 110, rotation: -24, svgOrigin: o(BOX.lower) }, { x: 0, y: 0, rotation: 0, duration: 1 }, 0)
    .fromTo(drop, { y: -560, scaleY: 1.5, opacity: 0, svgOrigin: `${BOX.drop.cx} ${BOX.drop.y}` }, { y: 0, scaleY: 1, opacity: 1, duration: 0.7, ease: 'power2.in' }, 0.3);
}
