'use client'
import { useEffect, useState, useSyncExternalStore } from 'react'
import { whenOpen } from './ready'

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

/** Tells once, when the element first comes into view. Behind the opening screen nothing counts as seen. */
export function onceSeen(element: Element, tell: () => void, margin = '0px 0px -9% 0px') {
  // Several reports can come at once, and a jump can pass the element without ever showing it.
  const seen = new IntersectionObserver(reports => {
    if (!reports.some(report => report.isIntersecting || report.boundingClientRect.bottom < 0)) return
    seen.disconnect()
    tell()
  }, { rootMargin: margin })
  let left = false
  void whenOpen().then(() => { if (!left) seen.observe(element) })
  return () => { left = true; seen.disconnect() }
}

/** Keeps what was pressed under the finger while something above it folds away. A scroll of one's own ends it. */
export function hold(element: Element) {
  const top = element.getBoundingClientRect().top, end = performance.now() + 420
  let mine = true
  const letGo = () => { mine = false }
  addEventListener('wheel', letGo, { passive: true, once: true })
  addEventListener('touchmove', letGo, { passive: true, once: true })
  const step = () => {
    if (!mine || !element.isConnected) return
    const off = element.getBoundingClientRect().top - top
    if (Math.abs(off) > 0.5) scrollBy({ top: off, behavior: 'instant' })
    if (performance.now() < end) requestAnimationFrame(step)
    else { removeEventListener('wheel', letGo); removeEventListener('touchmove', letGo) }
  }
  requestAnimationFrame(step)
}

/** Which of these parts of the page is being read. */
export function useWhere(ids: string[]) {
  const [at, setAt] = useState(ids[0]), key = ids.join(' ')
  useEffect(() => {
    const seen = new IntersectionObserver(all => all.forEach(one => one.isIntersecting && setAt(one.target.id)), { rootMargin: '-15% 0px -70% 0px' })
    key.split(' ').forEach(id => { const part = document.getElementById(id); if (part) seen.observe(part) })
    return () => seen.disconnect()
  }, [key])
  return at
}
