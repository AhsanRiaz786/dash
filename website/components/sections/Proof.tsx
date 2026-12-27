'use client'
import { Check, ChevronDown, Code, Download, KeyRound, MessageCircle, MessageCircleQuestionMark, type IconType } from '@/components/icons'
import { motion } from 'motion/react'
import { useState } from 'react'
import { FeedbackButton } from '@/components/Feedback'
import { Mark } from '@/components/Mark'
import { Rise, Words } from '@/components/Rise'
import { Button, LinkPill } from '@/components/ui/Button'
import type { Excerpt } from '@/lib/code'
import { useFeedback } from '@/lib/feedback'
import { GLIDE, hold, useMedia, useStill } from '@/lib/motion'
import { OUT } from '@/lib/release'
import { AUTHOR, CODE as TREE, source } from '@/lib/site'

const CLAIMS: { icon: IconType; title: string; text: string; check: string }[] = [
  { icon: KeyRound, title: 'Your computer keeps your keys', text: 'They are locked away with your other passwords.', check: 'Open Credential Manager in Windows and look for Dash. Your key is there, and in no file of ours.' },
  { icon: MessageCircle, title: 'Dash tells the AI not to invent', text: 'It sends rules with every question. Still, check every answer.', check: 'Ask about a job you never had. The rule in the last line says what Dash asks of the AI every time.' },
  { icon: Download, title: 'One download, from one place', text: 'After that, Dash talks only to the AI you chose.', check: 'The speech files come from this one address, once. Settings, Privacy in the app lists what goes where.' },
]

/** How to check one promise, and the lines of the app that keep it, read from its code when this page was built. */
const Evidence = ({ check, shown, fold }: { check: string; shown: Excerpt; fold?: boolean }) => {
  const [open, setOpen] = useState(!fold)
  return (
  <div className="deep flex min-w-0 flex-col overflow-hidden rounded-[20px] border border-line">
    <div className="flex gap-4 px-5 py-6 sm:px-7 lg:border-b lg:border-line"><Check size={20} className="mt-1 shrink-0 text-warm" /><p className="text-[1.08rem] leading-relaxed">{check}</p></div>
    {fold && <button type="button" aria-expanded={open} onClick={event => { hold(event.currentTarget); setOpen(!open) }} className="group flex min-h-12 items-center gap-2.5 px-5 text-left text-[0.94rem] text-soft"><Code size={16} className="text-warm" />{open ? 'Hide the lines' : 'Show the lines that do it'}<ChevronDown size={16} className={`ml-auto transition-transform duration-300 ease-spring ${open ? 'rotate-180' : ''}`} /></button>}
    {open && <>
    <p className="flex items-center gap-2.5 border-b border-line px-5 py-3.5 font-mono text-[0.8rem] text-soft"><Code size={15} className="shrink-0 text-warm" /><span className="truncate">{shown.file}</span><span className="ml-auto shrink-0 font-sans text-faint max-sm:hidden">The lines that do it</span></p>
    <div className="grow py-4 font-mono text-[0.76rem] leading-[1.7] sm:text-[0.82rem]">{shown.lines.map((line, i) => { const pad = line.length - line.trimStart().length; return <code key={i} className="appear flex pr-5" style={{ '--i': Math.min(i, 12) } as React.CSSProperties}><span aria-hidden className="w-11 shrink-0 select-none pr-3 text-right text-faint sm:w-14 sm:pr-4">{shown.start + i}</span><span className={`min-w-0 whitespace-pre-wrap [overflow-wrap:anywhere] ${line.trim().startsWith('#') || line.trim().startsWith('"""') ? 'text-warm-ink' : ''}`} style={{ paddingLeft: `min(${pad + 2}ch, 24%)`, textIndent: '-2ch' }}>{line.trim() || ' '}</span></code> })}</div>
    {OUT && <a href={source(shown.file)} target="_blank" rel="noreferrer" className="border-t border-line px-5 py-3 text-[0.9rem] text-soft transition-colors hover:text-ink">Open the whole file</a>}
    </>}
  </div>
  )
}

