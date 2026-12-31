'use client'
import { Cloud, FileText, Laptop, Trash2 } from '@/components/icons'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { Button } from '@/components/ui/Button'
import { isStill, whileScrolling } from '@/lib/motion'
import { marks } from '@/lib/sound'

const BARS = [18, 30, 24, 46, 34, 62, 40, 78, 52, 36, 88, 60, 44, 96, 70, 48, 82, 58, 38, 72, 50, 28, 56, 34, 22, 16], ASK = 'How long do refunds take?'
const STEPS = [
  ['The sound stays here.', 'From your computer or your microphone.'],
  ['It becomes text here.', 'The sound is deleted. It goes to a speech service only if you choose one.'],
  ['Only the question leaves.', 'With the notes that fit. With Take notes on, the meeting’s text goes too.'],
  ['The answer comes back.', 'Groq, OpenAI, Claude or another. You choose who gets the question.'],
]

/** What stays on the computer and what leaves it, told by the scroll. */
export function Journey() {
  const box = useRef<HTMLElement>(null), [live, setLive] = useState(false), [step, setStep] = useState(0)
  useEffect(() => setLive(!isStill()), [])
  useEffect(() => {
    if (!live) return
    const hear = marks([[1, 'dust'], [2, 'rush'], [3, 'gather']])
    return whileScrolling(box.current!, at => {
      const p = Math.min(0.999, Math.max(0, -at.top / Math.max(1, at.height - innerHeight))) * STEPS.length
      hear(p); setStep(Math.floor(p))
    })
  }, [live])
  return (
    <section ref={box} className="tale deep relative" style={{ height: live ? '350vh' : 'auto' }}>
      <div className={`${live ? 'sticky top-0 h-svh min-h-[620px]' : 'py-24'} flex flex-col justify-center overflow-clip`}>
        <div className="wrap relative pt-16">
          <div className="flex flex-wrap items-end justify-between gap-5">
            <h2 className="h-two">What leaves your computer.</h2>
            <span className="hidden pb-1 sm:block"><Button href="/privacy/" next>Read the privacy page</Button></span>
          </div>
          <div aria-hidden data-step={live ? step : 'all'} className="leave mt-8 sm:mt-10">
            <div className="leave-here">
              <p className="leave-tag"><Laptop size={20} />Your computer</p>
              <div className="leave-bars">{BARS.map((h, i) => <i key={i} style={{ '--h': h, '--i': i } as CSSProperties} />)}</div>
              <p className={`leave-gone transition-opacity duration-300 ${live && !step ? 'opacity-0' : 'delay-500'}`}><Trash2 size={18} /><span className="max-sm:hidden">Sound deleted</span></p>
              <p className="leave-words"><span className="contents">{ASK.split(' ').map((word, i) => <span key={i} style={{ '--i': i } as CSSProperties}>{word}{i < 4 && '\u00a0'}</span>)}</span></p>
            </div>
            <div className="leave-there">
              <p className="leave-tag"><Cloud size={20} />The company you chose</p>
              <p className="leave-empty">Nothing yet.</p>
              <p className="leave-names">Any of nine, or your own</p>
            </div>
            <p className="leave-slip leave-ask">{ASK}<small><FileText size={14} />One line from Refund rules</small></p>
            <p className="leave-slip leave-answer">Five days at most, back to the same card.</p>
          </div>
          <ol data-all={live ? undefined : ''} className="leave-steps">{STEPS.map(([title, text], i) => <li key={title} data-on={!live || i === step}><b>{title}</b><span>{text}</span></li>)}</ol>
        </div>
      </div>
    </section>
  )
}
