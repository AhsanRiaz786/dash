'use client'
import { AudioLines, Crop, FileText, Keyboard, PanelTop, SlidersHorizontal, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { Draw, Find, Playground, Sure } from '@/components/pages/Demos'
import { SystemSwitch } from '@/components/pages/SystemSwitch'
import { Rise, Words } from '@/components/Rise'
import { LinkPill } from '@/components/ui/Button'
import { useSystem } from '@/lib/platform'

const PARTS: [string, LucideIcon, string][] = [['live', AudioLines, 'Hears the question'], ['anywhere', Crop, 'Reads what you point at'], ['documents', FileText, 'Knows your notes'], ['overlay', PanelTop, 'Stays out of your way'], ['shortcuts', Keyboard, 'Shortcuts']]

const KEYS: [string, string, string][] = [
  ['Start or stop listening', 'Ctrl Alt L', '⌃ ⌘ L'], ['Ask about the selected text', 'Ctrl Alt G', '⌃ ⌘ G'], ['Ask about a part of the screen', 'Ctrl Alt I', '⌃ ⌘ I'], ['Ask about the whole screen', 'Ctrl Alt 9', '⌃ ⌘ 9'],
  ['Earlier answer', 'Ctrl Alt ←', '⌃ ⌘ ←'], ['Later answer', 'Ctrl Alt →', '⌃ ⌘ →'], ['Keep answers open', 'Ctrl Alt P', '⌃ ⌘ P'], ['Show or hide the answer window', 'Ctrl Alt H', '⌃ ⌘ H'], ['Start a new topic', 'Ctrl Alt X', '⌃ ⌘ X'], ['Show this list', 'Ctrl Alt /', '⌃ ⌘ /'],
]

const Top = ({ icon: Icon, title, children }: { icon: LucideIcon; title: string; children: ReactNode }) => (
  <div><span className="grid size-12 place-items-center rounded-[15px] bg-brand/14 text-brand"><Icon size={23} /></span><Words className="h-two mt-6">{title}</Words><Rise className="lead mt-4 max-w-xl">{children}</Rise></div>
)
const Facts = ({ items, className = '' }: { items: [string, string][]; className?: string }) => <dl className={`grid gap-x-10 gap-y-5 ${className}`}>{items.map(([name, about], i) => <Rise key={name} i={i} className="border-t border-line pt-4"><dt className="font-[600]">{name}</dt><dd className="mt-0.5 text-[0.96rem] text-soft">{about}</dd></Rise>)}</dl>

/** Four things Dash does. Each one can be tried right here. */
export function Features() {
  const mac = useSystem() === 'mac'
  return (
    <>
      <div className="wrap appear flex flex-wrap gap-2 pb-4">{PARTS.map(([id, icon, label]) => <LinkPill key={id} icon={icon} href={`#${id}`}>{label}</LinkPill>)}</div>
      <section id="live" className="band wrap grid items-start gap-12 lg:grid-cols-[1fr_1.05fr] lg:gap-20">
        <div className="lg:sticky lg:top-[120px]">
          <Top icon={AudioLines} title="It hears the question.">Press one shortcut and Dash listens to what your computer plays, or to a microphone. It lets small talk pass and answers what is meant for you.</Top>
          <Facts className="mt-9" items={[['Waits for the end', 'A short pause tells it that the question is complete.'], ['Remembers the last few', 'So “how would you make that faster?” makes sense.']]} />
        </div>
        <Rise i={1}><Sure /></Rise>
      </section>
      <section id="anywhere" className="deep">
        <div className="band wrap">
          <Top icon={Crop} title="It reads what you point at.">Select text in any app, or draw a box around code, a diagram or an error. Try it on this small screen.</Top>
          <Rise className="mt-10"><Draw /></Rise>
          <Facts className="mt-12 md:grid-cols-3" items={[['Selected text', 'Your clipboard stays exactly as it was.'], ['A part of the screen', 'Draw a box on any display you have.'], ['The whole screen', 'For a full task in one go.']]} />
        </div>
      </section>
      <section id="documents" className="band wrap grid items-start gap-12 lg:grid-cols-[1.25fr_1fr] lg:gap-20">
        <Rise className="lg:order-1"><Find /></Rise>
        <div className="max-lg:order-first lg:sticky lg:top-[120px] lg:order-2">
          <Top icon={FileText} title="It knows your own notes.">Add your résumé, slides, papers or code. Dash looks there first and tells the AI not to invent the rest. Check every answer all the same.</Top>
          <Facts className="mt-9" items={[['PDF, Word, text and code', 'Up to 25 MB for each file.'], ['Searched on your computer', 'Only a passage that fits goes along with a question.'], ['What you prepare for', 'A job description keeps every answer on the point.']]} />
        </div>
      </section>
      <section id="overlay" className="deep">
        <div className="band wrap">
          <Top icon={PanelTop} title="It stays out of your way.">Answers open in a small window that never takes the keyboard from you. Move these and see it change, as in the app.</Top>
          <Rise className="mt-10"><Playground /></Rise>
          <Facts className="mt-12 md:grid-cols-3" items={[['Goes away by itself', 'Pin it to keep it, or bring the last answer back.'], ['An ordinary window', 'Assume others can see it when you share your screen.'], ['Hidden stays hidden', 'Put it away with a shortcut and it waits until you ask.']]} />
        </div>
      </section>
      <section id="shortcuts">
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
