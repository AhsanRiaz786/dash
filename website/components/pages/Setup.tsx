'use client'
import { Headphones, KeyRound, Keyboard, PackageOpen, Play, Sun, Users, type IconType } from '@/components/icons'
import { useState, type ReactNode } from 'react'
import { MAKERS } from '@/components/Maker'
import { Warning } from '@/components/pages/Warning'
import { Shot, type ShotName } from '@/components/product/Shot'
import { Rise, Words } from '@/components/Rise'
import { Button, LinkPill } from '@/components/ui/Button'
import { useWhere } from '@/lib/motion'
import { PROVIDERS } from '@/lib/site'
import { Tick } from '@/components/ui/Tick'

const Steps = ({ items }: { items: string[] }) => <ol className="mt-5 grid gap-3">{items.map((text, i) => <li key={text} className="appear flex gap-3.5" style={{ '--i': i } as React.CSSProperties}><span className="tnum mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-tint text-[0.82rem] font-[650] text-warm-ink">{i + 1}</span><span>{text}</span></li>)}</ol>

const Open = () => (
  <>
    <p className="mb-7 max-w-xl text-balance text-soft">Windows asks once, because Dash has no paid certificate yet.</p>
    <Warning />
    <p className="mt-6 text-[0.95rem] text-soft">No file yet? It is on <a className="link" href="/download/">our download page</a>.</p>
  </>
)

const KEYS: Record<string, string[]> = {
  Groq: ['Open the Groq key page and sign in. It is free.', 'Press Create API Key, give it any name, and copy the key.', 'Paste it into Dash and press Test and save.'],
  'Google Gemini': ['Open the Gemini key page and sign in with a Google account.', 'Press Create API key and copy it.', 'Choose Gemini in Dash, paste the key, and press Test and save.'],
  OpenAI: ['Open the OpenAI key page and sign in. This is not your ChatGPT plan. It needs credit of its own.', 'Create a new key and copy it.', 'Choose OpenAI in Dash, paste the key, and press Test and save.'],
  Claude: ['Open the Claude key page and sign in. This is not your Claude plan. It needs credit of its own.', 'Create a new key and copy it.', 'Choose Claude in Dash, paste the key, and press Test and save.'],
  Ollama: ['Install Ollama from its website and open it.', 'Open the Ollama app and download a model, such as Llama 3.2.', 'Choose Ollama in Dash and press Check the connection.'],
}
const PICTURES: Record<string, ShotName> = { Groq: 'step-key', 'Google Gemini': 'step-gemini', OpenAI: 'step-openai', Claude: 'step-claude', Ollama: 'step-ollama' }
const short = (id: string) => id === 'Google Gemini' ? 'Gemini' : id
function Key({ who, setWho }: { who: string; setWho: (who: string) => void }) {
  const provider = PROVIDERS.find(p => p.name === who)!
  return (
    <>
      <p className="text-soft">Its AI writes your answers. A key is the password to your account there. Under More are OpenRouter, DeepSeek and others.</p>
      <div role="radiogroup" aria-label="Provider" className="mt-5 flex flex-wrap gap-2">
        {Object.keys(KEYS).map(id => {
          const Icon = MAKERS[id]
          return <button key={id} type="button" role="radio" aria-checked={who === id} onClick={() => setWho(id)} className={`flex h-11 items-center gap-2.5 rounded-full border pl-3 pr-4 text-[0.95rem] font-[550] transition-[background-color,color,border-color,transform] duration-200 active:scale-[0.96] ${who === id ? 'border-ink bg-ink text-bg' : 'border-line bg-panel hover:border-warm'}`}><Icon size={16} />{short(id)}</button>
        })}
      </div>
      <Steps key={who} items={KEYS[who]} />
      <div className="mt-6"><Button href={provider.url}>{who === 'Ollama' ? 'Open the Ollama website' : `Open the ${short(who)} key page`}</Button></div>
    </>
  )
}

const Sound = <Steps items={['Computer sound for calls, Microphone for people in the room.', 'Play something. The ring moves when Dash hears it.']} />

