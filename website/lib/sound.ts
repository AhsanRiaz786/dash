'use client'
import { useSyncExternalStore } from 'react'

// Every sound of the page is made here, in the browser, so nothing is downloaded for it. A browser allows sound
// after the first press or key, so that is when it begins. The button at the top switches it off for good.
export type Sound = 'arrive' | 'rush' | 'slam' | 'pop' | 'dust' | 'gather' | 'land' | 'flood' | 'page'
type State = 'on' | 'waits' | 'off'
const KEY = 'sound', heard = new Set<() => void>(), BED = 12
let wanted: boolean | undefined, awake = false, hushed = 0, moved = 0, dark = -1, afraid = 0
let room: AudioContext | undefined, out: GainNode, noise: AudioBuffer, bedTone: BiquadFilterNode, air: GainNode, airTone: BiquadFilterNode, fear: GainNode, music: GainNode

const wants = () => {
  if (wanted === undefined) {
    let kept: string | null = null
    try { kept = localStorage.getItem(KEY) } catch { /* private window */ }
    wanted = kept ? kept === 'on' : !matchMedia('(prefers-reduced-motion: reduce)').matches
  }
  return wanted
}
const tellAll = () => heard.forEach(tell => tell())
const ready = () => awake && wanted && !hushed && !document.hidden

/** The way of a value over time: a start, and then where it is after so many seconds. */
function curve(value: AudioParam, at: number, start: number, ...points: [number, number][]) {
  value.setValueAtTime(start, at)
  for (const [after, to] of points) value.exponentialRampToValueAtTime(to, at + after)
}
/** One note that may slide from one pitch to another. */
function note(after: number, from: number, to: number, long: number, loud: number, type: OscillatorType = 'sine', soft = 0.004, on: BaseAudioContext = room!, into: AudioNode = out) {
  const at = on.currentTime + after, tone = on.createOscillator(), gain = on.createGain()
  tone.type = type
  curve(tone.frequency, at, from, [long, to])
  curve(gain.gain, at, 0.0001, [soft, loud], [long, 0.0001])
  tone.connect(gain).connect(into)
  tone.start(at); tone.stop(at + long + 0.02)
}
/** Air that goes by: noise through a filter that moves. */
function wind(after: number, long: number, loud: number, peak: number, pitch: [number, number, number], narrow = 0.9) {
  const at = room!.currentTime + after, source = room!.createBufferSource(), band = room!.createBiquadFilter(), gain = room!.createGain()
  source.buffer = noise; source.loop = true
  band.type = 'bandpass'; band.Q.value = narrow
  curve(band.frequency, at, pitch[0], [long * peak, pitch[1]], [long, pitch[2]])
  curve(gain.gain, at, 0.0001, [long * peak, loud], [long, 0.0001])
  source.connect(band).connect(gain).connect(out)
  source.start(at, Math.random()); source.stop(at + long + 0.02)
}
/** Many small grains from one source, thinner and thinner. */
function grains(long: number, many: number, loud: number, pitch: number) {
  const at = room!.currentTime, source = room!.createBufferSource(), high = room!.createBiquadFilter(), gain = room!.createGain()
  source.buffer = noise; source.loop = true
  high.type = 'highpass'; high.frequency.value = pitch
  gain.gain.setValueAtTime(0, at)
  for (let i = 0; i < many; i++) {
    const t = at + long * (i / many) ** 1.5 + Math.random() * 0.02
    gain.gain.setValueAtTime(loud * (1 - i / many) * (0.35 + Math.random() * 0.65), t)
    gain.gain.setTargetAtTime(0, t + 0.002, 0.007)
  }
  source.connect(high).connect(gain).connect(out)
  source.start(at); source.stop(at + long + 0.2)
}
const PLAY: Record<Sound, () => void> = {
  arrive: () => { note(0, 440, 440, 0.28, 0.055); note(0.08, 659.3, 659.3, 0.4, 0.05) },
  rush: () => { wind(0, 1.1, 0.2, 0.45, [240, 2100, 420]); note(0, 68, 44, 0.9, 0.12, 'sine', 0.2) },
  slam: () => { note(0, 110, 36, 0.7, 0.42); wind(0, 0.45, 0.2, 0.06, [900, 420, 120], 0.6); note(0, 233, 220, 1.3, 0.04, 'triangle', 0.02); note(0, 247, 233, 1.3, 0.04, 'triangle', 0.02) },
  pop: () => { const pitch = 260 + Math.random() * 240; note(0, pitch * 1.7, pitch, 0.09, 0.1); note(0.012, pitch * 3, pitch * 2, 0.05, 0.03) },
  dust: () => { grains(1.5, 60, 0.2, 3400); wind(0, 1.4, 0.09, 0.12, [2600, 1500, 380]); note(0, 294, 140, 0.9, 0.05, 'sine', 0.05) },
  gather: () => { wind(0, 0.95, 0.15, 0.86, [360, 2700, 1800]); note(0, 147, 294, 0.95, 0.05, 'sine', 0.7) },
  land: () => { note(0, 120, 55, 0.26, 0.26); wind(0, 0.05, 0.1, 0.1, [700, 900, 500]);[293.7, 440, 587.3, 740].forEach((pitch, i) => note(0.05 + i * 0.05, pitch, pitch, 1.5, 0.045)) },
  flood: () => { wind(0, 0.85, 0.17, 0.5, [170, 950, 260], 0.7); note(0, 62, 98, 0.8, 0.14, 'sine', 0.35) },
  page: () => { wind(0, 0.6, 0.15, 0.35, [420, 2300, 700]); note(0, 196, 147, 0.4, 0.06, 'sine', 0.05) },
}

