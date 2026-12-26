'use client'
import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react'
import { isStill } from '@/lib/motion'
import { Puff, type Mood } from './Puff'

/** Where the sun of a page stands: in the lower or the upper corner, or half risen. */
export type View = 'low' | 'high' | 'half'

const useEarly = typeof window === 'undefined' ? useEffect : useLayoutEffect
const SHAPES = ['.sun', '.spot', '.scene-puff'], SPRING = 'linear(0, 0.009, 0.035 2.1%, 0.141, 0.281 6.7%, 0.723 12.9%, 0.938 16.7%, 1.017, 1.077, 1.121, 1.149 24.3%, 1.159, 1.163, 1.161, 1.154 29.9%, 1.129 32.8%, 1.051 39.6%, 1.017 43.1%, 0.991, 0.977 51%, 0.974 53.8%, 0.975 57.1%, 0.997 69.8%, 1.003 76.9%, 1.004 83.8%, 1)'
/** Where the shapes stood on the page before, in the window. */
let last: (DOMRect | undefined)[] = []

/** The sun, its dot and the puff are the same ones on every page: they travel from where they stood to where they belong. */
function glide(scene: HTMLElement) {
  const shapes = SHAPES.map(name => scene.querySelector<HTMLElement>(name)), from = last
  last = []
  if (!isStill()) shapes.forEach((shape, i) => {
    const a = from[i], b = shape?.getBoundingClientRect()
    if (!shape || !a?.width || !b?.width || a.bottom < -200) return
    const x = a.x + a.width / 2 - b.x - b.width / 2, y = a.y + a.height / 2 - b.y - scrollY - b.height / 2, size = a.width / b.width
    shape.animate([{ transform: `translate(${x}px, ${y}px)${i === 1 ? '' : ` scale(${size})`}` }, { transform: 'none' }], { duration: 580, easing: i ? SPRING : 'cubic-bezier(0.3, 0.9, 0.25, 1)', composite: 'add' })
  })
  return () => { last = shapes.map(shape => shape?.getBoundingClientRect()) }
}

/** The coloured field of a bold theme: one large sun cut by an edge, and one small dot. Other themes don't show it; the soft one seats the puff on it. */
export function Scene({ at, mood = 'idle' }: { at: 'first' | View | 'end'; mood?: Mood }) {
  const ref = useRef<HTMLDivElement>(null)
  useEarly(() => (at === 'end' ? undefined : glide(ref.current!)), [at])
  return (
  <div ref={ref} aria-hidden className={`scene scene-${at}`}>
    <i data-depth className="sun" style={{ '--depth': 0.12, '--reach': -10 } as CSSProperties} /><i data-depth className="spot" style={{ '--depth': -0.05, '--reach': 14 } as CSSProperties} />
    {at !== 'first' && at !== 'end' && <Tickle mood={mood} />}
  </div>
  )
}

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
