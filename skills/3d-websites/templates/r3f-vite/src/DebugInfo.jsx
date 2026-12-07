import { useEffect, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'

// ?debug overlay: draw calls, triangles, textures for the WHOLE frame.
// gl.info resets on every render() call, and a post-processing composer makes
// several calls per frame, so by default you would only see the last pass.
// Fix: turn autoReset off and reset once per frame ourselves.
export default function DebugInfo({ tier }) {
  const gl = useThree((s) => s.gl)
  const frame = useRef(0)
  const el = useRef(document.getElementById('debug'))

  useEffect(() => {
    if (el.current) el.current.hidden = false
    gl.info.autoReset = false
    return () => { gl.info.autoReset = true }
  }, [gl])

  // Negative priority: runs before rendering and does not take over the render loop.
  useFrame(() => {
    if (++frame.current % 30 === 0 && el.current) {
      const { render, memory } = gl.info // totals of the previous frame
      el.current.textContent = [
        `tier       ${tier}`,
        `draw calls ${render.calls}`,
        `triangles  ${render.triangles}`,
        `geometries ${memory.geometries}`,
        `textures   ${memory.textures}`,
        `dpr        ${gl.getPixelRatio().toFixed(2)}`,
      ].join('\n')
    }
    gl.info.reset()
  }, -1)
  return null
}
