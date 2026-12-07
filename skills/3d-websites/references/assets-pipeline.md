# Assets pipeline: glTF models, textures, environment maps

Read this before adding any model, texture or HDR to a page.

## The rule

Every asset is optimised before it is committed, and the decoders it needs are self-hosted.
A designer's raw export (often 20 to 80 MB with 4K PNG textures) never ships.

## 1. Inspect

```bash
npx @gltf-transform/cli inspect model.glb
```

Read the report for: draw-call count (meshes × materials), vertex count, texture sizes and
formats, and the estimated GPU memory of textures (VRAM). Uncompressed textures cost
width × height × 4 bytes × 1.33 (mipmaps) in GPU memory whatever their file size: one
4096² PNG is about 85 MB of VRAM.

## 2. Optimise

`@gltf-transform/cli` 4.5.1 (verified 2026-12-07). One command does most of the work:

```bash
npx @gltf-transform/cli optimize model.glb public/models/model.glb \
  --compress meshopt \
  --texture-compress webp \
  --texture-size 2048
```

What `optimize` does by default: dedupes, prunes unused data, welds vertices, simplifies
meshes lightly (`--simplify-error 0.0001`), joins meshes to cut draw calls, creates instancing
for repeated meshes (5+ copies), merges simple materials into palette textures, resamples
animations, and recompresses textures.

Choosing the options:

| Option | Choose | Why |
|---|---|---|
| `--compress meshopt` (default) | Most models, anything animated | Small, fast decode, compresses animation too; decoder is small JS/WASM |
| `--compress draco` | Static, very dense meshes | Smallest geometry; heavier decoder (WASM), geometry only |
| `--compress quantize` | You cannot load a decoder | Modest gain, no decoder needed |
| `--texture-compress webp` / `avif` | Download size matters most | Small files, but full size in GPU memory |
| `--texture-compress ktx2` | GPU memory matters (mobile, many textures) | Stays compressed on the GPU; needs KTX-Software (`ktx` CLI) installed and a KTX2 loader at runtime |
| `--texture-size 1024` | Mobile-first hero | 4× less memory than 2048 |
| `--simplify-ratio 0.5` | Scanned or CAD models | Keeps 50% of vertices; check the silhouette afterwards |
| `--join false` | You need to animate or pick individual parts | Joining merges them |

For fine control, run the single commands (`meshopt`, `draco`, `etc1s`, `uastc`, `resize`,
`simplify`, `prune`, `dedup`) one after another. A common KTX2 split: `uastc` for normal maps,
`etc1s` for colour textures.

Check the result with `inspect` again and record before/after sizes in the hand-over.

## 3. Load it

Vanilla, with all three decoders self-hosted:

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js'
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'

const draco = new DRACOLoader().setDecoderPath('/decoders/draco/')
const ktx2 = new KTX2Loader().setTranscoderPath('/decoders/basis/')
await ktx2.detectSupportAsync(renderer) // or detectSupport(renderer) on WebGLRenderer

const loader = new GLTFLoader()
  .setDRACOLoader(draco)
  .setKTX2Loader(ktx2)
  .setMeshoptDecoder(MeshoptDecoder)

const gltf = await loader.loadAsync('/models/model.glb')
scene.add(gltf.scene)
```

Copy the decoders once into `public/decoders/`: `node_modules/three/examples/jsm/libs/draco/`
and `node_modules/three/examples/jsm/libs/basis/`. Copy them in a `postinstall` script or
commit them; they must match the three version.

React Three Fiber with drei:

```jsx
import { useGLTF } from '@react-three/drei'

function Model(props) {
  // 2nd arg: Draco decoder path (string) or true; 3rd: Meshopt; 4th: extend the loader
  const { scene } = useGLTF('/models/model.glb', '/decoders/draco/', true)
  return <primitive object={scene} {...props} />
}
useGLTF.preload('/models/model.glb', '/decoders/draco/')
```

drei defaults that cause surprises:

- `useGLTF(url)` with no decoder path loads the Draco decoder from Google's CDN
  (`www.gstatic.com/draco/...`). That fails under a strict CSP, offline, or where a third-party
  request is not acceptable. Pass your own path.
- `useKTX2` and drei's KTX2 handling fetch the Basis transcoder from jsDelivr by default.
  Pass a local path. For KTX2 textures inside a glTF, use the 4th argument:
  `useGLTF(url, '/decoders/draco/', true, (loader) => loader.setKTX2Loader(ktx2))`.
- `<Environment preset="city" />` downloads an HDR from a CDN at runtime. Use
  `<Environment files="/env/studio_1k.hdr" />` with a self-hosted file, or build the lighting
  from `<Lightformer>`s (as the R3F starter does).

Turn a model into a typed, editable component: `npx gltfjsx model.glb --transform --types`
(gltfjsx 6.5.3). `--transform` also runs a gltf-transform optimisation; check its output
size like any other.

## 4. Environment maps and HDRs

- 1K (1024×512) equirectangular HDR is enough for reflections on most product shots; 2K at most.
  A 4K HDR is 20+ MB and is never needed for lighting alone.
- Convert to `.hdr` (RGBE) or ultra-HDR JPEG; drei's `useEnvironment` reads both.
- Lights baked into an environment map cost nothing per frame; each real-time shadow-casting
  light re-renders the scene into a shadow map.

## 5. Images and video used as textures

- Power-of-two sizes are no longer required for WebGL2, but keep sizes moderate (≤ 2048).
- `texture.colorSpace = THREE.SRGBColorSpace` for colour images (base colour, emissive,
  video); leave data textures (normal, roughness, metalness, AO) linear. Wrong colour space is
  the usual cause of "washed out" or "too dark" textures.
- Video textures: muted, `playsinline`, `loop`; pause the video when the canvas is off-screen.

## 6. Licences

Only ship models, textures and HDRs you have the rights to. Record the source and licence of
each asset (for example CC0 from a public library) in the project README. Do not ship
commercial fonts converted for `Text3D` unless the font licence allows embedding.
