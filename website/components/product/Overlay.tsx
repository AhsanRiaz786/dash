'use client'
import { Check, Copy } from '@/components/icons'
import dynamic from 'next/dynamic'
import { Fragment, useMemo, useState, type CSSProperties, type ReactNode } from 'react'
import { say } from '@/components/ui/Over'
import { useStill } from '@/lib/motion'

const Orb = dynamic(() => import('thinking-orbs').then(m => m.ThinkingOrb), { ssr: false, loading: () => <span className="block size-5" /> })
const Glow = dynamic(() => import('voice-glow').then(m => m.VoiceBeam), { ssr: false, loading: () => null })

export type Phase = 'listening' | 'hearing' | 'thinking' | 'answering' | 'done'

/** Bold words, short lists and paragraphs. Words after `shown` keep their place but stay unseen. */
export function Rich({ text, shown = Infinity }: { text: string; shown?: number }) {
  const blocks = useMemo(() => {
    let n = 0
    return text.split('\n\n').map(block => block.split('\n').map(line => {
      const item = line.startsWith('- ')
      const words = (item ? line.slice(2) : line).split(/(\*\*[^*]+\*\*)/).flatMap(part => {
        const bold = part.startsWith('**')
        return part.replaceAll('**', '').split(/(?<=\s)/).filter(Boolean).map(word => ({ word, bold, n: n++ }))
      })
      return { item, words }
    }))
  }, [text])
  const word = ({ word, bold, n }: { word: string; bold: boolean; n: number }): ReactNode => <span key={n} data-word className={`transition-opacity duration-200 ${bold ? 'font-[650]' : ''}`} style={{ opacity: n < shown ? 1 : 0 }}>{word}</span>
  return (
    <div className="grid gap-3">
      {blocks.map((lines, i) => lines[0].item
        ? <ul key={i} className="grid gap-1.5">{lines.map((line, j) => <li key={j} className="relative pl-4"><span aria-hidden data-word className="absolute left-0 top-[0.68em] h-0.5 w-2 rounded-full bg-warm transition-opacity" style={{ opacity: line.words[0].n < shown ? 1 : 0 }} />{line.words.map(word)}</li>)}</ul>
        : <p key={i}>{lines.map((line, j) => <Fragment key={j}>{line.words.map(word)}</Fragment>)}</p>)}
    </div>
  )
}
export const countWords = (text: string) => text.split(/\s+/).filter(word => word && word !== '-').length

const Dash = ({ wave }: { wave?: boolean }) => <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden><path d={wave ? 'M2 10c2.6-5 5.3-5 8 0s5.4 5 8 0' : 'M2 10c2.6 0 5.3 0 8 0s5.4 0 8 0'} fill="none" stroke="var(--warm)" strokeWidth="2.4" strokeLinecap="round" style={{ transition: 'd .3s var(--ease-settle)' }} /></svg>

/** Copies the answer, as the real window does. */
function Take({ text }: { text: string }) {
  const [done, setDone] = useState(false), Icon = done ? Check : Copy
  const copy = async () => {
    try { await navigator.clipboard.writeText(text) } catch { return say('Your browser did not allow it. Select the text and copy it yourself.', 'bad') }
    setDone(true)
    setTimeout(() => setDone(false), 1600)
  }
  return <button type="button" onClick={copy} className="appear group/t flex h-8 items-center gap-1.5 rounded-[10px] px-2.5 text-[0.82rem] transition-colors hover:bg-white/[0.08] hover:text-ink"><Icon size={14} className="transition-transform duration-200 ease-spring group-active/t:scale-75" /><span aria-live="polite">{done ? 'Copied' : 'Copy'}</span></button>
}

const STATUS: Record<Phase, string> = { listening: 'Listening', hearing: 'Hearing a question', thinking: 'Thinking', answering: 'Answering', done: 'Answered' }

/** The small window Dash opens over other apps. */
export function Overlay({ phase, ask, heard = Infinity, answer, shown = Infinity, from, status, className = '', style }: { phase: Phase; ask: string; heard?: number; answer: string; shown?: number; from?: string; status?: string; className?: string; style?: CSSProperties }) {
  const early = phase === 'listening' || phase === 'hearing', words = ask.split(' '), still = useStill()
  return (
    <div data-theme="dark" style={style} className={`relative overflow-hidden rounded-[22px] border border-line bg-[#1d1917]/96 text-[0.97rem] leading-[1.6] text-ink shadow-[inset_0_1px_0_rgb(255_255_255/0.08),0_30px_70px_-30px_rgb(0_0_0/0.8)] ${className}`}>
      <div className="flex h-[52px] items-center gap-2.5 pl-4 pr-3 text-soft">
        {phase === 'thinking' && !still ? <Orb state="working" size={20} theme="dark" /> : <Dash wave={phase === 'hearing'} />}
        <span className={`flex-1 truncate text-[0.92rem] ${phase === 'thinking' ? 'shimmer' : ''}`}>{status ?? STATUS[phase]}</span>
        {phase === 'done' && <Take text={answer.replaceAll('**', '')} />}
      </div>
      <div className="px-4 pb-5">
        <p key={ask} className="min-h-[1.6em] text-faint">{words.map((word, i) => <span key={i} data-word className="transition-opacity duration-200" style={{ opacity: phase === 'listening' ? 0 : i < heard ? 1 : 0 }}>{word} </span>)}</p>
        <div className="mt-2.5" aria-hidden={early || phase === 'thinking'}><Rich key={answer} text={answer} shown={phase === 'answering' ? shown : phase === 'done' ? Infinity : 0} /></div>
        <p className={`mt-3.5 inline-flex items-center gap-2 rounded-full bg-white/[0.06] px-3 py-1 text-[0.82rem] text-soft transition-opacity duration-300 ${from ? '' : 'invisible'} ${phase === 'done' ? 'opacity-100' : 'opacity-0'}`}>{from ?? 'No notes used'}</p>
      </div>
      {phase === 'hearing' && !still && <div className="pointer-events-none absolute inset-0"><Glow level={() => 0.45 + 0.35 * Math.sin(performance.now() / 150) * Math.sin(performance.now() / 390)} colorVariant="sunset" theme="dark" borderRadius={22} className="h-full!"><div className="h-full" /></Glow></div>}
    </div>
  )
}
