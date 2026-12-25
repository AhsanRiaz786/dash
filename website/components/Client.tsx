'use client'
import { Moon, Sun } from '@/components/icons'
import { useEffect, useState } from 'react'
import { IconButton } from './ui/Button'
import { Tip } from './ui/Over'

/** One listener for the light that follows the pointer over cards. */
export function PointerLight() {
  useEffect(() => {
    if (!matchMedia('(hover: hover) and (prefers-reduced-motion: no-preference)').matches) return
    let frame = 0
    const move = (event: PointerEvent) => {
      if (frame) return
      frame = requestAnimationFrame(() => {
        frame = 0
        const card = (event.target as Element | null)?.closest?.<HTMLElement>('.lit')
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

export const THEME = `try{var t=localStorage.getItem('theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');document.documentElement.dataset.theme=t}catch(e){}`

/** `bare` leaves out the hint, where a word already stands beside it. */
export function ThemeButton({ bare }: { bare?: boolean }) {
  const [dark, setDark] = useState(false)
  useEffect(() => setDark(document.documentElement.dataset.theme === 'dark'), [])
  const turn = () => {
    const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = next
    try { localStorage.setItem('theme', next) } catch { /* private window: the choice lasts for this page */ }
    setDark(next === 'dark')
  }
  const label = dark ? 'Use light colours' : 'Use dark colours'
  const button = <IconButton icon={dark ? Sun : Moon} label={label} onClick={turn} className="[&>svg]:appear" />
  return bare ? button : <Tip text={label}>{button}</Tip>
}
