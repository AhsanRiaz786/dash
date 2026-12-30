import { siApple } from 'simple-icons'
import { OUTER } from '@/components/puff-shapes'

type Brush = CanvasRenderingContext2D
export type Paint = (c: Brush) => void
/* Every shape is drawn once on a square of 400, in white, and the dust takes its places from it. */
const box = (c: Brush, x: number, y: number, w: number, h: number, r: number) => { c.beginPath(); c.roundRect(x, y, w, h, r) }
const line = (c: Brush, wide: number, ...points: number[]) => { c.lineWidth = wide; c.beginPath(); for (let i = 0; i < points.length; i += 2) c.lineTo(points[i], points[i + 1]); c.stroke() }
const say = (text: string, size: number): Paint => c => { c.font = `600 ${size}px "Host Grotesk Variable", sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, 200, 210) }
const bars: Paint = c => [70, 150, 250, 120, 320, 210, 290, 140, 230, 90].forEach((tall, i) => { box(c, 24 + i * 36, 200 - tall / 2, 20, tall, 10); c.fill() })
const tick: Paint = c => line(c, 44, 70, 214, 162, 306, 334, 108)
const logo = (path: string, size: number): Paint => c => { const k = 320 / size; c.translate(40, 40); c.scale(k, k); c.fill(new Path2D(path)) }
const question: Paint = c => { box(c, 40, 60, 320, 230, 56); c.moveTo(110, 280); c.lineTo(110, 356); c.lineTo(192, 288); c.fill(); c.globalCompositeOperation = 'destination-out'; c.font = '700 190px "Host Grotesk Variable", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('?', 200, 184) }
const tasks: Paint = c => [90, 200, 310].forEach((y, i) => { box(c, 40, y - 32, 64, 64, 18); c.fill(); box(c, 136, y - 13, [224, 150, 190][i], 26, 13); c.fill(); c.globalCompositeOperation = 'destination-out'; line(c, 10, 56, y + 1, 68, y + 13, 89, y - 12); c.globalCompositeOperation = 'source-over' })
const laptop: Paint = c => { c.lineWidth = 16; box(c, 66, 74, 268, 188, 20); c.stroke(); box(c, 26, 282, 348, 28, 14); c.fill(); [40, 84, 118, 70, 100, 46].forEach((tall, i) => { box(c, 116 + i * 30, 168 - tall / 2, 16, tall, 8); c.fill() }) }
const lock: Paint = c => { c.lineWidth = 30; c.beginPath(); c.arc(200, 150, 70, Math.PI, 0); c.lineTo(270, 200); c.moveTo(130, 150); c.lineTo(130, 200); c.stroke(); box(c, 86, 184, 228, 172, 34); c.fill(); c.globalCompositeOperation = 'destination-out'; c.beginPath(); c.arc(200, 256, 22, 0, 7); c.fill(); line(c, 16, 200, 262, 200, 306) }
const down: Paint = c => { line(c, 40, 200, 56, 200, 244); line(c, 40, 112, 164, 200, 252, 288, 164); box(c, 60, 312, 280, 38, 19); c.fill() }
const panes: Paint = c => [[48, 48], [208, 48], [48, 208], [208, 208]].forEach(([x, y]) => { box(c, x, y, 144, 144, 5); c.fill() })

/** What the dust becomes on each page. It says the same as the page does. */
export const SHAPES = {
  features: [bars, question, tasks],
  practice: [say('um…', 190), bars, tick],
  privacy: [bars, laptop, lock],
  download: [down, panes, logo(siApple.path, 24)],
  setup: [say('1', 380), say('2', 380), say('3', 380), say('4', 380), say('5', 380), tick],
  questions: [say('?', 420), question, tick],
  news: [say('New', 200), logo(OUTER, 256), tasks],
} satisfies Record<string, Paint[]>
export type Shape = keyof typeof SHAPES
