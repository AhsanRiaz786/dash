'use client'
import { AudioLines, Laptop, MessageCircle, RotateCcw, Scale, Volume2 } from '@/components/icons'
import Link from 'next/link'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { Both, Main, NotOut } from '@/components/Get'
import { Crowd } from '@/components/Crowd'
import { Puff, type Mood } from '@/components/Puff'
import { Parallax } from '@/components/Parallax'
import { Garland, Scene } from '@/components/Scene'
import { Ring, voice } from '@/components/product/Lights'
import { Overlay, type Phase } from '@/components/product/Overlay'
import { useTurn } from '@/components/product/useTurn'
import { Wave } from '@/components/product/Wave'
import { Button } from '@/components/ui/Button'
import { HERO } from '@/lib/demo'
import { isStill, onceSeen, useMedia, whileScrolling } from '@/lib/motion'
import { MAC, OUT, SYSTEMS } from '@/lib/release'

const layer = (depth: number, reach: number) => ({ '--depth': depth, '--reach': reach }) as CSSProperties
const at = (i: number) => ({ '--i': i }) as CSSProperties
const RING = { listening: 'listening', hearing: 'listening', thinking: 'processing', answering: 'idle', done: 'idle' } as const
const MOOD: Record<Phase, Mood> = { listening: 'listening', hearing: 'hearing', thinking: 'thinking', answering: 'answering', done: 'success' }
const PROOF = [[Scale, OUT ? 'Free' : 'Free, with no Dash account'], [AudioLines, 'Your voice stays on your computer'], [Laptop, `For ${SYSTEMS}`]] as const

