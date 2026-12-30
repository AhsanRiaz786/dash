'use client'
import { SYSTEMS } from '@/lib/release'
import { Ban, BookOpen, Briefcase, Check, Hand, Minus, School, Users, type IconType } from '@/components/icons'
import { useEffect, useRef, useState } from 'react'
import { Main } from '@/components/Get'
import { Rise, Words } from '@/components/Rise'
import { Button } from '@/components/ui/Button'
import { Segments } from '@/components/ui/Choice'
import { Receipt } from '@/components/ui/Show'
import { isStill, onceSeen } from '@/lib/motion'

type Place = { id: string; label: string; icon: IconType; verdict: string; why: string; tone: 'good' | 'warm' | 'bad'; mark: IconType; next: { label: string; href: string } }
const PLACES: Place[] = [
  { id: 'practice', label: 'Practice', icon: BookOpen, tone: 'good', mark: Check, verdict: 'Yes. This is what it does best.', why: 'Practise alone, run a mock interview, or study with your own notes. Nobody else is affected.', next: { label: 'Practise a question', href: '/practice/' } },
  { id: 'meeting', label: 'Meeting', icon: Users, tone: 'warm', mark: Hand, verdict: 'Yes, once the others know.', why: 'Tell people that you use a helper. In some places everyone has to agree before a conversation is written down.', next: { label: 'What Dash writes down', href: '/privacy/' } },
  { id: 'interview', label: 'Interview', icon: Briefcase, tone: 'warm', mark: Hand, verdict: 'Only if the interviewer agrees.', why: 'Many companies forbid live help, and using it anyway can cost you the offer. Ask first, or use Dash the day before.', next: { label: 'Prepare the day before', href: '/practice/#mock' } },
  { id: 'exam', label: 'Exam', icon: School, tone: 'bad', mark: Ban, verdict: 'No. Close it before you start.', why: 'Exams and supervised tests forbid outside help. Dash does not hide from the software that checks for it.', next: { label: 'Study with it instead', href: '/features/#documents' } },
]
const TONES = { good: 'bg-good/14 text-good', warm: 'bg-warm/16 text-warm-ink', bad: 'bg-bad/14 text-bad' }
const FITS = ['You practise for interviews and want honest feedback', 'You learn best by asking your own notes', 'You want to choose the provider and keep the keys yourself']
const NOT = ['You need a language other than English', 'You want a phone app: Dash runs on computers only', 'You want full meeting minutes: Dash keeps questions, not calls']

const List = ({ title, items, icon: Icon, look }: { title: string; items: string[]; icon: IconType; look: string }) => (
  <Rise><h3 className="text-[1.35rem]">{title}</h3><ul className="mt-4">{items.map(text => <li key={text} className="flex gap-3.5 border-t border-line py-3.5"><span className={`mt-0.5 grid size-6 shrink-0 place-items-center rounded-full ${look}`}><Icon size={14} /></span>{text}</li>)}</ul></Rise>
)

/** Pick where you want to use it and get a straight answer. */
export function Right() {
  const [id, setId] = useState('interview'), place = PLACES.find(p => p.id === id)!, Mark = place.mark
  return (
    <section className="band wrap">
      <div className="grid items-end gap-8 lg:grid-cols-[1fr_auto]">
        <Words>Can I use it here?</Words>
        <Rise><Segments label="Where you want to use it" panel="verdict" options={PLACES} value={id} onPick={setId} /></Rise>
      </div>
      <Rise className="card mt-7 p-6 sm:p-9">
        <div id="verdict" role="tabpanel" aria-label={place.label} aria-live="polite" key={id} className="appear flex flex-wrap items-center gap-x-8 gap-y-6">
          <span className={`pop grid size-[72px] shrink-0 place-items-center rounded-[22px] ${TONES[place.tone]}`}><Mark size={34} /></span>
          <div className="min-w-0 flex-[1_1_320px]"><p className="font-display text-[clamp(1.45rem,1.2rem+1.1vw,2.05rem)] font-[600] leading-[1.15] tracking-[-0.01em]">{place.verdict}</p><p className="mt-2 max-w-2xl text-soft">{place.why}</p></div>
          <Button href={place.next.href} next>{place.next.label}</Button>
        </div>
      </Rise>
      <div className="mt-14 grid gap-x-14 gap-y-10 md:grid-cols-2">
        <List title="A good fit if" items={FITS} icon={Check} look="bg-good/14 text-good" />
        <List title="Not the right tool if" items={NOT} icon={Minus} look="bg-ink/10 text-soft" />
      </div>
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
        <Receipt title="What Dash costs" total={{ label: 'You pay us', value: '$0' }} rows={[{ label: 'The app', note: `For ${SYSTEMS}`, value: '$0' }, { label: 'Updates', note: 'Every one', value: '$0' }, { label: 'Speech to text', note: 'On your computer', value: '$0' }, { label: 'Answers', note: 'On the free plan of Groq or Google, within its limits', value: '$0' }]} />
      </div></div>
    </div>
  )
}

export const Price = () => (
  <section className="border-y border-line bg-sunk/60">
    <div className="band wrap grid items-center gap-12 lg:grid-cols-[1.1fr_0.9fr] lg:gap-20">
      <div>
        <Words>Free, and it stays free.</Words>
        <Rise className="lead mt-5 max-w-xl">There is no trial, no paid version and nothing to cancel. The licence (MIT) lets anyone use, copy and change Dash. This version stays free for everyone, whatever comes later.</Rise>
        <Rise as="ul" className="mt-7 grid gap-3">
          {['Dash has no AI of its own, so it uses the one you choose', 'Groq and Google are AI companies. A free account with one is enough', 'Or Ollama, an AI that runs on your own computer, with no account'].map(text => <li key={text} className="flex gap-3"><Check size={18} className="mt-1 shrink-0 tick" />{text}</li>)}
        </Rise>
        <Rise className="mt-9"><Main /></Rise>
      </div>
      <Printed />
    </div>
  </section>
)
