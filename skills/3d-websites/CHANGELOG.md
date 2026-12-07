# Changelog

## 2.0.0 — 2026-12-07

- Rewrote the skill from a reference dump into a six-step workflow: decide, scaffold, build,
  budget, accessibility, QA and hand-over.
- Added two working starters, built and smoke-tested: `templates/vanilla-vite`
  (three r187 `WebGPURenderer` with automatic WebGL2 fallback and a TSL material) and
  `templates/r3f-vite` (R3F 9.8 island, drei 10.7, lazy post-processing, Lenis + GSAP
  ScrollTrigger), each with a README of measured numbers and version pins.
- Added `scripts/smoke-3d.mjs`: Playwright QA at three viewports (console errors, canvas
  actually draws, JS weight, reduced-motion still frame, readable page with 3D disabled).
- Replaced stale guidance: WebGPU is no longer "experimental, ignore"; new decision table for
  WebGL vs WebGPU and TSL vs GLSL; r183 `RenderPipeline` and `Timer`, r186 shadow-map removal,
  and the end of `three.min.js`.
- New references: stack decision with verified versions and peer limits, vanilla + TSL with a
  GLSL-to-TSL porting table, assets pipeline (gltf-transform optimise, Draco vs Meshopt vs
  KTX2, self-hosted decoders), performance budget, accessibility, gotchas.
- Default scroll approach is now native scroll plus a progress value, not `ScrollControls`,
  for accessibility and SEO.
- Added a gotchas file built from real runs, including drei's CDN defaults, `renderer.info`
  with composers, context leaks in single-page apps and the vertex-morph drift bug.
- Replaced the generic examples with one end-to-end Lumora hero walk-through.
- Frontmatter moved to the portable format (license, compatibility, metadata).
