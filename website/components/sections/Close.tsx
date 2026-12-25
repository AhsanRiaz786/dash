'use client'
import { Download } from 'lucide-react'
import { useState } from 'react'
import { Light } from '@/components/Light'
import { Rise, Words } from '@/components/Rise'
import { Button } from '@/components/ui/Button'
import { useMedia } from '@/lib/motion'

/** The line closes into a ring when the button is about to be pressed. */
export function Close({ title = 'Your next question is coming.', text = 'Be ready for it. Dash is free, open source and yours to keep.', more = { label: 'See the setup', href: '/setup/' } }: { title?: string; text?: string; more?: { label: string; href: string } }) {
  const [near, setNear] = useState(false), wide = useMedia('(min-width: 768px)')
  return (
    <section className="deep relative isolate overflow-clip">
      <div className="wrap grid justify-items-center py-[clamp(110px,15vw,200px)] text-center">
        <Words className="h-one max-w-3xl">{title}</Words>
        <div aria-hidden className="relative h-28 w-full sm:h-32"><Light mode={near ? 'listening' : 'line'} radius={wide ? 200 : 120} className="absolute left-1/2 top-1/2 -z-10 h-[620px] w-screen -translate-x-1/2 -translate-y-1/2" /></div>
        <Rise className="lead max-w-lg">{text}</Rise>
        <Rise className="mt-8 flex flex-wrap justify-center gap-3">
          <span onPointerEnter={() => setNear(true)} onPointerLeave={() => setNear(false)} onFocus={() => setNear(true)} onBlur={() => setNear(false)}><Button href="/download/" kind="main" size="large" icon={Download}>Get Dash free</Button></span>
          <Button href={more.href} size="large" kind="ghost" next>{more.label}</Button>
        </Rise>
      </div>
    </section>
  )
}
