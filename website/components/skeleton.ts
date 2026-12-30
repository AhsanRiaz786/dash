import { CapsuleGeometry, CatmullRomCurve3, Color, Group, InstancedMesh, Matrix4, Mesh, MeshBasicMaterial, MeshStandardMaterial, PlaneGeometry, Quaternion, ShaderMaterial, SphereGeometry, TubeGeometry, Vector3, type BufferGeometry } from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'

const UP = new Vector3(0, 1, 0), v = (x: number, y: number, z: number) => new Vector3(x, y, z), R = 0.92
/** How wide the head is at a height: a round top, strong cheeks and a narrow chin. */
const width = (y: number) => (y > -0.05 ? 1.03 : 1.03 - 0.36 * Math.min(1, (-0.05 - y) / 0.8) ** 1.25)
/** The point of the face at x and y. */
const on = (x: number, y: number, out = 0) => v(x, y, Math.sqrt(Math.max(0.02, R * R - (x / width(y)) ** 2 - y * y)) + out)

/** One bone with a knob at each end. */
function bone(a: Vector3, b: Vector3, r: number) {
  const long = a.distanceTo(b), turn = new Quaternion().setFromUnitVectors(UP, b.clone().sub(a).normalize()), knob = (at: Vector3) => new SphereGeometry(r * 1.45, 10, 8).translate(at.x, at.y, at.z)
  return [new CapsuleGeometry(r, long, 3, 8).applyMatrix4(new Matrix4().makeRotationFromQuaternion(turn).setPosition(a.clone().lerp(b, 0.5))), knob(a), knob(b)]
}
const join = (parts: BufferGeometry[]) => mergeGeometries(parts.map(part => part.index ? part.toNonIndexed() : part))

function hand() {
  const parts: BufferGeometry[] = []
  for (let i = 0; i < 4; i++) {
    const side = (i - 1.5) * 0.2, long = [0.86, 1, 0.94, 0.74][i], a = v(side * 0.55, 0, 0), b = v(side * 1.25, 0.46, 0.06), c = v(side * 1.75, 0.46 + 0.36 * long, 0.2), d = v(side * 1.95, 0.46 + 0.56 * long, 0.42), e = v(side * 1.9, 0.46 + 0.56 * long, 0.64)
    parts.push(...bone(a, b, 0.05), ...bone(b, c, 0.046), ...bone(c, d, 0.04), ...bone(d, e, 0.032))
  }
  parts.push(...bone(v(-0.16, 0.02, 0.02), v(-0.44, 0.22, 0.16), 0.05), ...bone(v(-0.44, 0.22, 0.16), v(-0.56, 0.44, 0.36), 0.042), ...bone(v(-0.05, -0.06, 0), v(-0.12, -0.72, -0.14), 0.056), ...bone(v(0.09, -0.06, 0), v(0.1, -0.72, -0.14), 0.048))
  return join(parts)
}
function chest() {
  const parts: BufferGeometry[] = []
  for (let i = 0; i < 6; i++) parts.push(new RoundedBoxGeometry(0.2, 0.17, 0.2, 2, 0.06).translate(0, -1.02 - i * 0.235, -0.12))
  for (let i = 0; i < 5; i++) for (const side of [-1, 1]) {
    const y = -1.2 - i * 0.235, w = [0.66, 0.84, 0.92, 0.86, 0.68][i], way = [v(0, y, -0.2), v(side * w * 0.72, y + 0.04, -0.3), v(side * w, y - 0.1, 0.1), v(side * w * 0.7, y - 0.24, 0.46), v(side * (i > 3 ? 0.42 : 0.13), y - 0.28, 0.56)]
    parts.push(new TubeGeometry(new CatmullRomCurve3(way), 22, 0.05, 7))
  }
  parts.push(new RoundedBoxGeometry(0.16, 0.92, 0.1, 2, 0.05).translate(0, -1.92, 0.56))
  for (const side of [-1, 1]) parts.push(...bone(v(side * 0.1, -1.1, 0.34), v(side * 1.02, -0.98, 0.02), 0.055))
  return join(parts)
}

