# Vanilla Three.js, WebGPURenderer and TSL

Read this when writing a vanilla scene, a custom material, a shader port, or post-processing
on `WebGPURenderer`. Verified against three r187.

## Imports

```js
// WebGPU renderer (WebGL2 fallback built in) + node materials
import * as THREE from 'three/webgpu'
import { color, mix, uniform, time, uv, texture, positionLocal, normalLocal, Fn } from 'three/tsl'

// Classic WebGL renderer
import * as THREE from 'three'

// Addons (loaders, controls, TSL display nodes): same path for both renderers
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
```

`three` and `three/webgpu` share `build/three.core.js`, so addons that import from `three`
work with `WebGPURenderer` in a bundler. Without a bundler, use an import map and point
`three`, `three/webgpu`, `three/tsl` and `three/addons/` at the same version:

```html
<script type="importmap">
{ "imports": {
  "three": "https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.webgpu.js",
  "three/webgpu": "https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.webgpu.js",
  "three/tsl": "https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.tsl.js",
  "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.187.0/examples/jsm/"
} }
</script>
```

There is no `three.min.js` any more: r187 ships only ES module and CommonJS builds. Old
snippets with `<script src=".../three.min.js">` and a global `THREE` are from before r160.

## Minimal `WebGPURenderer` scene

```js
const renderer = new THREE.WebGPURenderer({ canvas, antialias: true, alpha: true })
renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
renderer.setSize(canvas.clientWidth, canvas.clientHeight, false)
renderer.toneMapping = THREE.NeutralToneMapping

const scene = new THREE.Scene()
const camera = new THREE.PerspectiveCamera(35, canvas.clientWidth / canvas.clientHeight, 0.1, 50)
camera.position.z = 6

const mesh = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 1), new THREE.MeshStandardNodeMaterial())
scene.add(mesh, new THREE.HemisphereLight(0xffffff, 0x222233, 2))

const timer = new THREE.Timer() // THREE.Clock is deprecated since r183
renderer.setAnimationLoop((t) => {          // setAnimationLoop waits for async init
  timer.update(t)
  mesh.rotation.y += timer.getDelta() * 0.3
  renderer.render(scene, camera)
})
```

If you call `renderer.render()` yourself (single frames for reduced motion, render on demand),
`await renderer.init()` first. `renderer.backend.isWebGPUBackend` tells you which backend
you got. `renderer.onDeviceLost = (info) => { ... }` fires for a lost WebGPU device and for a
lost WebGL2 context on the fallback.

## TSL in five patterns

Node materials (`MeshStandardNodeMaterial`, `MeshPhysicalNodeMaterial`, `MeshBasicNodeMaterial`,
`SpriteNodeMaterial`, ...) keep the full PBR pipeline and let you replace one input at a time.

```js
const m = new THREE.MeshStandardNodeMaterial({ roughness: 0.3 })

// 1. Colour from position (replaces a fragment shader that mixes colours)
m.colorNode = mix(color('#5B8CFF'), color('#F2B84B'), positionLocal.y.mul(0.5).add(0.5))

// 2. A uniform you drive from JS (scroll progress, hover, audio level)
const uProgress = uniform(0)
m.emissiveNode = color('#5B8CFF').mul(uProgress)
// later: uProgress.value = 0.4

// 3. Vertex displacement (replaces a GLSL vertex shader)
const uAmp = uniform(0.1)
m.positionNode = positionLocal.add(normalLocal.mul(positionLocal.x.mul(4).add(time).sin().mul(uAmp)))

// 4. Textures
m.colorNode = texture(myTexture, uv().mul(2)) // tiled twice

// 5. Reusable functions with Fn (array-destructured parameters)
const ripple = Fn(([p, t]) => p.length().mul(10).sub(t.mul(3)).sin().mul(0.05))
m.positionNode = positionLocal.add(normalLocal.mul(ripple(positionLocal.xz, time)))
```

Fresnel rim (used in the vanilla starter):

