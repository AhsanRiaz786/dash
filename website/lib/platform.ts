'use client'
import { useSyncExternalStore } from 'react'

export type System = 'windows' | 'mac'
let chosen: System | null = null
const heard = new Set<() => void>()
const guess = (): System => (/Mac|iPhone|iPad/.test(navigator.userAgent) ? 'mac' : 'windows')

/** The visitor's system. Choosing the other one holds for every page. */
export const useSystem = () => useSyncExternalStore(tell => { heard.add(tell); return () => heard.delete(tell) }, () => chosen ?? guess(), () => 'windows' as System)
export const setSystem = (system: string) => { chosen = system as System; heard.forEach(tell => tell()) }
