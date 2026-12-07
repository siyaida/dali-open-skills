import { Suspense, lazy, useEffect, useState } from 'react'
import { Canvas, useThree } from '@react-three/fiber'
import { PerformanceMonitor } from '@react-three/drei'
import Scene from './Scene.jsx'
import DebugInfo from './DebugInfo.jsx'
import { useMediaQuery, useInView } from './hooks.js'

// Post-processing is its own chunk, fetched only when the device earns the high tier.
const Effects = lazy(() => import('./Effects.jsx'))

export default function App({ maxDpr = 2, debug = false, onReady, onLost }) {
  const reduced = useMediaQuery('(prefers-reduced-motion: reduce)')
  const visible = useInView('.hero')
  const [tier, setTier] = useState('high') // 'high' | 'low', driven by PerformanceMonitor

  // Off-screen: stop rendering. Reduced motion: render only when something changes.
  const frameloop = !visible ? 'never' : reduced ? 'demand' : 'always'

  return (
    <Canvas
      frameloop={frameloop}
      dpr={tier === 'high' ? [1, maxDpr] : 1}
      camera={{ position: [0, 0, 7], fov: 35 }}
      gl={{ antialias: true, powerPreference: 'high-performance' }}
      // The copy sits above the canvas; listen on the whole hero so pointer parallax
      // still works under the text.
      eventSource={document.querySelector('.hero')}
      eventPrefix="client"
      onCreated={({ gl }) => {
        gl.domElement.addEventListener('webglcontextlost', (e) => {
          e.preventDefault()
          onLost?.()
        })
        onReady?.()
      }}
    >
      <color attach="background" args={['#11141B']} />
      <PerformanceMonitor
        flipflops={3}
        onDecline={() => setTier('low')}
        onIncline={() => setTier('high')}
        onFallback={() => setTier('low')}
      >
        <Scene reduced={reduced} />
        <Suspense fallback={null}>{tier === 'high' && <Effects />}</Suspense>
      </PerformanceMonitor>
      {debug && <DebugInfo tier={tier} />}
      <InvalidateOnChange deps={[reduced, tier, visible]} />
    </Canvas>
  )
}

// In "demand" mode R3F renders only on invalidate(); nudge it when settings change.
function InvalidateOnChange({ deps }) {
  const invalidate = useThree((s) => s.invalidate)
  useEffect(() => invalidate(), deps) // eslint-disable-line react-hooks/exhaustive-deps
  return null
}
