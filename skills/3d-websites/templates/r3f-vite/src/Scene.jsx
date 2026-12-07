import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Environment, Lightformer, Instances, Instance } from '@react-three/drei'
import * as THREE from 'three'
import { scrollState } from './scroll.js'

const SIGNAL = new THREE.Color('#5B8CFF')
const EMBER = new THREE.Color('#F2B84B')

export default function Scene({ reduced }) {
  const group = useRef()
  const prism = useRef()
  const material = useRef()
  const { viewport, invalidate } = useThree()
  const portrait = viewport.aspect < 0.9

  // Reduced motion uses frameloop="demand": re-render only when scroll changes.
  useEffect(() => scrollState.subscribe(() => invalidate()), [invalidate])

  useFrame((state, delta) => {
    const p = scrollState.progress
    const dt = Math.min(delta, 0.1) // tab switches produce huge deltas
    if (reduced) {
      // Still pose: scroll position decides the pose, nothing moves on its own.
      prism.current.rotation.set(p * Math.PI * 0.6, 0.6, 0)
    } else {
      prism.current.rotation.y += dt * 0.25
      prism.current.rotation.x = THREE.MathUtils.damp(prism.current.rotation.x, p * Math.PI * 0.6, 4, dt)
      group.current.rotation.y = THREE.MathUtils.damp(group.current.rotation.y, state.pointer.x * 0.2, 3, dt)
    }
    material.current.color.lerpColors(SIGNAL, EMBER, p * 0.8)
    state.camera.position.z = 7 - p * 1.5
  })

  return (
    <>
      {/* Lighting without a network fetch: drei's Environment presets download HDRs
          from a CDN at runtime, Lightformers are rendered locally once. */}
      <Environment resolution={64}>
        <Lightformer intensity={3} position={[0, 4, 3]} scale={[8, 1, 1]} color="#ffffff" />
        <Lightformer intensity={2} position={[-4, -1, -3]} scale={[4, 4, 1]} color="#F2B84B" />
        <Lightformer intensity={2} position={[4, 0, 2]} scale={[2, 6, 1]} color="#5B8CFF" />
      </Environment>

      <group
        ref={group}
        position={portrait ? [0.2, -1.5, 0] : [1.7, 0, 0]}
        scale={portrait ? 0.62 : 1}
      >
        <mesh ref={prism}>
          <icosahedronGeometry args={[1.25, 1]} />
          <meshStandardMaterial
            ref={material}
            color={SIGNAL}
            emissive={SIGNAL}
            emissiveIntensity={0.25}
            roughness={0.3}
            metalness={0.4}
            flatShading
          />
        </mesh>
        <Dust count={240} />
      </group>
    </>
  )
}

// 240 particles, one draw call: drei <Instances> wraps THREE.InstancedMesh.
function Dust({ count }) {
  const positions = useMemo(() => {
    const v = new THREE.Vector3()
    return Array.from({ length: count }, () => v.randomDirection().multiplyScalar(1.8 + Math.random() * 1.6).toArray())
  }, [count])
  return (
    <Instances limit={count}>
      <octahedronGeometry args={[0.018, 0]} />
      <meshBasicMaterial color="#5B8CFF" transparent opacity={0.7} toneMapped={false} />
      {positions.map((p, i) => (
        <Instance key={i} position={p} />
      ))}
    </Instances>
  )
}
