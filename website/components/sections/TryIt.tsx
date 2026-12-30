'use client'
import { AlignLeft, FileText, List, MessageCircle, Play, Square } from '@/components/icons'
import { motion } from 'motion/react'
import { useEffect, useRef, useState } from 'react'
import { CallWindow } from '@/components/product/CallWindow'
import { Overlay } from '@/components/product/Overlay'
import { useTurn } from '@/components/product/useTurn'
import { Rise, Words } from '@/components/Rise'
import { Button } from '@/components/ui/Button'
import { Segments, Toggle, useArrows } from '@/components/ui/Choice'
import { YourTurn } from './YourTurn'
import { ASKS, type Style } from '@/lib/demo'
import { GLIDE, isStill, useStill } from '@/lib/motion'
import { forget, LAST, rested, skip, started, useSkips } from '@/lib/skips'

const STYLES = [{ id: 'spoken', label: 'Spoken', icon: MessageCircle }, { id: 'points', label: 'Key points', icon: List }, { id: 'detailed', label: 'Detailed', icon: AlignLeft }]

export function TryIt() {
  const [id, setId] = useState('release'), [style, setStyle] = useState<Style>('points'), [notes, setNotes] = useState(true), still = useStill()
  const one = ASKS.find(a => a.id === id)!, text = (to = one, how = style, use = notes) => (!use && to.without ? to.without : to.answers)[how]
  const turn = useTurn(one.ask, text()), busy = turn.phase !== 'done', skips = useSkips()
  useEffect(() => {
    if (!busy) return
    started()
    return rested
  }, [busy])
  const stage = useRef<HTMLDivElement>(null)
  // On a phone the answer is below the questions, so the page brings it into view.
  const look = () => { const box = stage.current?.getBoundingClientRect(); if (box && box.bottom > innerHeight && innerWidth < 1024) stage.current!.scrollIntoView({ block: 'start', behavior: isStill() ? 'auto' : 'smooth' }) }
  const pick = (next: string) => { const to = ASKS.find(a => a.id === next)!; setId(next); turn.play(to.ask, text(to)); look() }
  const { onKeyDown, keep } = useArrows(ASKS.map(a => a.id), id, pick)
  return (
    <section id="try" className="band wrap">
      <Words>They ask. You see this.</Words>
      <Rise className="lead mt-4 max-w-xl">Pick a question. These answers are prepared examples.</Rise>
      <Rise className="card zoom mt-10 grid overflow-hidden lg:grid-cols-[1fr_1.12fr]">
        <div className="grid content-start gap-7 p-5 sm:p-8">
          <div>
            <p className="mb-2.5 text-[0.92rem] text-soft">Someone asks</p>
            <div role="radiogroup" aria-label="Question" onKeyDown={onKeyDown} className="isolate grid gap-1">
              {ASKS.map(({ id: own, topic, ask }) => (
                <button key={own} ref={keep(own)} type="button" role="radio" aria-checked={own === id} tabIndex={own === id ? 0 : -1} onClick={() => pick(own)} className="group relative rounded-[15px] px-4 py-3 text-left">
                  {own === id && <motion.span layoutId="ask" transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[15px] border border-brand bg-raised shadow-[inset_0_1px_0_var(--gleam),var(--low)]" />}
                  <span className={`block text-[0.84rem] transition-colors ${own === id ? 'text-brand' : 'text-faint'}`}>{topic}</span>
                  <span className={`block origin-left font-[550] leading-snug transition-[color,transform] duration-200 group-active:scale-[0.985] ${own === id ? '' : 'text-soft group-hover:text-ink'}`}>{ask}</span>
                </button>
              ))}
            </div>
          </div>
          <div>
            <p className="mb-2.5 text-[0.92rem] text-soft">Dash answers in</p>
            <Segments label="Answer style" options={STYLES} value={style} onPick={next => { setStyle(next as Style); turn.again(text(one, next as Style)); look() }} />
          </div>
          <label className={`flex items-center gap-4 border-t border-line pt-6 transition-opacity ${one.without ? '' : 'opacity-50'}`}>
            <span className="sign"><FileText size={20} /></span>
            <span className="flex-1"><span className="block font-[600]">Use my notes</span><span className="block text-[0.92rem] text-soft">{one.notes ?? 'This question needs no notes.'}</span></span>
            <Toggle label="Use my notes" on={notes && !!one.without} disabled={!one.without} onSet={use => { setNotes(use); turn.again(text(one, style, use)); look() }} />
          </label>
        </div>
        <div ref={stage} className="deep stage relative isolate flex min-h-[600px] scroll-mt-24 flex-col justify-between gap-6 p-4 sm:p-7">
          <CallWindow talking={turn.phase === 'hearing'} />
          <Overlay phase={turn.phase} ask={one.ask} heard={turn.heard} answer={text()} shown={turn.shown} from={notes ? one.notes : undefined} className="ml-auto w-full max-w-[470px]" />
          <div className="flex items-center justify-between gap-4 max-sm:justify-end">
            <p className="text-[0.9rem] text-faint max-sm:hidden">One shortcut hides it.</p>
            {busy ? <span className={skips === LAST - 1 ? 'wary' : ''}><Button icon={Square} onClick={() => { skip(); turn.stop() }}>Skip to the end</Button></span> : <Button kind="main" icon={Play} onClick={() => turn.play()}>Play this question</Button>}
          </div>
          {skips === LAST && <YourTurn key={id} ask={one.ask} onAnswer={() => { forget(); turn.again(text()) }} onLeave={forget} />}
        </div>
      </Rise>
    </section>
  )
}
