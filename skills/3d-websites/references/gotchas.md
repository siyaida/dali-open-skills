# Gotchas

Read this before debugging anything strange. Each entry: symptom, cause, fix. Version-specific
entries name the release that introduced them.

## Versions and upgrades

- **"THREE.Clock: This module has been deprecated"** in an R3F app. three r183 deprecated
  `Clock` for `Timer`; R3F 9 still creates a `Clock`. Harmless; ignore until R3F updates. In
  your own code use `new THREE.Timer()` and call `timer.update(timestamp)` each frame.
- **"PostProcessing has been renamed to RenderPipeline"** (r183). Rename the class; the API is
  the same.
- **Soft shadows look harder after an upgrade and the console warns about PCFSoftShadowMap**
  (r186). It was removed from `WebGLRenderer` and falls back to `PCFShadowMap`. R3F's
  `<Canvas shadows>` requests it; pass `shadows="percentage"` or `"variance"` instead.
- **`npm install` fails with ERESOLVE after bumping three.** `postprocessing` 6.39.6 declares
  `three >=0.168 <0.188`; R3F 9.8 declares `react <19.4`. Pin `three` with `~` and React with
  `~`, and check `npm view <pkg> peerDependencies` before any bump.
- **"Multiple instances of Three.js being imported."** Two different three versions in the
  bundle, usually a library that depends on its own. `npm ls three`, then align versions or
  add `resolve: { dedupe: ['three'] }` to the Vite config. (`three` and `three/webgpu` share
  `three.core.js`; importing both is not the cause.)
- **Old snippets use `three.min.js` and a global `THREE`.** That UMD build is gone (r187 ships
  ES modules and CommonJS only). Use a bundler, or an import map pointing `three`,
  `three/webgpu`, `three/tsl` and `three/addons/` at one pinned version on a CDN.

## WebGPURenderer and TSL

- **"THREE.Renderer: .render() called before the backend is initialized."** (thrown, r187).
  WebGPU initialises asynchronously. `setAnimationLoop()` waits for you; a manual `render()`,
  `clear()` or `resetState()` needs `await renderer.init()` first.
- **Custom shader silently does nothing / material errors on WebGPU.** `ShaderMaterial`,
  `RawShaderMaterial` and `onBeforeCompile` are not supported by `WebGPURenderer`. Port to
  node materials and TSL, or stay on `WebGLRenderer`.
- **`EffectComposer` passes have no effect.** Same reason. Use `RenderPipeline` with
  `pass()` and the nodes in `three/addons/tsl/display/`.
- **Particles render as 1-pixel dots on WebGPU.** WebGPU has no point size. Use instanced
  meshes or sprites (`InstancedMesh`, `SpriteNodeMaterial`), as the vanilla starter's dust does.
- **Compute shaders do nothing on some devices.** They need the WebGPU backend; the WebGL2
  fallback does not run compute. Feature-detect and degrade.
- **Testing only covers the fallback.** Headless Chromium (CI, Playwright) has no WebGPU
  adapter by default, so `WebGPURenderer` runs on WebGL2 there. Launching with
  `--enable-unsafe-webgpu` does give an adapter and three reports the WebGPU backend, but in a
  December 2026 test the screenshots showed the canvas empty and the page logged
  "OperationError: Instance dropped in popErrorScope". Automate the WebGL2 path; check the
  WebGPU path by eye in a real desktop browser and on a phone.

## Rendering and colour

- **Textures look washed out or too dark.** Colour textures need
  `texture.colorSpace = THREE.SRGBColorSpace`; data textures (normal, roughness, AO) stay linear.
  glTF loaders set this for you; manual `TextureLoader` use does not.
- **A GLSL `ShaderMaterial` looks different from built-in materials.** Add
  `#include <tonemapping_fragment>` and `#include <colorspace_fragment>` at the end of the
  fragment shader.