/** The quiet chords under the page. They are worked out once, beside the page, and then only repeat. */
function drawn() {
  // Two rounds are drawn and only the second one is played: it already holds the end of the round before it.
  const draw = new OfflineAudioContext(2, BED * 2 * 24000, 24000), left = draw.createStereoPanner(), right = draw.createStereoPanner()
  left.pan.value = -0.45; right.pan.value = 0.45
  left.connect(draw.destination); right.connect(draw.destination)
  const CHORDS = [[73.4, 146.8, 220, 277.2, 329.6], [61.7, 123.5, 185, 220, 293.7], [98, 146.8, 246.9, 293.7, 370]], BELLS = [[1.2, 740], [2.9, 987.8], [5.3, 587.3], [6.7, 880], [9.1, 659.3], [10.4, 880]]
  for (const round of [0, BED]) {
    CHORDS.forEach((chord, i) => chord.forEach((pitch, n) => {
      for (const [side, off] of [[left, 0.998], [right, 1.002]] as const) note(round + i * 4, pitch * off, pitch * off, 6.4, n ? 0.03 : 0.055, n ? 'triangle' : 'sine', 2.4, draw, side)
    }))
    BELLS.forEach(([at, pitch], i) => note(round + at, pitch, pitch, 2.6, 0.013, 'sine', 0.03, draw, i % 2 ? left : right))
  }
  return draw.startRendering()
}
let chords: Promise<AudioBuffer> | undefined
/** Works the chords out ahead of time, so that they are there at the first press. */
export const tune = async () => { if (wants()) await (chords ??= drawn()) }
export const waits = () => !awake && wants()
async function bed() {
  const source = room!.createBufferSource(), gain = room!.createGain()
  source.buffer = await (chords ??= drawn())
  source.loop = true; source.loopStart = BED; source.loopEnd = BED * 2
  gain.gain.setValueAtTime(0.0001, room!.currentTime)
  gain.gain.exponentialRampToValueAtTime(2, room!.currentTime + 0.9)
  source.connect(gain).connect(bedTone)
  source.start(0, BED)
}
function build() {
  room = new AudioContext({ latencyHint: 'interactive' })
  noise = room.createBuffer(1, room.sampleRate * 2, room.sampleRate)
  const data = noise.getChannelData(0)
  for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1
  const guard = room.createDynamicsCompressor()
  guard.threshold.value = -14; guard.ratio.value = 6
  out = room.createGain(); out.gain.value = 0
  out.connect(guard).connect(room.destination)
  bedTone = room.createBiquadFilter(); bedTone.type = 'lowpass'; bedTone.frequency.value = 1900
  music = room.createGain(); bedTone.connect(music).connect(out)
  airTone = room.createBiquadFilter(); airTone.type = 'bandpass'; airTone.Q.value = 0.8; airTone.frequency.value = 400
  air = room.createGain(); air.gain.value = 0
  const blow = room.createBufferSource()
  blow.buffer = noise; blow.loop = true
  blow.connect(airTone).connect(air).connect(out); blow.start()
  // Low notes that rub against each other. They are only let in for the warning.
  fear = room.createGain(); fear.gain.value = 0; fear.connect(out)
  for (const [pitch, loud] of [[55, 0.5], [58.3, 0.4], [110, 0.22], [116.5, 0.2], [174.6, 0.07]]) {
    const tone = room.createOscillator(), gain = room.createGain()
    tone.type = 'triangle'; tone.frequency.value = pitch; gain.gain.value = loud
    tone.connect(gain).connect(fear); tone.start()
  }
  bed().catch(() => { /* the other sounds go on without it */ })
}
const fade = (to: number, slow: number) => { out.gain.cancelScheduledValues(room!.currentTime); out.gain.setTargetAtTime(to, room!.currentTime, slow) }
let resting = 0
/** Loud, silent or asleep, as the button, the film and the tab ask for it. */
function settle() {
  if (!room) return
  clearTimeout(resting)
  if (wanted && !hushed && !document.hidden) { void room.resume(); fade(1, 0.08) }
  else { fade(0, 0.05); resting = window.setTimeout(() => { void room?.suspend() }, 300) }
}

