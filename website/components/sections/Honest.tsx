'use client'
import { Ban, BookOpen, Briefcase, Check, Hand, School, Users, type IconType } from '@/components/icons'
import { useState } from 'react'
import { Rise, Words } from '@/components/Rise'
import { Button } from '@/components/ui/Button'
import { Segments } from '@/components/ui/Choice'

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
