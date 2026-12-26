'use client'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { Puff, type Mood } from './Puff'

/** Where the sun of a page stands: in the lower or the upper corner, or half risen. */
export type View = 'low' | 'high' | 'half'

/** The coloured field of a bold theme: one large sun cut by an edge, and one small dot. Other themes don't show it; the soft one seats the puff on it. */
export const Scene = ({ at, mood = 'idle' }: { at: 'first' | View | 'end'; mood?: Mood }) => (
  <div aria-hidden className={`scene scene-${at}`}>
    <i data-depth className="sun" style={{ '--depth': 0.12, '--reach': -10 } as CSSProperties} /><i data-depth className="spot" style={{ '--depth': -0.05, '--reach': 14 } as CSSProperties} />
    {at !== 'first' && at !== 'end' && <Tickle mood={mood} />}
  </div>
)

/** The puff on the sun of the soft theme. Whoever presses it makes it laugh. */
function Tickle({ mood }: { mood: Mood }) {
  const [glad, setGlad] = useState(0), timer = useRef(0)
  useEffect(() => () => clearTimeout(timer.current), [])
  const press = () => { clearTimeout(timer.current); setGlad(n => n + 1); timer.current = window.setTimeout(() => setGlad(0), 1900) }
  return <span className="scene-puff" onPointerDown={press}><Puff key={glad} mood={glad ? 'success' : mood} size={172} className="size-full!" /></span>
}

/** A string of small lights along the top of a stage, only in the festive theme. They follow the voice, and rest with it. */
export const Garland = ({ on }: { on: boolean }) => (
  <div aria-hidden className="garland" data-on={on}>{Array.from({ length: 13 }, (_, i) => <i key={i} style={{ '--i': i } as CSSProperties} />)}</div>
)
