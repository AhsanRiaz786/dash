'use client'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { Letter } from '@/components/ui/Pixels'
import { click } from '@/lib/sound'

/** Words that are typed in, letter by letter, each one heard and felt. The marked words come slower, harder, and keep trembling. */
export function Clicks({ text, heavy = '', onHeavy, onEnd }: { text: string; heavy?: string; onHeavy?: () => void; onEnd: () => void }) {
  const [shown, setShown] = useState(0), line = useRef<HTMLParagraphElement>(null), tell = useRef({ onHeavy, onEnd }), from = heavy ? text.indexOf(heavy) : text.length
  useEffect(() => { tell.current = { onHeavy, onEnd } })
  useEffect(() => {
    let at = 0, timer = 0
    const next = () => {
      const letter = text[at], hard = at >= from
      if (at === from) tell.current.onHeavy?.()
      at++; setShown(at)
      if (letter !== ' ') {
        const far = hard ? 4 : 2, side = at % 2 ? far : -far
        line.current?.parentElement?.animate([{ transform: `translate(${side}px, ${-far / 2}px)` }, { transform: 'none' }], { duration: 80, easing: 'steps(2)' })
        click(hard)
      }
      if (at >= text.length) { tell.current.onEnd(); return }
      timer = window.setTimeout(next, at === from ? 380 : letter === '.' ? 280 : hard ? 92 : (letter === ' ' ? 76 : 44) * (heavy ? 1 : 0.76))
    }
    timer = window.setTimeout(next, 160)
    return () => clearTimeout(timer)
  }, [text, from, heavy])
  let n = 0
  return (
    <p ref={line} className="clicks">
      <span className="sr-only">{text}</span>
      <span aria-hidden className="clicks-line">{text.split(' ').map((word, w) => {
        const start = n; n += word.length + 1
        return <span key={w} className="clicks-word">{[...word].map((letter, i) => <i key={i} data-in={start + i < shown} data-heavy={start + i >= from} style={{ '--i': i % 5 } as CSSProperties}><Letter of={letter} /></i>)}</span>
      })}</span>
    </p>
  )
}
