# React Three Fiber and drei patterns

Read this when building or debugging an R3F scene. Verified against `@react-three/fiber` 9.8.2,
`@react-three/drei` 10.7.9, `@react-three/postprocessing` 3.2.2, three r187.

## Canvas

```jsx
<Canvas
  camera={{ position: [0, 0, 7], fov: 35 }}  // default: fov 75, near 0.1, far 1000, z 5
  dpr={[1, 2]}               // default [1, 2]; cap lower on phones
  frameloop="always"         // "always" | "demand" (render on invalidate) | "never"
  gl={{ antialias: true, powerPreference: 'high-performance' }} // props, an instance, or a (sync or async) factory
  shadows={false}            // true = PCFSoft, which three r186+ downgrades to PCF with a warning;
                             // use "percentage" (PCF) or "variance" (VSM)
  flat={false}               // true = NoToneMapping (default is ACESFilmic)
  linear={false}             // true = turn off automatic sRGB output
  eventSource={sectionEl}    // listen for pointer events on another element
  eventPrefix="client"       // use clientX/Y when eventSource is not the canvas parent
  fallback={<img src="/poster.webp" alt="" />} // rendered if WebGL is unavailable
  onCreated={({ gl, scene, camera }) => {}}
/>
```

## Hooks (only inside `<Canvas>`)

```jsx
useFrame((state, delta) => {
  // state.camera, state.scene, state.gl, state.pointer (-1..1), state.viewport, state.clock
  ref.current.rotation.y += delta * 0.3 // mutate refs; never setState here
}, priority) // omit for normal use; > 0 takes over rendering (you call gl.render); < 0 runs earlier

const camera = useThree((s) => s.camera)           // selector: re-renders only when it changes
const invalidate = useThree((s) => s.invalidate)   // request a frame in "demand" mode
const { width, height, aspect } = useThree((s) => s.viewport) // world units at z = 0
```

Common mistakes: calling these hooks above `<Canvas>` (they throw), and deriving layout from
`size` in pixels instead of `viewport` in world units.

## Models

```jsx
import { useGLTF, useAnimations } from '@react-three/drei'

function Robot(props) {
  const group = useRef()
  const { nodes, materials, animations } = useGLTF('/models/robot.glb', '/decoders/draco/')
  const { actions } = useAnimations(animations, group)
  useEffect(() => { actions.Idle?.reset().fadeIn(0.3).play() }, [actions])
  return (
    <group ref={group} {...props} dispose={null}>
      <mesh geometry={nodes.Body.geometry} material={materials.Metal} />
    </group>
  )
}
useGLTF.preload('/models/robot.glb', '/decoders/draco/')

// Wrap anything that loads in Suspense
<Suspense fallback={null}><Robot /></Suspense>
```

`dispose={null}` stops R3F from disposing cached geometries when the component unmounts, so a
model reused elsewhere keeps working. Generate a typed component with
`npx gltfjsx model.glb --transform --types`. Decoder paths: see `assets-pipeline.md`.

## Scroll

Preferred: keep native document scroll; drive a number from it; read the number in `useFrame`.
The R3F starter does this with Lenis + GSAP ScrollTrigger in `src/scroll.js`.

drei `<ScrollControls pages={3}>` + `useScroll()` gives `scroll.offset` (0..1) and
`scroll.range(from, distance)` for per-section timing. It renders its own scroll container
over the canvas and `<Scroll html>` puts DOM content inside it. Good for self-contained
experiences; for marketing pages it fights native scroll, anchors, find-in-page and screen
readers, so prefer the native approach.

GSAP in React: use `useGSAP` from `@gsap/react` (2.1.2), which scopes and reverts animations
on unmount:

```jsx
import gsap from 'gsap'
import { useGSAP } from '@gsap/react'

useGSAP(() => {
  const mm = gsap.matchMedia()
  mm.add('(prefers-reduced-motion: no-preference)', () => {
    gsap.to(meshRef.current.rotation, { y: Math.PI * 2, scrollTrigger: { trigger: '#work', scrub: 1 } })
  })
}, [])
```

