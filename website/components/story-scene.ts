import {
  AmbientLight, BufferAttribute, BufferGeometry, CanvasTexture, DirectionalLight, Group, Mesh, MeshBasicMaterial, MeshPhysicalMaterial, NeutralToneMapping, NormalBlending, PMREMGenerator,
  PerspectiveCamera, PlaneGeometry, PointLight, Points, SRGBColorSpace, Scene, ShaderMaterial, WebGLRenderer, Color,
} from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { bubble, makePuff } from './crowd-scene'
import { makeSkeleton } from './skeleton'
import { calm } from '@/lib/calm'

const ASKED = ['What did we agree?', 'What did you do last week?', 'Who sends it?', 'By when?', 'And the budget?', 'Any updates?', 'You were there, right?', 'Can you sum it up?', 'What was the main point?', 'Did you write it down?']
const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v)), soft = (v: number) => { const t = clamp(v); return t * t * (3 - 2 * t) }, mix = (a: number, b: number, t: number) => a + (b - a) * t
/** 0 before `from`, 1 after `to`. */
export const part = (p: number, from: number, to: number) => soft((p - from) / (to - from))

/** Where the words of some elements stand, as points inside `stage`. */
function ink(stage: HTMLElement, marked: string, many: number) {
  const home = stage.getBoundingClientRect(), w = Math.ceil(home.width), h = Math.ceil(home.height), sheet = Object.assign(document.createElement('canvas'), { width: w, height: h }), c = sheet.getContext('2d', { willReadFrequently: true })!
  c.fillStyle = '#fff'; c.textBaseline = 'middle'
  for (const element of stage.querySelectorAll<HTMLElement>(marked)) {
    const looks = getComputedStyle(element), range = document.createRange()
    c.font = `${looks.fontWeight} ${looks.fontSize} ${looks.fontFamily}`; c.letterSpacing = looks.letterSpacing === 'normal' ? '0px' : looks.letterSpacing
    const walk = document.createTreeWalker(element, NodeFilter.SHOW_TEXT)
    for (let node = walk.nextNode(); node; node = walk.nextNode()) for (const { index, 0: word } of node.textContent!.matchAll(/\S+/g)) {
      range.setStart(node, index); range.setEnd(node, index + word.length)
      const at = range.getBoundingClientRect(); c.fillText(word, at.left - home.left, at.top - home.top + at.height / 2 + 1)
    }
  }
  const { data } = c.getImageData(0, 0, w, h), dots: number[] = []
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (data[(y * w + x) * 4 + 3] > 120) dots.push(x, y)
  const out = new Float32Array(many * 2), n = dots.length / 2
  if (n) for (let i = 0; i < many; i++) { const k = Math.floor(((i * 0.61803398875) % 1) * n) * 2; out[i * 2] = dots[k] + (Math.random() - 0.5); out[i * 2 + 1] = dots[k + 1] + (Math.random() - 0.5) }
  return out
}

/** A question written on the front of a speech bubble. */
function written(text: string) {
  const sheet = Object.assign(document.createElement('canvas'), { width: 512, height: 256 }), c = sheet.getContext('2d')!, lines: string[] = []
  c.fillStyle = '#2b130a'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = '600 61px "Host Grotesk Variable", sans-serif'
  for (const word of text.split(' ')) { const last = lines.at(-1); if (last && c.measureText(`${last} ${word}`).width < 460) lines[lines.length - 1] = `${last} ${word}`; else lines.push(word) }
  lines.forEach((line, i) => c.fillText(line, 256, 128 + (i - (lines.length - 1) / 2) * 65))
  const map = new CanvasTexture(sheet); map.colorSpace = SRGBColorSpace; map.anisotropy = 8
  return map
}

