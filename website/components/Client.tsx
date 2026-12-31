'use client'
import { usePathname } from 'next/navigation'
import { useEffect, useLayoutEffect, useRef } from 'react'
import { isStill } from '@/lib/motion'
import { settleSound, wake } from '@/lib/sound'
import { useTheme } from '@/lib/theme'

const useEarly = typeof window === 'undefined' ? useEffect : useLayoutEffect

/** One listener for the light that follows the pointer over cards. */
export function PointerLight() {
  useEffect(() => {
    if (!matchMedia('(hover: hover) and (prefers-reduced-motion: no-preference)').matches) return
    let frame = 0
    const move = (event: PointerEvent) => {
      if (frame) return
      frame = requestAnimationFrame(() => {
        frame = 0
        const card = (event.target as Element | null)?.closest?.<HTMLElement>('.get, .card, .lit')
        if (!card) return
        const box = card.getBoundingClientRect()
        card.style.setProperty('--mx', `${event.clientX - box.left}px`)
        card.style.setProperty('--my', `${event.clientY - box.top}px`)
      })
    }
    document.addEventListener('pointermove', move, { passive: true })
    return () => { document.removeEventListener('pointermove', move); cancelAnimationFrame(frame) }
  }, [])
  return null
}

/** Starts the sound of the page at the first press or key. Buttons stay silent. */
export function Sounds() {
  useEffect(() => {
    const GESTURES = ['pointerdown', 'pointerup', 'keydown'] as const, sleep = () => GESTURES.forEach(name => document.removeEventListener(name, begin, true))
    // The button starts them by itself. Otherwise its first press would switch off what it has just begun.
    const begin = (event: Event) => { if (!(event.target as Element | null)?.closest?.('[data-sound]') && wake()) sleep() }
    GESTURES.forEach(name => document.addEventListener(name, begin, { capture: true, passive: true }))
    document.addEventListener('visibilitychange', settleSound)
    return () => { sleep(); document.removeEventListener('visibilitychange', settleSound) }
  }, [])
  return null
}

/** Moving water behind the glass theme. It is fetched only when somebody chooses that theme. Without it four still drops remain. */
export function Water() {
  const theme = useTheme(), canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    if (theme !== 'glass' || isStill()) return
    let end: (() => void) | undefined, gone = false
    import('@/lib/pond').then(({ water }) => { if (!gone && canvas.current) end = water(canvas.current) }).catch(() => {})
    const element = canvas.current
    return () => { gone = true; end?.(); if (element) element.dataset.on = '' }
  }, [theme])
  return <div aria-hidden className="drops"><i /><i /><i /><i /><canvas ref={canvas} /></div>
}

/** Marks the moment between two pages, for the words that leave and those that come. */
export function PageChange() {
  const path = usePathname()
  useEarly(() => { delete document.documentElement.dataset.leaving }, [path])
  useEffect(() => {
    let timer = 0
    const press = (event: MouseEvent) => {
      const link = (event.target as Element | null)?.closest?.('a')
      if (!link || event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || link.target || link.origin !== location.origin || link.pathname === location.pathname || /\.\w+$/.test(link.pathname)) return
      Object.assign(document.documentElement.dataset, { leaving: '', moved: '' })
      clearTimeout(timer)
      timer = window.setTimeout(() => { delete document.documentElement.dataset.leaving }, 900)
    }
    document.addEventListener('click', press, true)
    return () => { document.removeEventListener('click', press, true); clearTimeout(timer) }
  }, [])
  return null
}
