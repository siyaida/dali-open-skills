// 8 · play — the mark as a live object. Three.js is loaded only when this beat comes near the viewport.
// The three pieces are extruded (with a bevel) from the same SVG paths as everywhere else (SVGLoader →
// ShapePath → ExtrudeGeometry; nothing is redrawn). Drag to spin with inertia; four materials dressed with
// the cloth textures under a studio environment built in code; "pattern" tiles the two arcs into a
// half-drop textile repeat; touching the drop makes it fall and ring.
import { $, $$, env, data, watch, clamp, lerp } from '../lib/env.js';
import { pathData, BOX } from '../lib/mark.js';

export function initPlay() {
  const section = $('#play'), stage = $('.play__stage'), canvas = $('.play__canvas');
  if (!env.webgl || !stage || !canvas) return;
  let api = null, booting = false, shown = false;
  const start = () => {
    if (api || booting) return;
    booting = true;
    boot(stage, canvas).then((a) => { api = a; if (api) api.visible(shown); })
      .catch((e) => { document.documentElement.classList.add('play-off'); console.warn('[play] 3D off, the static mark stays', e); });
  };
  watch(section, (vis) => { shown = vis; if (vis) start(); if (api) api.visible(vis); }, '70%');
  // a keyboard visitor tabbing through the wardrobe gets the playground ready before reaching it
  for (const id of ['wardrobe', 'play']) { const el = document.getElementById(id); if (el) el.addEventListener('focusin', start, { once: true }); }
  // the chips are in the page (and in the tab order) from the start: a choice made while the 3D is still loading is
  // shown at once and applied by boot() when the mark arrives
  const group = (b) => $$(b.dataset.mat ? '.play [data-mat]' : '.play [data-mode]');
  for (const b of $$('.play [data-mat], .play [data-mode]')) {
    b.addEventListener('click', () => {
      if (api) return;
      for (const o of group(b)) { o.classList.toggle('is-on', o === b); o.setAttribute('aria-pressed', o === b ? 'true' : 'false'); }
      start();
    });
  }
}

