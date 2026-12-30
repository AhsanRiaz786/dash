import {
  AmbientLight, BufferGeometry, CapsuleGeometry, CatmullRomCurve3, Color, DirectionalLight, ExtrudeGeometry, Group, IcosahedronGeometry, InstancedMesh,
  Matrix4, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, NeutralToneMapping, PMREMGenerator, PerspectiveCamera, PointLight, Quaternion, Scene, Shape, SphereGeometry, TorusGeometry, TubeGeometry, Vector3, WebGLRenderer,
} from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { calm } from '@/lib/calm'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'

/** What the page tells the scene. `drawn` is how far everything has been pulled into the puff, 0 to 1. */
type Spot = { x: number; y: number; size: number }
export type Told = {
  drawn: number; talking: boolean; middle: () => Spot
  /** Words that nothing may cover, as a box. */
  keep?: () => { x: number; y: number; w: number; h: number }
  /** Goes up by one each time there is something to be happy about: everything jumps. */
  cheers?: number
}
export type What = 'voices' | 'ticks'

const PAINT: Record<string, string[]> = {
  usual: ['#ff6414', '#fff0e4', '#2c221d', '#ff6414', '#ffb27c', '#fff0e4', '#3a2d27'],
  festive: ['#c22a49', '#edb84f', '#f6efdf', '#2f7a5c', '#c22a49', '#f6efdf', '#edb84f'],
}
const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v)), ease = (v: number) => { const t = clamp(v); return t * t * (3 - 2 * t) }

/** Speech bubbles as solid things: a square one, a round one and a wide one. Each about 2 across. */
export function bubble(w: number, h: number, r: number) {
  const s = new Shape(), x = w / 2, y = h / 2
  s.moveTo(-x + r, y); s.lineTo(x - r, y); s.quadraticCurveTo(x, y, x, y - r); s.lineTo(x, -y + r); s.quadraticCurveTo(x, -y, x - r, -y)
  s.lineTo(-x * 0.1, -y); s.quadraticCurveTo(-x * 0.35, -y - 0.4, -x * 0.72, -y - 0.42); s.quadraticCurveTo(-x * 0.48, -y - 0.2, -x * 0.5, -y)
  s.lineTo(-x + r, -y); s.quadraticCurveTo(-x, -y, -x, -y + r); s.lineTo(-x, y - r); s.quadraticCurveTo(-x, y, -x + r, y)
  const g = new ExtrudeGeometry(s, { depth: 0.34, bevelEnabled: true, bevelThickness: 0.17, bevelSize: 0.15, bevelSegments: 7, curveSegments: 18 })
  g.translate(0, 0.1, -0.17)
  return g
}
/** What is said, on the front and the back: three dots, two lines or a voice. */
function said(kind: number, z = 0.35) {
  const parts: BufferGeometry[] = []
  for (const side of [1, -1]) {
    if (kind === 0) for (const x of [-0.42, 0, 0.42]) { const g = new SphereGeometry(0.135, 20, 14); g.scale(1, 1, 0.55); g.translate(x, 0.1, z * side); parts.push(g) }
    if (kind === 1) for (const [y, long] of [[0.28, 0.86], [-0.08, 0.5]]) { const g = new CapsuleGeometry(0.075, long, 6, 14); g.rotateZ(Math.PI / 2); g.scale(1, 1, 0.6); g.translate(-(0.86 - long) / 2, y, z * side); parts.push(g) }
    if (kind === 2) [0.22, 0.52, 0.8, 0.4, 0.62, 0.24].forEach((tall, i) => { const g = new CapsuleGeometry(0.06, tall * 0.62, 6, 12); g.scale(1, 1, 0.6); g.translate((i - 2.5) * 0.23, 0.1, z * side); parts.push(g) })
  }
  return mergeGeometries(parts)
}

