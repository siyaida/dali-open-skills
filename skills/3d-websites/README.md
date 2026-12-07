# 3D Websites

> A request for 3D on a page goes in; a measured, accessible Three.js or React Three Fiber
> scene with a tested starter, a performance budget and a smoke-test report comes out.

Most 3D web work fails in the same places: a stack that cannot run its own shaders, models
straight from the designer at 40 MB, a phone at DPR 3 rendering nine times the pixels, a
hero that traps scrolling, and nothing at all when WebGL is missing. This skill is a
six-step workflow that closes those gaps, with two starters that were built, run and
smoke-tested on three r187 in December 2026.

## What you get

| Output | Detail |
|---|---|
| A stack decision | Vanilla or R3F, `WebGLRenderer` or `WebGPURenderer`, TSL or GLSL, in one paragraph with reasons |
| A working starter | `templates/vanilla-vite` (WebGPU + TSL, WebGL2 fallback) or `templates/r3f-vite` (R3F 9 + drei + post-processing + Lenis + GSAP) |
| An asset pipeline | gltf-transform commands for Draco, Meshopt, WebP and KTX2, with self-hosted decoders |
| A filled-in budget | Draw calls, triangles, texture memory, JS weight, DPR, measured with a `?debug` overlay |
| Accessibility built in | Copy in the DOM, reduced motion, poster fallback, context-loss handling, contrast scrim |
| A QA report | `scripts/smoke-3d.mjs`: three viewports, console errors, canvas actually draws, reduced-motion still frame, page readable with 3D off |

## Example

You say: *"Add a 3D hero to the Lumora site that reacts to scroll. The site is plain HTML."*

Claude picks vanilla three with `WebGPURenderer` and a TSL material, copies the vanilla
starter, adapts the layout and colours, checks the budget (3 draw calls, 2k triangles,
222 kB gzip loaded on idle), and runs the smoke test: all PASS, with the WebGPU path listed
as a manual check. Full walk-through: [examples/lumora-hero.md](examples/lumora-hero.md).

## Requirements

- Node.js 20.19+ (22 LTS or newer recommended) and npm.
- Optional: Playwright for the smoke test (`npm i -D playwright && npx playwright install chromium`),
  KTX-Software for KTX2 textures.
- No API keys, no paid services. A hero takes from under an hour (starter as-is) to a day
  (custom model, materials and QA on devices).

## Install

```
/plugin install web-builds@dali-open-skills
```

Manual: copy `skills/3d-websites` to `~/.claude/skills/`.

## How it works

1. **Decide** the framework, renderer and material system from a decision table.
2. **Scaffold** from a starter that already handles fallbacks, reduced motion and lazy loading.
3. **Build** the scene: layout, optimised assets, lighting, materials, scroll-driven motion.
4. **Budget**: agree numbers, measure with `?debug`, apply the techniques in payoff order.
5. **Accessibility**: DOM content, reduced motion, designed fallback, no scroll traps.
6. **QA**: build, smoke test, a real phone, Lighthouse; hand over the numbers and open risks.

## Gotchas it already knows

- `ShaderMaterial`, `onBeforeCompile` and `EffectComposer` do not run on `WebGPURenderer`;
  most drei shader materials and pmndrs post-processing therefore keep an R3F site on WebGL.
- three r183 renamed `PostProcessing` to `RenderPipeline` and deprecated `Clock` (R3F 9 still
  logs one warning); r186 removed `PCFSoftShadowMap`, which `<Canvas shadows>` still requests.
- `postprocessing` 6.39 caps three below 0.188 and R3F 9.8 caps React below 19.4: pin both.
- drei fetches the Draco decoder, the Basis transcoder and `Environment` presets from public
  CDNs by default, which breaks under a strict CSP or offline.
- `renderer.info` resets per `render()` call, so with a composer it shows only the last pass.
- A morphing mesh that reads back from the attribute it writes drifts and collapses; keep the
  original positions apart.
- SPAs leak WebGL contexts unless you dispose and force context loss on unmount.
- Headless Chromium tests the WebGL2 fallback, not WebGPU.

## Limits

- It does not model or texture assets; it optimises and loads what you have.
- The smoke test exercises the WebGL2 fallback (headless Chromium has no usable WebGPU
  capture); the WebGPU path needs a manual look in a real browser and on devices.
- WebXR, physics-heavy games and native apps are out of scope (physics gets one paragraph).
- Versions are pinned as of 2026-12-07; re-run `npm view` before starting.

## Origin

Distilled from production builds of 3D marketing sites and interactive heroes, then rewritten
and re-verified for three r187. Examples use the fictional brand Lumora.
