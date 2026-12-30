import { CanvasTexture, Mesh, MeshBasicMaterial, PlaneGeometry, SRGBColorSpace } from 'three'

/** Half the width, how far it opens, how round it is, and whether the corners go up (1) or down (-1). */
type Pose = { wide: number; open: number; round: number; glad: number }
export const SMILE: Pose = { wide: 0.1, open: 0, round: 0, glad: 1 }, SAD: Pose = { wide: 0.09, open: 0, round: 0, glad: -1 }
export const HAPPY: Pose = { wide: 0.15, open: 0.19, round: 0, glad: 1 }, GASP: Pose = { wide: 0.08, open: 0.2, round: 1, glad: 0 }
const WIDE: Pose = { wide: 0.135, open: 0.16, round: 0, glad: 1 }, ROUND: Pose = { wide: 0.066, open: 0.13, round: 1, glad: 0 }, FLAT: Pose = { wide: 0.14, open: 0.075, round: 0, glad: 1 }, HALF: Pose = { wide: 0.11, open: 0.085, round: 0.25, glad: 1 }, SHUT: Pose = { wide: 0.085, open: 0, round: 0, glad: 0.7 }
/** The shape a mouth has for a letter. */
export const saying = (letter: string) => /[ai]/i.test(letter) ? WIDE : /[ouwq]/i.test(letter) ? ROUND : /[ey]/i.test(letter) ? FLAT : /[a-z]/i.test(letter) && !/[mbp]/i.test(letter) ? HALF : SHUT
const TALK = 'hallo mia wo bei du ale so mei wau '
/** Talking about nothing in particular, `at` seconds in. */
export const chatting = (at: number) => saying(TALK[Math.floor(at * 10) % TALK.length])

const W = 0.5, H = 0.4, DOTS = 640, TOP = 0.09, INK = '#2b130a'
/** A mouth drawn on the front of a ball: a line that smiles, and that opens with a tongue inside. */
export function makeMouth(radius: number, deep: number) {
  const sheet = Object.assign(document.createElement('canvas'), { width: W * DOTS, height: H * DOTS }), c = sheet.getContext('2d')!, map = new CanvasTexture(sheet), form = new PlaneGeometry(W, H, 14, 12), at = form.getAttribute('position')
  map.colorSpace = SRGBColorSpace; map.anisotropy = 4
  for (let i = 0; i < at.count; i++) { const x = at.getX(i), y = at.getY(i) - 0.2; at.setXYZ(i, x, y, Math.sqrt(radius ** 2 - x * x - y * y) + deep + 0.006) }
  const now = { ...SMILE }
  let drawn = ''
  const draw = () => {
    const { wide: w, open, round, glad } = now, state = [w, open, round, glad].map(v => v.toFixed(3)).join(); if (state === drawn) return; drawn = state
    const bend = w * 0.5 * glad * (1 - round), top = TOP + 0.03 - bend * 0.35 + (round * open) / 2, up = 4 / 3 * (bend - round * open / 2), low = 4 / 3 * (bend + open * (1 - round / 2)), lean = 0.55 + round * 0.45, full = lean + (1 - lean) * Math.min(1, open * 9)
    c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, sheet.width, sheet.height); c.setTransform(DOTS, 0, 0, DOTS, sheet.width / 2, 0)
    const lips = new Path2D(); lips.moveTo(-w, top); lips.bezierCurveTo(-w * lean, top + up, w * lean, top + up, w, top); lips.bezierCurveTo(w * full, top + low, -w * full, top + low, -w, top); lips.closePath()
    if (open > 0.012) {
      c.fillStyle = '#4a1610'; c.fill(lips); c.save(); c.clip(lips)
      const floor = top + low * 0.75, size = Math.min(1, open / 0.12)
      c.fillStyle = '#ff7a5c'; c.beginPath(); c.ellipse(0, floor + 0.012, w * 0.66, open * 0.46 * size, 0, 0, 7); c.fill()
      c.restore()
    }
    c.strokeStyle = INK; c.lineWidth = 0.036; c.lineCap = c.lineJoin = 'round'; c.stroke(lips); map.needsUpdate = true
  }
  draw()
  return {
    mesh: new Mesh(form, new MeshBasicMaterial({ map, transparent: true, depthWrite: false, toneMapped: false })),
    /** Goes some of the way to another shape: `share` is 0 to 1. */
    toward: (to: Pose, share: number) => { for (const key of ['wide', 'open', 'round', 'glad'] as const) now[key] += (to[key] - now[key]) * share; draw() },
  }
}
