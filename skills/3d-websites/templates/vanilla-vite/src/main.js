// Bootstrap: decide whether to load 3D at all, then lazy-load it.
// The page is complete without this file; 3D is progressive enhancement.

const root = document.documentElement
const canvas = document.getElementById('hero-canvas')
const hero = canvas.closest('.hero')
const debugEl = document.getElementById('debug')
const params = new URLSearchParams(location.search)

const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)')
const isSmallScreen = matchMedia('(max-width: 720px)').matches
const saveData = navigator.connection?.saveData === true

function hasWebGL2() {
  try {
    const probe = document.createElement('canvas')
    const gl = probe.getContext('webgl2')
    gl?.getExtension('WEBGL_lose_context')?.loseContext() // give the probe context back
    return Boolean(gl)
  } catch {
    return false
  }
}

function giveUp(reason) {
  root.classList.add('no-3d')
  if (reason) console.info(`[hero] 3D skipped: ${reason}`)
}

async function boot() {
  if (saveData) return giveUp('Save-Data is on')
  // WebGPURenderer falls back to WebGL2 by itself; we only bail when neither exists.
  if (!('gpu' in navigator) && !hasWebGL2()) return giveUp('no WebGPU and no WebGL2')

  let scene
  try {
    const { createHeroScene } = await import('./hero-scene.js')
    scene = await createHeroScene(canvas, {
      maxDpr: isSmallScreen ? 1.5 : 2, // DPR cap: 3x phones would otherwise render 9x the pixels
      forceWebGL: params.has('webgl'), // ?webgl to test the WebGL2 fallback path
      onLost: () => {
        scene?.dispose()
        root.classList.remove('is-3d-ready')
        giveUp('GPU device or context lost')
      },
    })
  } catch (err) {
    console.error(err)
    return giveUp('renderer failed to start')
  }
  root.classList.add('is-3d-ready')

  // Scroll progress: 0 at the top of the page, 1 after scrolling two hero heights.
  const updateProgress = () => {
    const range = hero.offsetHeight * 2
    scene.setProgress(Math.min(1, Math.max(0, scrollY / range)))
    if (reducedMotion.matches) scene.renderOnce({ still: true })
  }
  addEventListener('scroll', updateProgress, { passive: true })
  updateProgress()

  // Pointer parallax, only for fine pointers and only with motion allowed.
  if (matchMedia('(pointer: fine)').matches) {
    addEventListener('pointermove', (e) => {
      if (reducedMotion.matches) return
      scene.setPointer((e.clientX / innerWidth) * 2 - 1, (e.clientY / innerHeight) * 2 - 1)
    }, { passive: true })
  }

  // Run the loop only when it can be seen and motion is allowed.
  let heroVisible = true
  const sync = () => {
    const shouldRun = heroVisible && !document.hidden && !reducedMotion.matches
    if (shouldRun) scene.start()
    else {
      scene.stop()
      // Reduced motion: draw one posed still frame instead of animating.
      if (reducedMotion.matches) scene.renderOnce({ still: true })
    }
  }
  new IntersectionObserver(([entry]) => {
    heroVisible = entry.isIntersecting
    sync()
  }).observe(hero)
  document.addEventListener('visibilitychange', sync)
  reducedMotion.addEventListener('change', sync)

  new ResizeObserver(() => {
    scene.resize()
    if (reducedMotion.matches) scene.renderOnce({ still: true })
  }).observe(canvas)

  if (params.has('debug')) {
    debugEl.hidden = false
    setInterval(() => { debugEl.textContent = scene.stats() }, 500)
  }

  // Single-page apps: call scene.dispose() when the route unmounts.
  addEventListener('pagehide', () => scene.stop())
}

// Let the text paint first; start 3D when the browser is idle.
const whenIdle = window.requestIdleCallback ?? ((cb) => setTimeout(cb, 200))
whenIdle(() => boot())