export function Hero() {
  const { ask, answers, notes } = HERO, turn = useTurn(ask, answers.spoken, 'listening'), [woken, setWoken] = useState(false), [near, setNear] = useState(false), stage = useRef<HTMLDivElement>(null), answer = useRef<HTMLDivElement>(null), ring = useRef<HTMLDivElement>(null), drawn = useRef(0), [solid, setSolid] = useState(false)
  const wide = useMedia('(min-width: 1024px)'), hearing = turn.phase === 'hearing', early = hearing || turn.phase === 'listening', waiting = turn.phase === 'listening' && turn.heard === Infinity
  useEffect(() => {
    if (isStill()) { setWoken(true); turn.stop(); return }
    let timer = 0, away = () => {}
    // The question plays when the stage is on screen. The answer waits a moment for its own part, and never longer.
    const seen = new Promise<void>(tell => { away = onceSeen(answer.current!, tell, '0px 0px -120px 0px') })
    const off = onceSeen(stage.current!, () => { timer = window.setTimeout(() => { setWoken(true); turn.play(ask, answers.spoken, seen, 900) }, 250) }, '0px 0px -90px 0px')
    return () => { off(); away(); clearTimeout(timer) }
    // Once, when the page opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  // The stage opens up to the whole screen, stands still, and the crowd is pulled into the puff until only the answer is left.
  useEffect(() => {
    const pin = stage.current
    if (!pin || isStill()) return
    return whileScrolling(pin, box => {
      const held = pin.dataset.held !== undefined && matchMedia('(min-width: 1024px)').matches, high = innerHeight, room = box.height - high
      const grow = Math.min(1, Math.max(0, 1 - box.top / (high * 0.46))), pull = held ? -box.top / (room * 0.8) : (high * 0.1 - box.top) / (box.height * 0.8)
      drawn.current = Math.min(1, Math.max(0, pull))
      pin.style.setProperty('--grow', grow.toFixed(4))
      pin.style.setProperty('--edge', Math.min(grow, Math.max(0, 1 - (high - box.bottom) / (high * 0.3))).toFixed(4))
      pin.style.setProperty('--drawn', drawn.current.toFixed(4))
    })
  }, [])
  return (
    <Parallax className="relative isolate pb-6 pt-[92px] sm:pt-[104px] lg:[@media(max-height:820px)]:pt-[88px]">
      <Scene at="first" />
      <div className="on-field wrap grid justify-items-center text-center">
        {!OUT && <Link href="/practice/" className="appear mb-3 rounded-full sm:mb-4 lg:[@media(max-height:820px)]:mb-3 transition-transform active:scale-[0.98]"><NotOut link /></Link>}
        <h1 className="h-hero">
          <span className="line-in"><span>The meeting assistant</span></span>
          <span className="line-in"><span style={at(1)} className="text-brand">that stays out of the way.</span></span>
        </h1>
        <p className="lead appear mt-4 max-w-[45rem] lg:[@media(max-height:820px)]:mt-3" style={at(4)}>Someone asks. Dash finds the answer in your notes and shows it beside your call.</p>
        <div className="appear mt-5 flex flex-wrap justify-center gap-3 sm:mt-6 lg:[@media(max-height:820px)]:mt-4" style={at(6)}>
          {OUT ? <Both mac="#get" /> : <Main />}
          {!MAC && <span className="contents max-sm:[@media(max-height:700px)]:hidden"><Button href="#try" size="large" icon={MessageCircle}>Ask it something</Button></span>}
        </div>
        <p className="appear mt-4 flex items-center gap-2 text-[0.92rem] text-soft sm:hidden" style={at(8)}><Laptop size={16} className="shrink-0 text-brand" />Free, for {SYSTEMS}</p>
        <ul className="appear mt-5 flex flex-col max-sm:hidden lg:[@media(max-height:820px)]:mt-3.5 gap-x-7 gap-y-1.5 whitespace-nowrap text-left text-[0.92rem] text-soft min-[860px]:flex-row min-[860px]:justify-center" style={at(8)}>
          {PROOF.map(([Icon, text]) => <li key={text} className="flex items-center gap-2"><Icon size={16} className="shrink-0 text-brand" />{text}</li>)}
        </ul>
      </div>

      <div ref={stage} data-held="" className="hero-pin mt-6 sm:mt-7 lg:[@media(max-height:820px)]:mt-5">
        <div onPointerEnter={() => setNear(true)} onPointerLeave={() => setNear(false)} className="deep hero-stage">
          <Garland on={hearing} />
          <Crowd drawn={drawn} talking={turn.phase === 'answering'} middle={ring} onReady={() => setSolid(true)} />
          <div data-depth aria-hidden style={layer(0.1, -12)} className="stage-light absolute -inset-20 -z-10 bg-[radial-gradient(44%_50%_at_44%_56%,rgb(255_106_43/0.2),transparent_72%),radial-gradient(30%_44%_at_96%_4%,rgb(156_203_255/0.12),transparent_72%)]" />
          {/* On a small screen the answer opens where the ring stood. */}
          <div data-depth style={layer(0, 12)} className="hero-ring absolute inset-0 -z-20">
            <Ring state={!woken || waiting ? 'idle' : RING[turn.phase]} level={hearing ? voice : 0} size={wide ? 470 : 240} near={near} className="hero-spot" />
            <Puff mood={!woken || waiting ? 'idle' : MOOD[turn.phase]} size={wide ? 176 : 96} className={`hero-spot transition-opacity duration-300 ${solid ? 'opacity-0' : ''}`} />
            <div ref={ring} aria-hidden className="hero-spot size-[104px] lg:size-[178px]" />
          </div>
          <div className="hero-cards wide grid gap-4 px-4 pb-20 pt-4 sm:px-8 sm:pt-6 lg:grid-cols-[300px_1fr_430px] lg:items-start lg:gap-6 lg:px-8 lg:pb-16 lg:pt-8 lg:[@media(max-height:820px)]:pt-6">
            <div className="hero-asked mx-auto w-full max-w-[430px]">
              <div className="rounded-[20px] border border-line bg-[color-mix(in_oklab,var(--panel)_82%,transparent)] backdrop-blur-xl p-4 lg:p-5 shadow-[inset_0_1px_0_rgb(255_255_255/0.07)]">
                <p className="flex items-center gap-2 text-[0.88rem] text-faint"><Volume2 size={16} />Playing on this computer</p>
                <Wave on={hearing} className="mt-3 h-7 lg:mt-5 lg:h-12" />
                <p className="mt-3 min-h-[1.4em] text-[1.06rem] lg:mt-5 lg:min-h-[3.1em] font-[550] leading-snug">
                  {ask.split(' ').map((word, i) => <span key={i} data-word className="transition-opacity duration-200" style={{ opacity: i < turn.heard ? 1 : 0 }}>{word} </span>)}
                </p>
              </div>
            </div>
            <span className="hidden lg:block" />
            <div ref={answer} className="hero-answer mx-auto w-full max-w-[430px]">
              <div data-word className={`transition-[opacity,transform] duration-500 ease-settle ${early ? 'max-lg:translate-y-3 max-lg:scale-[0.97] max-lg:opacity-0' : ''}`}>
                <Overlay phase={turn.phase} ask={ask} answer={answers.spoken} heard={turn.heard} shown={turn.shown} from={notes} />
              </div>
            </div>
          </div>
          <div className="wide absolute inset-x-0 bottom-0 flex items-center justify-between gap-4 px-5 py-4 text-[0.86rem] text-faint sm:px-12">
            <span>A prepared example. Dash writes its own answers.</span>
            <Button size="small" kind="ghost" icon={RotateCcw} aria-disabled={turn.phase !== 'done'} onClick={() => { if (turn.phase === 'done') turn.play() }}>Play again</Button>
          </div>
        </div>
      </div>
    </Parallax>
  )
}
