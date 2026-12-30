import { useSyncExternalStore } from 'react'

export type System = 'windows' | 'mac'
const never = () => () => {}
// An iPad calls itself a Mac, but has a touch screen.
const look = (): System => (/Mac/.test(navigator.userAgent) && navigator.maxTouchPoints < 2 ? 'mac' : 'windows')

/** The visitor's own computer, so its download comes first. */
export const useSystem = () => useSyncExternalStore(never, look, () => 'windows' as System)
