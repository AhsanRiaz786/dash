'use client'
import { useSyncExternalStore } from 'react'

/** Counts the answers someone skipped in a row. One answer heard to its end sets it back to none. */
export const LAST = 5

let count = 0, cut = false
const heard = new Set<() => void>()
const met = () => { try { return sessionStorage.getItem('skipped') === 'asked' } catch { return false } }
const set = (next: number) => { count = next; heard.forEach(tell => tell()) }

/** The last one has its answer once in a visit. */
export function skip() {
  cut = true
  if (met()) return set(0)
  set(count + 1)
  if (count === LAST) try { sessionStorage.setItem('skipped', 'asked') } catch { /* private window */ }
}
export const started = () => { cut = false }
export const rested = () => { if (!cut && count) set(0) }
export const forget = () => set(0)
export const useSkips = () => useSyncExternalStore(tell => { heard.add(tell); return () => { heard.delete(tell) } }, () => count, () => 0)
