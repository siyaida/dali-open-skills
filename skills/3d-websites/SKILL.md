---
name: 3d-websites
description: >-
  Builds 3D web experiences with Three.js, React Three Fiber and drei, from stack choice to a
  shipped, measured page. Decides WebGPU vs WebGL and TSL vs GLSL, scaffolds from two tested Vite
  starters (vanilla and R3F), builds scroll-driven scenes, optimises glTF models (Draco, Meshopt,
  KTX2 via gltf-transform), holds a performance budget (draw calls, texture memory, DPR caps,
  mobile) and an accessibility bar (reduced motion, non-WebGL fallback, content readable without
  3D), then runs a headless smoke test. Use when the user asks to "build a 3D website", "add a 3D
  hero", "create a 3D landing page", "add Three.js or React Three Fiber to a project", "make a
  scroll-driven 3D scene", "load a GLB model on a website", "write a shader or TSL material", "add
  bloom or post-processing", "move to WebGPU", or "why is my Three.js page slow on mobile".
license: MIT
compatibility: >-
  Needs Node.js 20.19+ (22 LTS or newer recommended) and npm. Optional: Playwright for the smoke
  test (npm i -D playwright), KTX-Software for KTX2 textures. Windows, macOS or Linux. No API keys.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# 3D websites

Ship 3D that earns its place: the page works without it, loads after the content, holds a
frame-rate budget on a mid-range phone, and stops moving when the user asks it to.

The workflow is six steps. Do them in order; each ends with something you can show.

1. Decide the stack
2. Scaffold from a starter
3. Build the scene
4. Hold the performance budget
5. Make it accessible
6. QA and hand over

## Step 1: decide the stack

Ask (or infer from the repo) three things: what the 3D is *for*, what the site is built with,
and which devices matter. Then pick from this table. Full reasoning, version pins and browser
support: [references/stack-decision.md](references/stack-decision.md). Read it when the choice is
not obvious or the user asks "WebGPU or WebGL?".

| Situation | Renderer | Materials | Starter |
|---|---|---|---|
| React app, wants drei helpers, post-processing, product viewers | `WebGLRenderer` (R3F default) | Built-in + drei; GLSL `shaderMaterial` for custom | `templates/r3f-vite` |
| Plain site, Astro, or any non-React page; new custom shaders | `WebGPURenderer` from `three/webgpu` (falls back to WebGL2 itself) | Node materials + TSL | `templates/vanilla-vite` |
| Existing code with `ShaderMaterial`, `onBeforeCompile` or `EffectComposer` | Stay on `WebGLRenderer` until you port them | GLSL | either |
| Compute-heavy (GPU particles, simulations) | `WebGPURenderer`, and accept no WebGL2 fallback for the compute parts | TSL compute | vanilla |

Rules that decide most cases:

- `ShaderMaterial`, `RawShaderMaterial`, `onBeforeCompile` and the classic `EffectComposer` do
  **not** run on `WebGPURenderer`. Most drei shader materials and `@react-three/postprocessing`
  are GLSL, so an R3F site that uses them stays on WebGL.
- TSL compiles to WGSL on WebGPU and GLSL on the WebGL2 fallback, so one TSL material covers both.
- three.js calls `WebGPURenderer` experimental and pins nothing across releases: pin `three` to
  one minor (`~0.187.0`) and read the release notes before bumping.
- If the 3D is decoration, a lighter answer may be better: a looping video, a Lottie, or CSS.
  Say so when it is true.

## Step 2: scaffold from a starter

Both starters are the same Lumora hero (a faceted prism, instanced dust, scroll-driven pose),
built and smoke-tested on 2026-12-07. Copy one into the project, never edit it in place:

```bash
cp -r "${CLAUDE_SKILL_DIR}/templates/vanilla-vite" ./hero-3d   # or templates/r3f-vite
cd hero-3d && npm install && npm run dev
```

On Windows PowerShell use `Copy-Item -Recurse`. Each template has a README with its measured
numbers, version pins and peer limits. What both already do, and what you keep when adapting:

- Copy is real HTML; the canvas is `aria-hidden` decoration.
- The 3D code is a dynamic `import()` started on `requestIdleCallback`, after first paint.
- Capability check: no WebGL2 (and no WebGPU), Save-Data, or a failed init adds `html.no-3d`
  and leaves a CSS poster in place.
- Context or device loss disposes the scene and falls back to the poster.
- Reduced motion renders still frames only; the loop stops off-screen.
- DPR capped (1.5 on small screens, 2 elsewhere); `?debug` shows draw calls and triangles.

Integrating into an existing app instead:

- **Astro**: put the canvas in a component and load the starter's bootstrap in a `<script>`;
  or use an R3F island with `client:visible`. Keep the copy in the `.astro` markup.
- **Next.js**: R3F components are client-only. Load the canvas with
  `next/dynamic(() => import('./Hero3D'), { ssr: false })` from a client component.
- **Existing React SPA**: mount R3F into one element as `templates/r3f-vite/src/mount.jsx`
  does, and call the returned `unmount()` on route change.

## Step 3: build the scene

Work in this order and check the `?debug` overlay after each step.

1. **Layout first.** Decide where the object sits on desktop and in portrait so the copy stays
   clear (the starters move it right on desktop, down and smaller in portrait).
2. **Assets.** Every model goes through gltf-transform before it touches the repo:
   `npx @gltf-transform/cli optimize in.glb public/models/out.glb --compress meshopt --texture-compress webp --texture-size 2048`.
   KTX2 (`--texture-compress ktx2`) cuts GPU memory but needs KTX-Software installed and the
   KTX2 loader wired up. Read [references/assets-pipeline.md](references/assets-pipeline.md)
   before loading any model.
