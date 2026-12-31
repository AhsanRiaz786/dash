'use client'
import { AudioLines, Crop, Download, FileText, Hand, Keyboard, Laptop, ListChecks, MessagesSquare, Mic, MousePointer2, PanelTop, Pencil, Users, type IconType } from '@/components/icons'
import type { ReactNode } from 'react'
import { Draw, Find, Playground, Sure } from '@/components/pages/Demos'
import { Afterwards } from '@/components/sections/Afterwards'
import { Talk } from '@/components/sections/Minutes'
import { Rise, Words } from '@/components/Rise'
import { LinkPill } from '@/components/ui/Button'

const PARTS: [string, IconType, string][] = [['live', AudioLines, 'Hears the question'], ['notes', ListChecks, 'Writes down your tasks'], ['anywhere', Crop, 'Reads what you point at'], ['documents', FileText, 'Knows your notes'], ['overlay', PanelTop, 'Stays out of your way'], ['shortcuts', Keyboard, 'Shortcuts']]

const KEYS: [string, string][] = [
  ['Start or stop listening', 'Ctrl Alt L'], ['Open the bar in any app', 'Ctrl Alt J'], ['Speak into any app', 'Ctrl Alt W'], ['Ask about the selected text', 'Ctrl Alt G'], ['Ask about a part of the screen', 'Ctrl Alt I'], ['Ask about the whole screen', 'Ctrl Alt 9'],
  ['Earlier answer', 'Ctrl Alt ←'], ['Later answer', 'Ctrl Alt →'], ['Keep answers open', 'Ctrl Alt P'], ['Show or hide the answer window', 'Ctrl Alt H'], ['Start a new topic', 'Ctrl Alt X'], ['Show this list', 'Ctrl Alt /'], ['New chat', 'Ctrl N'], ['Fold the menu', 'Ctrl B'],
]

const Top = ({ icon: Icon, title, children }: { icon: IconType; title: string; children: ReactNode }) => (
  <div><span className="sign" style={{ '--side': '48px' } as React.CSSProperties}><Icon size={23} /></span><Words className="h-two mt-6">{title}</Words><Rise className="lead mt-4 max-w-xl">{children}</Rise></div>
)
const Facts = ({ items, className = '' }: { items: [IconType, string][]; className?: string }) => <ul className={`flex flex-wrap gap-x-8 gap-y-3 ${className}`}>{items.map(([Icon, name], i) => <Rise as="li" key={name} i={i} className="flex items-center gap-2.5 font-[550]"><Icon size={18} className="shrink-0 text-warm" />{name}</Rise>)}</ul>

/** What Dash does. Each part can be tried right here. */
export function Features() {
  return (
    <>
      <div className="wrap appear flex flex-wrap gap-2 pb-4">{PARTS.map(([id, icon, label]) => <LinkPill key={id} icon={icon} href={`#${id}`}>{label}</LinkPill>)}</div>
      <section id="live" className="band wrap grid items-start gap-12 lg:grid-cols-[1fr_1.05fr] lg:gap-20">
        <div className="lg:sticky lg:top-[120px]">
          <Top icon={AudioLines} title="It hears the question.">Small talk passes. Questions get an answer.</Top>
          <Facts className="mt-9" items={[[MessagesSquare, 'Remembers the last few'], [Pencil, 'Spells your names right']]} />
        </div>
        <Rise i={1}><Sure /></Rise>
      </section>
      <section id="notes" className="border-t border-line">
        <div className="band wrap">
          <Top icon={ListChecks} title="It writes down your tasks.">What you promised, what others promised, what is decided and what is open.</Top>
          <Rise className="mt-10"><Talk /></Rise>
          <Facts className="mt-12 md:grid-cols-3" items={[[MessagesSquare, 'Ask about any meeting later'], [FileText, 'Keep the full transcript'], [Download, 'Save it as a file']]} />
        </div>
      </section>
      <Afterwards />
      <section id="anywhere" className="deep">
        <div className="band wrap">
          <Top icon={Crop} title="It reads what you point at.">Draw a box around anything. Try it here.</Top>
          <Rise className="mt-10"><Draw /></Rise>
          <Facts className="mt-12" items={[[MousePointer2, 'Selected text works too'], [Hand, 'Your clipboard stays as it was'], [Mic, 'Speak, and it types there'], [PanelTop, 'Or open one small bar with Ctrl Alt J']]} />
        </div>
      </section>
      <section id="documents" className="band wrap grid items-start gap-12 lg:grid-cols-[1.25fr_1fr] lg:gap-20">
        <Rise className="lg:order-1"><Find /></Rise>
        <div className="max-lg:order-first lg:sticky lg:top-[120px] lg:order-2">
          <Top icon={FileText} title="It knows your own notes.">Add files, and Dash looks there first. Still check the answer.</Top>
          <Facts className="mt-9" items={[[FileText, 'PDF, Word, text and code'], [Laptop, 'Searched on your computer']]} />
        </div>
      </section>
      <section id="overlay" className="deep">
        <div className="band wrap">
          <Top icon={PanelTop} title="It stays out of your way.">You keep typing. Move these and see it change.</Top>
          <Rise className="mt-10"><Playground /></Rise>
          <Facts className="mt-12 md:grid-cols-3" items={[[Hand, 'One shortcut hides it'], [Users, 'Others see it when you share, unless you turn that off']]} />
        </div>
      </section>
      <section id="shortcuts">
        <div className="band wrap">
          <Words className="h-two">Shortcuts, all yours to change.</Words>
          <Rise as="dl" className="mt-9 grid gap-x-12 md:grid-cols-2">
            {KEYS.map(([name, keys]) => <div key={name} className="flex items-center justify-between gap-4 border-t border-line py-3.5"><dt className="flex items-center gap-3"><Keyboard size={17} className="text-faint" />{name}</dt><dd className="flex shrink-0 gap-1">{keys.split(' ').map(key => <kbd key={key}>{key}</kbd>)}</dd></div>)}
          </Rise>
        </div>
      </section>
    </>
  )
}
