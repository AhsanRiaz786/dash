'use client'
import { useEffect, useRef } from 'react'
import { Puff } from '@/components/Puff'
import { whileSeen } from '@/lib/draw'
import { isStill } from '@/lib/motion'

const SAID = 'so um can everyone hear me   sorry I was on mute   who has the slides   I mean we could but honestly maybe next week   no wait um what about print   and did anyone ask the designers   one second   okay let’s see   '
const CLEAR = 'The budget stays the same.', SHORT = 'Same budget.', MID = 0.48
const n = (value: number) => value.toFixed(1)

/** In from the left, once around itself, through the puff, and calm from there on. It ends as a tick. The first part goes up to the top of the loop: the rest lies over it. */
function way(w: number, h: number, t: number) {
  const small = w < 700, y = h * 0.6, r = Math.min(h * 0.32, w * (small ? 0.105 : 0.13)), x = w * (small ? 0.19 : 0.27), s = t * 0.62, end = w - s * 3.4 - Math.max(16, w * 0.03)
  const first = `M${n(-t)} ${n(h * 0.3)}C${n(w * 0.06)} ${n(h * 0.2)} ${n(w * 0.1)} ${n(y + r * 0.62)} ${n(x)} ${n(y + r * 0.62)}C${n(x + r * 1.5)} ${n(y + r * 0.62)} ${n(x + r * 1.35)} ${n(y - r * 1.36)} ${n(x)} ${n(y - r * 1.36)}`
  const rest = `C${n(x - r * 1.35)} ${n(y - r * 1.36)} ${n(x - r * 1.2)} ${n(y + r * 0.3)} ${n(x + r * 0.7)} ${n(y + r * 0.2)}C${n(w * (MID - 0.1))} ${n(y + r * 0.14)} ${n(w * (MID - 0.08))} ${n(y)} ${n(w * MID)} ${n(y)}L${n(end)} ${n(y)}l${n(s * 1.2)} ${n(s * 1.2)}l${n(s * 2.2)} ${n(-s * 2.4)}`, top = `M${n(x)} ${n(y - r * 1.36)}`
  return [first, top + rest, first + rest]
}

/** A thick line with everything that is said on it. It passes the puff, and one clear sentence comes out. */
export function Ribbon() {
  const box = useRef<HTMLDivElement>(null), sheet = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const root = box.current!, canvas = sheet.current!, c = canvas.getContext('2d')!, still = isStill(), line = document.createElementNS('http://www.w3.org/2000/svg', 'path')
    let rest = 1, cut = 1, w = 1, h = 1, thick = 1, half = 0, run = 1, shown = still ? 1 : 0, spots = new Float32Array(0), under = new Path2D(), over = new Path2D(), noise = '', clear = '', said: [string, number][] = [], calm: [string, number][] = []
    /** Every letter with the place of its middle. */
    const set = (text: string, font: string) => { c.font = font; return [...text].flatMap((letter, i): [string, number][] => (letter === ' ' ? [] : [[letter, c.measureText(text.slice(0, i)).width + c.measureText(letter).width / 2]])) }
    const fit = () => {
      w = root.clientWidth; h = root.clientHeight; thick = Math.min(66, Math.max(27, w * 0.046))
      root.style.setProperty('--thick', `${thick}px`)
      const [first, second, whole] = way(w, h, thick), sharp = Math.min(devicePixelRatio, 2), family = getComputedStyle(root).fontFamily, length = (d: string) => { line.setAttribute('d', d); return line.getTotalLength() }
      canvas.width = Math.round(w * sharp); canvas.height = Math.round(h * sharp); c.setTransform(sharp, 0, 0, sharp, 0, 0)
      under = new Path2D(first); over = new Path2D(second); cut = length(first); rest = length(second); length(whole)
      // Where the line runs, every two dots. Asking for it while it moves would be slow.
      spots = new Float32Array((Math.ceil((cut + rest) / 2) + 2) * 2)
      for (let i = 0; i < spots.length / 2; i++) { const at = line.getPointAtLength(i * 2); spots[i * 2] = at.x; spots[i * 2 + 1] = at.y }
      half = 0; while (half < rest && (half < rest * 0.3 || spots[Math.floor((cut + half) / 2) * 2] < w * MID)) half += 2
      noise = `480 ${thick * (w < 700 ? 0.5 : 0.42)}px ${family}`; clear = `680 ${thick * 0.47}px ${family}`
      said = set(SAID, noise); calm = set(w < 700 ? SHORT : CLEAR, clear); c.font = noise; run = c.measureText(SAID).width || 1
      if (still) paint(0)
    }
    /** The letters that stand between two places of the line. */
    const write = (letters: [string, number][], start: number, again: number, from: number, to: number) => {
      for (let round = start; round < to; round += again) {
        for (const [letter, at] of letters) {
          const s = round + at; if (s < from || s > to) continue
          const i = Math.min(spots.length / 2 - 2, Math.max(1, s / 2 | 0)) * 2, x = spots[i], y = spots[i + 1], turn = Math.atan2(spots[i + 3] - spots[i - 1], spots[i + 2] - spots[i - 2])
          c.save(); c.translate(x, y); c.rotate(turn); c.fillText(letter, 0, 0); c.restore()
        }
      }
    }
    const paint = (now: number) => {
      const at = root.getBoundingClientRect(), goal = still ? 1 : Math.min(1, Math.max(0, (innerHeight * 0.98 - at.top) / (innerHeight * 0.5 + at.height * 0.5)))
      shown += (goal - shown) * (still ? 1 : 0.12)
      const front = shown * (cut + rest), past = Math.max(0, front - cut), begin = ((now * 74 + shown * 420) % run) - run
      root.style.setProperty('--at', Math.min(1, Math.max(0, (past - half + thick) / (thick * 2))).toFixed(3))
      c.globalCompositeOperation = 'source-over'; c.clearRect(0, 0, w, h)
      c.strokeStyle = '#ff6a2b'; c.fillStyle = '#2b130a'; c.lineJoin = 'round'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = noise
      c.lineCap = 'round'; c.lineWidth = thick; c.setLineDash([Math.min(front, cut), cut * 2]); c.stroke(under)
      // Words only stand on the line.
      c.globalCompositeOperation = 'source-atop'; write(said, begin, run, -thick, Math.min(front, cut) + thick)
      if (past > 1) {
        // A gap where it lies over itself.
        c.globalCompositeOperation = 'destination-out'; c.lineCap = 'butt'; c.lineWidth = thick * 1.2; c.setLineDash([past, rest * 2]); c.stroke(over)
        c.globalCompositeOperation = 'source-over'; c.lineCap = 'round'; c.lineWidth = thick; c.stroke(over)
        c.globalCompositeOperation = 'source-atop'; write(said, begin, run, cut - thick, cut + Math.min(past, half))
        c.font = clear
        write(calm, cut + half + thick * 1.75 - (1 - Math.min(1, Math.max(0, (past - half) / Math.max(1, rest - half)))) * w * 0.42, 1e9, cut + half, cut + past)
      }
    }
    const sized = new ResizeObserver(fit); sized.observe(root); fit()
    void document.fonts.ready.then(fit)
    const stop = still ? () => {} : whileSeen(root, paint)
    return () => { stop(); sized.disconnect() }
  }, [])
  return (
    <div ref={box} aria-hidden className="ribbon">
      <canvas ref={sheet} className="ribbon-sheet" />
      <span className="ribbon-puff"><Puff mood="hearing" size={96} /></span>
    </div>
  )
}