3. **Lighting.** Prefer an environment map plus one key light. In R3F, use `<Environment>` with
   `<Lightformer>`s or a self-hosted HDR; drei's `preset` names fetch HDRs from a CDN at runtime.
4. **Materials.** Built-in PBR first. Custom look: TSL on `WebGPURenderer`, GLSL on
   `WebGLRenderer`. Patterns and a GLSL-to-TSL porting table:
   [references/vanilla-and-tsl.md](references/vanilla-and-tsl.md).
5. **Motion.** Scroll drives a plain number (0 to 1) that the frame loop reads; never React
   state per scroll event. Keep native document scroll (good for accessibility and SEO) and add
   Lenis + GSAP ScrollTrigger only for smoothing and pinning. drei `ScrollControls` is fine for
   self-contained demos but moves the page into a canvas-owned scroll container.
   R3F specifics (hooks, events, models, post-processing, instancing):
   [references/r3f-patterns.md](references/r3f-patterns.md).
6. **Post-processing last**, behind a quality tier. Bloom with mipmap blur costs about 17
   extra passes in the R3F starter (19 draw calls a frame vs 2 without).

## Step 4: hold the performance budget

Agree the budget before polishing. Defaults for a hero on a mid-range phone:

| Metric | Budget | How to see it |
|---|---|---|
| Draw calls per frame | under 50 (hero), under 150 (full experience) | `?debug` overlay |
| Triangles on screen | under 300k mobile, 1M desktop | `?debug` overlay |
| Texture GPU memory | under 64 MB mobile | `gltf-transform inspect`, `renderer.info.memory` |
| 3D JS (gzip) | under 250 kB vanilla, under 400 kB R3F, loaded after first paint | build output |
| Model download | under 2 MB per hero model | `ls -l public/models` |
| DPR | max 1.5 on phones, 2 on desktop | `renderer.getPixelRatio()` |
| Frame time | steady 60 fps desktop, 30+ fps on a mid-range phone | Chrome DevTools Performance panel on a real device |
| LCP | unchanged by the 3D (the LCP element is text or the poster) | Lighthouse |

Techniques, measurement and the mobile checklist:
[references/performance-budget.md](references/performance-budget.md).

## Step 5: make it accessible

Non-negotiable for every 3D page. Details and code: [references/accessibility.md](references/accessibility.md).

- Every word of content exists in the DOM; the canvas is `aria-hidden="true"` unless it is the
  product itself (then give it a text alternative and keyboard controls).
- `prefers-reduced-motion: reduce` means no autonomous motion, no smooth-scroll hijack, no
  parallax. A still frame posed by scroll is fine.
- A non-WebGL fallback that looks intended: a poster (CSS, image or video still), not a blank box.
- Text over the canvas keeps WCAG contrast whatever the scene draws: use a scrim.
- Never trap keyboard focus or scrolling inside the canvas; `OrbitControls` on a full-screen
  hero steals wheel and touch scrolling.

## Step 6: QA and hand over

1. `npm run build`, then `npm run preview`, and note the chunk sizes.
2. Run the smoke test from the project folder (needs `npm i -D playwright` and
   `npx playwright install chromium` once):
   `node "${CLAUDE_SKILL_DIR}/scripts/smoke-3d.mjs" --url http://localhost:4173 --out qa-3d`.
   It checks three viewports for console errors, a canvas that actually draws, JS weight, the
   reduced-motion still frame, and a readable page with WebGL and WebGPU switched off. Exit 1 on
   any FAIL. Headless Chromium usually has no WebGPU, so it exercises the WebGL2 fallback.
3. On a real phone: frame rate while scrolling, heat after a minute, the poster with 3D off.
4. Lighthouse mobile on the built page: performance and LCP must not regress against the
   page without 3D.
5. Hand over: the budget table filled with measured numbers, the smoke report, screenshots,
   the stack decision in one paragraph, and any open risks (for example "WebGPU path not
   tested on Safari 26").

## Gotchas

The full list with fixes is in [references/gotchas.md](references/gotchas.md). Read it before
debugging anything strange. The ones that bite most often:

- "Multiple instances of Three.js being imported" means two three *versions* (often a library
  bundling its own). Check `npm ls three`, add `resolve: { dedupe: ['three'] }` in Vite.
  (`three` and `three/webgpu` share `three.core.js`, so mixing them in a bundler is fine.)
- Since r183, `PostProcessing` is `RenderPipeline` and `THREE.Clock` is deprecated for
  `THREE.Timer`. R3F 9 still creates a `Clock`, so one deprecation warning is expected.
- r186 removed `PCFSoftShadowMap` from `WebGLRenderer`; R3F's `<Canvas shadows>` asks for it
  and gets `PCFShadowMap` plus a warning. Pass `shadows="percentage"` or `"variance"`.
- With a post-processing composer, `gl.info` shows only the last pass unless you set
  `info.autoReset = false` and reset once per frame.
- Morphing vertices every frame: keep the original positions in a separate array. Reading back
  from the attribute you are writing makes the shape drift and collapse.
- SPAs leak WebGL contexts: on unmount dispose geometries, materials and textures, then
  `renderer.dispose()` (and `forceContextLoss()` on `WebGLRenderer`). Browsers cap live
  contexts at around 16.

## Example

[examples/lumora-hero.md](examples/lumora-hero.md): "Add a 3D hero to the Lumora site that
reacts to scroll" taken through all six steps, with the decisions, commands and the smoke
report it produced.
