'use client'
import { ArrowUpRight, Check, Code, Cpu, Download, KeyRound, Laptop, Minus, Radar, type LucideIcon } from 'lucide-react'
import { Mark } from '@/components/Mark'
import { Rise, Words } from '@/components/Rise'
import { Button, LinkPill } from '@/components/ui/Button'
import { Receipt } from '@/components/ui/Show'
import { AUTHOR, REPO, source } from '@/lib/site'

const FITS = ['You practise for interviews and want honest feedback', 'You learn best by asking your own notes', 'Your team is happy for you to use a helper in calls', 'You want to choose the provider and keep the keys yourself']
const NOT = ['Your interviewer or exam forbids help, which many do', 'You need a language other than English', 'You want a phone app: Dash runs on computers only', 'You want full meeting minutes: Dash keeps questions, not calls']

export const Right = () => (
  <section className="band wrap">
    <Words>Is it right for you?</Words>
    <div className="mt-10 grid gap-4 lg:grid-cols-2">
      <Rise className="card lit p-7 sm:p-9">
        <h3 className="text-[1.5rem]">A good fit if</h3>
        <ul className="mt-5 grid gap-3.5">{FITS.map(text => <li key={text} className="flex gap-3.5"><span className="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-good/14 text-good"><Check size={14} strokeWidth={3} /></span>{text}</li>)}</ul>
      </Rise>
      <Rise i={2} className="card lit p-7 sm:p-9">
        <h3 className="text-[1.5rem]">Not the right tool if</h3>
        <ul className="mt-5 grid gap-3.5">{NOT.map(text => <li key={text} className="flex gap-3.5"><span className="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-ink/10 text-soft"><Minus size={14} strokeWidth={3} /></span>{text}</li>)}</ul>
      </Rise>
    </div>
    <Rise className="mt-4 rounded-[20px] border border-warm/40 bg-tint px-7 py-5 text-warm-ink"><p><strong className="font-[650]">Ask before you use it live.</strong> Follow your interviewer&rsquo;s rules, and your local law on listening to a conversation.</p></Rise>
  </section>
)

export const Price = () => (
  <section className="border-y border-line bg-sunk/60">
    <div className="band wrap grid items-center gap-12 lg:grid-cols-[1.1fr_0.9fr] lg:gap-20">
      <div>
        <Words>Free, and it stays free.</Words>
        <Rise className="lead mt-5 max-w-xl">Dash is open source under the MIT licence. There is no trial, no account and nothing to cancel. You pay only what your provider charges, straight to them.</Rise>
        <Rise as="ul" className="mt-7 grid gap-3">
          {['Everything is included, there is no paid version', 'Groq and Google Gemini have a free plan with limits', 'Ollama costs nothing and needs no account'].map(text => <li key={text} className="flex gap-3"><Check size={18} strokeWidth={2.6} className="mt-1 shrink-0 text-brand" />{text}</li>)}
        </Rise>
        <Rise className="mt-9"><Button href="/download/" kind="main" size="large" icon={Download}>Get Dash free</Button></Rise>
      </div>
      <Rise i={2} className="mx-auto w-full max-w-[420px] rotate-[1.2deg] transition-transform duration-500 ease-spring hover:rotate-0">
        <Receipt title="What Dash costs" total={{ label: 'To us', value: '$0' }} rows={[{ label: 'The app', note: 'Windows and macOS', value: '$0' }, { label: 'Updates', note: 'Every one', value: '$0' }, { label: 'Speech to text', note: 'On your computer', value: '$0' }, { label: 'Answers', note: 'Paid to your provider, if at all', value: 'Their price' }]} />
      </Rise>
    </div>
  </section>
)

const CLAIMS: { icon: LucideIcon; title: string; text: string; file: string }[] = [
  { icon: Cpu, title: 'Speech is read on your computer', text: 'The part that turns sound into text, start to finish.', file: 'dash_app/engine/transcribe.py' },
  { icon: KeyRound, title: 'Keys go to the system key store', text: 'Never into a settings file, a log or an export.', file: 'dash_app/core/keys.py' },
  { icon: Radar, title: 'Nothing is reported to us', text: 'Every address Dash can talk to is in this file.', file: 'dash_app/engine/providers.py' },
  { icon: Laptop, title: 'What is sent with a question', text: 'The exact words that go to your provider.', file: 'dash_app/engine/prompts.py' },
]

export const Proof = () => (
  <section className="band wrap">
    <div className="grid gap-12 lg:grid-cols-[0.85fr_1.15fr] lg:gap-16">
      <div>
        <Words className="h-two">No reviews yet. Read the code instead.</Words>
        <Rise className="lead mt-5">Dash is new, and we won&rsquo;t make up quotes. Each promise on this page links to the file that keeps it.</Rise>
        <Rise className="card mt-9 flex items-center gap-4 p-5">
          <span className="grid size-14 shrink-0 place-items-center rounded-[16px] bg-[#17120f] text-[#f5f2f0]"><Mark size={32} /></span>
          <div className="min-w-0"><p className="font-[600]">{AUTHOR.name}</p><p className="text-[0.94rem] text-soft">Designs, builds and maintains Dash in the open.</p></div>
        </Rise>
        <Rise className="mt-4 flex flex-wrap gap-2.5"><LinkPill href={AUTHOR.url}>Profile on GitHub</LinkPill><LinkPill href={REPO} icon={Code}>All the source code</LinkPill></Rise>
      </div>
      <ul className="grid content-start gap-3">
        {CLAIMS.map(({ icon: Icon, title, text, file }, i) => (
          <Rise as="li" i={i} key={file}>
            <a href={source(file)} target="_blank" rel="noreferrer" className="card lit group flex items-start gap-4 p-5 transition-transform duration-200 active:scale-[0.99] sm:p-6">
              <span className="grid size-11 shrink-0 place-items-center rounded-[13px] bg-brand/12 text-brand"><Icon size={20} className="transition-transform duration-300 ease-spring group-hover:scale-110" /></span>
              <span className="min-w-0 flex-1"><span className="block text-[1.08rem] font-[600]">{title}</span><span className="block text-[0.96rem] text-soft">{text}</span><span className="mt-2 block truncate font-mono text-[0.8rem] text-faint">{file}</span></span>
              <ArrowUpRight size={19} className="shrink-0 text-faint transition-[transform,color] duration-300 ease-spring group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-brand" />
            </a>
          </Rise>
        ))}
      </ul>
    </div>
  </section>
)
