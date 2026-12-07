# Vanilla Three.js starter (WebGPU first, WebGL2 fallback)

A Lumora hero section: a faceted prism with a TSL node material, 240 instanced
"light dust" particles, scroll-driven pose and pointer parallax. Plain Vite, no framework.

```bash
npm install
npm run dev        # http://localhost:5173
npm run build      # dist/
npm run preview    # serve dist/ locally
```

Add `?debug` to the URL for draw calls, triangles and the active backend.
Add `?webgl` to force the WebGL2 backend (test the fallback path).

## What it already does

| Concern | How |
|---|---|
| Content without 3D | Hero copy is HTML in `index.html`. The canvas is `aria-hidden` decoration. |
| No WebGPU | `WebGPURenderer` falls back to its WebGL2 backend on its own. |
| No WebGL2 either, Save-Data on, or init fails | `html.no-3d`: the CSS gradient poster stays, canvas hidden. |
| GPU device / context lost | `renderer.onDeviceLost` disposes and falls back to the poster. |
| First paint | 3D module is a dynamic `import()` started on `requestIdleCallback`. |
| Reduced motion | No loop. One still frame, re-posed on scroll and resize. |
| Battery | Loop stops when the hero is off-screen or the tab is hidden. |
| DPR | Capped at 1.5 on small screens, 2 elsewhere. |

## Measured (three r187, Vite 8.4, headless Chromium on the WebGL2 fallback)

- 3 draw calls (prism, dust, output pass), about 2,000 triangles, no image textures.
- `hero-scene` chunk: about 820 kB minified, about 220 kB gzip. Main chunk: 4 kB.

## Change it

- Colours: `BRAND` in `src/hero-scene.js` and the tokens in `src/style.css`.
- The material: `prismMaterial.colorNode` / `emissiveNode` (TSL). TSL compiles to WGSL
  on WebGPU and GLSL on WebGL2. A GLSL `ShaderMaterial` will not run on this renderer.
- Load a model: `GLTFLoader` from `three/addons/loaders/GLTFLoader.js`, plus the Draco,
  Meshopt or KTX2 decoders your optimised `.glb` needs (see the skill's
  `references/assets-pipeline.md`).

## Versions (checked 2026-12-07 with `npm view`)

`three` 0.187.0 (pinned to `^0.187.0`, which means 0.187.x: three ships breaking
changes in minor releases), `vite` 8.4.1. Vite 8 needs Node 20.19+ or 22.12+.
