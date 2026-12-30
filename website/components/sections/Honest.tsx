'use client'
import { SYSTEMS } from '@/lib/release'
import { Ban, BookOpen, Briefcase, Check, Hand, School, Users, type IconType } from '@/components/icons'
import { useEffect, useRef, useState } from 'react'
import { Main } from '@/components/Get'
import { Rise, Words } from '@/components/Rise'
import { Thread } from '@/components/Thread'
import { Button } from '@/components/ui/Button'
import { Segments } from '@/components/ui/Choice'
import { Receipt } from '@/components/ui/Show'
import { isStill, onceSeen } from '@/lib/motion'
import { Tick } from '@/components/ui/Tick'

type Place = { id: string; label: string; icon: IconType; verdict: string; why: string; tone: 'good' | 'warm' | 'bad'; mark: IconType; next: { label: string; href: string } }
const PLACES: Place[] = [
  { id: 'meeting', label: 'Meeting', icon: Users, tone: 'warm', mark: Hand, verdict: 'Yes, once the others know.', why: 'In some places everyone has to agree before a conversation is written down.', next: { label: 'What Dash writes down', href: '/privacy/' } },
  { id: 'practice', label: 'Practice', icon: BookOpen, tone: 'good', mark: Check, verdict: 'Yes. This is what it does best.', why: 'Nobody else is affected.', next: { label: 'Practise a question', href: '/practice/' } },
  { id: 'interview', label: 'Interview', icon: Briefcase, tone: 'warm', mark: Hand, verdict: 'Only if the interviewer agrees.', why: 'Many companies forbid live help. Ask first.', next: { label: 'Prepare the day before', href: '/practice/#mock' } },
  { id: 'exam', label: 'Exam', icon: School, tone: 'bad', mark: Ban, verdict: 'No. Close it before you start.', why: 'Exams forbid outside help, and Dash does not hide from the software that checks.', next: { label: 'Study with it instead', href: '/features/#documents' } },
]
const TONES = { good: 'bg-good/14 text-good', warm: 'bg-warm/16 text-warm-ink', bad: 'bg-bad/14 text-bad' }


/** Pick where you want to use it and get a straight answer. */
export function Right() {
  const [id, setId] = useState('meeting'), place = PLACES.find(p => p.id === id)!, Mark = place.mark
  return (
    <section className="band wrap">
      <div className="grid items-end gap-8 lg:grid-cols-[1fr_auto]">
        <Words>Can I use it here?</Words>
        <Rise><Segments label="Where you want to use it" panel="verdict" options={PLACES} value={id} onPick={setId} /></Rise>
      </div>
      <Rise className="card mt-7 p-6 sm:p-9">
        <div id="verdict" role="tabpanel" aria-label={place.label} aria-live="polite" key={id} className="appear flex flex-wrap items-center gap-x-8 gap-y-6">
          <span className={`pop grid size-[72px] shrink-0 place-items-center rounded-[22px] ${TONES[place.tone]}`}><Mark size={34} /></span>
          <div className="min-w-0 flex-[1_1_320px]"><p className="font-display text-[clamp(1.45rem,1.2rem+1.1vw,2.05rem)] font-[600] leading-[1.15] tracking-[-0.03em]">{place.verdict}</p><p className="mt-2 max-w-2xl text-soft">{place.why}</p></div>
          <Button href={place.next.href} next>{place.next.label}</Button>
        </div>
      </Rise>
    </section>
  )
}

/** The receipt comes out of the slot when it is first seen. */
function Printed() {
  const paper = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const element = paper.current
    if (!element || isStill() || element.getBoundingClientRect().top < innerHeight * 0.7) return
    element.style.transform = 'translateY(-102%)'
    return onceSeen(element.parentElement!, () => element.animate([{ transform: 'translateY(-102%)' }, { transform: 'translateY(-64%)', offset: 0.3 }, { transform: 'translateY(-60%)', offset: 0.42 }, { transform: 'translateY(-22%)', offset: 0.72 }, { transform: 'translateY(-19%)', offset: 0.82 }, { transform: 'none' }], { duration: 1100, easing: 'ease-out' }).finished.finally(() => { element.style.transform = '' }), '0px 0px -30% 0px')
  }, [])
  return (
    <div className="mx-auto w-full max-w-[430px]">
      <div aria-hidden className="relative z-10 h-4 rounded-full bg-graphite shadow-[inset_0_2px_3px_rgb(0_0_0/0.5),inset_0_-1px_0_rgb(255_255_255/0.12)]" />
      <div className="-mt-2 overflow-hidden px-4 pb-2"><div ref={paper}>
        <Receipt title="What Dash costs" total={{ label: 'You pay us', value: '$0' }} rows={[{ label: 'The app', note: `For ${SYSTEMS}`, value: '$0' }, { label: 'Updates', note: 'Every one', value: '$0' }, { label: 'Speech to text', note: 'On your computer', value: '$0' }, { label: 'Answers', note: 'Within the limits of the free plan', value: '$0' }]} />
      </div></div>
    </div>
  )
}

export const Price = () => (
  <section className="relative isolate overflow-clip border-y border-line bg-sunk/60"><Thread way="loop" />
    <div className="band wrap grid items-center gap-12 lg:grid-cols-[1.1fr_0.9fr] lg:gap-20">
      <div>
        <Words>Free, at home and at work.</Words>
        <Rise className="lead mt-5 max-w-xl">No trial and no paid version.</Rise>
        <Rise as="ul" className="mt-7 grid gap-3">
          {['Answers come from Groq or Google, on their free plan', 'Or from Ollama, on your own computer'].map(text => <li key={text} className="flex gap-3"><Tick size={22} className="mt-0.5" />{text}</li>)}
        </Rise>
        <Rise className="mt-9"><Main /></Rise>
      </div>
      <Printed />
    </div>
  </section>
)
