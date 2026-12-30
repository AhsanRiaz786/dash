'use client'
import { useSyncExternalStore } from 'react'

// Every sound of the page is made here, in the browser, so nothing is downloaded for it. A browser allows sound
// after the first press or key, so that is when it begins. The button at the top switches it off for good.
export type Sound = 'arrive' | 'rush' | 'slam' | 'melt' | 'mend' | 'blink' | 'pop' | 'dust' | 'gather' | 'land' | 'flood'
type State = 'on' | 'waits' | 'off'
const KEY = 'sound', heard = new Set<() => void>(), BED = 12
let wanted: boolean | undefined, awake = false, hushed = 0, dark = -1, afraid = 0
let room: AudioContext | undefined, out: GainNode, bedTone: BiquadFilterNode, fear: GainNode, music: GainNode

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
/** Several notes, one shortly after the other, each struck and left to ring. */
const strum = (pitches: number[], gap: number, long: number, loud: number, type: OscillatorType = 'sine') => pitches.forEach((pitch, i) => note(i * gap, pitch, pitch, long, loud, type))
/** A dry tap, over in less than a tenth of a second. */
const tap = (after: number, pitch: number, loud = 0.06) => { note(after, pitch, pitch * 0.72, 0.045, loud, 'triangle', 0.001); note(after, pitch * 2.4, pitch * 1.9, 0.014, loud * 0.35, 'square', 0.001) }
/** A deep, round beat that is felt more than heard. */
const beat = (after: number, loud = 0.34) => { note(after, 104, 46, 0.42, loud); note(after, 61, 55, 0.7, loud * 0.4) }
/** A faint glint, high up. */
const glint = (after: number, loud = 0.013) => [2349, 3136, 2794, 3520].forEach((pitch, i) => note(after + i * 0.055, pitch, pitch, 0.2, loud))
// Struck sounds only: short, dry, and nothing that swells or blows.
const PLAY: Record<Sound, () => void> = {
  arrive: () => { tap(0, 1900); glint(0.04) },
  rush: () => { beat(0); tap(0, 1300) },
  melt: () => [330, 262, 208, 165, 131, 98].forEach((pitch, i) => note(i * 0.105, pitch, pitch * 0.92, 0.09, 0.15, 'square', 0.002)),
  mend: () => [98, 131, 165, 208, 262, 330].forEach((pitch, i) => note(i * 0.105, pitch, pitch * 1.06, 0.09, 0.14, 'square', 0.002)),
  blink: () => { note(0, 196, 150, 0.06, 0.2, 'square', 0.001); tap(0, 900, 0.1) },
  slam: () => { note(0, 110, 36, 0.5, 0.42); note(0, 420, 90, 0.34, 0.2, 'square', 0.001); note(0, 233, 220, 0.9, 0.04, 'triangle'); note(0, 247, 233, 0.9, 0.04, 'triangle') },
  pop: () => tap(0, 1150 + Math.random() * 950, 0.075),
  dust: () => { [2100, 1850, 1600, 1400, 1200, 1050].forEach((pitch, i) => tap(i * 0.05 + Math.random() * 0.012, pitch, 0.05)); beat(0.3, 0.22) },
  gather: () => { [1050, 1200, 1400, 1600, 1850, 2100].forEach((pitch, i) => tap(i * 0.05 + Math.random() * 0.012, pitch, 0.05)); glint(0.3) },
  land: () => { beat(0); tap(0, 1900); strum([293.7, 440, 587.3, 740], 0.045, 1.4, 0.04); glint(0.12) },
  flood: () => { beat(0, 0.4); tap(0, 1500); glint(0.08) },
}

