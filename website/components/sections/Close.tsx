'use client'
import { useRef, useState, type ReactNode } from 'react'
import { Main, Second } from '@/components/Get'
import { Crowd } from '@/components/Crowd'
import { Puff } from '@/components/Puff'
import { Rise, Words } from '@/components/Rise'
import { Scene } from '@/components/Scene'
import { useMedia } from '@/lib/motion'

/** The end of the first page. Dash looks forward to it when the button is about to be pressed. */
export function Close() {
  const [near, setNear] = useState(false), [cheers, setCheers] = useState(0), [solid, setSolid] = useState(false), spot = useRef<HTMLDivElement>(null), words = useRef<HTMLDivElement>(null), wide = useMedia('(min-width: 768px)')
  return (
    <section className="deep relative isolate overflow-clip"><Scene at="end" /><Crowd what="ticks" talking={near} cheers={cheers} middle={spot} keep={words} onReady={() => setSolid(true)} />
      <div className="wrap grid min-h-[min(100svh,1000px)] place-content-center justify-items-center py-[clamp(170px,17vw,230px)] text-center">
        <div ref={words} className="grid justify-items-center">
        <Words className="h-one max-w-3xl">Take it to your next meeting.</Words>
        <div aria-hidden className="relative my-3 h-36 w-full sm:h-44"><div ref={spot} className="absolute left-1/2 top-1/2 size-[104px] -translate-x-1/2 -translate-y-1/2 sm:size-[132px]" /><Puff mood={near ? 'success' : 'idle'} size={wide ? 128 : 104} className={`absolute left-1/2 top-1/2 -translate-x-[58.6%] -translate-y-[45%] transition-opacity duration-300 ${solid ? 'opacity-0' : ''}`} /></div>
        <Rise className="lead max-w-lg">Tell the others that you use it.</Rise>
        <Rise className="mt-8 flex flex-wrap justify-center gap-3">
          <span onPointerEnter={() => { setNear(true); setCheers(n => n + 1) }} onPointerLeave={() => setNear(false)} onFocus={() => setNear(true)} onBlur={() => setNear(false)}><Main /></span>
          <Second />
        </Rise>
        </div>
      </div>
    </section>
  )
}

/** The end of every other page: one sentence, and the one thing that comes next. */
export const End = ({ title, text, children }: { title: string; text: string; children: ReactNode }) => (
  <section className="deep">
    <div className="wrap flex flex-wrap items-center justify-between gap-x-12 gap-y-8 py-[clamp(60px,7vw,92px)]">
      <div className="max-w-xl"><Words className="h-two">{title}</Words><Rise className="lead mt-3">{text}</Rise></div>
      <Rise i={2} className="flex flex-wrap gap-3">{children}</Rise>
    </div>
  </section>
)
