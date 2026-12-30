'use client'
import { MessageCircleQuestionMark, Plus } from '@/components/icons'
import { AnimatePresence, motion } from 'motion/react'
import { useId, useState } from 'react'
import { Rise } from '@/components/Rise'
import { Button, LinkPill } from '@/components/ui/Button'
import { SearchBox } from '@/components/ui/Field'
import { Empty } from '@/components/ui/Show'
import { hold, SOFT, useStill, useWhere } from '@/lib/motion'
import { useFeedback } from '@/lib/feedback'
import type { Question } from '@/lib/questions'

const plain = (text: string) => text.toLowerCase().replace(/[^a-z0-9 ]/g, '')
const slug = (text: string) => text.toLowerCase().replaceAll(' ', '-')

/** Shows where the words that were searched for stand. */
function Marked({ text, terms }: { text: string; terms: string[] }) {
  if (!terms.length) return text
  return text.split(new RegExp(`(${terms.join('|')})`, 'gi')).map((part, i) => i % 2 ? <mark key={i} className="found">{part}</mark> : part)
}

function One({ ask, answer, links, open, onTurn, terms }: Question & { open: boolean; onTurn: () => void; terms: string[] }) {
  const id = useId(), still = useStill()
  return (
    <motion.li layout={still ? false : 'position'} layoutDependency={terms.join(' ')} transition={SOFT} initial={still ? false : { opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, transition: { duration: 0.1 } }} className="border-b border-line">
      <h3 className="font-sans text-[1.08rem] font-[600] tracking-normal"><button type="button" aria-expanded={open} aria-controls={id} onClick={event => { hold(event.currentTarget); onTurn() }} className="group flex w-full items-center justify-between gap-5 rounded-lg py-5 text-left transition-colors hover:text-brand"><span><Marked text={ask} terms={terms} /></span><Plus size={20} className={`shrink-0 text-faint transition-transform duration-300 ease-spring group-hover:text-brand ${open ? 'rotate-45' : ''}`} /></button></h3>
      <div id={id} inert={!open} className="grid transition-[grid-template-rows,opacity] duration-300 ease-settle" data-fold style={{ gridTemplateRows: open ? '1fr' : '0fr', opacity: open ? 1 : 0 }}>
        <div className="overflow-hidden"><p className="max-w-[44rem] text-balance text-soft">{answer}</p>{links && <p className="mt-3 flex gap-2">{links.map(link => <LinkPill key={link.href} href={link.href}>{link.label}</LinkPill>)}</p>}<div className="h-6" /></div>
      </div>
    </motion.li>
  )
}

/** Searches every question, even the ones that are not listed at first. */
const HINTS = ['price', 'Zoom', 'CV', 'internet', 'Mac']
export function Ask({ all, first }: { all: Question[]; first?: string[] }) {
  const [words, setWords] = useState(''), [open, setOpen] = useState(first?.[0] ?? all[0].ask), terms = plain(words).split(' ').filter(Boolean)
  const link = useFeedback()
  const found = terms.length ? all.filter(q => terms.every(term => plain(`${q.ask} ${q.answer} ${q.keys ?? ''}`).includes(term))) : first ? all.filter(q => first.includes(q.ask)) : all
  const groups = first || terms.length ? [''] : [...new Set(all.map(q => q.group))]
  const side = !first && !terms.length, names = [...new Set(all.map(q => q.group))], here = useWhere(names.map(slug)), number = Math.max(0, names.findIndex(name => slug(name) === here))
  return (
    <div className={first ? '' : 'grid gap-x-16 gap-y-8 lg:grid-cols-[210px_minmax(0,1fr)]'}>
      {!first && <nav aria-label="Groups" className="top-[112px] hidden self-start lg:sticky lg:block"><ul className={`relative transition-opacity duration-200 ${side ? '' : 'opacity-40'}`}><li aria-hidden className="absolute left-0 top-0 h-11 w-1 rounded-full bg-warm transition-transform duration-500 ease-settle" style={{ transform: `translateY(${number * 44}px)` }} />{names.map((group, i) => <li key={group}><a href={`#${slug(group)}`} aria-current={side && i === number ? 'true' : undefined} className={`flex h-11 items-center rounded-lg pl-5 transition-colors ${side && i === number ? 'font-[600] text-ink' : 'text-soft hover:text-ink'}`}>{group}</a></li>)}</ul></nav>}
      <div>
      <Rise><SearchBox label="Search the questions" hints={HINTS} value={words} onValue={setWords} count={`${found.length} found`} /></Rise>
      {groups.map(group => (
        <div key={group} id={group ? slug(group) : undefined} className="mt-8 first-of-type:mt-6">
          {group && <h2 className="text-[1.5rem] tracking-[-0.01em]">{group}</h2>}
          <ul className="relative"><AnimatePresence initial={false} mode="popLayout">{found.filter(q => !group || q.group === group).map(q => <One key={q.ask} {...q} terms={terms} open={open === q.ask} onTurn={() => setOpen(open === q.ask ? '' : q.ask)} />)}</AnimatePresence></ul>
        </div>
      ))}
      {!found.length && <Empty title={`Nothing about “${words.length > 48 ? `${words.slice(0, 48)}…` : words}”`} note="Try fewer words, or ask the maker."><Button size="small" href={link('problem')}>Ask the maker</Button></Empty>}
      <Rise className="mt-8 flex flex-wrap items-center gap-4"><Button href={link('problem')} icon={MessageCircleQuestionMark}>Ask the maker</Button><span className="text-[0.94rem] text-soft">Opens the feedback page. No account needed.</span></Rise>
      </div>
    </div>
  )
}