/** The music under the page: a slow, deep beat, plucked notes with an echo, and chords far behind them. It is worked out once, beside the page, and then only repeats. */
function drawn() {
  // Two rounds are drawn and only the second one is played: it already holds the end of the round before it.
  const draw = new OfflineAudioContext(2, BED * 2 * 24000, 24000), left = draw.createStereoPanner(), right = draw.createStereoPanner(), STEP = 3 / 16
  left.pan.value = -0.45; right.pan.value = 0.45
  left.connect(draw.destination); right.connect(draw.destination)
  // Four bars of three seconds. The numbers say which note of the chord is plucked at which sixteenth.
  const BARS: [chord: number[], plucks: [step: number, which: number][]][] = [
    [[73.4, 220, 293.7, 370, 440, 659.3], [[2, 3], [5, 4], [7, 2], [10, 5], [13, 3]]],
    [[61.7, 185, 246.9, 293.7, 440, 587.3], [[3, 4], [6, 3], [8, 5], [14, 2]]],
    [[98, 196, 246.9, 293.7, 440, 740], [[2, 2], [5, 5], [7, 4], [11, 3], [13, 4]]],
    [[55, 164.8, 220, 293.7, 440, 659.3], [[3, 3], [6, 5], [9, 4]]],
  ]
  const both = (after: number, from: number, to: number, long: number, loud: number, type: OscillatorType, soft: number) => { for (const side of [left, right]) note(after, from, to, long, loud * 0.7, type, soft, draw, side) }
  for (const round of [0, BED]) {
    BARS.forEach(([chord, plucks], bar) => {
      const at = round + bar * 3
      for (const [step, loud] of [[0, 0.1], [12, 0.07]]) { both(at + step * STEP, 98, 42, 0.36, loud, 'sine', 0.004); both(at + step * STEP, chord[0], chord[0], step ? 0.6 : 1.5, loud * 0.55, 'triangle', 0.012) }
      for (const [step, pitch] of [[4, 1700], [10, 1450], [15, 1900]]) note(at + step * STEP, pitch, pitch * 0.7, 0.03, 0.012, 'triangle', 0.001, draw, step === 10 ? left : right)
      chord.slice(1, 4).forEach((pitch, n) => { for (const [side, off] of [[left, 0.998], [right, 1.002]] as const) note(at, pitch * off, pitch * off, 4.2, 0.011 - n * 0.002, 'triangle', 1.1, draw, side) })
      plucks.forEach(([step, which], i) => {
        const near = i % 2 ? left : right, far = i % 2 ? right : left
        for (const [echo, loud, side] of [[0, 0.058, near], [2, 0.022, far], [4, 0.009, near]] as const) { note(at + (step + echo) * STEP, chord[which], chord[which], 0.55, loud, 'triangle', 0.003, draw, side); note(at + (step + echo) * STEP, chord[which] * 2, chord[which] * 2, 0.2, loud * 0.35, 'sine', 0.002, draw, side) }
      })
    })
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
  const guard = room.createDynamicsCompressor()
  guard.threshold.value = -14; guard.ratio.value = 6
  out = room.createGain(); out.gain.value = 0
  out.connect(guard).connect(room.destination)
  bedTone = room.createBiquadFilter(); bedTone.type = 'lowpass'; bedTone.frequency.value = 5200
  music = room.createGain(); bedTone.connect(music).connect(out)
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
/** 0 is the open sound of the page, 1 is muffled, for the bad moments of the story. */
export function mood(to: number) {
  if (!awake || !room || Math.abs(to - dark) < 0.04) return
  dark = to
  bedTone.frequency.setTargetAtTime(5200 * (1 - to) + 260 * to, room.currentTime, 0.12)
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
export function click(voice: 'light' | 'low' | 'deep') {
  if (!ready()) return
  // One pitch, hardly any change: that is what makes it a voice and not a row of notes. Most of it lies above 300 Hz, because a small loudspeaker plays nothing below that.
  const [pitch, long, loud] = { light: [330, 0.05, 0.075], low: [165, 0.095, 0.17], deep: [104, 0.24, 0.24] }[voice], at = pitch * (0.985 + Math.random() * 0.03)
  note(0, at, at * 0.93, long, loud, 'square', 0.002)
  note(0, at * 3, at * 2.8, long * 0.8, loud * 0.55, 'square', 0.002)
  note(0, at * 5.02, at * 4.6, long * 0.45, loud * 0.3, 'triangle', 0.001)
  navigator.vibrate?.({ light: 6, low: 12, deep: 24 }[voice])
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
