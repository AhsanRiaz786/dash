'use client'
import { AudioLines, Handshake, Laptop, MessageCircle, RotateCcw, Scale, Volume2 } from '@/components/icons'
import Link from 'next/link'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { Main, NotOut } from '@/components/Get'
import { Puff, type Mood } from '@/components/Puff'
import { Parallax } from '@/components/Parallax'
import { Scene } from '@/components/Scene'
import { Ring, voice } from '@/components/product/Lights'
import { Overlay, type Phase } from '@/components/product/Overlay'
import { useTurn } from '@/components/product/useTurn'
import { Wave } from '@/components/product/Wave'
import { Button } from '@/components/ui/Button'
import { HERO } from '@/lib/demo'
import { onceSeen, useMedia } from '@/lib/motion'
import { OUT } from '@/lib/release'

const layer = (depth: number, reach: number) => ({ '--depth': depth, '--reach': reach }) as CSSProperties
const at = (i: number) => ({ '--i': i }) as CSSProperties
const RING = { listening: 'listening', hearing: 'listening', thinking: 'processing', answering: 'idle', done: 'idle' } as const
const MOOD: Record<Phase, Mood> = { listening: 'listening', hearing: 'hearing', thinking: 'thinking', answering: 'answering', done: 'success' }
const PROOF = [[Scale, OUT ? 'Free and open source' : 'Free, with no Dash account'], [AudioLines, 'Only words go to the AI, never sound'], [Laptop, 'For Windows 10 and 11']] as const

export function Hero() {
  const { ask, answers, notes } = HERO, turn = useTurn(ask, answers.spoken, 'listening'), [woken, setWoken] = useState(false), [near, setNear] = useState(false), stage = useRef<HTMLDivElement>(null), answer = useRef<HTMLDivElement>(null)
  const wide = useMedia('(min-width: 1024px)'), hearing = turn.phase === 'hearing', early = hearing || turn.phase === 'listening', waiting = turn.phase === 'listening' && turn.heard === Infinity
  useEffect(() => {
    let timer = 0, away = () => {}
    // The question plays when its part is on screen, the answer waits for its own.
    const seen = new Promise<void>(tell => { away = onceSeen(answer.current!, tell, '0px 0px -190px 0px') })
    const off = onceSeen(stage.current!, () => { timer = window.setTimeout(() => { setWoken(true); turn.play(ask, answers.spoken, seen) }, 700) }, '0px 0px -130px 0px')
    return () => { off(); away(); clearTimeout(timer) }
    // Once, when the page opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  return (
    <Parallax className="relative isolate overflow-clip pb-6 pt-[100px] sm:pt-[104px]">
      <Scene at="first" />
      <div className="on-field wrap grid justify-items-center text-center">
        {!OUT && <Link href="/practice/" className="appear mb-4 rounded-full transition-transform active:scale-[0.98]"><NotOut link /></Link>}
        <h1 className="h-hero">
          <span className="line-in"><span>Hear the question.</span></span>
          <span className="line-in"><span style={at(1)} className="text-brand">See the answer.</span></span>
        </h1>
        <p className="lead appear mt-4 max-w-[45rem]" style={at(4)}>Dash listens to your computer, spots the question, and shows an answer built on your own notes. Use it to practise for interviews, to study, and in meetings where help is allowed.</p>
        <div className="appear mt-6 flex flex-wrap justify-center gap-3" style={at(6)}>
          <Main />
          <Button href="#try" size="large" icon={MessageCircle}>Ask it something</Button>
        </div>
        <ul className="appear mt-5 flex flex-col gap-x-7 gap-y-1.5 text-left text-[0.92rem] text-soft sm:flex-row sm:flex-wrap sm:justify-center" style={at(8)}>
          {PROOF.map(([Icon, text]) => <li key={text} className="flex items-center gap-2"><Icon size={16} className="shrink-0 text-brand" />{text}</li>)}
          <li className="mt-1.5 flex items-center gap-2 text-[0.98rem] font-semibold text-ink sm:basis-full sm:justify-center"><Handshake size={17} className="-mx-[0.5px] shrink-0 text-brand" />In a real interview? Only if they agree.</li>
        </ul>
      </div>

      <div ref={stage} className="appear mx-auto mt-7 w-full max-w-[1360px] px-3 sm:px-5" style={at(9)}>
        <div onPointerEnter={() => setNear(true)} onPointerLeave={() => setNear(false)} className="deep hero-stage relative isolate overflow-clip rounded-[30px] border border-line shadow-[inset_0_1px_0_rgb(255_255_255/0.08)] sm:rounded-[40px]">
          <div data-depth aria-hidden style={layer(0.1, -12)} className="stage-light absolute -inset-20 -z-10 bg-[radial-gradient(44%_50%_at_44%_56%,rgb(255_106_43/0.2),transparent_72%),radial-gradient(30%_44%_at_96%_4%,rgb(156_203_255/0.12),transparent_72%)]" />
          <div data-depth style={layer(wide ? 0.05 : 0, 12)} className="absolute inset-0 -z-10">
            <Ring state={!woken || waiting ? 'idle' : RING[turn.phase]} level={hearing ? voice : 0} size={wide ? 470 : 280} near={near} className="absolute left-1/2 top-[345px] -translate-x-1/2 -translate-y-1/2 lg:left-[44%] lg:top-[46%]" />
            <Puff mood={!woken || waiting ? 'idle' : MOOD[turn.phase]} size={wide ? 176 : 108} className="absolute left-1/2 top-[345px] -translate-x-[58.6%] -translate-y-[51%] lg:left-[44%] lg:top-[46%]" />
          </div>
          <div className="grid gap-[230px] px-4 pb-20 pt-6 sm:px-8 lg:min-h-[450px] lg:grid-cols-[300px_1fr_430px] lg:items-start lg:gap-6 lg:px-8 lg:pb-16 lg:pt-8">
            <div data-depth style={layer(wide ? -0.05 : 0, 20)} className="mx-auto w-full max-w-[430px]">
              <div className="rounded-[20px] border border-line bg-white/[0.045] p-5 shadow-[inset_0_1px_0_rgb(255_255_255/0.07)]">
                <p className="flex items-center gap-2 text-[0.88rem] text-faint"><Volume2 size={16} />Playing on this computer</p>
                <Wave on={hearing} className="mt-5 h-12" />
                <p className="mt-5 min-h-[3.1em] text-[1.06rem] font-[550] leading-snug">
                  {ask.split(' ').map((word, i) => <span key={i} data-word className="transition-opacity duration-200" style={{ opacity: i < turn.heard ? 1 : 0 }}>{word} </span>)}
                </p>
              </div>
            </div>
            <span className="hidden lg:block" />
            <div ref={answer} data-depth style={layer(wide ? -0.05 : 0, 30)} className="mx-auto w-full max-w-[430px]">
              <div data-word className={`transition-[opacity,transform] duration-500 ease-settle ${early ? 'translate-y-3 scale-[0.97] opacity-0' : ''}`}>
                <Overlay phase={turn.phase} ask={ask} answer={answers.spoken} shown={turn.shown} from={notes} />
              </div>
            </div>
          </div>
          <div className="absolute inset-x-0 bottom-0 flex items-center justify-between gap-4 px-5 py-4 text-[0.86rem] text-faint sm:px-12">
            <span>A prepared example. Dash writes its own answers.</span>
            <Button size="small" kind="ghost" icon={RotateCcw} aria-disabled={turn.phase !== 'done'} onClick={() => { if (turn.phase === 'done') turn.play() }}>Play again</Button>
          </div>
        </div>
      </div>
    </Parallax>
  )
}