const DUST = {
  vertexShader: `attribute vec2 to; attribute vec4 seed; uniform float gone, back, time, dot; uniform vec2 room; varying float vGlow; varying float vBack; varying float vSeen;
  vec3 swirl(vec3 p){ return vec3(sin(p.y*2.1+time*.5)+cos(p.z*1.7), sin(p.z*1.9+time*.4)+cos(p.x*2.3), sin(p.x*1.6)+cos(p.y*2.7+time*.3)); }
  void main(){
    // It crumbles from the right end of the line, and comes together again from the top.
    float leave = clamp((gone*1.7 - (1.0 - position.x/room.x)*.55 - seed.x*.15)/.9, 0.0, 1.0); leave = leave*leave*(3.0-2.0*leave);
    float come = clamp((back*1.75 - (to.y/room.y)*.5 - seed.y*.25)/.9, 0.0, 1.0); come = 1.0 - pow(1.0 - come, 3.0);
    vec3 cloud = normalize(seed.xyz - .5) * (0.35 + seed.w*.75);
    cloud += swirl(cloud*1.4) * .16;
    float turn = time*.12 + come*2.4; cloud.xz = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * cloud.xz;
    float near = 1.0 / (1.55 - cloud.z);
    vec2 away = room*.5 + cloud.xy * near * min(room.x, room.y*1.5) * vec2(1.0, .72);
    vec2 at = mix(position.xy, away, leave); at.y += sin(leave*3.14159) * (seed.z - .3) * room.y*.12;
    at = mix(at, to, come);
    float loose = leave*(1.0 - come);
    vGlow = loose; vBack = come; vSeen = 1.0 - .45*loose*seed.y;
    gl_Position = vec4(at.x/room.x*2.0 - 1.0, 1.0 - at.y/room.y*2.0, 0.0, 1.0);
    gl_PointSize = dot * mix(1.0, .8 + near*seed.w*2.6, loose);
  }`,
  fragmentShader: `uniform float seen; varying float vGlow, vBack, vSeen;
  void main(){ float r = length(gl_PointCoord - .5); if (r > .5) discard; vec3 ink = vec3(.96,.94,.92), warm = vec3(1.0,.42,.16), dark = vec3(.17,.075,.04);
    vec3 c = mix(mix(ink, dark, vBack), warm, vGlow*.92); gl_FragColor = vec4(c, seen*vSeen*smoothstep(.5,.3,r)); }`,
}

/**
 * The story of a meeting nobody prepared for. `goal` is how far the page has been scrolled through it, 0 to 1.
 * The scene only draws: the words are ordinary text on the page, and the grains start and land exactly on them.
 */
