'use client'
import { useCallback, useEffect, useRef, useState, type CSSProperties } from 'react'
import { FileText, RotateCcw } from '@/components/icons'
import { Fluid } from '@/components/Fluid'
import { Puff } from '@/components/Puff'
import { isStill } from '@/lib/motion'

const FACES = [['Sam', '#ffb48f'], ['Mia', '#f6c667'], ['Ravi', '#a9c8f5'], ['Lena', '#cdb4f0']]
/* What happens, and how long each part lasts. The long ones are the point. */
const PARTS = [['asked', 2600], ['still', 1700], ['turn', 3400], ['line', 3900], ['alone', 1500], ['help', 0]] as const
type Part = 'wait' | (typeof PARTS)[number][0]
const ORDER: Part[] = ['wait', ...PARTS.map(([name]) => name)]

/** Text that is written letter by letter. A comma or a full stop takes longer. */
function Typed({ text, pace, on, className }: { text: string; pace: number; on: boolean; className: string }) {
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

/** The second after a question, when everyone waits. It plays once, by itself, when it is on the screen. */
export function Quiet() {
  const box = useRef<HTMLElement>(null), timer = useRef(0), [part, setPart] = useState<Part>('help')
  const at = ORDER.indexOf(part), since = (name: Part) => at >= ORDER.indexOf(name)

  const play = useCallback(() => {
    clearTimeout(timer.current)
    if (isStill()) return setPart('help')
    let n = 0
    const next = () => { const [name, long] = PARTS[n++]; setPart(name); if (long) timer.current = window.setTimeout(next, long) }
    setPart('wait')
    timer.current = window.setTimeout(next, 260)
  }, [])

  useEffect(() => {
    const element = box.current!
    if (isStill()) return
    let played = false
    const seen = new IntersectionObserver(reports => reports.forEach(({ isIntersecting }) => {
      if (isIntersecting && !played) { played = true; play() }
      // Nobody waits for something that is not on the screen.
      else if (!isIntersecting && played) { clearTimeout(timer.current); setPart('help') }
      else if (!isIntersecting) setPart('wait')
    }), { rootMargin: '-38% 0px -38% 0px' })
    seen.observe(element)
    return () => { seen.disconnect(); clearTimeout(timer.current) }
  }, [play])

  // The menu goes away too, until the pointer or the keyboard asks for it.
  const hush = at >= 2 && at <= 5
  useEffect(() => {
    document.documentElement.toggleAttribute('data-hush', hush)
    return () => document.documentElement.removeAttribute('data-hush')
  }, [hush])

  return (
    <section ref={box} aria-labelledby="quiet" data-part={part} className="deep quiet">
      <Fluid strength={0.42} />
      <div className="quiet-room">
        <div aria-hidden className="quiet-faces">
          {FACES.map(([name, hue], i) => (
            <div key={name} className="quiet-face" data-asks={!i && part === 'asked'} style={{ '--hue': hue, '--i': i } as CSSProperties}><span><b /><b /></span><small>{name}</small></div>
          ))}
        </div>
        <Typed text="“What did we agree about the budget?”" pace={46} on={since('asked')} className="quiet-ask" />
        <div className="quiet-floor">
          <Typed text="You knew this. On Monday." pace={92} on={part === 'line' || part === 'alone'} className="quiet-line" />
          <div className="quiet-help">
            <div data-theme="dark" className="answer-window pane quiet-answer"><Puff size={44} mood={since('help') ? 'answering' : 'asleep'} className="shrink-0" /><div><p>The total stays the same. A part of it moves from print to online ads.</p><p className="mt-1.5 flex items-center gap-1.5 text-[0.88rem] text-faint"><FileText size={15} />Monday notes.docx</p></div></div>
            <h2 id="quiet" className="h-two mt-9 text-balance">You don&rsquo;t have to remember everything.</h2>
            <button type="button" onClick={play} className="quiet-again press"><RotateCcw size={16} />Play it again</button>
          </div>
        </div>
      </div>
    </section>
  )
}