```js
import { dot, float, normalView, positionViewDirection } from 'three/tsl'
const fresnel = float(1).sub(dot(normalView, positionViewDirection).abs()).pow(2)
m.emissiveNode = color('#5B8CFF').mul(fresnel)
```

## Porting GLSL to TSL

| GLSL | TSL |
|---|---|
| `uniform float uTime;` | built-in `time`, or `const uTime = uniform(0)` |
| `varying vec2 vUv; vUv = uv;` | use `uv()` directly in fragment nodes; `varying(node)` for custom values |
| `gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);` | `material.positionNode = p` (local space); the projection is done for you |
| `gl_FragColor = vec4(c, 1.0);` | `material.colorNode = c` (lit) or `MeshBasicNodeMaterial` + `colorNode` (unlit); `fragmentNode` for full control |
| `texture2D(tMap, vUv)` | `texture(map, uv())` |
| `a * b + c`, `sin(x)`, `mix(a, b, t)` | `a.mul(b).add(c)`, `x.sin()` or `sin(x)`, `mix(a, b, t)` |
| `if (x > 0.5) { ... }` | `If(x.greaterThan(0.5), () => { ... })` inside an `Fn` |
| `for (int i = 0; i < 16; i++)` | `Loop(16, ({ i }) => { ... })` inside an `Fn` |
| `onBeforeCompile` string patch | assign the slot you were patching: `colorNode`, `normalNode`, `positionNode`, `emissiveNode`, `roughnessNode`, `opacityNode` |

Port one material at a time and compare screenshots with `forceWebGL: true` and without:
the two backends should match.

## Post-processing on `WebGPURenderer`

`EffectComposer` does not work here. Use `RenderPipeline` (named `PostProcessing` before r183;
the old name still works with a deprecation warning) and effect nodes from
`three/addons/tsl/display/`:

```js
import { pass } from 'three/tsl'
import { bloom } from 'three/addons/tsl/display/BloomNode.js'

const pipeline = new THREE.RenderPipeline(renderer)
const scenePass = pass(scene, camera)
const sceneColor = scenePass.getTextureNode('output')
pipeline.outputNode = sceneColor.add(bloom(sceneColor, 0.6, 0.4, 0.8)) // strength, radius, threshold

renderer.setAnimationLoop(() => pipeline.render()) // instead of renderer.render()
```

Available display nodes in r187 include `bloom`, `dof`, `fxaa`, `smaa`, `ao` (GTAO), `ssr`,
`chromaticAberration`, `film`, `godrays`, `outline`, `pixelationPass` and `traa`. Each is a
full-screen pass: budget them like draw calls.

## GLSL on `WebGLRenderer` (when you must)

```js
import * as THREE from 'three'

const material = new THREE.ShaderMaterial({
  uniforms: { uTime: { value: 0 }, uColor: { value: new THREE.Color('#5B8CFF') } },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    uniform float uTime;
    void main() {
      vUv = uv;
      vec3 p = position;
      p.z += sin(p.x * 5.0 + uTime) * 0.1;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
    }`,
  fragmentShader: /* glsl */ `
    varying vec2 vUv;
    uniform vec3 uColor;
    uniform float uTime;
    void main() {
      gl_FragColor = vec4(uColor * (0.5 + 0.5 * sin(vUv.y * 10.0 + uTime)), 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
})
// each frame: material.uniforms.uTime.value = timer.getElapsed()
```

The two `#include` lines make a custom shader respect the renderer's tone mapping and output
colour space; without them it looks washed out or too dark next to built-in materials.

## Classic `WebGLRenderer` setup notes

- `renderer.setPixelRatio(Math.min(devicePixelRatio, 2))`; `outputColorSpace` is sRGB by default.
- Shadows: `renderer.shadowMap.enabled = true`. Since r186 `PCFSoftShadowMap` is removed and
  silently becomes `PCFShadowMap` with a warning; ask for `PCFShadowMap` or `VSMShadowMap`.
- On SPA unmount: `renderer.setAnimationLoop(null)`, dispose geometries, materials and
  textures, `renderer.dispose()`, then `renderer.forceContextLoss()` so the browser frees the
  context immediately.