/** The skeleton in the dark: a head with a grin, its chest and two hands. `eye` is the one that lights up. */
export function makeSkeleton() {
  const bones = new MeshStandardMaterial({ color: new Color('#eee6d8'), roughness: 0.72 }), hollow = new MeshBasicMaterial({ color: '#030202' }), all = new Group(), head = new Group(), body = new Mesh(chest(), bones)
  const form = new SphereGeometry(R, 56, 40), at = form.getAttribute('position')
  for (let i = 0; i < at.count; i++) at.setX(i, at.getX(i) * width(at.getY(i)))
  form.computeVertexNormals(); head.add(new Mesh(form, bones))

  // Holes for the eyes, the nose and the mouth, and a crack over one eye.
  const holes: BufferGeometry[] = []
  for (const side of [-1, 1]) {
    const spot = on(side * 0.34, 0.06, -0.045), nose = on(side * 0.055, -0.2, 0)
    holes.push(new SphereGeometry(1, 26, 18).scale(0.225, 0.25, 0.1).rotateZ(side * 0.22).rotateY(side * 0.36).translate(spot.x, spot.y, spot.z), new SphereGeometry(1, 14, 10).scale(0.042, 0.09, 0.05).rotateZ(side * 0.42).translate(nose.x, nose.y, nose.z))
  }
  const grin = (t: number) => { const x = t * 0.5; return on(x, -0.55 + 0.26 * t * t, 0) }
  holes.push(new TubeGeometry(new CatmullRomCurve3(Array.from({ length: 13 }, (_, i) => grin(i / 6 - 1))), 40, 0.098, 8))
  holes.push(new TubeGeometry(new CatmullRomCurve3([[-0.24, 0.32], [-0.31, 0.45], [-0.22, 0.53], [-0.3, 0.68], [-0.2, 0.78]].map(([x, y]) => on(x, y, -0.002))), 20, 0.012, 5))
  head.add(new Mesh(join(holes), hollow))

  const many = 10, teeth = new InstancedMesh(new RoundedBoxGeometry(0.086, 0.088, 0.07, 2, 0.022), bones, many * 2), m = new Matrix4(), q = new Quaternion(), one = v(1, 1, 1)
  for (let i = 0; i < many; i++) {
    const t = ((i + 0.5) / many * 2 - 1) * 0.94, spot = grin(t), lean = Math.atan2(0.52 * t, 0.5)
    q.setFromAxisAngle(UP, spot.x * 1.05).multiply(new Quaternion().setFromAxisAngle(v(0, 0, 1), lean))
    for (const row of [0, 1]) teeth.setMatrixAt(i * 2 + row, m.compose(v(spot.x - Math.sin(lean) * (row ? -0.047 : 0.047), spot.y + Math.cos(lean) * (row ? -0.047 : 0.047), spot.z + 0.075), q, one))
  }
  head.add(teeth)

  // Two far lights deep in the holes at first. Then one of them opens.
  const pins = [-1, 1].map(side => { const spot = on(side * 0.33, 0.06, 0.06), pin = new Mesh(new SphereGeometry(0.03, 14, 10), new MeshBasicMaterial({ color: '#eaf4ff', toneMapped: false })); pin.position.copy(spot); head.add(pin); return pin })
  const eye = new Group(), ring = new Mesh(new SphereGeometry(0.115, 24, 16), new MeshBasicMaterial({ color: '#4cc4ff', toneMapped: false })), core = new Mesh(new SphereGeometry(0.05, 18, 12), new MeshBasicMaterial({ color: '#f2fbff', toneMapped: false }))
  const flame = new Mesh(new PlaneGeometry(1.9, 1.9), new ShaderMaterial({
    transparent: true, depthWrite: false, depthTest: false, uniforms: { on: { value: 0 }, time: { value: 0 } },
    vertexShader: 'varying vec2 v; void main(){ v = uv - .5; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'varying vec2 v; uniform float on, time; void main(){ vec2 p = v*2.; p.x += sin(p.y*9. - time*9.)*.05*smoothstep(0.,.7,p.y); float r = length(p*vec2(1.5,p.y > 0. ? .82 : 1.5)); float a = pow(max(0., 1. - r), 2.4) + .5*pow(max(0., 1. - length(p)*1.05), 3.); gl_FragColor = vec4(.3,.77,1., min(1.,a)*on); }',
  }))
  ring.scale.z = core.scale.z = 0.5; core.position.z = 0.045; flame.position.z = 0.1; eye.add(ring, core, flame); eye.position.copy(on(0.33, 0.06, 0.05)); head.add(eye)
  const palm = hand(), hands = [-1, 1].map(side => { const one = new Mesh(palm, bones); one.scale.set(side * 0.92, 0.92, 0.92); all.add(one); return one })
  all.add(head, body)
  return { all, head, body, hands, pins, eye, flame: flame.material as ShaderMaterial, bones }
}
