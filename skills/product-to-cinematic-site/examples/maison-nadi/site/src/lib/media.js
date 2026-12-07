// Films: sources are attached only when a film comes near the viewport, it plays only while visible,
// and with reduced motion it never plays (the poster is the designed still).
import { $$, env, watch } from './env.js';

export function arm(video) {
  if (video.dataset.armed) return video;
  video.dataset.armed = '1';
  if (video.dataset.poster && !video.getAttribute('poster')) video.setAttribute('poster', video.dataset.poster);
  // the 1280 file on phones and small tablets, the large one elsewhere
  const small = Math.max(innerWidth, innerHeight) * Math.min(window.devicePixelRatio || 1, 2) <= 1800 && (video.dataset.webmS || video.dataset.mp4S);
  for (const [type, key] of [['video/webm', 'webm'], ['video/mp4', 'mp4']]) {
    const url = (small && video.dataset[`${key}S`]) || video.dataset[key];
    if (!url) continue;
    const s = document.createElement('source'); s.src = url; s.type = type; video.appendChild(s);
  }
  video.muted = true; video.playsInline = true;
  video.load();
  return video;
}
export function play(video) { if (!env.motion) return; arm(video); const p = video.play(); if (p) p.catch(() => {}); }
export function pause(video) { if (!video.paused) video.pause(); }

/** films marked data-autoplay play while on screen; `skip` lists the ones a beat drives itself */
export function initMedia(skip = []) {
  if (!env.motion) return;
  for (const v of $$('video[data-autoplay]')) {
    if (skip.includes(v)) continue;
    watch(v.closest('.beat') || v, (vis) => (vis ? play(v) : pause(v)), '25%');
  }
}