async function boot(stage, canvas) {
  const THREE = await import('three');
  const { SVGLoader } = await import('three/examples/jsm/loaders/SVGLoader.js');

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(env.dpr(2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.92;
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(28, 1, 0.1, 100);

  // ---- a studio made in code: dark warm room, three soft boxes and a rose strip → PMREM environment
  {
    const room = new THREE.Scene();
    room.background = new THREE.Color(0x1c130e);
    const box = (hex, power, w, h, pos) => {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(hex).multiplyScalar(power), side: THREE.DoubleSide }));
      m.position.set(pos[0], pos[1], pos[2]); m.lookAt(0, 0, 0); room.add(m);
    };
    box(0xfff0dc, 13, 7, 7, [-6, 7, 6]);       // key, warm, high left
    box(0xffd9a0, 7, 2.2, 11, [8, 0.5, 2.5]);  // rose strip, right
    box(0xf4ecdf, 3.5, 9, 3, [0, -6.5, 5]);    // ivory bounce from below
    box(0xffffff, 5, 4, 5, [1, 3, -8]);        // rim from behind
    box(0xc9918a, 2.4, 14, 1.4, [0, 8.5, -2]); // a thread of rose overhead
    box(0xe8d8c0, 1.1, 14, 14, [0, 2, 11]);    // a broad, dim front wall so the metal has something to hold
    box(0x8a5446, 1.4, 6, 9, [-9, -1, -1]);    // ember, low left
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(room, 0.035).texture;
    pmrem.dispose();
  }
  const key = new THREE.DirectionalLight(0xfff0de, 2.6); key.position.set(-4, 5.5, 5); scene.add(key);
  const rim = new THREE.PointLight(0xc9918a, 26, 30, 2); rim.position.set(3.5, -1.5, -4); scene.add(rim);

  // ---- geometry from the exact paths
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000"><path id="upper" d="${pathData('upper')}"/><path id="lower" d="${pathData('lower')}"/><path id="drop" d="${pathData('drop')}"/></svg>`;
  const parsed = new SVGLoader().parse(svg);
  const U = 1 / 300;                                   // path units → world units (the mark is about 3 tall)
  const geo = {};
  parsed.paths.forEach((p, i) => {
    const id = p.userData?.node?.id || ['upper', 'lower', 'drop'][i];
    const shapes = p.toShapes();
    const isDrop = id === 'drop';
    const g = new THREE.ExtrudeGeometry(shapes, {
      depth: isDrop ? 124 : 96, bevelEnabled: true, bevelThickness: isDrop ? 22 : 20, bevelSize: isDrop ? 12 : 15, bevelOffset: isDrop ? -12 : -15,
      bevelSegments: isDrop ? 10 : 7, curveSegments: 4, steps: 1,
    });
    g.translate(-500, -500, -(isDrop ? 124 : 96) / 2);
    g.computeVertexNormals();
    geo[id] = g;
  });

  // ---- cloth textures (the same neutral greys the wardrobe tints)
  const loader = new THREE.TextureLoader();
  const tex = (url, rep = 1 / 230) => {
    const t = loader.load(url); t.wrapS = t.wrapT = THREE.MirroredRepeatWrapping; t.repeat.set(rep, rep); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
  };
  const bump = (url, rep = 1 / 230) => { const t = tex(url, rep); t.colorSpace = THREE.NoColorSpace; return t; };
  // rose thread: fine satin-stitch ridges drawn in code
  const threadTex = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
    g.fillStyle = '#808080'; g.fillRect(0, 0, 256, 256);
    for (let i = -256; i < 512; i += 5) {
      const v = 120 + Math.random() * 110;
      g.strokeStyle = `rgb(${v},${v},${v})`; g.lineWidth = 2.2 + Math.random() * 1.4;
      g.beginPath(); g.moveTo(i, 0); g.lineTo(i + 70, 256); g.stroke();
    }
    const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1 / 120, 1 / 120); return t;
  })();
  const C = data.cloth || {};
  const mats = {
    satin: new THREE.MeshPhysicalMaterial({ color: 0xf2e8d6, roughness: 0.34, metalness: 0, sheen: 1, sheenRoughness: 0.3, sheenColor: new THREE.Color(0xfff3df), map: tex(C.satin), bumpMap: bump(C.satin), bumpScale: 1.4, clearcoat: 0.22, clearcoatRoughness: 0.45, envMapIntensity: 0.95 }),
    linen: new THREE.MeshPhysicalMaterial({ color: 0xe9dfcd, roughness: 0.96, metalness: 0, sheen: 0.5, sheenRoughness: 0.9, sheenColor: new THREE.Color(0xfff7ea), map: tex(C.linen, 1 / 170), bumpMap: bump(C.linen, 1 / 170), bumpScale: 4.5, envMapIntensity: 0.75 }),
    thread: new THREE.MeshPhysicalMaterial({ color: 0xc9918a, roughness: 0.36, metalness: 1, bumpMap: threadTex, bumpScale: 1.6, envMapIntensity: 1.35 }),
    velvet: new THREE.MeshPhysicalMaterial({ color: 0x4f1912, roughness: 1, metalness: 0, sheen: 1, sheenRoughness: 0.55, sheenColor: new THREE.Color(0xd9785a), map: tex(C.velvet, 1 / 200), bumpMap: bump(C.velvet, 1 / 200), bumpScale: 2.2, envMapIntensity: 0.4 }),
  };
  const dropMat = new THREE.MeshPhysicalMaterial({ color: 0xd59a92, roughness: 0.2, metalness: 1, envMapIntensity: 1.9, emissive: new THREE.Color(0x4a2420), emissiveIntensity: 0.55 });
  let matId = 'satin';

  // ---- the mark
  const markG = new THREE.Group(); scene.add(markG);
  const flip = new THREE.Group(); flip.scale.set(U, -U, U); markG.add(flip);
  const upper = new THREE.Mesh(geo.upper, mats[matId]); const lower = new THREE.Mesh(geo.lower, mats[matId]);
  flip.add(upper, lower);
  // the drop lives outside the spinning group while it falls
  const dropPivot = new THREE.Group(); scene.add(dropPivot);
  const dropFlip = new THREE.Group(); dropFlip.scale.set(U, -U, U); dropPivot.add(dropFlip);
  const dropGeo = geo.drop.clone(); dropGeo.translate(-(BOX.drop.cx - 500), -(BOX.drop.cy - 500), 0);   // centred on itself
  const drop = new THREE.Mesh(dropGeo, dropMat); dropFlip.add(drop);
  const dropHome = new THREE.Vector3((BOX.drop.cx - 500) * U, -(BOX.drop.cy - 500) * U, 0);

  // ---- the rings the drop leaves where it lands
  const FLOOR = -2.05;
  const ringMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT: { value: 9 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec2 vUv; uniform float uT;
      void main(){ float d = length(vUv-.5)*2.; float a = 0.;
        for(int i=0;i<3;i++){ float t = uT - float(i)*0.22; if(t>0.){ float r = 1.0-exp(-t*1.25); float w = 0.012+0.03*r; a += smoothstep(w,0.,abs(d-r*0.96))*exp(-t*1.25)*(1.-float(i)*.25); } }
        a += exp(-d*d*38.)*exp(-uT*4.5)*1.4;
        a *= smoothstep(1.,.82,d);
        gl_FragColor = vec4(vec3(.92,.74,.36)*a, a); }`,
  });
  const ring = new THREE.Mesh(new THREE.PlaneGeometry(7.5, 7.5), ringMat); ring.rotation.x = -Math.PI / 2; ring.position.y = FLOOR; scene.add(ring);
  // a soft contact shadow under the mark
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(5.2, 5.2), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { uA: { value: 0.55 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'varying vec2 vUv; uniform float uA; void main(){ float d = length((vUv-.5)*vec2(2.,2.6)); gl_FragColor = vec4(0.,0.,0., smoothstep(1.,0.,d)*uA); }',
  }));
  shadow.rotation.x = -Math.PI / 2; shadow.position.y = FLOOR - 0.01; scene.add(shadow);

  // ---- pattern mode: the two arcs tiled into a half-drop repeat
  const COLS = 9, ROWS = 5, CELL_X = 2.55, CELL_Y = 3.35, PS = 0.62;
  const patG = new THREE.Group(); patG.visible = false; scene.add(patG);
  const patFlip = new THREE.Group(); patFlip.scale.set(1, -1, 1); patG.add(patFlip);   // the mirror lives on a parent: instance matrices cannot flip winding
  const count = COLS * ROWS;
  const inst = {
    upper: new THREE.InstancedMesh(geo.upper, mats[matId], count),
    lower: new THREE.InstancedMesh(geo.lower, mats[matId], count),
    drop: new THREE.InstancedMesh(geo.drop, dropMat, count),
  };
  Object.values(inst).forEach((m) => { m.frustumCulled = false; patFlip.add(m); });
  const cells = [];
  for (let c = 0; c < COLS; c++) for (let r = 0; r < ROWS; r++) {
    const cx = c - (COLS - 1) / 2, cy = r - (ROWS - 1) / 2 + (c % 2 ? 0.5 : 0);
    cells.push({ cx, cy, delay: Math.min(1, Math.hypot(cx * 0.8, cy) / 4.2) * 0.62 });
  }
  const dummy = new THREE.Object3D();
  const pat = { t: 0, drift: 0 };
  function layoutPattern() {
    const periodX = 2 * CELL_X * PS, periodY = CELL_Y * PS;
    const ox = (pat.drift * 0.16) % periodX, oy = (pat.drift * 0.1) % periodY;
    cells.forEach((cell, i) => {
      const s = clamp((pat.t - cell.delay) / 0.38); const e = 1 - Math.pow(1 - s, 4);
      dummy.position.set(cell.cx * CELL_X * PS + ox, cell.cy * CELL_Y * PS + oy, 0);
      dummy.rotation.set(0, (1 - e) * 1.4, 0);
      dummy.scale.set(Math.max(1e-5, U * PS * e), Math.max(1e-5, U * PS * e), Math.max(1e-5, U * PS * 0.5 * e));
      dummy.updateMatrix();
      inst.upper.setMatrixAt(i, dummy.matrix); inst.lower.setMatrixAt(i, dummy.matrix); inst.drop.setMatrixAt(i, dummy.matrix);
    });
    Object.values(inst).forEach((m) => { m.instanceMatrix.needsUpdate = true; });
  }

  // ---- state
  const S = { ry: -0.9, rx: 0.06, vy: 0, vx: 0, dragging: false, mode: 'mark', markScale: 1, dropState: 'home', dropY: 0, dropV: 0, dropT: 0, ringT: 9, kick: 0, intro: 0 };
  let W = 1, H = 1, visible = false, raf = 0, last = performance.now(), needs = true;

  function resize() {
    W = stage.clientWidth; H = stage.clientHeight;
    renderer.setPixelRatio(env.dpr(2));
    renderer.setSize(W, H, false);
    camera.aspect = W / H;
    // frame the mark (≈ 2.4 × 3.1 world units) with room for the controls, whatever the stage's shape
    const fitH = 3.1 / 0.66, fitW = 2.4 / 0.66 / camera.aspect;
    const dist = Math.max(fitH, fitW) / (2 * Math.tan((camera.fov * Math.PI) / 360));
    camera.position.set(0, 0.55, dist); camera.lookAt(0, -0.12, 0);
    camera.updateProjectionMatrix(); needs = true;
  }
  new ResizeObserver(resize).observe(stage); resize();

  // ---- interaction
  const tmp = new THREE.Vector3();
  let px = 0, py = 0, moved = 0, downOnDrop = false;
  // is the pointer on the drop? (its centre projected to the screen; a raycast is unreliable on a mirrored mesh)
  const hitDrop = (e) => {
    if (S.mode !== 'mark' || S.dropState !== 'home') return false;
    const r = canvas.getBoundingClientRect();
    dropPivot.getWorldPosition(tmp).project(camera);
    const sx = (tmp.x * 0.5 + 0.5) * r.width, sy = (-tmp.y * 0.5 + 0.5) * r.height;
    const perUnit = r.height / (2 * Math.tan((camera.fov * Math.PI) / 360) * camera.position.z);
    return Math.hypot(e.clientX - r.left - sx, e.clientY - r.top - sy) < Math.max(26, BOX.drop.h * U * 0.7 * perUnit);
  };
  canvas.addEventListener('pointerdown', (e) => {
    px = e.clientX; py = e.clientY; moved = 0; downOnDrop = hitDrop(e);
    S.dragging = true; canvas.classList.add('is-dragging');
    try { canvas.setPointerCapture(e.pointerId); } catch { /* fine */ }
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!S.dragging) { canvas.style.cursor = hitDrop(e) ? 'pointer' : ''; return; }
    const dx = e.clientX - px, dy = e.clientY - py; px = e.clientX; py = e.clientY; moved += Math.abs(dx) + Math.abs(dy);
    S.vy = dx * 0.0105 * 60; S.ry += dx * 0.0105;
    S.rx = clamp(S.rx + dy * 0.004, -0.55, 0.55);
    needs = true;
  });
  const up = () => { if (!S.dragging) return; S.dragging = false; canvas.classList.remove('is-dragging'); if (downOnDrop && moved < 8) letFall(); };
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', () => { S.dragging = false; canvas.classList.remove('is-dragging'); });
  canvas.tabIndex = 0;
  canvas.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') { S.vy -= 6; e.preventDefault(); } else if (e.key === 'ArrowRight') { S.vy += 6; e.preventDefault(); }
    else if (e.key === ' ' || e.key === 'Enter') { letFall(); e.preventDefault(); }
  });

  function letFall() {
    if (S.dropState !== 'home' || S.mode !== 'mark') return;
    // release from where the drop is right now (the mark may be mid-turn)
    dropPivot.rotation.set(S.rx, S.ry, 0);
    S.dropState = 'fall'; S.dropV = 0; S.dropT = 0;
  }

  function setMaterial(id) {
    if (!mats[id] || id === matId) return;
    matId = id; S.kick = 1;                               // a turn of the wrist as it changes clothes
    S.vy += (S.vy >= 0 ? 1 : -1) * 9;
    setTimeout(() => { upper.material = lower.material = mats[id]; inst.upper.material = inst.lower.material = mats[id]; needs = true; }, 150);
  }
  function setMode(mode) {
    if (mode === S.mode) return;
    S.mode = mode;
    if (mode === 'pattern') { patG.visible = true; if (S.dropState !== 'home') { S.dropState = 'home'; } }
  }

  for (const b of $$('.play [data-mat]')) b.addEventListener('click', () => { setMaterial(b.dataset.mat); press('[data-mat]', b); });
  for (const b of $$('.play [data-mode]')) b.addEventListener('click', () => { setMode(b.dataset.mode); press('[data-mode]', b); });
  const dropBtn = $('.play [data-drop]'); if (dropBtn) dropBtn.addEventListener('click', () => { if (S.mode !== 'mark') { setMode('mark'); press('[data-mode]', $('.play [data-mode="mark"]')); } letFall(); });
  function press(sel, on) { for (const b of $$(`.play ${sel}`)) { b.classList.toggle('is-on', b === on); b.setAttribute('aria-pressed', b === on ? 'true' : 'false'); } }

  // ---- frame
  function frame(now) {
    raf = requestAnimationFrame(frame);
    const dt = Math.max(0, Math.min(env.qa ? 0.4 : 0.05, (now - last) / 1000)); last = now;
    const t = now / 1000;
    // spin: inertia, then a soft spring that always brings the mark back to face the visitor (a mirrored mark is not
    // the mark), where it sways slowly to show its depth (no sway with reduced motion)
    if (!S.dragging) {
      const TAU = Math.PI * 2, front = Math.round(S.ry / TAU) * TAU;
      const sway = env.motion && S.mode === 'mark' ? Math.sin(t * 0.5) * 0.44 : 0;
      S.vy += (-(S.ry - (front + sway)) * 2.4 - S.vy * 2.0) * dt;
      S.ry += S.vy * dt;
      S.rx = lerp(S.rx, 0.06, 1 - Math.exp(-dt * 1.2));
    }
    S.intro = Math.min(1, S.intro + dt * 0.9);
    const ie = 1 - Math.pow(1 - S.intro, 4);
    const toPattern = S.mode === 'pattern';
    pat.t = clamp(pat.t + (toPattern ? dt / 1.5 : -dt / 0.9));
    S.markScale = lerp(S.markScale, toPattern ? 0 : 1, 1 - Math.exp(-dt * (toPattern ? 7 : 4)));
    S.kick = Math.max(0, S.kick - dt * 2.2);

    const bob = env.motion ? Math.sin(t * 0.9) * 0.035 : 0;
    markG.rotation.set(S.rx, S.ry, 0);
    markG.position.y = bob;
    markG.scale.setScalar(Math.max(0.0001, S.markScale * (0.6 + 0.4 * ie) * (1 + Math.sin(S.kick * Math.PI) * 0.05)));
    markG.visible = S.markScale > 0.004;

    // the drop
    if (S.dropState === 'home') {
      dropPivot.position.copy(dropHome).applyEuler(markG.rotation).multiplyScalar(markG.scale.x); dropPivot.position.y += bob;
      dropPivot.rotation.copy(markG.rotation);
      if (S.dropT < 1) S.dropT = Math.min(1, S.dropT + dt * 1.6);
      dropPivot.scale.setScalar(Math.max(1e-4, markG.scale.x * (1 - Math.pow(1 - S.dropT, 3))));
      dropPivot.visible = markG.visible;
    } else if (S.dropState === 'fall') {
      S.dropV -= 9.5 * dt; dropPivot.position.y += S.dropV * dt;
      dropPivot.scale.set(1 - Math.min(0.18, -S.dropV * 0.03), 1 + Math.min(0.5, -S.dropV * 0.07), 1 - Math.min(0.18, -S.dropV * 0.03));
      if (dropPivot.position.y <= FLOOR + 0.12) {
        S.dropState = 'ring'; S.ringT = 0; ring.position.x = dropPivot.position.x; ring.position.z = dropPivot.position.z; dropPivot.visible = false;
      }
    } else if (S.dropState === 'ring') {
      if (S.ringT > 1.25) { S.dropState = 'home'; S.dropT = 0; dropPivot.scale.setScalar(0.0001); dropPivot.visible = true; }
    }
    S.ringT += dt; ringMat.uniforms.uT.value = S.ringT;
    shadow.material.uniforms.uA.value = 0.5 * S.markScale * ie;

    // the pattern
    if (pat.t > 0.001) {
      pat.drift += dt * (env.motion ? 1 : 0);
      patG.visible = true;
      patG.rotation.set(-0.42 + S.rx * 0.6, clamp(Math.sin(S.ry) * 0.45, -0.5, 0.5), -0.1);
      patG.position.set(0, 0.1, -1.6);
      layoutPattern();
    } else patG.visible = false;

    renderer.render(scene, camera);
  }

  // a material or a mode chosen on the chips while the 3D was still loading
  {
    const m = $('.play [data-mat].is-on'), md = $('.play [data-mode].is-on');
    if (m && mats[m.dataset.mat] && m.dataset.mat !== matId) { matId = m.dataset.mat; upper.material = lower.material = inst.upper.material = inst.lower.material = mats[matId]; }
    if (md && md.dataset.mode !== S.mode) setMode(md.dataset.mode);
  }
  if (window.__site) window.__site.play = { S, pat, scene, renderer };
  // ---- hand-over
  renderer.compile(scene, camera);
  document.documentElement.classList.add('play-gl');
  return {
    visible(v) {
      if (v === visible) return; visible = v;
      cancelAnimationFrame(raf);
      if (v) { last = performance.now(); raf = requestAnimationFrame(frame); }
    },
  };
}
