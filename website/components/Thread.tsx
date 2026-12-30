'use client'
import { useEffect, useRef } from 'react'
import { isStill, whileScrolling } from '@/lib/motion'

type Way = (w: number, h: number) => string
const n = (value: number) => value.toFixed(1)
const WAYS: Record<string, Way> = {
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