/** On a wide screen the evidence stands beside the promises. On a phone it opens under the one you press. */
export function Proof({ code }: { code: Excerpt[] }) {
  const [at, setAt] = useState(0), still = useStill(), link = useFeedback(), wide = useMedia('(min-width: 1024px)')
  return (
    <section className="band wrap">
      <div className="grid items-end gap-x-16 gap-y-6 lg:grid-cols-[1fr_0.8fr]">
        <Words>{OUT ? 'No reviews yet.\nCheck us instead.' : 'No reviews yet.\nRead our promises.'}</Words>
        <div><Rise className="lead">Dash is new, and we won&rsquo;t make up quotes. Here are three promises, and the lines in the app that keep them. {OUT ? 'You can check each one yourself.' : 'Read them now, and check each one yourself on the day Dash is out.'}</Rise>
        <Rise i={1} className="mt-5 flex flex-wrap items-center gap-x-4 gap-y-3">{OUT ? <FeedbackButton kind="review" size="small">Leave the first review</FeedbackButton> : <Button href={link('problem')} icon={MessageCircleQuestionMark} size="small">Ask the maker</Button>}<span className="text-[0.9rem] text-soft">Opens the feedback page. Your note goes to the maker.</span></Rise></div>
      </div>
      <Rise className="mt-11 grid gap-4 lg:grid-cols-[0.8fr_1.2fr] lg:gap-6">
        <ul className="isolate grid content-start gap-1">
          {CLAIMS.map(({ icon: Icon, title, text, check }, i) => {
            const on = at === i
            return (
              <li key={title}>
                <button type="button" aria-expanded={on} aria-controls={wide ? 'evidence' : `evidence-${i}`} onClick={event => { if (!wide) hold(event.currentTarget); setAt(i) }} className="group relative flex w-full items-start gap-4 rounded-[18px] p-4 text-left sm:p-5">
                  {on && <motion.span layoutId="promise" transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[18px] border border-brand bg-panel shadow-[inset_0_1px_0_var(--gleam),var(--low)]" />}
                  <span className={`grid size-10 shrink-0 place-items-center rounded-[12px] transition-colors duration-200 ${on ? 'bg-brand text-over' : 'bg-brand/12 text-brand'}`}><Icon size={19} className="transition-transform duration-300 ease-spring group-hover:scale-110 group-active:scale-90" /></span>
                  <span><span className="block text-[1.06rem] font-[600]">{title}</span><span className="mt-0.5 block text-[0.95rem] text-soft">{text}</span></span>
                </button>
                <div id={`evidence-${i}`} inert={!on || wide} data-fold className="grid transition-[grid-template-rows,opacity] duration-300 ease-settle lg:hidden" style={{ gridTemplateRows: on ? '1fr' : '0fr', opacity: on ? 1 : 0 }}><div className="overflow-hidden"><div className="pb-4 pt-2">{!wide && <Evidence fold check={check} shown={code[i]} />}</div></div></div>
              </li>
            )
          })}
        </ul>
        <div id="evidence" className="hidden lg:grid lg:[&>*]:col-start-1 lg:[&>*]:row-start-1">{wide && CLAIMS.map(({ title, check }, i) => <div key={title} inert={at !== i} className={`grid ${at === i ? '' : 'invisible'}`}><Evidence key={at === i ? 'on' : 'off'} check={check} shown={code[i]} /></div>)}</div>
      </Rise>
      <Rise className="mt-10 flex flex-wrap items-center gap-x-5 gap-y-4 border-t border-line pt-7">
        <span className="deep grid size-12 shrink-0 place-items-center rounded-[15px]"><Mark size={40} /></span>
        <p className="min-w-0 flex-[1_1_260px]"><span className="block font-[600]">Made by {AUTHOR.name}</span><span className="block text-[0.95rem] text-soft">{OUT ? 'Designed, built and looked after in the open.' : 'The code of the app goes public together with the download.'}</span></p>
        <LinkPill href={AUTHOR.url}>Profile on GitHub</LinkPill>{OUT && <LinkPill href={TREE} icon={Code}>All the source code</LinkPill>}
      </Rise>
    </section>
  )
}
