'use client'
import { useSyncExternalStore } from 'react'
import { isStill } from './motion'

/** What can be chosen. `device` follows the computer or phone. */
export const THEMES = [['light', 'Light'], ['dark', 'Dark'], ['device', 'Same as my device'], ['signature', 'Ember'], ['cute', 'Peach Fuzz'], ['festive', 'Fairy Lights'], ['glass', 'Liquid Glass']] as const
export type Theme = (typeof THEMES)[number][0]

/** Runs before the first paint, so the page never shows the wrong colours first. */
export const FIRST = `try{var t=localStorage.getItem('theme');document.documentElement.dataset.theme=t&&t!=='device'?t:matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'}catch(e){}setTimeout(function(){var o=document.getElementById('opening');if(o)o.removeAttribute('data-up')},24000)`

const NIGHT = '(prefers-color-scheme: dark)', heard = new Set<() => void>()
let chosen: Theme | undefined
function read(): Theme {
  if (!chosen) {
    let kept: string | null = null
    try { kept = localStorage.getItem('theme') } catch { /* private window */ }
    chosen = THEMES.find(([id]) => id === kept)?.[0] ?? 'device'
  }
  return chosen
}

/** The new colours grow as a circle from the place that was pressed. */
function show(theme: Theme, from?: { x: number; y: number }) {
  const page = document.documentElement, next = theme === 'device' ? (matchMedia(NIGHT).matches ? 'dark' : 'light') : theme
  if (page.dataset.theme === next) return
  const change = () => { page.dataset.theme = next }
  if (isStill() || !document.startViewTransition) return change()
  const x = from?.x ?? innerWidth / 2, y = from?.y ?? 0, reach = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y))
  page.classList.add('spreading')
  const turn = document.startViewTransition(change)
  turn.ready.then(() => page.animate({ clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${reach}px at ${x}px ${y}px)`] }, { duration: 560, easing: 'cubic-bezier(.65,0,.35,1)', pseudoElement: '::view-transition-new(root)' })).catch(() => {})
  turn.finished.finally(() => page.classList.remove('spreading'))
}

export function choose(theme: Theme, from?: { x: number; y: number }) {
  chosen = theme
  try { localStorage.setItem('theme', theme) } catch { /* private window: the choice lasts for this page */ }
  show(theme, from)
  heard.forEach(tell => tell())
}

const watch = (tell: () => void) => {
  const device = matchMedia(NIGHT), turn = () => { if (read() === 'device') show('device') }
  if (!heard.size) device.addEventListener('change', turn)
  heard.add(tell)
  return () => { heard.delete(tell); if (!heard.size) device.removeEventListener('change', turn) }
}
export const useTheme = () => useSyncExternalStore<Theme>(watch, read, () => 'device')
