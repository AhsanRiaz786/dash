'use client'
import { AlignLeft, FileText, List, MessageCircle, Play, Square } from '@/components/icons'
import { motion } from 'motion/react'
import { useRef, useState } from 'react'
import { CallWindow } from '@/components/product/CallWindow'
import { Overlay } from '@/components/product/Overlay'
import { useTurn } from '@/components/product/useTurn'
import { Rise, Words } from '@/components/Rise'
import { Button } from '@/components/ui/Button'
import { Segments, Toggle, useArrows } from '@/components/ui/Choice'
import { ASKS, type Style } from '@/lib/demo'
import { GLIDE, isStill, useStill } from '@/lib/motion'

const STYLES = [{ id: 'spoken', label: 'Spoken', icon: MessageCircle }, { id: 'points', label: 'Key points', icon: List }, { id: 'detailed', label: 'Detailed', icon: AlignLeft }]

export function TryIt() {
  const [id, setId] = useState('guest'), [style, setStyle] = useState<Style>('points'), [notes, setNotes] = useState(true), still = useStill()
  const one = ASKS.find(a => a.id === id)!, text = (to = one, how = style, use = notes) => (!use && to.without ? to.without : to.answers)[how]
  const turn = useTurn(one.ask, text()), busy = turn.phase !== 'done'
  const stage = useRef<HTMLDivElement>(null)
  // On a phone the answer is below the questions, so the page brings it into view.
  const look = () => { const box = stage.current?.getBoundingClientRect(); if (box && box.bottom > innerHeight && innerWidth < 1024) stage.current!.scrollIntoView({ block: 'start', behavior: isStill() ? 'auto' : 'smooth' }) }
  const pick = (next: string) => { const to = ASKS.find(a => a.id === next)!; setId(next); turn.play(to.ask, text(to)); look() }
  const { onKeyDown, keep } = useArrows(ASKS.map(a => a.id), id, pick)
  return (
    <section id="try" className="band wrap">
      <Words>Ask it something.</Words>
      <Rise className="lead mt-4 max-w-xl">Pick a question, then change how Dash answers. These answers are prepared, so you don&rsquo;t need an account.</Rise>
      <Rise className="card mt-10 grid overflow-hidden lg:grid-cols-[1fr_1.12fr]">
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
            <span className="grid size-11 shrink-0 place-items-center rounded-[13px] bg-brand/12 text-brand"><FileText size={20} /></span>
            <span className="flex-1"><span className="block font-[600]">Use my notes</span><span className="block text-[0.92rem] text-soft">{one.notes ?? 'This question needs no notes.'}</span></span>
            <Toggle label="Use my notes" on={notes && !!one.without} disabled={!one.without} onSet={use => { setNotes(use); turn.again(text(one, style, use)); look() }} />
          </label>
        </div>
        <div ref={stage} className="deep stage relative isolate flex min-h-[600px] scroll-mt-24 flex-col justify-between gap-6 p-4 sm:p-7">
          <CallWindow talking={turn.phase === 'hearing'} />
          <Overlay phase={turn.phase} ask={one.ask} heard={turn.heard} answer={text()} shown={turn.shown} from={notes ? one.notes : undefined} className="ml-auto w-full max-w-[470px]" />
          <div className="flex items-center justify-between gap-4 max-sm:justify-end">
            <p className="text-[0.9rem] text-faint max-sm:hidden">The answer window opens over the app you are in.</p>
            {busy ? <Button icon={Square} onClick={turn.stop}>Skip to the end</Button> : <Button kind="main" icon={Play} onClick={() => turn.play()}>Play this question</Button>}
          </div>
        </div>
      </Rise>
    </section>
  )
}
