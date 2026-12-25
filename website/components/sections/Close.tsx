'use client'
import { useState, type ReactNode } from 'react'
import { Main, Second } from '@/components/Get'
import { Light } from '@/components/Light'
import { Puff } from '@/components/Puff'
import { Rise, Words } from '@/components/Rise'
import { Scene } from '@/components/Scene'
import { useMedia } from '@/lib/motion'

/** The end of the first page. The line closes into a ring when the button is about to be pressed. */
export function Close() {
  const [near, setNear] = useState(false), wide = useMedia('(min-width: 768px)')
  return (
    <section className="deep relative isolate overflow-clip"><Scene at="end" />
      <div className="wrap grid justify-items-center py-[clamp(110px,15vw,200px)] text-center">
        <Words className="h-one max-w-3xl">Say your next answer out loud first.</Words>
        <div aria-hidden className="relative h-28 w-full sm:h-32"><Light mode={near ? 'listening' : 'line'} radius={wide ? 200 : 120} className="absolute left-1/2 top-1/2 -z-10 h-[620px] w-screen -translate-x-1/2 -translate-y-1/2" /><Puff mood={near ? 'success' : 'idle'} size={wide ? 128 : 104} className="absolute left-1/2 top-1/2 -translate-x-[58.6%] -translate-y-[62%]" /></div>
        <Rise className="lead max-w-lg">Dash is free, and what you practise stays yours.</Rise>
        <Rise className="mt-8 flex flex-wrap justify-center gap-3">
          <span onPointerEnter={() => setNear(true)} onPointerLeave={() => setNear(false)} onFocus={() => setNear(true)} onBlur={() => setNear(false)}><Main /></span>
          <Second />
        </Rise>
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
