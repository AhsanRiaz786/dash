import {
  AmbientLight, BufferAttribute, BufferGeometry, CanvasTexture, DirectionalLight, Group, Mesh, MeshBasicMaterial, MeshPhysicalMaterial, NeutralToneMapping, NormalBlending, PMREMGenerator,
  PerspectiveCamera, PlaneGeometry, PointLight, Points, SRGBColorSpace, Scene, ShaderMaterial, SphereGeometry, WebGLRenderer,
} from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { bubble, makePuff } from './crowd-scene'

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
  gl.toneMapping = NeutralToneMapping; gl.toneMappingExposure = 0.98
  const maker = new PMREMGenerator(gl), room = new RoomEnvironment(); scene.environment = maker.fromScene(room, 0.03).texture; maker.dispose(); room.dispose()
  const key = new DirectionalLight('#fff4ea', 2), under = new PointLight('#7fb4ff', 0, 14), glow = new PointLight('#ffa566', 30, 30), fill = new AmbientLight('#ffffff', 0.25)
  key.position.set(3, 6, 8); glow.position.set(-5, -3, 5); scene.add(key, under, glow, fill); camera.position.z = 12

  const puff = makePuff(); scene.add(puff.all)
  // The eye that knows what is coming.
  const iris = new Mesh(new SphereGeometry(0.15, 28, 20), new MeshBasicMaterial({ color: '#6fd0ff', toneMapped: false })), halo = new Mesh(new PlaneGeometry(1.5, 1.5), new ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, uniforms: { on: { value: 0 } }, vertexShader: 'varying vec2 v; void main(){ v = uv - .5; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 v; uniform float on; void main(){ float r = length(v*vec2(1.,1.25))*2.; gl_FragColor = vec4(.44,.82,1., on*pow(max(0.,1.-r),2.6)); }' }))
  iris.scale.set(1, 1.25, 0.6); iris.position.z = 0.03; halo.position.z = 0.16; puff.eyes[1].add(iris, halo)

  const form = bubble(2.5, 1.36, 0.42), paints = ['#ff6414', '#fff0e4', '#ffb27c'].map(color => new MeshPhysicalMaterial({ color, roughness: 0.24, clearcoat: 1, clearcoatRoughness: 0.08 })), face = new PlaneGeometry(2.36, 1.18)
  const signs = ASKED.map(text => new MeshBasicMaterial({ map: written(text), transparent: true, toneMapped: false, depthWrite: false })), breathe = () => new Promise(done => setTimeout(done))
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

  let w = 1, h = 1, scale = 1, wide = true, seen = false, frame = 0, last = 0, time = 0, shown = -1, blink = 3
  const measure = () => {
    w = stage.clientWidth; h = stage.clientHeight; wide = w >= 900
    const sharp = Math.min(devicePixelRatio, 1.6); gl.setPixelRatio(sharp); gl.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); scale = 2 * Math.tan(camera.fov * Math.PI / 360) * camera.position.z / h
    const from = ink(stage, '[data-ink="point"]', many), to = ink(stage, '[data-ink="memo"]', many), at = grains.getAttribute('position'), end = grains.getAttribute('to')
    for (let i = 0; i < many; i++) { at.setXYZ(i, from[i * 2], from[i * 2 + 1], 0); end.setXY(i, to[i * 2], to[i * 2 + 1]) }
    at.needsUpdate = end.needsUpdate = true
    dustLook.uniforms.room.value = [w, h]; dustLook.uniforms.dot.value = (wide ? 2 : 1.7) * sharp
  }
  const spot = (x: number, y: number) => [(x - 0.5) * w * scale, (0.5 - y) * h * scale] as const

  const draw = (dt: number) => {
    const to = clamp(goal()); shown = shown < 0 ? to : shown + (to - shown) * (1 - Math.exp(-dt * 7)); time += dt
    const p = shown, warn = part(p, 0.05, 0.1) * (1 - part(p, 0.19, 0.24)), storm = part(p, 0.17, 0.22) * (1 - part(p, 0.46, 0.52)), lost = part(p, 0.5, 0.55) * (1 - part(p, 0.74, 0.8)), kept = part(p, 0.76, 0.86)
    tell(p)
    // Puff: a warning in the dark, a dodge between the questions, a small worry under the sentence, and at your side at the end.
    const a = spot(0.5, wide ? 0.4 : 0.36), b = spot(0.5, 0.5), c = spot(0.5, 0.76), d = wide ? spot(0.27, 0.5) : spot(0.5, 0.21), swerve = Math.sin(p * 74) * 1.15 * storm
    const inStorm = part(p, 0.17, 0.24), after = part(p, 0.48, 0.55), end = kept
    const x = mix(mix(mix(a[0], b[0], inStorm), c[0], after), d[0], end) + swerve, y = mix(mix(mix(a[1], b[1], inStorm), c[1], after), d[1], end) + Math.sin(end * Math.PI) * 1.4 + Math.cos(p * 51) * 0.5 * storm
    const big = h * scale, size = mix(mix(mix(0.125, 0.07, inStorm), 0.062, after), wide ? 0.17 : 0.085, end) * big * part(p, 0.03, 0.09)
    puff.all.visible = size > 0.002
    puff.all.position.set(x, y, 0); puff.all.scale.setScalar(Math.max(0.001, size))
    puff.body.position.y = Math.sin(time * 1.6) * 0.05; puff.body.rotation.set(mix(0, 0.42, lost) - end * 0.05, mix(0.1, 0.42, end) + Math.sin(time * 0.6) * 0.12, Math.sin(time * 0.9) * 0.04 - swerve * 0.42 + lost * Math.sin(time * 2.2) * 0.09)
    blink -= dt; if (blink < -0.15) blink = 2.4 + Math.random() * 3
    const lid = blink < 0 ? 0.1 : 1
    puff.eyes[0].scale.set(1, mix(lid, 0.07, warn), 1); puff.eyes[1].scale.set(1, warn > 0.5 ? 1 : lid, 1)
    const flare = warn * (0.82 + 0.18 * Math.sin(time * 11)); iris.visible = warn > 0.02; (halo.material as ShaderMaterial).uniforms.on.value = flare
    under.position.set(x + size * 0.5, y + size * 0.1, size * 1.7); under.intensity = flare * 10
    const lit = 1 - 0.86 * warn; key.intensity = 2 * lit; fill.intensity = 0.25 * lit; glow.intensity = mix(30, 7, warn); scene.environmentIntensity = 0.42 * mix(1, 0.16, warn)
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
    camera.position.x = Math.sin(time * 31) * 0.045 * storm; camera.position.y = Math.cos(time * 27) * 0.045 * storm; camera.rotation.z = Math.sin(time * 19) * 0.006 * storm

    const u = dustLook.uniforms; u.gone.value = part(p, 0.57, 0.7); u.back.value = clamp((p - 0.74) / 0.15); u.time.value = time
    u.seen.value = part(p, 0.565, 0.58) * (1 - part(p, 0.895, 0.93)); dust.visible = u.seen.value > 0.001
    gl.render(scene, camera)
  }
  const tick = (now: number) => { frame = 0; if (!seen) return; const dt = Math.min(1 / 30, (now - last) / 1000 || 1 / 60); last = now; draw(dt); frame = requestAnimationFrame(tick) }
  const sized = new ResizeObserver(() => { measure(); if (!frame) draw(1 / 60) }), watch = new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; if (seen && !frame) { last = performance.now(); frame = requestAnimationFrame(tick) } }, { rootMargin: '60px' })
  await document.fonts.ready; await breathe()
  measure(); await breathe(); for (const { one } of asks) one.visible = true
  await gl.compileAsync(scene, camera); for (const { map } of signs) { gl.initTexture(map!); await breathe() }
  sized.observe(stage); watch.observe(stage);
  return () => {
    seen = false; cancelAnimationFrame(frame); sized.disconnect(); watch.disconnect()
    scene.traverse(one => { if (one instanceof Mesh || one instanceof Points) { one.geometry.dispose(); const look = one.material as MeshBasicMaterial; look.map?.dispose(); look.dispose() } }); scene.environment?.dispose(); gl.dispose()
  }
}
