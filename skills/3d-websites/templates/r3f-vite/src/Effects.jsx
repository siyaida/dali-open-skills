import { EffectComposer, Bloom, Vignette } from '@react-three/postprocessing'

// Only mounted on the "high" tier. Each effect is an extra full-screen pass,
// so this is the first thing to drop when PerformanceMonitor reports a decline.
export default function Effects() {
  return (
    <EffectComposer multisampling={4}>
      <Bloom mipmapBlur luminanceThreshold={0.75} intensity={0.6} />
      <Vignette darkness={0.45} offset={0.3} />
    </EffectComposer>
  )
}
