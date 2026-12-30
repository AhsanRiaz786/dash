'use client'
import { useEffect, useRef, type CSSProperties } from 'react'
import { isStill, whileScrolling } from '@/lib/motion'

/** The name, as wide as the page. Its letters come up with the scroll, and grow heavy near the pointer. */
export function FootMark() {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const box = ref.current!, letters = [...box.querySelectorAll<HTMLElement>('i')]
    if (isStill()) return
    box.style.setProperty('--up', '0')
    const stop = whileScrolling(box, at => box.style.setProperty('--up', Math.min(1, Math.max(0, (innerHeight - at.top) / (at.height * 0.94))).toFixed(3)))
    if (!matchMedia('(hover: hover) and (pointer: fine)').matches) return stop
    const heavy = letters.map(() => 500), goal = letters.map(() => 500)
    let frame = 0
    const step = () => {
      let far = 0
      letters.forEach((letter, i) => { heavy[i] += (goal[i] - heavy[i]) * 0.12; far = Math.max(far, Math.abs(goal[i] - heavy[i])); letter.style.fontVariationSettings = `'wght' ${heavy[i].toFixed(0)}` })
      frame = far > 1 ? requestAnimationFrame(step) : 0
    }
    const look = (event: PointerEvent) => {
      const inside = event.type === 'pointermove'
      letters.forEach((letter, i) => { const at = letter.getBoundingClientRect(), off = Math.abs(event.clientX - at.left - at.width / 2) / (at.width * 1.25); goal[i] = inside ? 500 + 300 * Math.max(0, 1 - off) - 170 * Math.min(1, Math.max(0, off - 1)) : 500 })
      frame ||= requestAnimationFrame(step)
    }
    box.addEventListener('pointermove', look); box.addEventListener('pointerleave', look)
    return () => { stop(); cancelAnimationFrame(frame); box.removeEventListener('pointermove', look); box.removeEventListener('pointerleave', look) }
  }, [])
  return <div ref={ref} aria-hidden className="foot-mark">{[...'Dash'].map((letter, i) => <span key={i}><i style={{ '--i': i } as CSSProperties}>{letter}</i></span>)}</div>
}
