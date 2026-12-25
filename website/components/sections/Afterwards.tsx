'use client'
import { AudioLines, ChevronDown, Crop, Download, MessagesSquare, Pencil, SearchX, Star, type LucideIcon } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { useRef, useState } from 'react'
import { Rich } from '@/components/product/Overlay'
import { Rise, Words } from '@/components/Rise'
import { Button, IconButton, LinkPill } from '@/components/ui/Button'
import { Segments } from '@/components/ui/Choice'
import { SearchBox } from '@/components/ui/Field'
import { say } from '@/components/ui/Over'
import { Empty } from '@/components/ui/Show'
import { csv, DAY, type Entry } from '@/lib/history'
import { SOFT, useStill } from '@/lib/motion'

const KINDS: Record<Entry['source'], [LucideIcon, string]> = { heard: [AudioLines, 'Heard'], practice: [MessagesSquare, 'Practice'], region: [Crop, 'Screen'], typed: [Pencil, 'Typed'] }

export function Afterwards() {
  const [words, setWords] = useState(''), [kind, setKind] = useState('all'), [only, setOnly] = useState(false), [open, setOpen] = useState(3), still = useStill(), panel = useRef<HTMLDivElement>(null)
  const [stars, setStars] = useState(() => new Set(DAY.filter(e => e.star).map(e => e.id)))
  const found = DAY.filter(e => (kind === 'all' || e.source === kind) && (!only || stars.has(e.id)) && `${e.ask} ${e.answer}`.toLowerCase().includes(words.trim().toLowerCase()))
  const star = (id: number) => setStars(now => { const next = new Set(now); if (!next.delete(id)) next.add(id); return next })
  // In the starred view the row goes away with its star, so the keyboard moves to the next one.
  const unstar = (button: HTMLElement, id: number) => {
    const row = button.closest('li')!, near = row.nextElementSibling ?? row.previousElementSibling ?? panel.current!
    if (only) near.querySelector<HTMLElement>('button[aria-pressed]')?.focus({ preventScroll: true })
    star(id)
  }
  const save = () => {
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([csv(found)], { type: 'text/csv' }))
    link.download = 'dash-history-sample.csv'
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 1000)
    say(`${found.length} ${found.length === 1 ? 'answer' : 'answers'} saved as a table`, 'good')
  }
  return (
    <section className="band wrap grid gap-10 lg:grid-cols-[0.75fr_1.25fr] lg:gap-16">
      <div>
        <Words className="h-two">Nothing you learned gets lost.</Words>
        <Rise className="lead mt-4">Every question and answer stays in a history on your computer. Search it, star the good ones, and take it with you as a table.</Rise>
        <Rise className="mt-7"><Button icon={Download} disabled={!found.length} onClick={save}>Download this sample</Button></Rise>
      </div>
      <Rise i={1} className="card p-4 sm:p-6">
        <div ref={panel} className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-center">
          <SearchBox label="Search the sample history" value={words} onValue={setWords} count={`${found.length} found`} />
          <LinkPill icon={Star} chosen={only} onClick={() => setOnly(!only)}>Starred</LinkPill>
        </div>
        <div className="mt-3"><Segments size="small" label="Kind" value={kind} onPick={setKind} options={[{ id: 'all', label: 'All' }, ...Object.entries(KINDS).map(([id, [, label]]) => ({ id, label }))]} /></div>
        <ul className="mt-4 min-h-[340px]">
          <AnimatePresence initial={false} mode="popLayout">
            {found.map(({ id, time, source, ask, answer }) => {
              const [Icon, label] = KINDS[source], on = open === id
              return (
                <motion.li key={id} layout={still ? false : 'position'} transition={SOFT} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, transition: { duration: 0.1 } }} className="border-b border-line last:border-0">
                  <div className="flex items-center gap-1">
                    <button type="button" aria-expanded={on} aria-controls={`past-${id}`} onClick={() => setOpen(on ? 0 : id)} className="group flex min-w-0 flex-1 items-center gap-3 rounded-xl py-3 text-left">
                      <span className="grid size-9 shrink-0 place-items-center rounded-[11px] bg-brand/12 text-brand" title={label}><Icon size={17} /></span>
                      <span className="min-w-0 flex-1 text-balance font-[550] leading-snug">{ask}</span>
                      <span className="tnum hidden text-[0.86rem] text-faint sm:block">{time}</span>
                      <ChevronDown size={17} className={`shrink-0 text-faint transition-transform duration-300 ease-spring group-hover:text-ink ${on ? 'rotate-180' : ''}`} />
                    </button>
                    <IconButton icon={Star} label={stars.has(id) ? 'Remove star' : 'Star'} size={38} on={stars.has(id)} onClick={event => stars.has(id) ? unstar(event.currentTarget, id) : star(id)} />
                  </div>
                  <div id={`past-${id}`} data-fold className="grid transition-[grid-template-rows,opacity] duration-300 ease-settle" style={{ gridTemplateRows: on ? '1fr' : '0fr', opacity: on ? 1 : 0 }} inert={!on}><div className="overflow-hidden"><div className="pb-4 pl-12 pr-10 text-[0.95rem] text-soft"><Rich text={answer} /></div></div></div>
                </motion.li>
              )
            })}
          </AnimatePresence>
          {!found.length && <li><Empty icon={SearchX} {...(only && !words ? { title: 'No star here', note: 'Press the star beside an answer you want to find again.' } : { title: 'Nothing found', note: 'Try another word, or show everything again.' })}><Button size="small" onClick={() => { setWords(''); setKind('all'); setOnly(false); panel.current?.querySelector('input')?.focus() }}>Show everything</Button></Empty></li>}
        </ul>
      </Rise>
    </section>
  )
}
