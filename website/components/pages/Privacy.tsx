'use client'
import { AppWindow, AudioLines, FileText, KeyRound, Laptop, ListChecks, MessageCircle, Mic, Scan, Send, Target, UserRound, type IconType } from '@/components/icons'
import { useState } from 'react'
import { Rise, Words } from '@/components/Rise'
import { CopyButton, LinkPill } from '@/components/ui/Button'
import { Segments, Toggle } from '@/components/ui/Choice'
import { Tag } from '@/components/ui/Show'
import { OUT } from '@/lib/release'
import { source } from '@/lib/site'
import { VisitsChoice } from '@/components/Visits'

const THINGS: { icon: IconType; name: string; here: string; sent?: string; always?: string }[] = [
  { icon: AudioLines, name: 'Sound', here: 'Turned into text on your computer, then thrown away.', always: 'Nothing, unless you choose a speech service. Then that service hears it.' },
  { icon: MessageCircle, name: 'Questions', here: 'Kept in your history, until you delete it or switch it off.', sent: 'The question in writing, with a few earlier answers.' },
  { icon: ListChecks, name: 'Meeting notes', here: 'The notes, each with its sentence. The rest only if you ask for it.', sent: 'The text of the meeting, to write the notes. The notes again when you ask about it, with the transcript if you keep it.' },
  { icon: FileText, name: 'Documents', here: 'The files, and the index Dash searches.', sent: 'Only the parts that match a question.' },
  { icon: UserRound, name: 'About you', here: 'What you wrote about yourself.', sent: 'Only with questions about you.' },
  { icon: Target, name: 'What you prepare for', here: 'The job description or topic you pasted.', sent: 'With every question.' },
  { icon: Mic, name: 'Practice answers', here: 'Your words and the feedback, in your history.', sent: 'What you said, in writing, to get feedback.' },
  { icon: Scan, name: 'Screenshots', here: 'Never saved to a file.', sent: 'The picture, when you press the shortcut ask about your screen with that setting on, or let Dash learn names from it.' },
  { icon: KeyRound, name: 'Keys', here: 'In the key store of your system.', sent: 'Each key, to its own provider only.' },
]

/** Where each thing lives. Choosing a provider on the computer empties the second column. */
function Where() {
  const [who, setWho] = useState('online'), local = who === 'local'
  return (
    <section className="wrap pb-[clamp(76px,10vw,148px)]">
      <Rise className="flex flex-wrap items-center justify-between gap-4"><p className="font-[600]">Who writes your answers?</p><Segments label="Who writes your answers?" value={who} onPick={setWho} options={[{ id: 'online', label: 'Online' }, { id: 'local', label: 'Ollama' }]} /></Rise>
      <Rise className="card mt-5 overflow-hidden">
        <div className="hidden grid-cols-[0.8fr_1.2fr_1.2fr] gap-6 border-b border-line px-7 py-4 text-[0.9rem] text-faint md:grid"><span /><span className="flex items-center gap-2"><Laptop size={16} />Stays on your computer</span><span className="flex items-center gap-2"><Send size={16} />Goes to your provider</span></div>
        {THINGS.map(({ icon: Icon, name, here, sent, always }) => (
          <div key={name} className="grid gap-x-6 gap-y-1.5 border-b border-line px-5 py-5 last:border-0 sm:px-7 md:grid-cols-[0.8fr_1.2fr_1.2fr] md:items-center">
            <p className="flex items-center gap-3 font-[600]"><Icon size={19} className="text-brand" />{name}</p>
            <p className="text-soft max-md:pl-8">{here}</p>
            <p key={who} className="appear max-md:pl-8">{always || (sent && !local) ? <><span className="mr-1.5 text-faint md:hidden">Sent:</span>{always ?? sent}</> : <><span className="mr-1.5 text-faint md:hidden">Sent:</span><Tag tone="good">Nothing</Tag></>}</p>
          </div>
        ))}
      </Rise>
      <Rise className="mt-5 max-w-3xl text-[0.95rem] text-soft">{local ? 'Ollama runs the model on your own computer, so questions never leave it. It needs a capable machine, and answers take longer.' : 'What a provider does with a question is up to its own terms. Read them before you send anything you may not share. If you save keys for two providers, Dash asks the second when the first fails. You can switch that off.'}</Rise>
    </section>
  )
}

