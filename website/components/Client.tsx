'use client'
import { usePathname } from 'next/navigation'
import { useEffect, useLayoutEffect } from 'react'
import { sound } from '@/lib/sound'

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

/** One listener for the small sounds under the pointer. They stay silent until someone switches them on. */
export function Sounds() {
  useEffect(() => {
    const PRESSABLE = 'a, button, [role="radio"], [role="switch"], [role="tab"], label'
    let last: Element | null = null
    const over = (event: PointerEvent) => {
      const now = event.pointerType === 'mouse' ? (event.target as Element | null)?.closest?.(PRESSABLE) ?? null : null
      if (now && now !== last) sound('touch')
      last = now
    }
    const press = (event: MouseEvent) => {
      const now = (event.target as Element | null)?.closest?.(PRESSABLE)
      if (now && !now.closest('[data-quiet]')) sound(now.matches('[role="checkbox"], [role="switch"], [aria-pressed]') ? 'tick' : 'press')
    }
    document.addEventListener('pointerover', over, { passive: true }); document.addEventListener('click', press)
    return () => { document.removeEventListener('pointerover', over); document.removeEventListener('click', press) }
  }, [])
  return null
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
