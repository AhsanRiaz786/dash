'use client'
import { Download, ListChecks, MessagesSquare, PanelTop, type IconType } from '@/components/icons'
import Link from 'next/link'
import { Shot } from '@/components/product/Shot'
import { Rise, Words } from '@/components/Rise'
import { Compare, Tag, Timeline } from '@/components/ui/Show'
import { OUT, RELEASE } from '@/lib/release'

const NEW: { icon: IconType; title: string; text: string; href: string }[] = [
  { icon: MessagesSquare, title: 'Ask about any meeting.', text: 'Dash says which one it comes from.', href: '/features/#notes' },
  { icon: ListChecks, title: 'Every meeting has its page.', text: 'Notes, transcript and answers.', href: '/features/#notes' },
  { icon: PanelTop, title: 'Scroll back to an answer.', text: 'The answer window keeps them.', href: '/features/#overlay' },
  { icon: Download, title: 'Take it with you.', text: 'Copy a meeting, or save it as a file.', href: '/features/#notes' },
]
const DETAILS: [string, string[]][] = [
  ['New', ['A page to ask and chat', 'Earlier chats to go on with', 'A page for every meeting', 'The full transcript, if you want it', 'Meetings saved as a file', 'Search in what was said']],
  ['Better', ['Answers open where your mouse is', 'The tag opens smoothly', 'Many meetings open quickly', 'Only starred answers have a star']],
  ['Still missing', ['Who said what', 'A link to your calendar', 'A paid certificate']],
]

/** What setting up looked like before. The values are made up. */
const Terminal = () => (
  <div className="flex h-full flex-col justify-center bg-[#100d0b] p-[6%] font-mono text-[clamp(0.68rem,1.2vw,0.92rem)] leading-[2] text-[#c2b8b1]">
    {['$ git clone https://github.com/m-faizananwar/dash.git', '$ cd dash', '$ pip install -r requirements.txt', '$ cp .env.example .env', '$ nano .env', '  GROQ_API_KEY=', '  LLM_MODEL=llama-3.3-70b-versatile', '  MIN_CLASSIFIER_CONFIDENCE=65', '$ python pipeline.py'].map(line => <p key={line} className="truncate"><span className="text-[#ff8a57]">{line.startsWith('$') ? '$' : ' '}</span>{line.slice(1)}</p>)}
  </div>
)

export const News = () => (
  <>
    <section className="wrap pb-[clamp(76px,10vw,148px)]">
      <ul className="grid gap-4 sm:grid-cols-2">
        {NEW.map(({ icon: Icon, title, text, href }, i) => (
          <Rise as="li" key={title} i={i}><Link href={href} className="card lit group flex h-full gap-4 p-6 transition-transform duration-200 active:scale-[0.99]"><span className="sign"><Icon size={20} className="transition-transform duration-300 ease-spring group-hover:scale-110" /></span><span><span className="block text-[1.12rem] font-[600]">{title}</span><span className="mt-1 block text-soft">{text}</span></span></Link></Rise>
        ))}
      </ul>
      <div className="mt-[clamp(64px,8vw,112px)] grid items-center gap-x-16 gap-y-8 lg:grid-cols-[0.8fr_1.2fr]">
        <div><Words className="h-two">Nine typed lines, or one window.</Words><Rise className="lead mt-4">Drag the handle.</Rise></div>
        <Rise><Compare label="Compare the old setup with the new one" names={['Before', 'Now']} before={<Terminal />} after={<Shot name="step-key" alt="Pasting a key in the welcome of Dash" className="h-full rounded-none border-0 shadow-none" />} /></Rise>
      </div>
    </section>
    <section className="border-y border-line bg-sunk/60">
      <div className="band wrap">
        <Words className="h-two">All of it, line by line.</Words>
        <div className="mt-10 grid gap-x-12 gap-y-10 lg:grid-cols-3">{DETAILS.map(([title, lines], i) => <Rise key={title} i={i}><h3 className="text-[1.35rem]">{title}</h3><ul className="mt-4">{lines.map(line => <li key={line} className="border-t border-line py-3 text-soft">{line}</li>)}</ul></Rise>)}</div>
      </div>
    </section>
    <section className="band wrap grid gap-12 lg:grid-cols-[0.8fr_1.2fr] lg:gap-20">
      <div><Words className="h-two">Where Dash is now.</Words><Rise className="lead mt-5">What is done, and what is next.</Rise></div>
      <Rise><Timeline steps={[
        { title: 'The first Dash', note: 'For people who don’t mind typing commands.' },
        { title: `Version ${RELEASE.version} for Windows`, note: 'Built, and tested on Windows 11.' },
        { title: 'Out for everyone', note: OUT ? 'Ready to download.' : 'The download buttons start working, and the code goes public.', state: OUT ? 'done' : 'now' },
      ]} /></Rise>
    </section>
  </>
)
export const Edition = () => <Tag>{`Version ${RELEASE.version}`}</Tag>
