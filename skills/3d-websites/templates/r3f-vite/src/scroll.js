// Page-level scroll: Lenis smooth scroll synced to GSAP ScrollTrigger, plus a tiny
// store the 3D scene reads every frame. No React state on scroll (no re-renders).
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import Lenis from 'lenis'
import 'lenis/dist/lenis.css'

gsap.registerPlugin(ScrollTrigger)

const listeners = new Set()

export const scrollState = {
  progress: 0, // 0 at the top, 1 after two viewport heights
  subscribe(fn) {
    listeners.add(fn)
    return () => listeners.delete(fn)
  },
}

export function initScroll() {
  // Lenis 1.3 honours prefers-reduced-motion by default (respectReducedMotion: true):
  // smoothing switches off, scroll stays native-feeling.
  const lenis = new Lenis()
  lenis.on('scroll', ScrollTrigger.update)
  gsap.ticker.add((time) => lenis.raf(time * 1000)) // one clock for Lenis and GSAP
  gsap.ticker.lagSmoothing(0)

  ScrollTrigger.create({
    trigger: document.body,
    start: 'top top',
    end: () => `+=${window.innerHeight * 2}`,
    invalidateOnRefresh: true,
    onUpdate(self) {
      scrollState.progress = self.progress
      listeners.forEach((fn) => fn(self.progress))
    },
  })
  return lenis
}
