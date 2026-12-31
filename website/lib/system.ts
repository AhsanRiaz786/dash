import { useSyncExternalStore } from 'react'

export type System = 'windows' | 'mac'
const never = () => () => {}
// An iPad calls itself a Mac, but has a touch screen.
const look = (): System => (/Mac/.test(navigator.userAgent) && navigator.maxTouchPoints < 2 ? 'mac' : 'windows')

/** What a note to the maker is sorted by. Empty until the page runs in a browser. */
const name = () => {
  const said = navigator.userAgent
  return /iPhone|iPad|Android/.test(said) || (/Mac/.test(said) && navigator.maxTouchPoints > 1) ? 'Phone' : /Mac/.test(said) ? 'Mac' : /Windows/.test(said) ? 'Windows' : 'Other'
}
export const useSystemName = () => useSyncExternalStore(never, name, () => '')

/** The visitor's own computer, so its download comes first. */
export const useSystem = () => useSyncExternalStore(never, look, () => 'windows' as System)