/** A tick on a seal with a wavy edge, and a tick in a box. */
function seal(waves: number, deep: number) {
  const s = new Shape(), n = waves * 14
  for (let i = 0; i <= n; i++) { const a = (i / n) * Math.PI * 2, r = 0.86 + Math.cos(a * waves) * deep; if (i) s.lineTo(Math.cos(a) * r, Math.sin(a) * r); else s.moveTo(r, 0) }
  const g = new ExtrudeGeometry(s, { depth: 0.26, bevelEnabled: true, bevelThickness: 0.14, bevelSize: 0.12, bevelSegments: 6 }); g.translate(0, 0, -0.13)
  return g
}
function crate() {
  const s = new Shape(), x = 0.7, r = 0.3
  s.moveTo(-x + r, x); s.lineTo(x - r, x); s.quadraticCurveTo(x, x, x, x - r); s.lineTo(x, -x + r); s.quadraticCurveTo(x, -x, x - r, -x); s.lineTo(-x + r, -x); s.quadraticCurveTo(-x, -x, -x, -x + r); s.lineTo(-x, x - r); s.quadraticCurveTo(-x, x, -x + r, x)
  const g = new ExtrudeGeometry(s, { depth: 0.42, bevelEnabled: true, bevelThickness: 0.17, bevelSize: 0.15, bevelSegments: 7, curveSegments: 16 }); g.translate(0, 0, -0.21)
  return g
}
function check(z: number) {
  const parts: BufferGeometry[] = [], ends = [[-0.4, 0], [-0.12, -0.28], [0.42, 0.32]]
  for (const side of [1, -1]) {
    const at = ends.map(([x, y]) => new Vector3(x, y, z * side))
    for (let i = 0; i < 2; i++) parts.push(new TubeGeometry(new CatmullRomCurve3([at[i], at[i + 1]]), 1, 0.1, 14))
    for (const p of at) { const g = new SphereGeometry(0.1, 14, 14); g.translate(p.x, p.y, p.z); parts.push(g) }
  }
  return mergeGeometries(parts.map(g => { const flat = g.index ? g.toNonIndexed() : g; return flat }))
}

