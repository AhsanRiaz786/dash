'use client'
import { useEffect, useRef, useState } from 'react'
import { click } from '@/lib/sound'

/** Words that are hammered in, letter by letter. Each letter jolts the box around them, and the marked words keep trembling. */
export function Clicks({ text, heavy, step }: { text: string; heavy: string; step: number }) {
  const [shown, setShown] = useState(0), line = useRef<HTMLParagraphElement>(null)
  useEffect(() => {
    let at = 0, timer = 0
    const next = () => {
      at++; setShown(at)
      const letter = text[at - 1], hard = at > text.indexOf(heavy) && !!heavy
      if (letter !== ' ') {
        const far = hard ? 5 : 2, side = at % 2 ? far : -far
        line.current?.parentElement?.animate([{ transform: `translate(${side}px, ${-far / 2}px)` }, { transform: `translate(${-side / 2}px, ${far / 2}px)` }, { transform: 'none' }], { duration: 90 })
        click(step, hard)
      }
      if (at < text.length) timer = window.setTimeout(next, (letter === ' ' ? 90 : 48) + (hard ? 42 : 0) + (at === text.indexOf(heavy) ? 260 : 0))
    }
    timer = window.setTimeout(next, 120)
    return () => clearTimeout(timer)
  }, [text, heavy, step])
  let n = 0
  return (
    <p ref={line} className="clicks">
      <span className="sr-only">{text}</span>
      <span aria-hidden>{text.split(' ').map((word, w) => <span key={w}><span className="inline-block">{[...word].map((letter, i) => { const at = n++; return <i key={i} data-in={at < shown} data-heavy={!!heavy && at >= text.indexOf(heavy)} style={{ '--i': at % 5 } as React.CSSProperties}>{letter}</i> })}</span>{n++ < 0 ? '' : ' '}</span>)}</span>
    </p>
  )
}
