'use client'
import { useSyncExternalStore } from 'react'

const QUERY = '(prefers-reduced-motion: reduce)'
const watch = (query: string) => (heard: () => void) => {
  const list = matchMedia(query)
  list.addEventListener('change', heard)
  return () => list.removeEventListener('change', heard)
}
export const isStill = () => matchMedia(QUERY).matches
export const useStill = () => useSyncExternalStore(watch(QUERY), isStill, () => false)
export const useMedia = (query: string) => useSyncExternalStore(watch(query), () => matchMedia(query).matches, () => false)

/** Things that glide from one place to another. */
export const GLIDE = { type: 'spring', stiffness: 520, damping: 42, mass: 0.65 } as const
export const SOFT = { type: 'spring', stiffness: 260, damping: 30, mass: 0.8 } as const

/** Calls back once per frame at most, while the page scrolls and the element is near the screen. */
export function whileScrolling(element: Element, tell: (box: DOMRect) => void) {
  let frame = 0
  const look = () => { frame = 0; tell(element.getBoundingClientRect()) }
  const ask = () => { frame ||= requestAnimationFrame(look) }
  const seen = new IntersectionObserver(([entry]) => {
    removeEventListener('scroll', ask)
    if (entry.isIntersecting) { addEventListener('scroll', ask, { passive: true }); ask() }
  }, { rootMargin: '10% 0px' })
  seen.observe(element)
  addEventListener('resize', ask)
  return () => { seen.disconnect(); removeEventListener('scroll', ask); removeEventListener('resize', ask); cancelAnimationFrame(frame) }
}

/** Tells once, when the element first comes into view. */
export function onceSeen(element: Element, tell: () => void, margin = '0px 0px -9% 0px') {
  // Several reports can come at once, and a jump can pass the element without ever showing it.
  const seen = new IntersectionObserver(reports => {
    if (!reports.some(report => report.isIntersecting || report.boundingClientRect.bottom < 0)) return
    seen.disconnect()
    tell()
  }, { rootMargin: margin })
  seen.observe(element)
  return () => seen.disconnect()
}