/** Begins at the first press or key. Tells whether it did. */
export function wake() {
  if (awake || !wants() || !navigator.userActivation?.isActive) return awake
  if (!room) build()
  void room!.resume().then(() => { if (awake) return; awake = true; settle(); tellAll() })
  return true
}
export function sound(name: Sound) {
  if (!ready() || !room) return
  PLAY[name]()
}
/** The air while the page moves. It follows the speed and is gone when the page stands still. */
export function breeze(speed: number) {
  if (!ready() || !room || performance.now() - moved < 40) return
  moved = performance.now()
  const now = room.currentTime, much = Math.min(1, speed / 4)
  air.gain.cancelScheduledValues(now); airTone.frequency.cancelScheduledValues(now)
  air.gain.setTargetAtTime(0.085 * much, now, 0.05); airTone.frequency.setTargetAtTime(300 + 1100 * much, now, 0.08)
  air.gain.setTargetAtTime(0, now + 0.12, 0.16)
}
/** 0 is the open sound of the page, 1 is muffled, for the bad moments of the story. */
export function mood(to: number) {
  if (!awake || !room || Math.abs(to - dark) < 0.04) return
  dark = to
  bedTone.frequency.setTargetAtTime(1900 * (1 - to) + 260 * to, room.currentTime, 0.12)
}
/** The tension under the warning, 0 to 1. */
export function dread(to: number) {
  if (!awake || !room || Math.abs(to - afraid) < 0.03 && to) return
  if (to === afraid) return
  afraid = to
  fear.gain.setTargetAtTime(to * 0.2, room.currentTime, 0.25)
}
/** The music stops at once, and comes back as softly as it was. */
export function silence(to: boolean) {
  if (!room) return
  const now = room.currentTime
  music.gain.cancelScheduledValues(now)
  if (to) music.gain.setTargetAtTime(0, now, 0.012); else music.gain.setTargetAtTime(1, now, 0.35)
}
/** One letter that is typed: heard, and felt on a phone. */
export function click(hard: boolean) {
  if (!ready()) return
  const pitch = (hard ? 118 : 188) * (0.95 + Math.random() * 0.1)
  note(0, pitch * 1.5, pitch, hard ? 0.09 : 0.05, hard ? 0.26 : 0.16, 'triangle', 0.002)
  wind(0, 0.022, hard ? 0.22 : 0.15, 0.1, [2100, 2500, 1500])
  navigator.vibrate?.(hard ? 22 : 9)
}
/** Plays each mark of a scene when the scroll goes past it. Only the last one, after a jump. */
export function marks(list: [at: number, name: Sound][]) {
  let past = -1
  return (p: number) => {
    let count = 0
    while (count < list.length && p > list[count][0]) count++
    if (past >= 0 && count > past) sound(list[count - 1][1])
    past = count
  }
}
/** Silence while a film speaks. */
export function hush() { hushed++; settle(); return () => { hushed--; settle() } }
export const settleSound = settle
export function setSound(to: boolean) {
  wanted = to
  try { localStorage.setItem(KEY, to ? 'on' : 'off') } catch { /* private window */ }
  if (to && !awake) wake(); else settle()
  if (to) setTimeout(() => sound('arrive'), 60)
  tellAll()
}
const state = (): State => (wants() ? awake ? 'on' : 'waits' : 'off')
export const useSound = () => useSyncExternalStore<State>(tell => { heard.add(tell); return () => { heard.delete(tell) } }, state, () => 'waits')