/** The puff as a soft solid ball: orange down behind, a cream face in front, and three locks that trail to the left. */
export function makePuff() {
  const all = new Group(), body = new Group(), face = new Group(), hot = new Color('#ff6414'), peach = new Color('#ffb27c'), cream = new Color('#fff5ec')
  const clay = new MeshPhysicalMaterial({ roughness: 0.62, sheen: 0.7, sheenRoughness: 0.5, sheenColor: new Color('#ffd8c2') }), N = 128, lumps: [Vector3, number, Color][] = []
  for (let i = 0; i < N; i++) {
    const z = 1 - (2 * i + 1) / N, r = Math.sqrt(1 - z * z), a = i * 2.39996, angle = Math.acos(z)
    if (angle < 0.66) continue
    const p = new Vector3(Math.cos(a) * r, Math.sin(a) * r, z * 0.86)
    lumps.push([p.multiplyScalar(angle < 0.96 ? 0.8 : 0.87), angle < 0.96 ? 0.25 : 0.28 + (i % 3) * 0.025, angle < 0.96 ? peach : hot])
  }
  const lock = (from: number[], bend: number[], to: number[]) => { for (let k = 0; k <= 13; k++) { const u = k / 13, q = (n: number) => (1 - u) ** 2 * from[n] + 2 * u * (1 - u) * bend[n] + u * u * to[n]; lumps.push([new Vector3(q(0), q(1), q(2)), from[3] + (to[3] - from[3]) * u ** 0.75, hot]) } }
  lock([-0.55, 0.05, -0.25, 0.5], [-1.2, 0.36, -0.3], [-1.86, 0.12, -0.3, 0.07]); lock([-0.4, 0.55, -0.25, 0.38], [-0.95, 0.96, -0.3], [-1.38, 0.7, -0.3, 0.06]); lock([-0.4, -0.5, -0.25, 0.38], [-0.9, -0.34, -0.3], [-1.26, -0.56, -0.3, 0.06])
  const down = new InstancedMesh(new IcosahedronGeometry(1, 5), clay, lumps.length), m = new Matrix4()
  lumps.forEach(([p, s, c], i) => { down.setMatrixAt(i, m.makeScale(s, s, s).setPosition(p)); down.setColorAt(i, c) })
  const front = new Mesh(new SphereGeometry(0.86, 48, 32), new MeshPhysicalMaterial({ color: cream, roughness: 0.6 })); front.scale.setScalar(1.03); front.position.z = 0.12
  const dark = new MeshPhysicalMaterial({ color: '#2b130a', roughness: 0.16, clearcoat: 1 }), white = new MeshStandardMaterial({ color: '#ffffff', emissive: '#ffffff', emissiveIntensity: 0.6 }), rosy = new MeshStandardMaterial({ color: '#ffb393', roughness: 0.8 })
  const eyes = [-1, 1].map(side => {
    const eye = new Group(), ball = new Mesh(new SphereGeometry(0.128, 28, 20), dark), shine = new Mesh(new SphereGeometry(0.036, 12, 10), white), cheek = new Mesh(new SphereGeometry(0.1, 20, 14), rosy)
    ball.scale.set(1, 1.34, 0.6); shine.position.set(0.042, 0.07, 0.075); eye.add(ball, shine); eye.position.set(side * 0.29, 0.06, 0.95); eye.rotation.y = side * 0.3
    cheek.scale.set(1.15, 0.7, 0.3); cheek.position.set(side * 0.48, -0.17, 0.83); cheek.rotation.y = side * 0.55; face.add(eye, cheek)
    return eye
  })
  const smile = new Mesh(new TorusGeometry(0.115, 0.026, 12, 30, Math.PI), dark); smile.rotation.z = Math.PI; smile.position.set(0, -0.12, 0.985)
  const mouth = new Mesh(new SphereGeometry(0.17, 28, 20), new MeshStandardMaterial({ color: '#2b130a', roughness: 0.5 })), tongue = new Mesh(new SphereGeometry(0.09, 20, 14), new MeshStandardMaterial({ color: '#ff6a2b', roughness: 0.5 }))
  mouth.position.set(0, -0.2, 0.94); tongue.position.set(0, -0.27, 1.01); face.add(smile, mouth, tongue)
  body.add(down, front, face); all.add(body)
  return { all, body, eyes, smile, mouth, tongue, clay, skin: [front, face] }
}

