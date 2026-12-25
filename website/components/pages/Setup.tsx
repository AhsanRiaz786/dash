'use client'
import { Check, FileText, Headphones, KeyRound, Keyboard, PackageOpen, Play, type LucideIcon } from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'
import { SystemSwitch } from '@/components/pages/SystemSwitch'
import { Shot, type ShotName } from '@/components/product/Shot'
import { Rise, Words } from '@/components/Rise'
import { Button, LinkPill } from '@/components/ui/Button'
import { Segments } from '@/components/ui/Choice'
import { useSystem } from '@/lib/platform'
import { PROVIDERS } from '@/lib/site'

const Steps = ({ items }: { items: string[] }) => <ol className="mt-5 grid gap-3">{items.map((text, i) => <li key={text} className="appear flex gap-3.5" style={{ '--i': i } as React.CSSProperties}><span className="tnum mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-tint text-[0.82rem] font-[650] text-warm-ink">{i + 1}</span><span>{text}</span></li>)}</ol>

function Open() {
  const system = useSystem()
  return (
    <>
      <p className="text-soft">Your computer asks you once, because Dash has no paid certificate yet. It asks this about every new app without one. It does not mean that something is wrong.</p>
      <div className="mt-5"><SystemSwitch /></div>
      <Steps key={system} items={system === 'windows'
        ? ['Double-click the file you downloaded.', 'A blue window says “Windows protected your PC”. Press More info.', 'Press Run anyway, then Install. Dash needs no administrator.']
        : ['Open the file you downloaded and drag Dash to Applications.', 'Open Dash. macOS says it cannot check it. Press Done.', 'Open System Settings, Privacy & Security, scroll down and press Open Anyway.']} />
      <p className="mt-5 text-[0.95rem] text-soft">Only do this for a file from <a className="link" href="/download/">our download page</a>.</p>
    </>
  )
}

const KEYS: Record<string, string[]> = {
  Groq: ['Open the Groq key page and sign in. It is free.', 'Press Create API Key, give it any name, and copy the key.', 'Paste it into Dash and press Test and save.'],
  'Google Gemini': ['Open the Gemini key page and sign in with a Google account.', 'Press Create API key and copy it.', 'Choose Gemini in Dash, paste the key, and press Test and save.'],
  Ollama: ['Install Ollama from its website and open it.', 'Open the Ollama app and download a model, such as Llama 3.2.', 'Choose Ollama in Dash and press Check the connection.'],
}
function Key() {
  const [who, setWho] = useState('Groq'), provider = PROVIDERS.find(p => p.name === who)!
  return (
    <>
      <p className="text-soft">A provider is the company whose AI writes your answers. A key is a password that lets Dash use your account there. There is no Dash account.</p>
      <div className="mt-5"><Segments label="Provider" value={who} onPick={setWho} options={Object.keys(KEYS).map(id => ({ id, label: id === 'Google Gemini' ? 'Gemini' : id }))} /></div>
      <Steps key={who} items={KEYS[who]} />
      <div className="mt-6"><Button href={provider.url}>{who === 'Ollama' ? 'Open the Ollama website' : `Open the ${who === 'Groq' ? 'Groq' : 'Gemini'} key page`}</Button></div>
    </>
  )
}

const Sound = () => {
  const mac = useSystem() === 'mac'
  return (
    <>
      <Steps items={['Choose Computer sound for calls and videos, or Microphone for people in the room.', 'Press Check and play something. The line moves when Dash hears it.']} />
      {mac && <p className="mt-5 rounded-[14px] border border-line bg-panel px-4 py-3 text-[0.95rem] text-soft"><strong className="font-[600] text-ink">On a Mac,</strong> allow Screen and system audio when macOS asks, then open Dash once more. Apple requires that for any app that hears the computer.</p>}
    </>
  )
}

