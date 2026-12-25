'use client'
import { Code, Cpu, Download, KeyRound, MessageCircle, type LucideIcon } from 'lucide-react'
import { motion } from 'motion/react'
import { useState } from 'react'
import { Mark } from '@/components/Mark'
import { Rise, Words } from '@/components/Rise'
import { LinkPill } from '@/components/ui/Button'
import { useArrows } from '@/components/ui/Choice'
import type { Excerpt } from '@/lib/code'
import { GLIDE, useStill } from '@/lib/motion'
import { OUT } from '@/lib/release'
import { AUTHOR, REPO, source } from '@/lib/site'

const CLAIMS: { icon: LucideIcon; title: string; text: string }[] = [
  { icon: Cpu, title: 'Speech becomes text here', text: 'A model on your own computer reads the sound. No address in sight.' },
  { icon: KeyRound, title: 'Keys go to the system key store', text: 'Windows Credential Manager or the Mac Keychain, never a file.' },
  { icon: MessageCircle, title: 'Dash tells the AI not to invent', text: 'These are the rules it sends with every question. Still, check every answer.' },
  { icon: Download, title: 'One download, from one place', text: 'The speech files come from here once. Everything else goes to your provider.' },
]

/** The lines of the app that keep each promise, read from its code when this page was built. */
export function Proof({ code }: { code: Excerpt[] }) {
  const [at, setAt] = useState('0'), still = useStill(), ids = CLAIMS.map((_, i) => String(i)), { onKeyDown, keep } = useArrows(ids, at, setAt), shown = code[Number(at)]
  return (
    <section className="band wrap">
      <div className="grid items-end gap-x-16 gap-y-6 lg:grid-cols-[1fr_0.8fr]">
        <Words>No reviews yet. Read the code.</Words>
        <Rise className="lead">Dash is new, and we won&rsquo;t make up quotes. These are the lines that keep our promises, copied from the app itself.</Rise>
      </div>
      <Rise className="mt-11 grid gap-4 lg:grid-cols-[0.8fr_1.2fr] lg:gap-6">
        <div role="tablist" aria-label="Promises" aria-orientation="vertical" onKeyDown={onKeyDown} className="grid content-start gap-1">
          {CLAIMS.map(({ icon: Icon, title, text }, i) => {
            const on = at === String(i)
            return (
              <button key={title} ref={keep(String(i))} type="button" role="tab" aria-selected={on} aria-controls="lines" tabIndex={on ? 0 : -1} onClick={() => setAt(String(i))} className="group relative isolate flex items-start gap-4 rounded-[18px] p-4 text-left transition-transform active:scale-[0.99] sm:p-5">
                {on && <motion.span layoutId="promise" transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[18px] border border-line bg-panel shadow-[inset_0_1px_0_var(--gleam),var(--low)]" />}
                <span className={`grid size-10 shrink-0 place-items-center rounded-[12px] transition-colors duration-200 ${on ? 'bg-brand text-over' : 'bg-brand/12 text-brand'}`}><Icon size={19} className="transition-transform duration-300 ease-spring group-hover:scale-110" /></span>
                <span><span className="block text-[1.06rem] font-[600]">{title}</span><span className="mt-0.5 block text-[0.95rem] text-soft">{text}</span></span>
              </button>
            )
          })}
        </div>
        <div id="lines" role="tabpanel" aria-label={CLAIMS[Number(at)].title} data-theme="dark" className="flex min-w-0 flex-col overflow-hidden rounded-[20px] border border-line bg-[#17120f] text-ink">
          <p className="flex items-center gap-2.5 border-b border-line px-5 py-3.5 font-mono text-[0.8rem] text-soft"><Code size={15} className="shrink-0 text-warm" /><span className="truncate">{shown.file}</span></p>
          <pre key={at} tabIndex={0} aria-label={`Code from ${shown.file}`} className="grow overflow-x-auto py-4 font-mono text-[0.78rem] leading-[1.75] sm:text-[0.84rem]">{shown.lines.map((line, i) => <code key={i} className="appear flex pr-5" style={{ '--i': Math.min(i, 12) } as React.CSSProperties}><span aria-hidden className="w-14 shrink-0 select-none pr-4 text-right text-faint/70">{shown.start + i}</span><span className={line.trim().startsWith('#') || line.trim().startsWith('"""') ? 'text-warm-ink' : ''}>{line || ' '}</span></code>)}</pre>
          {OUT && <a href={source(shown.file)} target="_blank" rel="noreferrer" className="border-t border-line px-5 py-3 text-[0.9rem] text-soft transition-colors hover:text-ink">Open the whole file</a>}
        </div>
      </Rise>
      <Rise className="mt-10 flex flex-wrap items-center gap-x-5 gap-y-4 border-t border-line pt-7">
        <span className="grid size-12 shrink-0 place-items-center rounded-[15px] bg-[#17120f] text-[#f5f2f0]"><Mark size={28} /></span>
        <p className="min-w-0 flex-[1_1_260px]"><span className="block font-[600]">Made by {AUTHOR.name}</span><span className="block text-[0.95rem] text-soft">{OUT ? 'Designed, built and looked after in the open.' : 'The code of the app goes public together with the download.'}</span></p>
        <LinkPill href={AUTHOR.url}>Profile on GitHub</LinkPill>{OUT && <LinkPill href={REPO} icon={Code}>All the source code</LinkPill>}
      </Rise>
    </section>
  )
}