const ASK = 'What changed after you moved orders online?'
/** The real request, put together from the same pieces the app uses. */
function Sent() {
  const [notes, setNotes] = useState(true), [about, setAbout] = useState(true), [before, setBefore] = useState(true), [goal, setGoal] = useState(false)
  const blocks = [
    { who: 'Instructions', text: 'Answer the question they were asked, so they can understand it and reply in their own words. Get the facts right. Never invent experience…', on: true },
    { who: 'What you prepare for', text: 'Shop manager at a larger store.', on: goal },
    { who: 'About you', text: 'I manage a shop with a team of six, and moved our orders online.', on: about },
    { who: 'From your documents', text: '“Moved orders online last spring; the lunch queue disappeared within a month.”', on: notes },
    { who: 'Earlier answer', text: '“Last spring I moved our shop’s orders online…”', on: before },
    { who: 'Question', text: ASK, on: true },
  ].filter(block => block.on)
  const flips = [['Documents', notes, setNotes], ['About you', about, setAbout], ['Earlier answers', before, setBefore], ['What you prepare for', goal, setGoal]] as const
  return (
    <section className="deep">
      <div className="band wrap grid gap-12 lg:grid-cols-[0.8fr_1.2fr] lg:gap-20">
        <div>
          <Words className="h-two">See exactly what is sent.</Words>
          <Rise className="lead mt-5">Switch things off and watch the message change.</Rise>
          <Rise className="mt-8 grid gap-1">{flips.map(([label, on, set]) => <div key={label} className="flex min-h-12 items-center justify-between gap-6 border-t border-line py-2"><span>{label}</span><Toggle label={label} on={on} onSet={set} /></div>)}</Rise>
          {OUT && <Rise className="mt-7"><LinkPill href={source('dash_app/engine/prompts.py')}>Read the full wording</LinkPill></Rise>}
        </div>
        <Rise i={2} className="card self-start p-5 sm:p-7">
          <div className="flex items-center justify-between gap-4"><p className="font-[600]">One question, on its way</p><CopyButton text={blocks.map(b => `${b.who}\n${b.text}`).join('\n\n')} /></div>
          <ul className="mt-4 grid gap-2" aria-live="polite">{blocks.map(({ who, text }) => <li key={who} className="appear rounded-[13px] border border-line bg-raised px-4 py-3"><p className="text-[0.86rem] text-warm-ink">{who}</p><p className="mt-0.5 text-[0.96rem]">{text}</p></li>)}</ul>
        </Rise>
      </div>
    </section>
  )
}

function OnDisk() {
  const folder = '%LOCALAPPDATA%\\Dash'
  const files: [string, string][] = [['dash.db', 'History, meeting notes and the index of your documents'], ['settings.json', 'Every setting, never a key'], ['my-questions.json', 'Practice questions you added'], ['documents', "Dash's copies of the files you added"], ['models', 'The speech files, about 240 MB'], ['logs', 'Technical messages, never a question or an answer']]
  return (
    <section className="band wrap">
      <Words className="h-two">One folder holds it all.</Words><Rise className="lead mt-4 max-w-2xl">Delete it and Dash forgets everything. Remove your keys in Dash first, because Windows keeps those.</Rise>
      <Rise className="card mt-8 flex flex-wrap items-center justify-between gap-4 p-4 pl-6"><div><code className="break-all font-mono text-[0.95rem]">{folder}</code><p className="mt-0.5 text-[0.92rem] text-soft">Paste this into the address bar at the top of a File Explorer window.</p></div><CopyButton text={folder} label="Copy the path" /></Rise>
      <Rise as="dl" className="mt-4 grid gap-x-12 md:grid-cols-2">{files.map(([name, what]) => <div key={name} className="flex flex-wrap items-baseline justify-between gap-x-6 border-t border-line py-3.5"><dt>{what}</dt><dd className="font-mono text-[0.86rem] text-faint">{name}</dd></div>)}</Rise>
    </section>
  )
}

const CONNECTIONS: [string, string][] = [['The AI you chose', 'For each answer, with your own key.'], ['Hugging Face', 'Once, to download the speech files from huggingface.co.'], ['This website', 'When Dash opens and once a day, to see if there is a new version. A new one comes from GitHub.'], ['A web page', 'Only when you press a link in Dash. The feedback page also learns the version, whether you use Mac or Windows, and the screen you came from.']]

export const Privacy = () => (
  <>
    <Where />
    <VisitsChoice />
    <Sent />
    <OnDisk />
    <section className="border-t border-line bg-sunk/60">
      <div className="band wrap grid gap-14 lg:grid-cols-2 lg:gap-20">
        <div>
          <Words className="h-two">Four places Dash connects to.</Words>
          <dl className="mt-8">{CONNECTIONS.map(([name, about], i) => <Rise key={name} i={i} className="border-t border-line py-4"><dt className="font-[600]">{name}</dt><dd className="text-soft">{about}</dd></Rise>)}</dl>
          <Rise className="mt-4 text-soft">The app needs no account and shows no advertising. This website counts its visits on our own server: your IP address, the rough place it belongs to, your device and browser, the site you came from and the pages you open. One cookie recognises you when you return. All of it is deleted after 90 days.</Rise>
        </div>
        <div>
          <Words className="h-two">Others can see it when you share.</Words>
          <Rise className="mt-8 flex gap-4 border-t border-line pt-5"><AppWindow size={21} className="mt-0.5 shrink-0 text-brand" /><p className="text-balance text-soft">Assume that others can see the answer window when you share or record your screen. Dash does not hide from monitoring software.</p></Rise>
          <Rise i={1} className="mt-6 flex gap-4 border-t border-line pt-5"><AudioLines size={21} className="mt-0.5 shrink-0 text-brand" /><p className="text-balance text-soft">Dash writes down what other people ask. In some places everyone has to agree to that.</p></Rise>
        </div>
      </div>
    </section>
  </>
)
