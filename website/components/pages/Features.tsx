'use client'
import { AudioLines, Crop, FileText, Keyboard, PanelTop, SlidersHorizontal, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { SystemSwitch } from '@/components/pages/SystemSwitch'
import { Shot } from '@/components/product/Shot'
import { Rise, Words } from '@/components/Rise'
import { LinkPill } from '@/components/ui/Button'
import { useSystem } from '@/lib/platform'

type Part = { id: string; icon: LucideIcon; title: string; text: string; details: [string, string][]; shot: string; alt: string }
const PARTS: Part[] = [
  { id: 'live', icon: AudioLines, title: 'It hears the question.', text: 'Press one shortcut and Dash listens to what your computer plays, or to a microphone. When someone asks something, the answer opens at the edge of your screen.', shot: 'live-dark', alt: 'The Live page while Dash hears a voice', details: [['Knows a question from small talk', 'You decide how sure it must be before it answers.'], ['Waits for the end', 'A short pause tells it that the question is complete.'], ['Remembers the last few', 'So “how would you make that faster?” makes sense.']] },
  { id: 'anywhere', icon: Crop, title: 'It reads what you point at.', text: 'Select text in any app, or draw a box around code, a diagram or an error. One shortcut later you have an explanation next to it.', shot: 'code', alt: 'Code explained in the Live page', details: [['Selected text', 'Your clipboard stays exactly as it was.'], ['A part of the screen', 'Draw a box on any display you have.'], ['The whole screen', 'For a full task in one go.']] },
  { id: 'documents', icon: FileText, title: 'It knows your own notes.', text: 'Add your résumé, slides, papers or code. Dash looks there first, so answers use your real experience and never invent a job you did not have.', shot: 'documents-dark', alt: 'Documents and notes added to Dash', details: [['PDF, Word, text and code', 'Up to 25 MB for each file.'], ['Searched on your computer', 'Only a fitting passage goes along with a question.'], ['What you prepare for', 'A job description keeps every answer on the point.']] },
  { id: 'overlay', icon: PanelTop, title: 'It stays out of your way.', text: 'Answers open in a small window that never takes the keyboard from you. Make it bigger, lighter or more solid, and put it in any corner.', shot: 'overlay-settings', alt: 'Settings for the answer window', details: [['Three answer styles', 'Sentences to say, key points, or the full reasoning.'], ['Goes away by itself', 'Pin it to keep it, or bring the last answer back.'], ['An ordinary window', 'It can be seen when you share your screen.']] },
]

const KEYS: [string, string, string][] = [
  ['Start or stop listening', 'Ctrl Alt L', '⌘ ⇧ L'], ['Ask about the selected text', 'Ctrl Alt G', '⌘ ⇧ G'], ['Ask about a part of the screen', 'Ctrl Alt I', '⌘ ⇧ I'], ['Ask about the whole screen', 'Ctrl Alt 9', '⌘ ⇧ 9'],
  ['Earlier answer', 'Ctrl Alt ←', '⌃ ⌘ ←'], ['Later answer', 'Ctrl Alt →', '⌃ ⌘ →'], ['Keep answers open', 'Ctrl Alt P', '⌃ ⌘ P'], ['Show or hide the answer window', 'Ctrl Alt H', '⌘ ⇧ H'], ['Start a new topic', 'Ctrl Alt X', '⌘ ⇧ X'], ['Show this list', 'Ctrl Alt /', '⌘ ⇧ /'],
]

const Section = ({ part: { id, icon: Icon, title, text, details, shot, alt }, turned }: { part: Part; turned: boolean }): ReactNode => (
  <section id={id} className={turned ? 'deep' : ''}>
    <div className={`band wrap grid items-center gap-10 lg:gap-16 ${turned ? 'lg:grid-cols-[1.3fr_1fr]' : 'lg:grid-cols-[1fr_1.3fr]'}`}>
      <div className={turned ? 'lg:order-2' : ''}>
        <span className="grid size-12 place-items-center rounded-[15px] bg-brand/14 text-brand"><Icon size={23} /></span>
        <Words className="h-two mt-6">{title}</Words>
        <Rise className="mt-4 text-soft">{text}</Rise>
        <dl className="mt-7 grid gap-4">{details.map(([name, about], i) => <Rise key={name} i={i} className="border-l-2 border-warm pl-4"><dt className="font-[600]">{name}</dt><dd className="text-[0.96rem] text-soft">{about}</dd></Rise>)}</dl>
      </div>
      <Rise i={1}><Shot name={shot} alt={alt} /></Rise>
    </div>
  </section>
)

export function Features() {
  const mac = useSystem() === 'mac'
  return (
    <>
      <div className="wrap appear flex flex-wrap gap-2 pb-6">{PARTS.map(({ id, icon, title }) => <LinkPill key={id} icon={icon} href={`#${id}`}>{title.replace('.', '')}</LinkPill>)}</div>
      {PARTS.map((part, i) => <Section key={part.id} part={part} turned={i % 2 === 1} />)}
      <section id="shortcuts" className="border-t border-line bg-sunk/60">
        <div className="band wrap">
          <div className="flex flex-wrap items-end justify-between gap-6">
            <div><Words className="h-two">Ten shortcuts, all yours to change.</Words><Rise className="lead mt-4">They work in any app. Dash tells you when another program already uses one.</Rise></div>
            <SystemSwitch />
          </div>
          <Rise as="dl" className="mt-9 grid gap-x-12 md:grid-cols-2">
            {KEYS.map(([name, windows, apple]) => <div key={name} className="flex items-center justify-between gap-4 border-t border-line py-3.5"><dt className="flex items-center gap-3"><Keyboard size={17} className="text-faint" />{name}</dt><dd className="flex shrink-0 gap-1">{(mac ? apple : windows).split(' ').map(key => <kbd key={key}>{key}</kbd>)}</dd></div>)}
          </Rise>
          <Rise className="mt-10 flex items-start gap-4 border-t border-line pt-8"><SlidersHorizontal size={20} className="mt-1 shrink-0 text-brand" /><p className="max-w-2xl text-soft"><strong className="font-[600] text-ink">Make it yours.</strong> Colours, corner, text size, answer length, models, how long Dash waits, what it remembers: each setting changes at once, and every group can be reset.</p></Rise>
        </div>
      </section>
    </>
  )
}
