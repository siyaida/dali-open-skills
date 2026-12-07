// Lumora hero scene: WebGPURenderer (WebGL2 fallback built in) + a TSL node material.
// Measured budget (r187, ?debug overlay): 3 draw calls (prism, dust, output pass),
// about 2k triangles, no image textures.
import * as THREE from 'three/webgpu'
import {
  color, mix, sin, time, float, uniform, dot,
  normalView, positionViewDirection, positionLocal,
} from 'three/tsl'

const BRAND = { ink: '#11141B', signal: '#5B8CFF', ember: '#F2B84B' }

export async function createHeroScene(canvas, { maxDpr = 2, forceWebGL = false, onLost } = {}) {
  const renderer = new THREE.WebGPURenderer({ canvas, antialias: true, alpha: true, forceWebGL })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, maxDpr))
  renderer.setSize(canvas.clientWidth, canvas.clientHeight, false)
  renderer.toneMapping = THREE.NeutralToneMapping
  // Fires for a lost WebGPU device and for a lost WebGL2 context on the fallback backend.
  renderer.onDeviceLost = (info) => {
    console.warn('[hero] device lost', info?.message ?? '')
    onLost?.(info)
  }
  // We render outside setAnimationLoop (renderOnce), so wait for the backend explicitly.
  await renderer.init()
  const backend = renderer.backend.isWebGPUBackend ? 'WebGPU' : 'WebGL2 (fallback)'

  const scene = new THREE.Scene()
  const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 50)
  camera.position.set(0, 0, 7)

  scene.add(new THREE.HemisphereLight(0xdfe6ff, 0x11141b, 1.4))
  const key = new THREE.DirectionalLight(0xffffff, 2.5)
  key.position.set(3, 4, 5)
  scene.add(key)
  const rim = new THREE.DirectionalLight(BRAND.ember, 2)
  rim.position.set(-4, -1, -3)
  scene.add(rim)

  // --- The prism: one mesh, one TSL material --------------------------------
  // TSL compiles to WGSL on WebGPU and to GLSL on the WebGL2 fallback.
  // A GLSL ShaderMaterial would NOT run on WebGPURenderer.
  const uProgress = uniform(0) // scroll progress 0..1, set from JS
  const facing = dot(normalView, positionViewDirection).abs()
  const fresnel = float(1).sub(facing).pow(2)
  const band = sin(positionLocal.y.mul(5).add(time.mul(0.9))).mul(0.5).add(0.5)

  const prismMaterial = new THREE.MeshStandardNodeMaterial({ roughness: 0.3, metalness: 0.2, flatShading: true })
  prismMaterial.colorNode = mix(color(BRAND.signal), color(BRAND.ember), band.mul(uProgress.mul(0.7).add(0.3)))
  prismMaterial.emissiveNode = color(BRAND.signal).mul(fresnel).mul(1.6)

  const prismGeometry = new THREE.IcosahedronGeometry(1.25, 1)
  const prism = new THREE.Mesh(prismGeometry, prismMaterial)

  // --- Light dust: 240 instances, still one draw call -----------------------
  // (WebGPU has no point size, so sized particles are instanced meshes, not gl.POINTS.)
  const dustGeometry = new THREE.OctahedronGeometry(0.018, 0)
  const dustMaterial = new THREE.MeshBasicNodeMaterial({ color: BRAND.signal, transparent: true, opacity: 0.7 })
  const dust = new THREE.InstancedMesh(dustGeometry, dustMaterial, 240)
  const m = new THREE.Matrix4()
  const p = new THREE.Vector3()
  for (let i = 0; i < dust.count; i++) {
    p.randomDirection().multiplyScalar(1.8 + Math.random() * 1.6)
    m.makeTranslation(p.x, p.y, p.z)
    dust.setMatrixAt(i, m)
  }
  dust.instanceMatrix.needsUpdate = true

  const group = new THREE.Group()
  group.add(prism, dust)
  scene.add(group)

  // --- State --------------------------------------------------------------
  const timer = new THREE.Timer() // THREE.Clock is deprecated since r183
  let progress = 0
  const pointer = new THREE.Vector2()
  const smoothPointer = new THREE.Vector2()
  let running = false

  function layout() {
    const portrait = camera.aspect < 0.9
    // Portrait: smaller, lower, bleeding off the bottom so the copy above stays clear.
    group.position.set(portrait ? 0.2 : 1.7, portrait ? -1.5 : 0, 0)
    group.scale.setScalar(portrait ? 0.62 : 1)
  }

  function resize() {
    const w = canvas.clientWidth
    const h = canvas.clientHeight
    if (!w || !h) return
    renderer.setSize(w, h, false)
    camera.aspect = w / h
    camera.updateProjectionMatrix()
    layout()
  }

  function update(delta) {
    smoothPointer.lerp(pointer, 1 - Math.exp(-delta * 4)) // frame-rate independent damping
    prism.rotation.y += delta * 0.25
    prism.rotation.x = progress * Math.PI * 0.6 + smoothPointer.y * 0.15
    group.rotation.y = smoothPointer.x * 0.2
    dust.rotation.y -= delta * 0.03
    camera.position.z = 7 - progress * 1.5
  }

  function applyStill() {
    // Reduced motion: no autonomous spin, but scroll position still poses the scene.
    prism.rotation.set(progress * Math.PI * 0.6, 0.6, 0)
    camera.position.z = 7 - progress * 1.5
  }

  function loop(timestamp) {
    timer.update(timestamp)
    update(Math.min(timer.getDelta(), 0.1)) // clamp: tab switches give huge deltas
    renderer.render(scene, camera)
  }

  resize()

  return {
    backend,
    setProgress(v) {
      progress = v
      uProgress.value = v
    },
    setPointer(x, y) { pointer.set(x, y) },
    start() {
      if (running) return
      running = true
      timer.reset()
      renderer.setAnimationLoop(loop)
    },
    stop() {
      running = false
      renderer.setAnimationLoop(null)
    },
    renderOnce({ still = false } = {}) {
      if (running) return
      if (still) applyStill()
      renderer.render(scene, camera)
    },
    resize,
    stats() {
      const { render, memory } = renderer.info
      return [
        `backend    ${backend}`,
        `draw calls ${render.drawCalls}`,
        `triangles  ${render.triangles}`,
        `geometries ${memory.geometries}`,
        `textures   ${memory.textures}`,
        `dpr        ${renderer.getPixelRatio().toFixed(2)}`,
      ].join('\n')
    },
    dispose() {
      this.stop()
      prismGeometry.dispose()
      prismMaterial.dispose()
      dustGeometry.dispose()
      dustMaterial.dispose()
      dust.dispose()
      timer.dispose()
      renderer.dispose()
    },
  }
}
