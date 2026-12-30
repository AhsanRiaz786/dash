'use client'
import Link from 'next/link'
import { useEffect, useState } from 'react'
import { choose, start, useChoice } from '@/lib/clarity'
import { CLARITY } from '@/lib/visits'
import { isStill } from '@/lib/motion'
import { Puff, type Mood } from './Puff'
import { Rise } from './Rise'
import { Button } from './ui/Button'
import { Toggle } from './ui/Choice'

type Scene = 'ask' | 'yes' | 'sad' | 'cry' | 'fine' | 'gone'
const SAYS: Record<Exclude<Scene, 'gone'>, [string, Mood]> = {
  ask: ['May we see how this page is used?', 'idle'], yes: ['Thank you!', 'success'],
  sad: ['Oh… okay.', 'gloomy'], cry: ['Oh… okay.', 'crying'], fine: ['No worries. Enjoy the page.', 'success'],
}
const NEXT: Partial<Record<Scene, [Scene, number]>> = { yes: ['gone', 2000], sad: ['cry', 900], cry: ['fine', 1500], fine: ['gone', 2200] }

/** Asks once. The answer counts at the press, and the puff's little show after it can be ignored. */
export function Visits() {
  const choice = useChoice(), [scene, setScene] = useState<Scene>('ask'), [late, setLate] = useState(false)
  useEffect(() => { if (CLARITY) start(); const timer = setTimeout(() => setLate(true), 2600); return () => clearTimeout(timer) }, [])
  useEffect(() => {
    const [to, after] = NEXT[scene] ?? []
    if (!to) return
    const timer = setTimeout(() => setScene(to), after)
    return () => clearTimeout(timer)
  }, [scene])
  if (!CLARITY || !late || scene === 'gone' || scene === 'ask' && choice) return null
  const [words, mood] = SAYS[scene]
  return (
    <section aria-label="Your visit" className="visits">
      <Puff mood={mood} size={84} className="-my-2 -ml-1 shrink-0" />
      <div className="min-w-0 flex-1">
        <p key={words} role="status" className="appear font-[600] leading-snug">{words}</p>
        {scene === 'ask' && <>
          <p className="mt-1 text-[0.9rem] leading-snug text-soft">Microsoft Clarity shows us clicks and scrolling, never what you type. <Link href="/privacy/#visits" className="underline decoration-line underline-offset-4 hover:text-ink">Details</Link></p>
          <div className="mt-3 grid grid-cols-2 gap-2">
            <Button size="small" onClick={() => { choose('yes'); setScene('yes') }}>Accept</Button>
            <Button size="small" onClick={() => { choose('no'); setScene(isStill() ? 'fine' : 'sad') }}>Decline</Button>
          </div>
        </>}
      </div>
    </section>
  )
}

/** The same choice on the privacy page, so it can be taken back as easily as it was given. */
export function VisitsChoice() {
  const choice = useChoice()
  if (!CLARITY) return null
  return (
    <Rise className="wrap pb-[clamp(56px,8vw,110px)]"><div id="visits" className="card flex scroll-mt-28 flex-wrap items-center justify-between gap-x-8 gap-y-4 p-5 sm:p-7">
      <div className="max-w-[60ch]"><p className="font-[600]">Show us how this website is used</p><p className="mt-1 text-soft">With your yes, Microsoft Clarity records clicks and scrolling here and sets cookies for it. The words on the page and everything you type are hidden from it. Never in the app.</p></div>
      <Toggle label="Show us how this website is used" on={choice === 'yes'} onSet={on => choose(on ? 'yes' : 'no')} />
    </div></Rise>
  )
}
