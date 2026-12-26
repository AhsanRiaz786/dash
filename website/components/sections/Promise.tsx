'use client'
import { useEffect, useRef, type CSSProperties } from 'react'
import { Rise } from '@/components/Rise'
import { Roll } from '@/components/Roll'
import { isStill, whileScrolling } from '@/lib/motion'

const SAID = 'Your voice never leaves your computer. The AI you chose gets the question, and what helps to answer it. A picture of your screen goes only when you press for it.'
const FACTS = [
  { value: 0, unit: '', text: 'servers of our own. There is no Dash account, and nothing about you is collected.' },
  { value: 64, unit: '', text: 'practice questions in eight topics, plus your own from any job description.' },
  { value: 4, unit: '', text: 'ways to get answers: Groq, Google Gemini, Ollama, or another AI company you use.' },
  { value: 239, unit: ' MB', text: 'to download once. After that, speech is understood without internet.' },
]

export function Promise_() {
  const ref = useRef<HTMLParagraphElement>(null), words = SAID.split(' ')
  useEffect(() => {
    const text = ref.current
    if (!text || isStill()) return
    return whileScrolling(text, box => text.style.setProperty('--lit', String(Math.max(0, Math.min(1, (innerHeight * 0.86 - box.top) / (innerHeight * 0.5 + box.height * 0.6))))))
  }, [])
  return (
    <section className="border-y border-line bg-sunk/60">
      <div className="band wrap">
        <p ref={ref} className="max-w-[60rem] text-balance font-display text-[clamp(1.9rem,1.1rem+3.4vw,4.1rem)] font-[600] leading-[1.08] tracking-[-0.035em]">
          {words.map((word, i) => <span key={i} style={{ opacity: `clamp(0.4, calc(var(--lit, 1) * ${words.length + 3} - ${i}), 1)` } as CSSProperties}>{word} </span>)}
        </p>
        <ul className="mt-16 grid gap-x-10 gap-y-9 sm:grid-cols-2 lg:mt-24 lg:grid-cols-4">
          {FACTS.map(({ value, unit, text }, i) => (
            <Rise as="li" i={i} key={text} className="border-t-2 border-ink pt-5">
              <p className="flex items-baseline font-display text-[clamp(2.8rem,2.2rem+1.6vw,3.9rem)] font-[600] leading-none tracking-[-0.04em]"><Roll value={value} />{unit && <span className="ml-1.5 text-[0.42em] tracking-[-0.01em]">{unit}</span>}</p>
              <p className="mt-4 text-[0.98rem] text-soft">{text}</p>
            </Rise>
          ))}
        </ul>
      </div>
    </section>
  )
}