export async function crowd(canvas: HTMLCanvasElement, told: Told, options: { what: What; many: number; still: boolean; theme: () => string }) {
  const gl = new WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' }), scene = new Scene(), camera = new PerspectiveCamera(28, 1, 0.1, 60)
  gl.debug.checkShaderErrors = false; gl.toneMapping = NeutralToneMapping; gl.toneMappingExposure = 0.98
  const maker = new PMREMGenerator(gl), room = new RoomEnvironment()
  scene.environment = maker.fromScene(room, 0.03).texture; scene.environmentIntensity = 0.42; maker.dispose(); room.dispose()
  const key = new DirectionalLight('#fff4ea', 2.1), warm = new PointLight('#ffa566', 44, 24), cold = new PointLight('#8fb8ff', 46, 24)
  key.position.set(4, 7, 9); warm.position.set(-6, -4, 4); cold.position.set(7, 4, -3); scene.add(key, warm, cold, new AmbientLight('#ffffff', 0.25)); camera.position.z = 16

  const puff = makePuff(); scene.add(puff.all)
  const gloss = new MeshPhysicalMaterial({ roughness: 0.24, clearcoat: 1, clearcoatRoughness: 0.08 }), marks = new MeshPhysicalMaterial({ roughness: 0.34, clearcoat: 0.6 })
  const ticks = options.what === 'ticks', each = Math.ceil(options.many / 3), n = each * 3
  const forms = ticks ? [seal(9, 0.07), crate(), seal(12, 0.05)] : [bubble(1.62, 1.28, 0.34), bubble(1.5, 1.4, 0.7), bubble(1.9, 1.12, 0.5)], words = ticks ? [check(0.28), check(0.39), check(0.28)] : [said(1), said(0), said(2)]
  const shells = forms.map(form => new InstancedMesh(form, gloss, each)), prints = words.map(form => new InstancedMesh(form, marks, each))
  for (const one of [...shells, ...prints]) { one.frustumCulled = false; scene.add(one) }
  const all = Array.from({ length: n }, (_, i) => {
    const a = i * 2.39996, far = 3.2 + (i % 5) * 0.9
    return { at: new Vector3(Math.cos(a) * far * 1.7, Math.sin(a) * far * 0.8, (i % 4 - 1.5) * 0.9), v: new Vector3(), turn: new Quaternion().setFromAxisAngle(new Vector3(Math.sin(a), Math.cos(a), 0.4).normalize(), (i % 7 - 3) * 0.28), w: new Vector3(Math.sin(i * 3.1), Math.cos(i * 1.7), Math.sin(i * 5.3)).multiplyScalar(0.22), size: 0.7 + (i * 7 % 5) * 0.11, eaten: 0 }
  })
  let painted = ''
  const paint = () => {
    const theme = options.theme(); if (theme === painted) return
    painted = theme
    const set = PAINT[theme] ?? PAINT.usual, c = new Color()
    all.forEach((_, i) => { const k = i % 3, j = Math.floor(i / 3), shade = set[(i * 3 + k) % set.length]; shells[k].setColorAt(j, c.set(shade)); const light = c.getHSL({ h: 0, s: 0, l: 0 }).l > 0.6; prints[k].setColorAt(j, c.set(light ? '#ff6a2b' : '#fff5ec')) })
    for (const one of [...shells, ...prints]) if (one.instanceColor) one.instanceColor.needsUpdate = true
  }

  let wide = 1, high = 1, scale = 1, seen = false, frame = 0, last = 0, clock = 0, blink = 2, gape = 0, open = 0, cheered = told.cheers ?? 0
  const hand = { x: 0, y: 0, on: 0, at: new Vector3(99, 0, 0) }, middle = new Vector3(), apart = new Vector3(), free = new Vector3(), q = new Quaternion(), m = new Matrix4(), size = new Vector3(), place = new Vector3(), spin = new Vector3(0, 0, 1)
  let freeW = 0, freeH = 0
  const fit = () => {
    wide = canvas.clientWidth || 1; high = canvas.clientHeight || 1
    gl.setPixelRatio(Math.min(devicePixelRatio, wide > 900 ? 1.6 : 1.8)); gl.setSize(wide, high, false)
    camera.aspect = wide / high; camera.updateProjectionMatrix(); scale = 2 * Math.tan(camera.fov * Math.PI / 360) * camera.position.z / high
  }

  function step(dt: number) {
    const spot = told.middle(); middle.set((spot.x - wide / 2) * scale, (high / 2 - spot.y) * scale, 0)
    const box = told.keep?.(), own = spot.size * scale / 2, reach = wide * scale / 2, k = Math.min(1, Math.max(box && wide < high ? 0.62 : 0.3, reach / 6.4))
    hand.at.lerp(place.set((hand.x - wide / 2) * scale, (high / 2 - hand.y) * scale, 0.4), 1 - Math.exp(-dt * 16))
    const cheer = (told.cheers ?? 0) !== cheered; cheered = told.cheers ?? 0
    if (box) { free.set((box.x - wide / 2) * scale, (high / 2 - box.y) * scale, 0); freeW = box.w * scale * 0.62; freeH = box.h * scale * 0.6 }
    for (let i = 0; i < n; i++) {
      const one = all[i], from = 0.04 + 0.7 * ((i * 11) % n) / n
      one.eaten = ease((told.drawn - from) / 0.24)
      apart.copy(one.at).sub(middle)
      // Everything leans in to the middle, less from the sides, so that the crowd is wider than high.
      const tall = !!box && wide < high; one.v.x -= apart.x * (tall ? 1.6 : 0.62) * dt; one.v.y -= apart.y * (tall ? 0.7 : 1.15) * dt; one.v.z -= (apart.z + 0.5) * 2.4 * dt
      one.v.y += Math.sin(clock * 0.7 + i) * 0.22 * dt
      const mine = one.size * k * (1 - one.eaten)
      for (let j = i + 1; j < n; j++) {
        const other = all[j], need = (mine + other.size * k * (1 - other.eaten)) * 1.06; apart.copy(one.at).sub(other.at)
        const far = apart.length() || 0.01; if (far >= need) continue
        apart.multiplyScalar((need - far) / far * 0.5); one.at.add(apart); other.at.sub(apart); apart.multiplyScalar(2.6); one.v.add(apart); other.v.sub(apart)
        one.w.x += apart.y * 0.5; one.w.y -= apart.x * 0.5; other.w.x -= apart.y * 0.5; other.w.y += apart.x * 0.5
      }
      const push = (centre: Vector3, round: number, hard: number) => {
        apart.copy(one.at).sub(centre); if (centre === middle) apart.z = 0; const far = apart.length() || 0.01; if (far >= round) return
        apart.multiplyScalar((round - far) / far); one.at.addScaledVector(apart, hard); one.v.addScaledVector(apart, 5); one.w.x -= apart.y * 1.4; one.w.y += apart.x * 1.4
      }
      push(middle, own * 1.42 + mine, 0.35)
      if (cheer) { one.v.y += 5 + (i % 4); one.v.x += Math.sin(i * 9.1) * 3; one.w.set(Math.sin(i * 2.3), Math.cos(i * 4.1), Math.sin(i)).multiplyScalar(6) }
      if (box) {
        // An oval around the words. Whatever comes too near slides off to the outside.
        const x = (one.at.x - free.x) / (freeW + mine), y = (one.at.y - free.y) / (freeH + mine), far = Math.hypot(x, y) || 0.01
        if (tall) { const up = one.at.y >= free.y ? 1 : -1, gap = freeH + mine - Math.abs(one.at.y - free.y); if (gap > 0) { one.at.y += up * gap * 0.3; one.v.y += up * 2 } }
        else if (far < 1) { const out = (1 - far) / far; one.at.x += x * out * (freeW + mine) * 0.3; one.at.y += y * out * (freeH + mine) * 0.3; one.v.x += x * out * 3; one.v.y += y * out * 3 }
      }
      if (hand.on) push(hand.at, 0.95 + mine, 0.22)
      one.v.multiplyScalar(Math.exp(-dt * 1.5)); one.w.multiplyScalar(Math.exp(-dt * 0.9)); one.w.clampLength(0.08, 6)
      one.at.addScaledVector(one.v, dt)
      const fast = one.w.length(); one.turn.premultiply(q.setFromAxisAngle(apart.copy(one.w).divideScalar(fast), fast * dt)).normalize()
    }
    return { own, k }
  }
  function draw(dt: number, own: number, k: number) {
    let near = 0
    all.forEach((one, i) => {
      if (one.eaten > 0.25 && one.eaten < 0.98) near = Math.max(near, 1 - Math.abs(one.eaten - 0.7) * 1.6)
      place.copy(one.at).sub(middle).multiplyScalar(1 - one.eaten).applyAxisAngle(spin, one.eaten * 2.6).add(middle); place.z += one.eaten * own * 0.9
      place.y -= one.eaten * own * 0.2
      size.setScalar(Math.max(0.0001, one.size * k * (1 - one.eaten ** 1.3)))
      m.compose(place, one.turn, size); shells[i % 3].setMatrixAt(Math.floor(i / 3), m); prints[i % 3].setMatrixAt(Math.floor(i / 3), m)
    })
    for (const one of [...shells, ...prints]) one.instanceMatrix.needsUpdate = true
    gape += (Math.max(near, told.talking ? 0.32 + 0.3 * Math.abs(Math.sin(clock * 9)) : 0) - gape) * (1 - Math.exp(-dt * 14))
    open = gape > 0.06 ? 1 : 0
    blink -= dt; if (blink < -0.16) blink = 2.6 + Math.random() * 3.4
    const lid = blink < 0 ? 0.12 : 1, bob = Math.sin(clock * 1.5) * 0.05
    puff.all.position.copy(middle); puff.all.scale.setScalar(own); puff.body.position.y = bob
    puff.body.scale.set(1 + gape * 0.07, 1 - gape * 0.04 + bob * 0.3, 1 + gape * 0.05)
    const lookX = hand.on ? clamp((hand.at.x - middle.x) / 5, -1, 1) : Math.sin(clock * 0.5) * 0.35, lookY = hand.on ? clamp((hand.at.y - middle.y) / 3, -1, 1) : 0, t = 1 - Math.exp(-dt * 6)
    puff.body.rotation.y += (0.1 + lookX * 0.46 - puff.body.rotation.y) * t; puff.body.rotation.x += (-lookY * 0.3 - puff.body.rotation.x) * t; puff.body.rotation.z = Math.sin(clock * 0.9) * 0.05
    for (const eye of puff.eyes) eye.scale.y += (lid - eye.scale.y) * Math.min(1, dt * 34)
    puff.smile.visible = !open; puff.mouth.visible = puff.tongue.visible = !!open
    puff.mouth.scale.set(0.75 + gape * 0.55, 0.2 + gape * 1.05, 0.5); puff.tongue.scale.set(0.8 + gape * 0.5, 0.2 + gape * 0.7, 0.4)
    puff.mouth.position.y = -0.14 - gape * 0.08; puff.tongue.position.y = -0.18 - gape * 0.17
    paint(); gl.render(scene, camera)
  }
  const tick = (now: number) => {
    frame = 0; if (!seen) return
    const dt = Math.min(1 / 30, (now - last) / 1000 || 1 / 60); last = now; clock += dt
    const { own, k } = step(dt); draw(dt, own, k); frame = requestAnimationFrame(tick)
  }
  const settle = () => { let now = { own: 1, k: 1 }; for (let i = 0; i < 170; i++) { clock += 1 / 60; now = step(1 / 60) } draw(1, now.own, now.k) }
  const sized = new ResizeObserver(() => { fit(); if (options.still) settle() }), watch = new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; if (seen && !options.still && !frame) { last = performance.now(); frame = requestAnimationFrame(tick) } })
  const move = (event: PointerEvent) => { const box = canvas.getBoundingClientRect(); if (!hand.on) hand.at.set((event.clientX - box.left - wide / 2) * scale, (high / 2 - event.clientY + box.top) * scale, 3); hand.x = event.clientX - box.left; hand.y = event.clientY - box.top; hand.on = hand.y > -40 && hand.y < high + 40 ? 1 : 0 }
  const gone = () => { hand.on = 0 }
  fit(); await gl.compileAsync(scene, camera); await calm(); settle(); sized.observe(canvas); watch.observe(canvas)
  if (!options.still && matchMedia('(hover: hover)').matches) { addEventListener('pointermove', move, { passive: true }); document.documentElement.addEventListener('pointerleave', gone) }
  return () => {
    seen = false; cancelAnimationFrame(frame); sized.disconnect(); watch.disconnect(); removeEventListener('pointermove', move); document.documentElement.removeEventListener('pointerleave', gone)
    scene.traverse(one => { if (one instanceof Mesh) { one.geometry.dispose(); (Array.isArray(one.material) ? one.material : [one.material]).forEach(x => x.dispose()) } }); scene.environment?.dispose(); gl.dispose()
  }
}
