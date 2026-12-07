// Bootstrap: page-level scroll first, then (maybe) the 3D island.
// Nothing here blocks first paint; the copy in index.html is already readable.
import './style.css'

const root = document.documentElement
const mountEl = document.getElementById('scene-root')
const saveData = navigator.connection?.saveData === true
const isSmallScreen = matchMedia('(max-width: 720px)').matches

function hasWebGL2() {
  try {
    const gl = document.createElement('canvas').getContext('webgl2')
    gl?.getExtension('WEBGL_lose_context')?.loseContext()
    return Boolean(gl)
  } catch {
    return false
  }
}

function giveUp(reason) {
  root.classList.add('no-3d')
  console.info(`[hero] 3D skipped: ${reason}`)
}

async function boot() {
  // Smooth scroll + scroll progress work with or without 3D.
  const { initScroll } = await import('./scroll.js')
  initScroll()

  if (saveData) return giveUp('Save-Data is on')
  // This starter uses WebGLRenderer: drei materials and @react-three/postprocessing are GLSL.
  if (!hasWebGL2()) return giveUp('no WebGL2')

  try {
    const { mount } = await import('./mount.jsx')
    const unmount = mount(mountEl, {
      maxDpr: isSmallScreen ? 1.5 : 2,
      debug: new URLSearchParams(location.search).has('debug'),
      onReady: () => root.classList.add('is-3d-ready'),
      onLost: () => {
        unmount()
        root.classList.remove('is-3d-ready')
        giveUp('WebGL context lost')
      },
    })
  } catch (err) {
    console.error(err)
    giveUp('3D failed to start')
  }
}

const whenIdle = window.requestIdleCallback ?? ((cb) => setTimeout(cb, 200))
whenIdle(() => boot())