export async function story(canvas: HTMLCanvasElement, stage: HTMLElement, goal: () => number, tell: (p: number) => void) {
  const gl = new WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' }), scene = new Scene(), camera = new PerspectiveCamera(40, 1, 0.1, 90)
  gl.debug.checkShaderErrors = false; gl.toneMapping = NeutralToneMapping; gl.toneMappingExposure = 0.98
  const maker = new PMREMGenerator(gl), room = new RoomEnvironment(); scene.environment = maker.fromScene(room, 0.03).texture; maker.dispose(); room.dispose()
  const key = new DirectionalLight('#fff4ea', 2), under = new PointLight('#7fb4ff', 0, 14), glow = new PointLight('#ffa566', 30, 30), fill = new AmbientLight('#ffffff', 0.25)
  key.position.set(3, 6, 8); glow.position.set(-5, -3, 5); scene.add(key, under, glow, fill); camera.position.z = 12

  const puff = makePuff(); scene.add(puff.all)
  // What waits in the dark: first two far lights, then bones, then the eye.
  const bony = makeSkeleton(), rim = new DirectionalLight('#8fb4ff', 0), floor = new PointLight('#cfe0ff', 0, 16), hot = new Color('#ffffff'), coal = new Color('#1b1210')
  rim.position.set(-3, 5, -7); puff.all.add(bony.all); scene.add(rim, floor)
  const form = bubble(2.5, 1.36, 0.42), paints = ['#ff6414', '#fff0e4', '#ffb27c'].map(color => new MeshPhysicalMaterial({ color, roughness: 0.24, clearcoat: 1, clearcoatRoughness: 0.08 })), face = new PlaneGeometry(2.36, 1.18)
  const signs = ASKED.map(text => new MeshBasicMaterial({ map: written(text), transparent: true, toneMapped: false, depthWrite: false })), breathe = () => calm()
  await breathe()
  const asks = Array.from({ length: 20 }, (_, i) => {
    const one = new Group(), label = new Mesh(face, signs[i % signs.length])
    label.position.set(0, 0.1, 0.36); one.add(new Mesh(form, paints[i % 3]), label); scene.add(one)
    const a = i * 2.39996 + 0.6
    return { one, a, far: 2.1 + (i % 4) * 0.55, from: 0.16 + (i / 20) * 0.27 }
  })

  const many = innerWidth > 900 ? 15000 : 7000, grains = new BufferGeometry(), seeds = new Float32Array(many * 4).map(() => Math.random())
  grains.setAttribute('position', new BufferAttribute(new Float32Array(many * 3), 3)); grains.setAttribute('to', new BufferAttribute(new Float32Array(many * 2), 2)); grains.setAttribute('seed', new BufferAttribute(seeds, 4))
  const dustLook = new ShaderMaterial({ ...DUST, transparent: true, depthTest: false, depthWrite: false, blending: NormalBlending, uniforms: { gone: { value: 0 }, back: { value: 0 }, time: { value: 0 }, dot: { value: 2 }, seen: { value: 0 }, room: { value: [1, 1] } } }), dust = new Points(grains, dustLook)
  dust.frustumCulled = false; dust.renderOrder = 9; scene.add(dust);

  let w = 1, h = 1, scale = 1, wide = true, seen = false, frame = 0, last = 0, time = 0, shown = -1, blink = 3, beat = 0, jolt = 0
  const measure = () => {
    w = stage.clientWidth; h = stage.clientHeight; wide = w >= 900
    const sharp = Math.min(devicePixelRatio, 1.6); gl.setPixelRatio(sharp); gl.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); scale = 2 * Math.tan(camera.fov * Math.PI / 360) * camera.position.z / h
    const from = ink(stage, '[data-ink="point"]', many), to = ink(stage, '[data-ink="memo"]', many), at = grains.getAttribute('position'), end = grains.getAttribute('to')
    for (let i = 0; i < many; i++) { at.setXYZ(i, from[i * 2], from[i * 2 + 1], 0); end.setXY(i, to[i * 2], to[i * 2 + 1]) }
    at.needsUpdate = end.needsUpdate = true
    dustLook.uniforms.room.value = [w, h]; dustLook.uniforms.dot.value = (wide ? 2 : 1.7) * sharp
  }
  const spot = (x: number, y: number) => [(x - 0.5) * w * scale, (0.5 - y) * h * scale] as const

  const draw = (dt: number, still = -1) => {
    if (still >= 0) shown = still
    const to = still < 0 ? clamp(goal()) : still; shown = shown < 0 ? to : shown + (to - shown) * (1 - Math.exp(-dt * 7)); time += dt
    const p = shown, warn = part(p, 0.02, 0.05) * (1 - part(p, 0.19, 0.215)), storm = part(p, 0.17, 0.22) * (1 - part(p, 0.46, 0.52)), lost = part(p, 0.5, 0.55) * (1 - part(p, 0.74, 0.8)), kept = part(p, 0.76, 0.86)
    if (still < 0) tell(p)
    // Three steps, each one closer and with a jolt.
    const deep = clamp((p - 0.085) / 0.1), bare = part(deep, 0.3, 0.36), lit2 = part(deep, 0.62, 0.68), now = warn < 0.5 ? 0 : deep > 0.62 ? 3 : deep > 0.3 ? 2 : 1
    if (now > beat) jolt = now === 3 ? 1 : 0.55
    beat = now; jolt *= Math.exp(-dt * 7)
    // Puff: a warning in the dark, a dodge between the questions, a small worry under the sentence, and at your side at the end.
    const a = spot(0.5, wide ? 0.4 : 0.36), b = spot(0.5, 0.5), c = spot(0.5, 0.76), d = wide ? spot(0.27, 0.5) : spot(0.5, 0.21), swerve = Math.sin(p * 74) * 1.15 * storm
    const inStorm = part(p, 0.17, 0.24), after = part(p, 0.48, 0.55), end = kept
    const x = mix(mix(mix(a[0], b[0], inStorm), c[0], after), d[0], end) + swerve, y = mix(mix(mix(a[1], b[1], inStorm), c[1], after), d[1], end) + Math.sin(end * Math.PI) * 1.4 + Math.cos(p * 51) * 0.5 * storm
    const big = h * scale, size = mix(mix(mix(0.125, 0.07, inStorm), 0.062, after), wide ? 0.17 : 0.085, end) * big * part(p, 0.03, 0.09) * (1 + (bare * 0.16 + lit2 * 0.24) * warn) * Math.max(0.05, p > 0.17 && p < 0.24 ? Math.abs(2 * warn - 1) : 1)
    puff.all.visible = size > 0.002
    puff.all.position.set(x, y, 0); puff.all.scale.setScalar(Math.max(0.001, size))
    puff.body.position.y = Math.sin(time * 1.6) * 0.05; puff.body.rotation.set(mix(0, 0.42, lost) - end * 0.05, mix(0.1, 0.42, end) + Math.sin(time * 0.6) * 0.12, Math.sin(time * 0.9) * 0.04 - swerve * 0.42 + lost * Math.sin(time * 2.2) * 0.09)
    blink -= dt; if (blink < -0.15) blink = 2.4 + Math.random() * 3
    const lid = blink < 0 ? 0.1 : 1
    for (const eye of puff.eyes) eye.scale.y = lid
    const gone = warn > 0.5, flare = lit2 * warn * (0.86 + 0.14 * Math.sin(time * 11))
    bony.all.visible = gone; for (const one of puff.skin) one.visible = !gone
    puff.clay.color.lerpColors(hot, coal, warn); puff.clay.sheen = 0.7 * (1 - warn)
    if (gone) {
      const creep = Math.sin(time * 0.8), shiver = jolt * Math.sin(time * 70)
      bony.head.position.set(0, creep * 0.03, 0.3); bony.head.rotation.set(0.1 - lit2 * 0.02 + shiver * 0.04, Math.sin(time * 0.5) * 0.1, Math.sin(time * 0.37) * 0.05 - lit2 * 0.13 + shiver * 0.05)
      bony.body.position.y = -(1 - bare) * 0.9 - creep * 0.02; bony.body.visible = bare > 0.02
      bony.hands.forEach((one, i) => {
        const side = i ? 1 : -1, x = mix(3.4, wide ? 1.95 : 1.42, bare) - lit2 * 0.12, up = mix(-3.4, -1.5, bare) + lit2 * 0.42 + Math.sin(time * 1.1 + i * 2) * 0.05
        one.visible = bare > 0.02; one.position.set(side * x, up, 0.7); one.rotation.set(0.12 + lit2 * 0.22 + shiver * 0.06, side * -0.3, side * (0.24 - lit2 * 0.12) + Math.sin(time * 0.9 + i) * 0.04)
      })
      bony.pins.forEach((pin, i) => { pin.visible = !i || lit2 < 0.05; pin.scale.setScalar(0.7 + 0.3 * Math.sin(time * 2.1) + (1 - bare) * 0.5) })
      bony.eye.visible = lit2 > 0.02; bony.eye.scale.setScalar(Math.max(0.01, lit2 * (1 + jolt * 0.5))); bony.flame.uniforms.on.value = flare; bony.flame.uniforms.time.value = time
    }
    under.position.set(x + size * 0.36, y + size * 0.12, size * 2); under.intensity = flare * 15
    // The light goes down with every step and comes from below, where nobody expects it.
    const lit = 1 - warn; key.intensity = 2 * lit; fill.intensity = 0.25 * lit + 0.02; glow.intensity = 30 * lit; scene.environmentIntensity = 0.42 * mix(1, 0.03, warn)
    rim.intensity = warn * (2.6 - bare * 1.2); floor.position.set(-size * 0.5, y - size * 2.6, size * 2.8); floor.intensity = warn * bare * (9 - lit2 * 3.5) * (1 - jolt * 0.75) * size
    const gasp = storm * 0.7 + end * 0.75; puff.smile.visible = gasp < 0.1; puff.mouth.visible = gasp >= 0.1; puff.tongue.visible = end > 0.3
    puff.smile.rotation.z = lost > 0.4 ? 0 : Math.PI; puff.smile.position.y = lost > 0.4 ? -0.24 : -0.12
    puff.mouth.scale.set(mix(0.5, 1.05, end), 0.25 + gasp * 0.62, 0.5); puff.mouth.position.y = -0.19; puff.tongue.position.y = -0.26; puff.tongue.scale.set(1, 0.6, 0.4)

    for (const { one, a: turn, far, from } of asks) {
      const t = (p - from) / 0.115; one.visible = t > 0 && t < 1; if (!one.visible) continue
      const z = mix(-46, camera.position.z + 1, t ** 1.25), narrow = wide ? 1 : 0.62, spin = turn + t * 0.7
      one.position.set(Math.cos(spin) * far * 1.5 * narrow, Math.sin(spin) * far * 0.92, z)
      one.rotation.set(Math.sin(turn * 3) * 0.24 - Math.sin(spin) * 0.12, Math.cos(spin) * -0.3, Math.sin(turn * 5) * 0.2 + t * 0.12); one.scale.setScalar(narrow * soft(t * 5))
    }
    // The camera shakes a little while it hails.
    const shake = 0.045 * storm + 0.16 * jolt; camera.position.x = Math.sin(time * 31) * shake; camera.position.y = Math.cos(time * 27) * shake; camera.rotation.z = Math.sin(time * 19) * (0.006 * storm + 0.02 * jolt)

    const u = dustLook.uniforms; u.gone.value = part(p, 0.57, 0.7); u.back.value = clamp((p - 0.74) / 0.15); u.time.value = time
    u.seen.value = part(p, 0.565, 0.58) * (1 - part(p, 0.895, 0.93)); dust.visible = u.seen.value > 0.001
    gl.render(scene, camera)
  }
  const tick = (now: number) => { frame = 0; if (!seen) return; const dt = Math.min(1 / 30, (now - last) / 1000 || 1 / 60); last = now; draw(dt); frame = requestAnimationFrame(tick) }
  const sized = new ResizeObserver(() => { measure(); if (!frame) draw(1 / 60) }), watch = new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; if (seen && !frame) { last = performance.now(); frame = requestAnimationFrame(tick) } }, { rootMargin: '60px' })
  await document.fonts.ready; await breathe()
  measure(); await breathe(); for (const { one } of asks) one.visible = true
  await gl.compileAsync(scene, camera); for (const { map } of signs) { gl.initTexture(map!); await breathe() }
  // Every part is drawn once out of sight, one at a time, so that nothing has to be prepared while it is on screen.
  for (const at of [0.1, 0.13, 0.18, 0.24, 0.34, 0.62, 0.8, 0.96]) { if (seen) break; await breathe(); draw(1 / 60, at) }
  shown = -1; beat = 0; jolt = 0
  sized.observe(stage); watch.observe(stage);
  return () => {
    seen = false; cancelAnimationFrame(frame); sized.disconnect(); watch.disconnect()
    scene.traverse(one => { if (one instanceof Mesh || one instanceof Points) { one.geometry.dispose(); const look = one.material as MeshBasicMaterial; look.map?.dispose(); look.dispose() } }); scene.environment?.dispose(); gl.dispose()
  }
}
