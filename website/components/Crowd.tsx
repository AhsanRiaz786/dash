'use client'
import { useEffect, useRef, type RefObject } from 'react'
import { isStill } from '@/lib/motion'
import { covered, need } from '@/lib/ready'
import type { What } from './crowd-scene'

/**
 * Everybody talks at once: speech bubbles that push each other around, and the puff in the middle of them.
 * The scene is fetched after the page is there. Until then, and where it cannot run, `onReady` stays silent and the drawn puff is shown.
 */
type Props = { what?: What; drawn?: RefObject<number>; talking?: boolean; cheers?: number; middle: RefObject<HTMLElement | null>; keep?: RefObject<HTMLElement | null>; onReady: () => void }
export function Crowd({ what = 'voices', drawn, talking = false, cheers = 0, middle, keep, onReady }: Props) {
  const ref = useRef<HTMLCanvasElement>(null), says = useRef({ talking, cheers }), ready = useRef(onReady)
  useEffect(() => { says.current = { talking, cheers }; ready.current = onReady })
  useEffect(() => {
    const canvas = ref.current!
    let stop = () => {}, left = false
    const boxed = (of: HTMLElement) => { const own = canvas.getBoundingClientRect(), box = of.getBoundingClientRect(); return { x: box.left - own.left + box.width / 2, y: box.top - own.top + box.height / 2, w: box.width, h: box.height } }
    const begin = async () => {
      try {
        const { crowd } = await import('./crowd-scene')
        if (left) return
        const end = await crowd(canvas, {
          get drawn() { return drawn?.current ?? 0 }, get talking() { return says.current.talking }, get cheers() { return says.current.cheers },
          middle: () => { const { x, y, w } = boxed(middle.current!); return { x, y, size: w } },
          keep: keep && (() => boxed(keep.current!)),
        }, { what, many: innerWidth > 1000 ? 27 : 15, still: isStill(), theme: () => document.documentElement.dataset.theme ?? '' })
        if (left) { end(); return }
        stop = end
        canvas.dataset.live = ''
        ready.current()
      } catch { /* No graphics card, or an old browser: the drawn puff stays. */ }
    }
    // Made when it is nearly on screen, and in a quiet moment.
    let idle = 0
    const near = new IntersectionObserver(([entry]) => { if (!entry.isIntersecting) return; near.disconnect(); idle = window.requestIdleCallback?.(begin, { timeout: 900 }) ?? window.setTimeout(begin, 250) }, { rootMargin: '900px 0px' })
    // Behind the opening screen it is made at once.
    if (covered()) void begin().then(need()); else near.observe(canvas)
    return () => { left = true; near.disconnect(); window.cancelIdleCallback?.(idle); clearTimeout(idle); stop() }
  }, [what, drawn, middle, keep])
  return <canvas ref={ref} aria-hidden className="crowd" />
}
