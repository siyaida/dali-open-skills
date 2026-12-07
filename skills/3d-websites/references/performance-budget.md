# Performance budget

Read this when setting the budget (step 4), when a scene drops frames, or before a mobile
release.

## Budget defaults

Agree these with the user before polishing. They assume a hero or one-section experience on a
mid-range phone from the last three years.

| Metric | Hero | Full-page experience |
|---|---|---|
| Draw calls per frame | < 50 | < 150 |
| Triangles rendered | < 300k mobile / 1M desktop | < 500k mobile / 2M desktop |
| Texture GPU memory | < 64 MB mobile | < 128 MB mobile |
| Shadow-casting lights | 0 or 1 | ≤ 2 |
| Full-screen post passes | 0 mobile, a few desktop | measured, behind a tier |
| 3D JS, gzip | < 250 kB vanilla / < 400 kB R3F | as measured, lazy |
| Models, total download | < 2 MB | < 8 MB, streamed per section |
| DPR | ≤ 1.5 phones, ≤ 2 desktop | same |
| Frame rate | 60 fps desktop, steady 30+ fps phone | same |

Measured references from the starters (three r187): vanilla hero 3 draw calls, about 2k
triangles, 220 kB gzip; R3F hero 2 draw calls without effects and 19 with Bloom (mipmap blur)
plus Vignette, 333 kB gzip for the island plus 41 kB for the lazy effects chunk.

## Measure

- `?debug` overlay in both starters: draw calls, triangles, geometries, textures, DPR.
  - `WebGPURenderer`: `renderer.info.render.drawCalls`, `.triangles`, `renderer.info.memory`.
  - `WebGLRenderer`: `renderer.info.render.calls`, `.triangles`, `renderer.info.memory`.
  - With a post-processing composer, set `renderer.info.autoReset = false` and call
    `renderer.info.reset()` once per frame, or you only see the last pass.
- drei `<Stats />` or `<StatsGl />` for an FPS and GPU-time graph during development only.
- Chrome DevTools Performance panel, recorded **on a real phone** over USB (remote debugging).
  Desktop throttling does not simulate a weak GPU.
- `npx @gltf-transform/cli inspect` for model and texture costs.
- The smoke test (`scripts/smoke-3d.mjs`) for JS weight and regressions; its frame numbers
  come from software rendering and only show relative change.

## Techniques, in order of payoff

1. **Cap DPR.** A 3× phone at DPR 3 renders 9× the pixels of DPR 1. Fragment-heavy scenes
   scale with pixels, not triangles.
2. **Stop rendering when nothing changes.** Off-screen: stop the loop
   (`setAnimationLoop(null)`, or R3F `frameloop="never"`). Static scenes: R3F
   `frameloop="demand"` plus `invalidate()` when something changes.
3. **Cut draw calls.** Merge static meshes (`gltf-transform optimize` joins by default), use
   `InstancedMesh` / drei `<Instances>` for repeats, share materials, use texture atlases.
4. **Shrink textures.** 2048 max, 1024 on mobile, KTX2 when GPU memory is the limit.
5. **Shadows.** Prefer baked shadows, drei `<ContactShadows frames={1}>` or `<AccumulativeShadows>`
   (render once) over real-time shadow maps. One shadow light at most, small `shadow.mapSize`,
   tight shadow camera.
6. **Quality tiers.** drei `<PerformanceMonitor>` (or your own FPS average): on decline, drop
   DPR to 1, remove post-processing, reduce particle count. Start high, fall back fast.
7. **Level of detail.** `THREE.LOD` or drei `<Detailed distances={[0, 10, 20]}>` for large scenes.
8. **Transparency costs.** Many overlapping transparent surfaces overdraw; sort-free additive
   particles with `depthWrite: false` are cheaper.
9. **Raycasting.** For pointer events on dense meshes, raycast against a simple proxy or use
   `three-mesh-bvh` (drei `<Bvh>`).
10. **Loading.** Lazy-import the 3D code, preload the hero model with
    `<link rel="preload" as="fetch" crossorigin>` only if it is above the fold, stream the
    rest per section.

## R3F-specific rules

- Never `setState` inside `useFrame`; mutate refs. React re-rendering at 60 fps is the most
  common R3F slowdown.
- Reuse objects in the loop (`const v = new Vector3()` at module or `useMemo` scope); allocating
  in `useFrame` causes garbage-collection stutter.
- Use selectors: `useThree((s) => s.camera)` instead of `useThree()` to avoid re-renders.
- `<Instances>` creates one React component per instance: fine for hundreds; for tens of
  thousands, write the `InstancedMesh` matrices directly.

## Mobile checklist

- [ ] DPR ≤ 1.5, antialiasing reconsidered (DPR ≥ 2 often makes MSAA unnecessary).
- [ ] No post-processing, or one cheap pass, on the low tier.
- [ ] Textures ≤ 1024, total VRAM checked.
- [ ] Loop stops off-screen and in background tabs.
- [ ] One minute of scrolling on a real phone: no stutter, not hot.
- [ ] Safari on iOS tested: memory limits are lower and a tab that uses too much GPU memory
      is reloaded without warning.