Lenis + ScrollTrigger sync (one clock for both):

```js
const lenis = new Lenis()
lenis.on('scroll', ScrollTrigger.update)
gsap.ticker.add((time) => lenis.raf(time * 1000))
gsap.ticker.lagSmoothing(0)
```

## Events

```jsx
<mesh
  onClick={(e) => { e.stopPropagation(); select(e.object) }}
  onPointerOver={(e) => { e.stopPropagation(); setHovered(true) }}
  onPointerOut={() => setHovered(false)}
/>
```

The event carries `object`, `point`, `distance`, `uv`, `face`, `nativeEvent`.
`stopPropagation()` stops it reaching meshes behind. Set `document.body.style.cursor` on hover
for a pointer cursor. Events raycast every mesh with handlers: keep handlers on few, simple
meshes.

## Post-processing (`@react-three/postprocessing`, WebGL only)

```jsx
import { EffectComposer, Bloom, Vignette, SMAA } from '@react-three/postprocessing'

<EffectComposer multisampling={4}>   // 0 if you add SMAA instead
  <Bloom mipmapBlur luminanceThreshold={0.8} intensity={0.6} />
  <Vignette darkness={0.45} offset={0.3} />
</EffectComposer>
```

Selective glow without `SelectiveBloom`: give glowing materials `emissive` with
`emissiveIntensity > 1` and `toneMapped={false}`, and set `luminanceThreshold` near 1.
Mount the composer behind a quality tier and lazy-load it (the starter's `Effects.jsx`).

## Instancing

```jsx
import { Instances, Instance } from '@react-three/drei'

<Instances limit={500}>
  <boxGeometry />
  <meshStandardMaterial />
  {items.map((p, i) => <Instance key={i} position={p} />)}
</Instances>
```

One draw call for all instances. For tens of thousands, use a raw `<instancedMesh args={[geo, mat, count]}>`
and write matrices with `setMatrixAt` in a `useLayoutEffect`.

## Adaptive quality

```jsx
const [tier, setTier] = useState('high')
<PerformanceMonitor flipflops={3} onDecline={() => setTier('low')} onIncline={() => setTier('high')} onFallback={() => setTier('low')}>
  <Scene tier={tier} />
</PerformanceMonitor>
<Canvas dpr={tier === 'high' ? [1, 2] : 1} />
```

Other drei helpers for the same job: `<AdaptiveDpr pixelated />` (lowers DPR while the camera
moves) and `<AdaptiveEvents />` (pauses raycasting during regression).

## drei helpers worth knowing

| Helper | Use | Note |
|---|---|---|
| `Environment` + `Lightformer` | Image-based lighting without files | `preset="..."` fetches an HDR from a CDN |
| `ContactShadows`, `AccumulativeShadows` | Cheap soft ground shadows | `frames={1}` for static scenes |
| `Float` | Gentle bobbing | Disable under reduced motion |
| `PresentationControls` | Bounded drag-to-rotate for product views | Better than `OrbitControls` on scrolling pages |
| `Html` | DOM anchored to a 3D point | `occlude` costs a raycast per frame |
| `Text` (troika) | SDF text in 3D | Not readable by assistive tech: mirror it in the DOM |
| `useProgress` + `Html center` | Loading percentage | Or keep the CSS poster until `onCreated` |
| `Instances`, `Merged`, `Detailed`, `Bvh` | Draw calls, LOD, fast raycasts | |
| `View` | Several scenes in one canvas tied to DOM elements | One WebGL context for many sections |
| `MeshTransmissionMaterial` | Glass | Renders the scene again into a buffer: expensive |
| `Stats`, `StatsGl` | FPS and GPU time while developing | Remove from production |

## Physics

`@react-three/rapier` 2.2.0 (peer fiber ^9.0.4): `<Physics>` with `<RigidBody>` children.
Physics runs on the CPU in WASM; budget it like draw calls and pause it off-screen
(`<Physics paused={!visible}>`).
