import type { CSSProperties } from 'react'

/** Text that is written letter by letter. A comma or a full stop takes longer. */
export function Typed({ text, pace, on, className }: { text: string; pace: number; on: boolean; className: string }) {
  let at = 0
  return (
    <p className={className}>
      <span className="sr-only">{text}</span>
      <span aria-hidden data-on={on} className="typed">{text.split(' ').map((word, w) => <span key={w}><span className="inline-block">{[...word].map((letter, i) => {
        const when = at
        at += /[.,]/.test(letter) ? pace * 7 : pace
        return <i key={i} style={{ '--at': `${when}ms` } as CSSProperties}>{letter}</i>
      })}</span> </span>)}</span>
    </p>
  )
}
