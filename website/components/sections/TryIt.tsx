'use client'
import { AlignLeft, FileText, List, MessageCircle, Play, Square } from '@/components/icons'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { Overlay } from '@/components/product/Overlay'
import { useTurn } from '@/components/product/useTurn'
import { Rise, Words } from '@/components/Rise'
import { Segments, Toggle, useArrows } from '@/components/ui/Choice'
import { YourTurn } from './YourTurn'
import { ASKS, type Style } from '@/lib/demo'
import { isStill } from '@/lib/motion'
import { forget, LAST, rested, skip, started, useSkips } from '@/lib/skips'

const STYLES = [{ id: 'spoken', label: 'Spoken', icon: MessageCircle }, { id: 'points', label: 'Key points', icon: List }, { id: 'detailed', label: 'Detailed', icon: AlignLeft }]
const FACES = [['S', '#ffb27c'], ['T', '#9ccbff'], ['M', '#ffd36b']]

export function TryIt() {
  const [id, setId] = useState('release'), [style, setStyle] = useState<Style>('points'), [notes, setNotes] = useState(true), [flying, setFlying] = useState(false)
  const one = ASKS.find(a => a.id === id)!, text = (to = one, how = style, use = notes) => (!use && to.without ? to.without : to.answers)[how]
  const turn = useTurn(one.ask, text()), busy = turn.phase !== 'done', skips = useSkips()
  useEffect(() => {
    if (!busy) return
    started()
    return rested
  }, [busy])
  const stage = useRef<HTMLDivElement>(null), list = useRef<HTMLDivElement>(null), wait = useRef(0)
  useEffect(() => () => clearTimeout(wait.current), [])
  // On a phone the answer is below the questions, so the page brings it into view.
  const look = () => { const box = stage.current?.getBoundingClientRect(); if (box && box.bottom > innerHeight && innerWidth < 1000) stage.current!.scrollIntoView({ block: 'start', behavior: isStill() ? 'auto' : 'smooth' }) }
  /** The question leaves its place in an arc, and the window catches it. */
  const fly = (at: number) => {
    const from = list.current?.children[at] as HTMLElement | undefined, to = stage.current?.querySelector<HTMLElement>('.ask-window')
    if (!from || !to || isStill() || innerWidth < 1000) return 0
    const a = from.getBoundingClientRect(), b = to.getBoundingClientRect(), copy = from.cloneNode(true) as HTMLElement
    copy.classList.add('ask-fly'); copy.setAttribute('aria-hidden', 'true'); copy.setAttribute('inert', ''); copy.removeAttribute('role')
    Object.assign(copy.style, { left: `${a.left}px`, top: `${a.top}px`, width: `${a.width}px`, transition: 'none', transformOrigin: '0 0' })
    document.body.append(copy)
    const x = b.left + 18 - a.left, y = b.top + 58 - a.top
    copy.animate([{ transform: 'none', opacity: 1 }, { transform: `translate(${x * 0.55}px, ${Math.min(y, 0) - 64}px) rotate(5deg) scale(.86)`, opacity: 1, offset: 0.55 }, { opacity: 1, offset: 0.82 }, { transform: `translate(${x}px, ${y}px) scale(.5)`, opacity: 0 }], { duration: 620, easing: 'cubic-bezier(.45, 0, .3, 1)' }).finished.catch(() => {}).then(() => copy.remove())
    to.animate([{ transform: 'none' }, { transform: 'translateX(9px) rotate(.7deg) scale(1.012)' }, { transform: 'none' }], { delay: 500, duration: 460, easing: 'cubic-bezier(.3, 1.5, .5, 1)' })
    return 420
  }
  const pick = (next: string) => {
    const to = ASKS.find(a => a.id === next)!, late = fly(ASKS.indexOf(to))
    clearTimeout(wait.current); turn.stop(); setId(next); setFlying(late > 0); look()
    const begin = () => { setFlying(false); turn.play(to.ask, text(to)) }
    if (late) wait.current = window.setTimeout(begin, late); else begin()
  }
  const { onKeyDown, keep } = useArrows(ASKS.map(a => a.id), id, pick)
  return (
    <section id="try" className="band wrap">
      <Words>They ask. You see this.</Words>
      <Rise className="ask-stage zoom mt-10">
        <div ref={list} role="radiogroup" aria-label="Pick a question" onKeyDown={onKeyDown} className="ask-said">
          {ASKS.map(({ id: own, topic, ask }, i) => (
            <button key={own} ref={keep(own)} type="button" role="radio" aria-checked={own === id} tabIndex={own === id ? 0 : -1} onClick={() => pick(own)} className="ask-one">
              <span aria-hidden className="ask-face" style={{ '--face': FACES[i % 3][1] } as CSSProperties}>{FACES[i % 3][0]}</span>
              <span><small>{topic}</small><b>{ask}</b></span>
            </button>
          ))}
        </div>
        <div ref={stage} className="ask-show scroll-mt-24">
          <div className="relative"><Overlay phase={flying ? 'listening' : turn.phase} ask={one.ask} heard={turn.heard} answer={text()} shown={turn.shown} from={notes ? one.notes : undefined} status={turn.phase === 'done' && !flying ? 'Example' : undefined} className="ask-window" />
            <div className="ask-play">{busy ? <span className={skips === LAST - 1 ? 'wary' : ''}><button type="button" aria-label="Skip to the end" title="Skip to the end" onClick={() => { skip(); turn.stop() }} className="try-play press"><Square size={20} solid /></button></span> : <button type="button" aria-label="Play this question" title="Play this question" onClick={() => pick(id)} className="try-play press"><Play size={24} solid /></button>}</div></div>
          <div className="ask-dock">
            <Segments size="small" label="Answer style" options={STYLES} value={style} onPick={next => { setStyle(next as Style); turn.again(text(one, next as Style)); look() }} />
            <label className={`ask-notes transition-opacity ${one.without ? '' : 'opacity-50'}`}><FileText size={18} />My notes<Toggle label="Use my notes" on={notes && !!one.without} disabled={!one.without} onSet={use => { setNotes(use); turn.again(text(one, style, use)); look() }} /></label>
          </div>
          {skips === LAST && <div data-theme="dark" className="absolute inset-0 z-30 overflow-hidden rounded-[28px] bg-bg text-ink"><YourTurn key={id} ask={one.ask} onAnswer={() => { forget(); turn.again(text()) }} onLeave={forget} /></div>}
        </div>
      </Rise>
    </section>
  )
}
