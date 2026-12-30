'use client'
import { useEffect, useRef } from 'react'
import { isStill, whileScrolling } from '@/lib/motion'

type Way = (w: number, h: number) => string
const n = (value: number) => value.toFixed(1)
/** A voice, drawn as a wave that calms down while it runs to the right. */
const voice = (x0: number, x1: number, y: number, tall: number, waves: number) => {
  const steps = waves * 2, step = (x1 - x0) / steps
  return Array.from({ length: steps }, (_, i) => { const x = x0 + i * step, high = tall * (1 - i / steps) ** 1.25 * (i % 2 ? 1 : -1); return `C${n(x + step * 0.36)} ${n(y + high)} ${n(x + step * 0.64)} ${n(y + high)} ${n(x + step)} ${n(y)}` }).join('')
}
const WAYS: Record<string, Way> = {
  /** Someone speaks, and it ends as a tick. */
  said: (w, h) => { const y = h * 0.52, end = w * 0.8, s = Math.min(w * 0.06, 74); return `M-40 ${n(y)}${voice(-40, w * 0.56, y, h * 0.62, 5)}C${n(w * 0.66)} ${n(y)} ${n(end - s * 2.6)} ${n(y - s * 0.4)} ${n(end - s)} ${n(y)}L${n(end)} ${n(y + s)}L${n(end + s * 2.1)} ${n(y - s * 1.3)}` },
  /** Comes in at the top, turns once around itself and leaves at the bottom. */
  loop: (w, h) => { const r = Math.min(w * 0.13, h * 0.24), x = w * 0.8, y = h * 0.42; return `M${n(w + 40)} ${n(h * 0.06)}C${n(x + r)} ${n(h * 0.04)} ${n(x + r * 1.7)} ${n(y + r)} ${n(x)} ${n(y + r)}S${n(x - r * 1.5)} ${n(y - r)} ${n(x)} ${n(y - r)}S${n(x + r * 1.3)} ${n(y + r * 1.9)} ${n(x - r * 1.4)} ${n(y + r * 1.7)}S${n(w * 0.2)} ${n(h * 0.72)} -40 ${n(h * 0.94)}` },
}

/** One thick line that draws itself while the page scrolls. It lies behind the words of its section. */
export function Thread({ way, className = '' }: { way: keyof typeof WAYS; className?: string }) {
  const ref = useRef<SVGSVGElement>(null)
  useEffect(() => {
    const picture = ref.current!, path = picture.querySelector('path')!
    let long = 1
    const fit = () => {
      const { clientWidth: w, clientHeight: h } = picture
      path.setAttribute('d', WAYS[way](w, h))
      long = path.getTotalLength()
      path.style.strokeDasharray = isStill() ? '' : `${long}`
    }
    const sized = new ResizeObserver(fit)
    sized.observe(picture)
    fit()
    if (isStill()) return () => sized.disconnect()
    path.style.strokeDashoffset = `${long}`
    // Finished when the section stands in the middle, so nobody scrolls past half a line.
    const stop = whileScrolling(picture, box => { const share = Math.min(1, Math.max(0, (innerHeight * 0.96 - box.top) / (innerHeight * 0.42 + box.height * 0.6))); path.style.strokeDashoffset = `${long * (1 - share)}` })
    return () => { stop(); sized.disconnect() }
  }, [way])
  return <svg ref={ref} aria-hidden className={`thread ${className}`}><path /></svg>
}
