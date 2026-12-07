# React Three Fiber starter (R3F island + Lenis + GSAP ScrollTrigger)

The same Lumora hero as the vanilla starter, built with React Three Fiber, drei and
`@react-three/postprocessing`. React renders only the 3D island inside `#scene-root`;
the copy is plain HTML, so the page reads without JavaScript or WebGL.

```bash
npm install
npm run dev        # http://localhost:5173
npm run build      # dist/
npm run preview    # serve dist/ locally
```

Add `?debug` to the URL for whole-frame draw calls, triangles and the quality tier.

## Files

| File | Job |
|---|---|
| `src/main.js` | Bootstrap: scroll module first, then capability checks, then lazy-mount the island |
| `src/scroll.js` | Lenis smooth scroll synced to GSAP ScrollTrigger; exposes `scrollState.progress` |
| `src/App.jsx` | `<Canvas>`: frameloop policy, DPR, `PerformanceMonitor` tiers, context-loss handling |
| `src/Scene.jsx` | Prism, instanced dust, local `Lightformer` environment, scroll and pointer animation |
| `src/Effects.jsx` | Bloom + vignette; lazy chunk, mounted on the high tier only |
| `src/DebugInfo.jsx` | Frame totals from `gl.info` (with `autoReset` off, see the comment) |

## What it already does

- **Frame loop policy**: `always` when visible, `demand` under reduced motion (renders on
  scroll only), `never` when the hero is off-screen.
- **Quality tiers**: `PerformanceMonitor` drops to DPR 1 and removes post-processing when
  the frame rate declines.
- **No network for lighting**: `Environment` with `Lightformer`s. drei's `preset` option
  downloads HDR files from a CDN at runtime; self-host them if you use presets.
- **Scroll without re-renders**: scroll progress lives in a plain object read in `useFrame`;
  React state never changes on scroll.
- **Pointer events under the copy**: `eventSource` is the whole hero, not the canvas.

## Measured (three r187, R3F 9.8, headless Chromium)

- High tier: 19 draw calls per frame (2 for the scene, 17 for Bloom's mipmap blur and the
  vignette). Low tier: the scene's 2.
- Chunks: island about 1.2 MB minified / 333 kB gzip, effects 120 kB / 41 kB, scroll
  (GSAP + ScrollTrigger + Lenis) 137 kB / 51 kB, bootstrap 4 kB.

## Versions and peer limits (checked 2026-12-07)

| Package | Version | Why the range |
|---|---|---|
| `@react-three/fiber` | 9.8.2 | Peer: `react` and `react-dom` `>=19 <19.4`, so React is pinned `~19.3.1` |
| `@react-three/drei` | 10.7.9 | Needs fiber 9 |
| `@react-three/postprocessing` | 3.2.2 | Needs fiber 9.7+ |
| `postprocessing` | 6.39.6 | Peer: `three >=0.168 <0.188`, so three is pinned `~0.187.0` |
| `three` | 0.187.0 | |
| `gsap` | 3.15.1 | Free for commercial use under GSAP's own "Standard No Charge" licence (not MIT) |
| `lenis` | 1.3.30 | MIT. Honours `prefers-reduced-motion` by default |
| `vite` / `@vitejs/plugin-react` | 8.4.1 / 6.3.1 | Node 20.19+ or 22.12+ |

Known console noise: R3F 9 still creates a `THREE.Clock`, which three r183+ marks as
deprecated, so you will see one "THREE.Clock: This module has been deprecated" warning.
It is harmless. R3F 10 (beta in December 2026) targets WebGPU and newer three.
