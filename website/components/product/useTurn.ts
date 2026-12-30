'use client'
import { useCallback, useEffect, useRef, useState } from 'react'
import { isStill } from '@/lib/motion'
import { sound } from '@/lib/sound'
import { countWords, type Phase } from './Overlay'

/** Plays one question from the first sound to the full answer. */
export function useTurn(ask: string, answer: string, start: Phase = 'done') {
  const [phase, setPhase] = useState<Phase>(start), [heard, setHeard] = useState(start === 'done' ? Infinity : 0), [shown, setShown] = useState(Infinity)
  const timers = useRef<number[]>([]), round = useRef(0)
  const clear = () => { round.current++; timers.current.forEach(clearTimeout); timers.current = [] }
  useEffect(() => clear, [])
  const later = (ms: number, run: () => void) => { timers.current.push(window.setTimeout(run, ms)) }

  const write = useCallback((text: string, start: number) => {
    const words = countWords(text)
    later(start, () => { setShown(0); setPhase('answering'); sound('arrive') })
    for (let i = 1; i <= words; i++) later(start + i * 34, () => setShown(i))
    later(start + words * 34 + 260, () => { setShown(Infinity); setPhase('done') })
  }, [])

  /** From the beginning: listen, hear, think, answer. With `ready` it rests after the question until someone can see the answer, at most `rest` long. */
  const play = useCallback((q = ask, a = answer, ready?: Promise<unknown>, rest = 0) => {
    clear()
    if (isStill()) { setPhase('done'); setHeard(Infinity); setShown(Infinity); return }
    const words = q.split(' ').length
    setPhase('listening'); setHeard(0)
    later(260, () => setPhase('hearing'))
    for (let i = 1; i <= words; i++) later(340 + i * 110, () => setHeard(i))
    const end = 340 + words * 110 + 280
    later(end, async () => {
      const mine = round.current
      setHeard(Infinity)
      if (ready) { setPhase('listening'); await Promise.race([ready, new Promise(done => later(rest, () => done(0)))]) }
      if (mine !== round.current) return
      setPhase('thinking')
      write(a, 560)
    })
  }, [ask, answer, write])

  /** Only the answer again, for a changed setting. */
  const again = useCallback((a: string) => {
    clear()
    setHeard(Infinity)
    if (isStill()) { setPhase('done'); return }
    setPhase('thinking')
    write(a, 620)
  }, [write])

  const stop = useCallback(() => { clear(); setHeard(Infinity); setShown(Infinity); setPhase('done') }, [])
  return { phase, heard, shown, play, again, stop }
}