const PARTS: { id: string; icon: LucideIcon; title: string; body: ReactNode; shot?: ShotName; alt?: string }[] = [
  { id: 'open', icon: PackageOpen, title: 'Open the installer', body: <Open /> },
  { id: 'key', icon: KeyRound, title: 'Choose who answers', body: <Key />, shot: 'step-key', alt: 'The step in Dash where a key is pasted and tested' },
  { id: 'sound', icon: Headphones, title: 'Choose what it hears', body: <Sound />, shot: 'step-sound', alt: 'The step in Dash that checks the sound' },
  { id: 'notes', icon: FileText, title: 'Tell it about you', body: <Steps items={['Drop in your résumé, slides or notes. PDF, Word, text and code all work.', 'Write a line about yourself and what you are preparing for.', 'Or skip this. You can add them later under Documents.']} />, shot: 'step-notes', alt: 'The step in Dash where notes are added' },
  { id: 'controls', icon: Keyboard, title: 'Learn three shortcuts', body: <Steps items={['Read where answers appear: a small window at the edge of your screen.', 'Try the three shortcuts: listen, ask about selected text, and hide.', 'If one is taken by another app, click it and press new keys.']} />, shot: 'step-controls', alt: 'The step in Dash that shows where answers appear' },
  { id: 'try', icon: Play, title: 'Ask your first question', body: <Steps items={['Press one of the example questions. The answer opens at the edge of your screen.', 'Press Open Dash, then Start listening.', 'Play a video with a question in it. Dash answers when the question ends.']} />, shot: 'step-try', alt: 'The last step in Dash with a first answer' },
]

/** Which part is on screen, for the list on the side. */
function useWhere() {
  const [at, setAt] = useState('open')
  useEffect(() => {
    const seen = new IntersectionObserver(all => all.forEach(one => one.isIntersecting && setAt(one.target.id)), { rootMargin: '-30% 0px -60% 0px' })
    PARTS.forEach(({ id }) => { const part = document.getElementById(id); if (part) seen.observe(part) })
    return () => seen.disconnect()
  }, [])
  return at
}

export function Setup() {
  const at = useWhere(), number = PARTS.findIndex(part => part.id === at)
  return (
    <section className="wrap grid gap-x-16 pb-[clamp(76px,10vw,148px)] lg:grid-cols-[250px_1fr]">
      <nav aria-label="Steps" className="sticky top-[112px] hidden self-start lg:block">
        <div className="relative">
          <span aria-hidden className="absolute left-0 top-0 h-11 w-1 rounded-full bg-warm transition-transform duration-500 ease-settle" style={{ transform: `translateY(${number * 44}px)` }} />
          <ol>{PARTS.map(({ id, title }, i) => <li key={id}><a href={`#${id}`} aria-current={at === id ? 'step' : undefined} className={`flex h-11 items-center gap-2.5 rounded-lg pl-5 transition-colors ${at === id ? 'font-[600] text-ink' : 'text-soft hover:text-ink'}`}>{title}{i < number && <Check size={15} strokeWidth={2.8} className="appear text-brand" />}</a></li>)}</ol>
        </div>
      </nav>
      <div>
        {PARTS.map(({ id, icon: Icon, title, body, shot, alt }, i) => (
          <section key={id} id={id} className="border-t border-line py-12 first:border-0 first:pt-0 sm:py-16">
            <Rise className="flex items-center gap-4"><span className="grid size-12 shrink-0 place-items-center rounded-[15px] bg-brand/14 text-brand"><Icon size={23} /></span><span className="text-[0.95rem] text-faint">{i ? `Step ${i} of ${PARTS.length - 1} in the app` : 'Before the first step'}</span></Rise>
            <div className={`mt-5 grid gap-10 ${shot ? 'md:grid-cols-[1fr_1fr]' : ''}`}>
              <div className="max-w-xl"><Words className="h-two">{title}</Words><div className="mt-4">{body}</div></div>
              {shot && <Rise i={2} className="max-w-[460px]"><Shot close name={shot} alt={alt!} /></Rise>}
            </div>
          </section>
        ))}
        <Rise className="flex flex-wrap gap-2.5 border-t border-line pt-8"><LinkPill href="/questions/">Something not working?</LinkPill><LinkPill href="/features/#shortcuts">Learn the shortcuts</LinkPill><LinkPill href="/practice/">Practise a question</LinkPill></Rise>
      </div>
    </section>
  )
}
