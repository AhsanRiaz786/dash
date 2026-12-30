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
  // The last bit of the first part. The words on the second part begin there, so that no letter is lost where the two meet.
  const ends = [[x, y + r * 0.62], [x + r * 1.5, y + r * 0.62], [x + r * 1.35, y - r * 1.36], [x, y - r * 1.36]], at = 0.7
  const between = (a: number[], b: number[]) => [a[0] + (b[0] - a[0]) * at, a[1] + (b[1] - a[1]) * at], pair = (a: number[]) => `${n(a[0])} ${n(a[1])}`
  const [a, b, c] = [0, 1, 2].map(i => between(ends[i], ends[i + 1])), [d, e] = [between(a, b), between(b, c)], tail = `M${pair(between(d, e))}C${pair(e)} ${pair(c)} ${pair(ends[3])}`
  return [first, top + rest, first + rest, tail + rest]
}

/** A thick line with everything that is said on it. It passes the puff, and one clear sentence comes out. */
export function Ribbon() {
  const box = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const root = box.current!, all = (name: string) => [...root.querySelectorAll<SVGPathElement>(name)], under = all('.ribbon-under'), over = all('.ribbon-over'), [wayIn, wayOut, early, late] = all('.ribbon-way')
    const noise = [...root.querySelectorAll('.ribbon-noise textPath')], calm = root.querySelector('.ribbon-clear textPath')!, [left, right] = root.querySelectorAll('rect'), still = isStill()
    let rest = 1, cut = 1, lead = 0, w = 1, h = 1, thick = 1, half = 0, run = 1, shown = still ? 1 : 0
    const fit = () => {
      w = root.clientWidth; h = root.clientHeight; thick = Math.min(66, Math.max(27, w * 0.046))
      root.style.setProperty('--thick', `${thick}px`)
      const [first, second, whole, tailed] = way(w, h, thick)
      early.setAttribute('d', whole); late.setAttribute('d', tailed)
      for (const line of [wayIn, ...under]) line.setAttribute('d', first)
      for (const line of [wayOut, ...over]) line.setAttribute('d', second)
      cut = wayIn.getTotalLength(); rest = wayOut.getTotalLength(); lead = late.getTotalLength() - rest
      calm.textContent = w < 700 ? SHORT : CLEAR
      for (const [rect, x] of [[left, 0], [right, w * MID]] as const) { rect.setAttribute('x', n(x)); rect.setAttribute('y', '-200'); rect.setAttribute('width', n(w * (x ? 1 - MID : MID))); rect.setAttribute('height', n(h + 400)) }
      let low = 0, high = rest
      for (let i = 0; i < 18; i++) { const mid = (low + high) / 2; if (mid < rest * 0.3 || wayOut.getPointAtLength(mid).x < w * MID) low = mid; else high = mid }
      half = low
      run = (noise[0].parentElement as unknown as SVGTextElement).getComputedTextLength() / 3 || 1
      if (still) paint(0)
    }
    const paint = (now: number) => {
      const at = root.getBoundingClientRect(), goal = still ? 1 : Math.min(1, Math.max(0, (innerHeight * 0.98 - at.top) / (innerHeight * 0.5 + at.height * 0.5)))
      shown += (goal - shown) * (still ? 1 : 0.12)
      const front = shown * (cut + rest), past = Math.max(0, front - cut)
      for (const line of under) line.style.strokeDasharray = `${n(Math.min(front, cut))} ${n(cut * 2)}`
      for (const line of over) { line.style.strokeDasharray = `${n(past)} ${n(rest * 2)}`; line.style.visibility = past > 1 ? '' : 'hidden' }
      root.style.setProperty('--at', Math.min(1, Math.max(0, (past - half + thick) / (thick * 2))).toFixed(3))
      const slide = ((now * 74 + shown * 420) % run) - run
      noise[0].setAttribute('startOffset', n(slide)); noise[1].setAttribute('startOffset', n(slide - cut + lead))
      calm.setAttribute('startOffset', n(half + thick * 1.75 - (1 - Math.min(1, Math.max(0, (past - half) / Math.max(1, rest - half)))) * w * 0.42))
    }
    const sized = new ResizeObserver(fit); sized.observe(root); fit()
    void document.fonts.ready.then(fit)
    const stop = still ? () => {} : whileSeen(root, paint)
    return () => { stop(); sized.disconnect() }
  }, [])
  return (
    <div ref={box} aria-hidden className="ribbon">
      <svg className="ribbon-sheet">
        <defs>
          <path id="ribbon-first" className="ribbon-way" /><path id="ribbon-second" className="ribbon-way" /><path id="ribbon-early" className="ribbon-way" /><path id="ribbon-late" className="ribbon-way" />
          <clipPath id="ribbon-in"><rect /></clipPath><clipPath id="ribbon-out"><rect /></clipPath>
          {['under', 'over'].map(part => <mask key={part} id={`ribbon-${part}`} maskUnits="userSpaceOnUse" x="-200" y="-200" width="4000" height="2000"><path className={`ribbon-line ribbon-cover ribbon-${part}`} /></mask>)}
        </defs>
        <path className="ribbon-line ribbon-under" />
        <g mask="url(#ribbon-under)"><text className="ribbon-noise"><textPath href="#ribbon-early">{SAID.repeat(3)}</textPath></text></g>
        <path className="ribbon-line ribbon-over ribbon-edge" />
        <path className="ribbon-line ribbon-over" />
        <g mask="url(#ribbon-over)">
          <g clipPath="url(#ribbon-in)"><text className="ribbon-noise"><textPath href="#ribbon-late">{SAID.repeat(3)}</textPath></text></g>
          <g clipPath="url(#ribbon-out)"><text className="ribbon-clear"><textPath href="#ribbon-second">{CLEAR}</textPath></text></g>
        </g>
      </svg>
      <span className="ribbon-puff"><Puff mood="hearing" size={96} /></span>
    </div>
  )
}
