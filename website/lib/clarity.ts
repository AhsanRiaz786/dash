'use client'
import { useSyncExternalStore } from 'react'
import { CLARITY } from './visits'

export type Choice = 'yes' | 'no' | ''
type Clarity = ((...words: unknown[]) => void) & { q?: unknown[] }
const KEY = 'visits', heard = new Set<() => void>()
let kept: Choice | undefined, loaded = false

const read = (): Choice => {
  if (kept === undefined) { try { const was = localStorage.getItem(KEY); kept = was === 'yes' || was === 'no' ? was : '' } catch { kept = '' } }
  return kept
}

/** Nothing of it is on the page before a yes. Ads are always refused. */
function load() {
  if (loaded || !/^\w+$/.test(CLARITY)) return
  loaded = true
  const page = window as unknown as { clarity?: Clarity }
  const line: Clarity = page.clarity ??= (...words) => { (line.q ??= []).push(words) }
  line('consentv2', { ad_Storage: 'denied', analytics_Storage: 'granted' })
  const script = document.createElement('script')
  script.async = true
  script.src = `https://www.clarity.ms/tag/${CLARITY}`
  document.head.append(script)
}

export function choose(to: 'yes' | 'no') {
  const before = read()
  kept = to
  try { localStorage.setItem(KEY, to) } catch { /* private window: the choice lasts for this page */ }
  if (to === 'yes') load()
  heard.forEach(tell => tell())
  if (to === 'no' && before === 'yes') {
    // Its cookies go, and a fresh page has none of it left.
    (window as unknown as { clarity?: Clarity }).clarity?.('consent', false)
    setTimeout(() => location.reload(), 300)
  }
}
export const start = () => { if (read() === 'yes') load() }
export const useChoice = () => useSyncExternalStore(tell => { heard.add(tell); return () => heard.delete(tell) }, read, () => 'no' as Choice)
