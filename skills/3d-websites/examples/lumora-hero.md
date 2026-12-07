# Example: a 3D hero for Lumora

Lumora is a fictional AI product studio (see the repository's `docs/FICTIONAL-BRANDS.md`):
ink `#11141B`, paper `#F6F4EF`, signal blue `#5B8CFF`, ember `#F2B84B`, tagline
"Ideas, built in light."

## The request

> Add a 3D hero to the Lumora site. Something that feels like light. It should react when
> people scroll. The site is plain HTML today.

## Step 1: decide

- Purpose: decoration around the headline, not a product viewer. Copy stays HTML.
- Site: plain HTML, no React. So vanilla Three.js, not R3F.
- Custom look wanted (a glow that warms with scroll), no legacy shaders: `WebGPURenderer` +
  a TSL node material. WebGL2 fallback comes with it.
- Devices: the studio's traffic is about half mobile. Budget for a mid-range phone.

Decision recorded for the hand-over:

> Vanilla three r187 with `WebGPURenderer` (WebGL2 fallback automatic) and one TSL material.
> R3F was not needed: no React on the site and one scene only.

## Step 2: scaffold

```bash
cp -r "${CLAUDE_SKILL_DIR}/templates/vanilla-vite" ./lumora-hero
cd lumora-hero && npm install && npm run dev
```

The starter is already this hero. In a real project, move `src/main.js`,
`src/hero-scene.js` and the hero CSS into the site and keep the HTML copy where it is.

## Step 3: build

- Layout: prism right of the copy on desktop; lower, smaller and bleeding off the bottom in
  portrait so the headline stays clear.
- No model file needed: an icosahedron (detail 1, flat shaded) reads as "faceted light".
- Material (TSL): `colorNode` mixes signal blue into ember by a moving band whose strength
  follows scroll progress; `emissiveNode` adds a fresnel rim in signal blue.
- Particles: 240 tiny octahedrons in one `InstancedMesh` (WebGPU has no point size).
- Motion: slow spin, scroll poses the prism and dollies the camera, small pointer parallax on
  fine pointers only.

## Step 4: budget (measured with `?debug` and the build output)

| Metric | Budget | Measured |
|---|---|---|
| Draw calls | < 50 | 3 |
| Triangles | < 300k | 2,001 |
| Image textures | < 64 MB | 0 |
| 3D JS gzip | < 250 kB, lazy | 222 kB, loaded on idle |
| Main JS gzip | small | 2 kB |
| DPR | ≤ 1.5 phone | 1.5 phone, 2 desktop |

## Step 5: accessibility

- Canvas `aria-hidden`; headline, copy and both buttons are HTML.
- Reduced motion: no loop; a still frame re-posed on scroll.
- Gradient scrim behind the copy; CSS radial-gradient poster in the brand colours when 3D is
  unavailable.

## Step 6: QA

```bash
npm run build && npm run preview   # serves on http://localhost:4173
npm i -D playwright && npx playwright install chromium
node "${CLAUDE_SKILL_DIR}/scripts/smoke-3d.mjs" --url http://localhost:4173 --out qa-3d
```

Report produced on 2026-12-07 (headless Chromium, so the WebGL2 fallback path):

| Check | Status | Detail |
|---|---|---|
| mobile: console errors | PASS | |
| mobile: canvas draws something | PASS | |
| mobile: JS transferred | INFO | 218 KB |
| tablet: console errors | PASS | |
| desktop: canvas draws something | PASS | |
| reduced motion: canvas holds still | PASS | two frames 1.2 s apart are identical |
| no 3D: content readable | PASS | selector "h1" |
| no 3D: uncaught exceptions | PASS | |

Open risks written into the hand-over: "The automated run covers the WebGL2 fallback. The
WebGPU path still needs a manual check in desktop Chrome, Safari 26 and a mid-range Android
phone."
