'use client'
import { useEffect, useRef, type ReactNode } from 'react'
import { isStill, whileScrolling } from '@/lib/motion'

/**
 * Gives the layers inside it depth. A layer sets `data-depth` with two style numbers:
 * --depth, how far it lags behind the scroll, and --reach, how many pixels it follows the pointer.
 */
export function Parallax({ children, className = '', id }: { children: ReactNode; className?: string; id?: string }) {
  const ref = useRef<HTMLElement>(null)
  useEffect(() => {
    const stage = ref.current
    if (!stage || isStill()) return
    const mouse = matchMedia('(hover: hover) and (pointer: fine)').matches
    const share = matchMedia('(min-width: 768px)').matches ? 1 : 0.35
    const stop = whileScrolling(stage, box => stage.style.setProperty('--sy', String(Math.round(-box.top * share * 10) / 10)))
    let frame = 0, x = 0, y = 0, atX = 0, atY = 0
    const step = () => {
      atX += (x - atX) * 0.09
      atY += (y - atY) * 0.09
      stage.style.setProperty('--px', atX.toFixed(3))
      stage.style.setProperty('--py', atY.toFixed(3))
      frame = Math.abs(x - atX) + Math.abs(y - atY) > 0.004 ? requestAnimationFrame(step) : 0
    }
    const move = (event: PointerEvent) => {
      x = (event.clientX / innerWidth) * 2 - 1
      y = (event.clientY / innerHeight) * 2 - 1
      frame ||= requestAnimationFrame(step)
    }
    if (mouse) stage.addEventListener('pointermove', move)
    return () => { stop(); stage.removeEventListener('pointermove', move); cancelAnimationFrame(frame) }
  }, [])
  return <section ref={ref} id={id} className={className}>{children}</section>
}