const PARTS: { id: string; icon: IconType; title: string; name?: string; body: ReactNode; shot?: ShotName; alt?: string }[] = [
  { id: 'open', icon: PackageOpen, title: 'Open the installer', body: <Open /> },
  { id: 'you', icon: Users, title: 'Say who you are', name: 'Hello', body: <Steps items={['Your name, so Dash knows which tasks are yours.', 'What you need help with, and what you do.', 'Drop in your notes or résumé, or skip any of it.']} />, shot: 'step-you', alt: 'The step in Dash that asks what you do and takes your notes' },
  { id: 'key', icon: KeyRound, title: 'Choose who answers', name: 'Answers', body: null, shot: 'step-key', alt: 'The step in Dash where a key is pasted and tested' },
  { id: 'sound', icon: Headphones, title: 'Choose what it hears', name: 'Sound', body: Sound, shot: 'step-sound', alt: 'The step in Dash that checks the sound' },
  { id: 'look', icon: Sun, title: 'Pick your look', name: 'Look', body: <Steps items={['Seven looks. The whole app changes at once.', 'Change it any time under Settings, General.']} />, shot: 'step-look', alt: 'The step in Dash that shows the seven themes' },
  { id: 'controls', icon: Keyboard, title: 'Learn three shortcuts', name: 'Controls', body: <Steps items={['Listen, ask about selected text, hide.', 'Is one taken? Click it and press new keys.']} />, shot: 'step-controls', alt: 'The step in Dash that shows where answers appear' },
  { id: 'try', icon: Play, title: 'Ask your first question', name: 'Try it', body: <Steps items={['Press an example. The answer opens at the edge of your screen.', 'Then press Open Dash.']} />, shot: 'step-try', alt: 'The last step in Dash with a first answer' },
]

export function Setup() {
  const [who, setWho] = useState('Groq'), at = useWhere(PARTS.map(part => part.id)), number = PARTS.findIndex(part => part.id === at)
  return (
    <section className="wrap grid gap-x-16 pb-[clamp(76px,10vw,148px)] lg:grid-cols-[250px_1fr]">
      <nav aria-label="Steps" className="sticky top-[112px] hidden self-start lg:block">
        <div className="relative">
          <span aria-hidden className="absolute left-0 top-0 h-11 w-1 rounded-full bg-warm transition-transform duration-500 ease-settle" style={{ transform: `translateY(${number * 44}px)` }} />
          <ol>{PARTS.map(({ id, title }, i) => <li key={id}><a href={`#${id}`} aria-current={at === id ? 'step' : undefined} className={`flex h-11 items-center gap-2.5 rounded-lg pl-5 transition-colors ${at === id ? 'font-[600] text-ink' : 'text-soft hover:text-ink'}`}>{title}{i < number && <Tick size={18} />}</a></li>)}</ol>
        </div>
      </nav>
      <div>
        {PARTS.map(({ id, icon: Icon, title, name, body, shot, alt }, i) => (
          <section key={id} id={id} className="border-t border-line py-12 first:border-0 first:pt-0 sm:py-16">
            <Rise className="flex items-center gap-4"><span className="sign" style={{ '--side': '48px' } as React.CSSProperties}><Icon size={23} /></span><span className="text-[0.95rem] text-faint">{name ? <>In the app: <strong className="font-[600] text-ink">{name}</strong></> : 'Before the app opens'}</span></Rise>
            <div className={`mt-5 grid gap-10 ${shot ? 'md:grid-cols-[1fr_1fr]' : ''}`}>
              <div className={shot ? 'max-w-xl' : 'max-w-4xl'}><Words className="h-two">{title}</Words><div className="mt-4">{id === 'key' ? <Key who={who} setWho={setWho} /> : body}</div></div>
              {shot && <Rise i={2} className="max-w-[460px]"><Shot close key={who} name={id === 'key' ? PICTURES[who] : shot} alt={alt!} className={id === 'key' ? 'appear' : ''} /></Rise>}
            </div>
          </section>
        ))}
        <Rise className="flex flex-wrap gap-2.5 border-t border-line pt-8"><LinkPill href="/questions/">Something not working?</LinkPill><LinkPill href="/features/#shortcuts">Learn the shortcuts</LinkPill><LinkPill href="/practice/">Practise a question</LinkPill></Rise>
      </div>
    </section>
  )
}
