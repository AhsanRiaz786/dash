'use client'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { MessageCircle, Square } from '@/components/icons'
import { Wave } from '@/components/product/Wave'
import { Button } from '@/components/ui/Button'

/** Where the skip button goes when it is pressed. After that it gives in. */
const ASIDE = [[-44, -56], [-84, -104], [0, 0]], WORDS = 105

/** Whoever skips every answer is asked the question instead. Dash can answer it, and nobody has to wait for that. */
export function YourTurn({ ask, onAnswer, onLeave }: { ask: string; onAnswer: () => void; onLeave: () => void }) {
  const [said, setSaid] = useState(0), [quiet, setQuiet] = useState(0), [missed, setMissed] = useState(0), box = useRef<HTMLDivElement>(null)
  const words = ask.split(' '), asked = said >= words.length, [x, y] = missed ? ASIDE[missed - 1] : [0, 0]
  useEffect(() => { const stage = box.current!; stage.focus({ preventScroll: true }); if (stage.getBoundingClientRect().top < 88) stage.scrollIntoView({ block: 'start', behavior: 'smooth' }) }, [])
  useEffect(() => {
    if (asked) return
    const timer = setTimeout(() => setSaid(said + 1), said ? WORDS : 1500)
    return () => clearTimeout(timer)
  }, [said, asked])
  useEffect(() => {
    if (!asked) return
    const timer = setInterval(() => setQuiet(n => n + 1), 1000)
    return () => clearInterval(timer)
  }, [asked])
  const face = 'grid size-14 shrink-0 place-items-center rounded-full font-display text-[1.5rem] font-[600] transition-shadow duration-300'
  return (
    <div ref={box} tabIndex={-1} className="your-turn absolute inset-0 scroll-mt-24 z-30 flex flex-col justify-between gap-6 p-5 outline-none sm:p-8">
      <div className="grid gap-7">
        <div className="flex gap-4">
          <span aria-hidden className={`${face} bg-[#4a2c1c] text-[#ffc3a3] ${asked ? '' : 'shadow-[0_0_0_7px_rgb(255_106_43/0.16)]'}`}>S</span>
          <div className="grid min-w-0 gap-2">
            <p className="flex h-6 items-center gap-2 text-[0.9rem] text-soft">Sam<Wave on={!asked} className="h-4 w-20" /></p>
            <p className="text-[1.05rem] text-soft">You skipped every answer, so I&rsquo;ll ask you.</p>
            <p className="font-display text-[1.6rem] font-[500] leading-tight sm:text-[2rem]"><span className="sr-only">{ask}</span><span aria-hidden>{words.map((word, i) => <span key={i} className="transition-opacity duration-200" style={{ opacity: i < said ? 1 : 0 }}>{word} </span>)}</span></p>
            <p role="status" className={`text-[1.05rem] text-soft transition-opacity duration-300 ${quiet >= 7 ? '' : 'opacity-0'}`}>{quiet >= 7 ? 'Hello? Can you hear me?' : ' '}</p>
          </div>
        </div>
        <div className={`flex items-center gap-4 transition-opacity duration-500 ${asked ? '' : 'opacity-40'}`}>
          <span aria-hidden className={`${face} bg-[#33404c] text-[#c5dcf3] ${asked ? 'shadow-[0_0_0_7px_rgb(156_203_255/0.16)]' : ''}`}>Y</span>
          <div><p className="text-[0.9rem] text-soft">You</p><p className="font-display text-[1.3rem] font-[500] tabular-nums">{asked ? `${quiet} ${quiet === 1 ? 'second' : 'seconds'} of silence` : 'Your turn is next'}</p></div>
        </div>
      </div>
      <div className="flex flex-wrap items-center justify-end gap-3">
        <span className="relative">
          {missed > 0 && <span key={missed} aria-hidden className="missed" style={{ '--x': `${missed > 1 ? ASIDE[missed - 2][0] : 0}px`, '--y': `${missed > 1 ? ASIDE[missed - 2][1] : 0}px` } as CSSProperties}>Missed</span>}
          <span className="inline-block transition-transform duration-200 ease-spring" style={{ transform: `translate(${x}px, ${y}px)` }}>
            <Button icon={Square} onClick={() => (missed < ASIDE.length ? setMissed(missed + 1) : onLeave())}>{missed < ASIDE.length ? 'Skip to the end' : 'Fine, skip it'}</Button>
          </span>
        </span>
        <Button kind="main" icon={MessageCircle} onClick={onAnswer}>Let Dash answer</Button>
      </div>
    </div>
  )
}
