# Stack decision: framework, renderer, materials

Read this when the stack is not obvious, when the user asks "WebGPU or WebGL?", or before
upgrading three.js in an existing project.

## 1. Framework: vanilla Three.js or React Three Fiber

| Choose | When |
|---|---|
| **Vanilla Three.js** | The site is not React (plain HTML, Astro, Svelte, Vue, WordPress); one hero or one scene; you want the smallest bundle; you want `WebGPURenderer` + TSL today |
| **React Three Fiber (R3F) + drei** | The site is React already; the scene has many interactive parts tied to UI state; you want drei's helpers (`Environment`, `Text`, `Html`, `PresentationControls`, `useGLTF`, `Instances`) and `@react-three/postprocessing` |

R3F is a renderer for three.js, not a different engine: everything in three.js works in R3F,
and R3F does not slow rendering down (the scene graph lives outside React). The cost is
bundle size (React + R3F + drei) and React's rules (no setState in the frame loop).

## 2. Renderer: `WebGLRenderer` or `WebGPURenderer`

Facts as of three r187 (October 2026), from the three.js manual and release notes:

- `WebGPURenderer` is imported from `three/webgpu`. It uses WebGPU when the browser has it
  and **falls back to a WebGL2 backend automatically**. `forceWebGL: true` forces the
  fallback (useful for testing).
- WebGPU initialises asynchronously. Use `renderer.setAnimationLoop()` (it waits for init),
  or `await renderer.init()` before any manual `render()` call.
- Not supported on `WebGPURenderer`: `ShaderMaterial`, `RawShaderMaterial`, built-in
  materials modified with `onBeforeCompile`, and the classic `EffectComposer` and its passes.
  Those must be ported to node materials, TSL and the node post-processing stack.
- `WebGLRenderer` is maintained and still "the recommended choice for pure WebGL 2
  applications" per the manual, but gets no large new features. Some scenes are still
  faster on `WebGLRenderer`.
- The three.js manual still describes `WebGPURenderer` as experimental. Pin `three` to one
  minor version.

Decision:

| Your project has | Use |
|---|---|
| R3F + drei materials (`MeshTransmissionMaterial`, `MeshReflectorMaterial`, `shaderMaterial`) or `@react-three/postprocessing` | `WebGLRenderer` |
| A new vanilla scene, custom look, no legacy GLSL | `WebGPURenderer` + TSL |
| Existing GLSL shaders you cannot port now | `WebGLRenderer` |
| GPU compute (millions of particles, simulations) | `WebGPURenderer`; compute does not run on the WebGL2 fallback, so design a fallback |
| R3F but you want WebGPU | Possible in R3F 9 with an async `gl` factory (below); give up drei's GLSL materials and pmndrs post-processing. R3F 10 (beta, December 2026) is built around WebGPU. |

R3F 9 with `WebGPURenderer` (pattern from the R3F Canvas docs):

```jsx
import * as THREE from 'three/webgpu'
import { Canvas, extend } from '@react-three/fiber'

extend(THREE) // makes <meshStandardNodeMaterial /> etc. available as JSX

<Canvas
  gl={async (props) => {
    const renderer = new THREE.WebGPURenderer(props)
    await renderer.init()
    return renderer
  }}
>
  ...
</Canvas>
```

## 3. Materials: TSL or GLSL

| | TSL (Three Shading Language) | GLSL `ShaderMaterial` |
|---|---|---|
| Runs on | `WebGPURenderer` (WGSL) and its WebGL2 fallback (GLSL) | `WebGLRenderer` only |
| Written as | JavaScript node graph: `color(...).mul(fresnel)` | Shader strings |
| Extends built-in PBR | Yes: set `colorNode`, `emissiveNode`, `positionNode`, `normalNode` on a node material | Only via `onBeforeCompile` string patching |
| Post-processing | `RenderPipeline` + `pass()` + effect nodes (`bloom`, `dof`, `fxaa`, ...) | `EffectComposer` (three) or pmndrs `postprocessing` |

Rule: new custom shading on `WebGPURenderer` is TSL. Keep GLSL only where you are on
`WebGLRenderer` for one of the reasons above. Porting guide: `vanilla-and-tsl.md`.

## 4. WebGPU browser support (check caniuse.com/webgpu before you promise anything)

Reported status, late 2025 into 2026:

- Chrome and Edge: desktop since 113 (Windows, macOS, ChromeOS); Android since 121 on
  Android 12+ with Qualcomm or ARM GPUs; Linux in progress.
- Safari 26: macOS Tahoe 26, iOS 26, iPadOS 26, visionOS 26.
- Firefox: Windows since 141, Apple-silicon macOS since 145; Linux and Android in progress.

Everything else gets the WebGL2 fallback automatically, and a device with neither gets your
poster. Test all three paths: WebGPU (a recent desktop Chrome), WebGL2 (`?webgl` in the
vanilla starter, or headless Chromium), and none (the smoke test's no-3D run).

## 5. Versions verified on 2026-12-07 (`npm view <pkg> version`)

| Package | Version | Notes |
|---|---|---|
| `three` | 0.187.0 (r187) | Breaking changes ship in minor versions: pin `~0.187.0` |
| `@react-three/fiber` | 9.8.2 | Peer `react >=19 <19.4`; 10.0.0 is in beta |
| `@react-three/drei` | 10.7.9 | Peer fiber ^9 |
| `@react-three/postprocessing` | 3.2.2 | Peer fiber >=9.7 |
| `postprocessing` | 6.39.6 | Peer `three >=0.168 <0.188`: blocks three 0.188 until it updates |
| `gsap` | 3.15.1 | Free incl. former Club plugins, "Standard No Charge" licence, not MIT |
| `lenis` | 1.3.30 | MIT; `respectReducedMotion` defaults to true |
| `react` / `react-dom` | 19.3.1 | |
| `vite` | 8.4.1 | Node 20.19+ or 22.12+ |
| `@vitejs/plugin-react` | 6.3.1 | Needs Vite 8 |
| `@gltf-transform/cli` | 4.5.1 | |
| `gltfjsx` | 6.5.3 | |
| `@react-three/rapier` | 2.2.0 | Physics, if needed |

Re-check before starting: `npm view three version` and `npm view postprocessing peerDependencies`.
A three release can be blocked by a peer range for a few weeks.
