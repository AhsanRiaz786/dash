'use client'
import { AudioLines, FileText, KeyRound, MessagesSquare, type LucideIcon } from 'lucide-react'
import Link from 'next/link'
import { Shot } from '@/components/product/Shot'
import { Rise, Words } from '@/components/Rise'
import { LinkPill } from '@/components/ui/Button'
import { Compare, Tag, Timeline } from '@/components/ui/Show'
import { OUT, RELEASE } from '@/lib/release'
import { source } from '@/lib/site'

const NEW: { icon: LucideIcon; title: string; text: string; href: string }[] = [
  { icon: KeyRound, title: 'Set up by pressing buttons', text: 'Paste your key and press Test. Your computer keeps it with its other passwords.', href: '/setup/#key' },
  { icon: AudioLines, title: 'One press to listen', text: 'When Dash hears a question, the answer opens at the edge of your screen.', href: '/features/#live' },
  { icon: FileText, title: 'Answers from your own notes', text: 'Add your résumé, and questions about you use your real experience.', href: '/features/#documents' },
  { icon: MessagesSquare, title: 'Practise out loud', text: 'Answer a question and see what worked and what to change.', href: '/practice/' },
]
const DETAILS: [string, string[]][] = [
  ['New', ['A real app for Windows, and one for Mac that still has to be tried on a Mac', 'Mock interviews made from a job description', 'History you can search, star and export', 'Other AI companies, next to Groq, Gemini and Ollama', 'A light and a dark look, and a mode without movement']],
  ['Better', ['Every setting has a switch or a slider, and changes at once', 'Shortcuts can be changed, and Dash says when another app has them', 'A failed answer says why, and what to do', 'Downloads carry on where they stopped']],
  ['Still missing', ['Languages other than English', 'A certificate, so your computer warns you the first time', 'A test on a real Mac']],
]

/** What setting up looked like before. The values are made up. */
const Terminal = () => (
  <div className="flex h-full flex-col justify-center bg-[#100d0b] py-[6%] pl-[6%] pr-[23%] font-mono text-[clamp(0.68rem,1.2vw,0.92rem)] leading-[2] text-[#c2b8b1]">
    {['$ git clone https://github.com/m-faizananwar/dash.git', '$ cd dash', '$ pip install -r requirements.txt', '$ cp .env.example .env', '$ nano .env', '  GROQ_API_KEY=', '  LLM_MODEL=llama-3.3-70b-versatile', '  MIN_CLASSIFIER_CONFIDENCE=65', '$ python pipeline.py'].map(line => <p key={line} className="truncate"><span className="text-[#ff8a57]">{line.startsWith('$') ? '$' : ' '}</span>{line.slice(1)}</p>)}
  </div>
)

export const News = () => (
  <>
    <section className="wrap pb-[clamp(76px,10vw,148px)]">
      <ul className="grid gap-4 sm:grid-cols-2">
        {NEW.map(({ icon: Icon, title, text, href }, i) => (
          <Rise as="li" key={title} i={i}><Link href={href} className="card lit group flex h-full gap-4 p-6 transition-transform duration-200 active:scale-[0.99]"><span className="grid size-11 shrink-0 place-items-center rounded-[13px] bg-brand/12 text-brand"><Icon size={20} className="transition-transform duration-300 ease-spring group-hover:scale-110" /></span><span><span className="block text-[1.12rem] font-[600]">{title}</span><span className="mt-1 block text-soft">{text}</span></span></Link></Rise>
        ))}
      </ul>
      <div className="mt-[clamp(64px,8vw,112px)] grid items-center gap-x-16 gap-y-8 lg:grid-cols-[0.8fr_1.2fr]">
        <div><Words className="h-two">Nine typed lines, or one window.</Words><Rise className="lead mt-4">The first Dash was set up by typing commands. Drag the handle to compare the two.</Rise></div>
        <Rise><Compare start={80} label="Compare the old setup with the new one" names={['Before', 'Now']} before={<Terminal />} after={<Shot name="step-key" alt="Pasting a key in the welcome of Dash" className="h-full rounded-none border-0 shadow-none" />} /></Rise>
      </div>
    </section>
    <section className="border-y border-line bg-sunk/60">
      <div className="band wrap">
        <Words className="h-two">All of it, line by line.</Words>
        <div className="mt-10 grid gap-x-12 gap-y-10 lg:grid-cols-3">{DETAILS.map(([title, lines], i) => <Rise key={title} i={i}><h3 className="text-[1.35rem]">{title}</h3><ul className="mt-4">{lines.map(line => <li key={line} className="border-t border-line py-3 text-soft">{line}</li>)}</ul></Rise>)}</div>
      </div>
    </section>
    <section className="band wrap grid gap-12 lg:grid-cols-[0.8fr_1.2fr] lg:gap-20">
      <div><Words className="h-two">Where Dash is now.</Words><Rise className="lead mt-5">No dates we can&rsquo;t keep. This is what is done, and what is next.</Rise>{OUT && <Rise className="mt-7"><LinkPill href={source('docs/mac-check.md')}>What we still check on a Mac</LinkPill></Rise>}</div>
      <Rise><Timeline steps={[
        { title: 'The first Dash', note: 'For people who don’t mind typing commands.' },
        { title: `Version ${RELEASE.version} for Windows`, note: 'Built, and tested on Windows 11.' },
        { title: 'Version for Mac', note: 'Written, and waiting for a test on a real Mac.', state: 'now' },
        { title: 'Out for everyone', note: OUT ? 'Ready to download.' : 'The download buttons start working, and the code goes public.', state: OUT ? 'done' : 'next' },
      ]} /></Rise>
    </section>
  </>
)
export const Edition = () => <Tag>{`Version ${RELEASE.version}`}</Tag>
