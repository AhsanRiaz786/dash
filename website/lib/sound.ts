'use client'
import { useSyncExternalStore } from 'react'

// Short, dry sounds, made on the spot. Nothing is loaded, and nothing plays until someone switches them on.
export type Sound = 'touch' | 'press' | 'tick' | 'arrive' | 'land'
const KEY = 'sound', heard = new Set<() => void>()
let on = false, asked = false, room: AudioContext | undefined, noise: AudioBuffer | undefined

const read = () => {
  if (!asked && typeof window !== 'undefined') { asked = true; try { on = localStorage.getItem(KEY) === 'on' } catch { /* private window */ } }
  return on
}
function open() {
  if (!room) {
    room = new AudioContext()
    noise = room.createBuffer(1, room.sampleRate * 0.1, room.sampleRate)
    const data = noise.getChannelData(0)
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1
  }
  if (room.state === 'suspended') void room.resume()
  return room
}
/** One soft knock that slides from one pitch to another. */
function knock(after: number, from: number, to: number, long: number, loud: number) {
  const { currentTime } = room!, at = currentTime + after, tone = room!.createOscillator(), gain = room!.createGain()
  tone.frequency.setValueAtTime(from, at)
  tone.frequency.exponentialRampToValueAtTime(to, at + long)
  gain.gain.setValueAtTime(0.0001, at)
  gain.gain.exponentialRampToValueAtTime(loud, at + 0.004)
  gain.gain.exponentialRampToValueAtTime(0.0001, at + long)
  tone.connect(gain).connect(room!.destination)
  tone.start(at); tone.stop(at + long + 0.02)
}
/** One grain of paper. */
function grain(after: number, pitch: number, long: number, loud: number) {
  const at = room!.currentTime + after, source = room!.createBufferSource(), band = room!.createBiquadFilter(), gain = room!.createGain()
  source.buffer = noise!
  band.type = 'bandpass'; band.frequency.value = pitch; band.Q.value = 1.4
  gain.gain.setValueAtTime(loud, at)
  gain.gain.exponentialRampToValueAtTime(0.0001, at + long)
  source.connect(band).connect(gain).connect(room!.destination)
  source.start(at, Math.random() * 0.05, long)
}
const PLAY: Record<Sound, () => void> = {
  touch: () => grain(0, 3600, 0.016, 0.05),
  press: () => { knock(0, 210, 95, 0.07, 0.16); grain(0, 1700, 0.014, 0.08) },
  tick: () => { grain(0, 2600, 0.014, 0.07); knock(0.015, 520, 540, 0.07, 0.07); knock(0.085, 780, 790, 0.1, 0.06) },
  arrive: () => { knock(0, 392, 396, 0.12, 0.05); knock(0.08, 588, 592, 0.17, 0.045) },
  land: () => { knock(0, 130, 62, 0.16, 0.2); grain(0, 700, 0.03, 0.05) },
}
export function sound(name: Sound) {
  if (!read() || document.hidden || !navigator.userActivation?.hasBeenActive) return
  open()
  PLAY[name]()
}
export function setSound(to: boolean) {
  read()
  on = to
  try { localStorage.setItem(KEY, to ? 'on' : 'off') } catch { /* private window */ }
  if (to) { open(); PLAY.arrive() }
  heard.forEach(tell => tell())
}
export const useSound = () => useSyncExternalStore(tell => { heard.add(tell); return () => { heard.delete(tell) } }, read, () => false)
