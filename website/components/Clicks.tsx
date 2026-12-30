'use client'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { Letter } from '@/components/ui/Pixels'
import { click } from '@/lib/sound'

/** Words that are spoken letter by letter, at an even pace, each one heard and felt. With marked words the whole line is said slowly, in a low voice, and the marked ones slower still. */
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
        click(heavy ? hard ? 'deep' : 'low' : 'light')
      }
      if (at >= text.length) { tell.current.onEnd(); return }
      timer = window.setTimeout(next, at === from ? 520 : letter === '.' ? 300 : hard ? 165 : heavy ? 98 : 42)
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
        return <span key={w} className="clicks-word">{[...word].map((letter, i) => <i key={i} data-in={start + i < shown} data-next={start + i === shown || undefined} data-heavy={start + i >= from} style={{ '--i': i % 5 } as CSSProperties}><Letter of={letter} /></i>)}</span>
      })}</span>
    </p>
  )
}