- **Composer output has a black or wrong background on a transparent canvas.** Post-processing
  and alpha do not mix well; give the scene an explicit background colour (the R3F starter
  does) and let the CSS poster only cover the loading state.
- **Debug numbers say 1 draw call.** `renderer.info` resets on every `render()` call; a
  composer makes many. Set `info.autoReset = false` and reset once per frame.

## Geometry and animation

- **A morphing shape drifts and collapses after a few seconds.** The loop reads positions back
  from the same `BufferAttribute` it writes. Keep the original positions in a separate
  `Float32Array` and compute each frame from those.
- **Animation jumps after switching tabs.** The first delta after a hidden tab is seconds long.
  Clamp it: `Math.min(delta, 0.1)`.
- **Colour transitions:** `color.lerpColors(a, b, t)` interpolates between two colours in place
  without allocating; use it in the loop instead of creating new `Color` objects.

## Lifecycle and memory

- **WebGL contexts pile up in a single-page app and old canvases go black.** Each mount creates
  a context; browsers keep a limited number alive (Chrome drops the oldest beyond about 16).
  On unmount: stop the loop, dispose geometries, materials, textures and render targets,
  `renderer.dispose()`, and on `WebGLRenderer` also `renderer.forceContextLoss()`.
- **The WebGL support probe itself leaks a context.** `document.createElement('canvas').getContext('webgl2')`
  creates a real context. Release it with `gl.getExtension('WEBGL_lose_context')?.loseContext()`
  (both starters do).
- **Context lost on mobile after backgrounding.** Listen for `webglcontextlost`
  (`WebGLRenderer`) or set `renderer.onDeviceLost` (`WebGPURenderer`) and fall back to the poster,
  or rebuild the scene.
- **iOS Safari reloads the tab.** It exceeded the GPU memory limit. Smaller textures, KTX2,
  fewer render targets, lower DPR.

## Layout and input

- **Canvas is the wrong size or blurry after a layout change.** Resize from a
  `ResizeObserver` on the canvas or its container, not only `window.resize`, and call
  `renderer.setSize(w, h, false)` so three does not overwrite your CSS size.
- **R3F canvas has zero height.** `<Canvas>` fills its parent; the parent needs a size.
- **The page will not scroll past the hero.** `OrbitControls` (or a wheel listener) on a
  full-viewport canvas captures wheel and touch input. Use `PresentationControls` with limits or
  enable orbiting only after an explicit click.
- **Pointer parallax stops under the headline.** The copy sits above the canvas and swallows
  pointer events. Listen on the section (R3F `eventSource={section}` with `eventPrefix="client"`).
- **Smooth scroll and ScrollTrigger drift apart.** Drive Lenis from the GSAP ticker, call
  `ScrollTrigger.update` on Lenis scroll, and set `gsap.ticker.lagSmoothing(0)`.

## Network, CSP and privacy

- **Models fail under a strict Content-Security-Policy or offline.** drei's `useGLTF` loads the
  Draco decoder from `www.gstatic.com` unless you pass a path; `useKTX2` loads the Basis
  transcoder from jsDelivr; `<Environment preset>` downloads HDRs from a CDN. Self-host all three
  (see `assets-pipeline.md`) or allow those origins in `connect-src` and `script-src`.
- **Decoder version mismatch errors.** Self-hosted decoders must come from the same three
  version as the loaders. Copy them from `node_modules/three/examples/jsm/libs/` on install.

## Build

- **Vite warns that a chunk is larger than 500 kB.** three alone is over that. Load 3D through
  a dynamic `import()` after first paint and raise `build.chunkSizeWarningLimit` to just above
  the measured size, so a real regression still warns.
- **GSAP licence questions.** GSAP 3.13+ is free for commercial use, including the former Club
  plugins, under its own "Standard No Charge" licence (not MIT). The main restriction is using it
  inside a visual no-code animation builder that competes with its owner's product. Note it in
  the project's licence list.
