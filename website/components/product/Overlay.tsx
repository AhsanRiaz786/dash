'use client'
import { lens } from '@/lib/lens'
import { Check, Copy } from '@/components/icons'
import { Fragment, useMemo, useState, type CSSProperties, type ReactNode } from 'react'
import { Doing, useLong, VoiceLight, WorkLight } from '@/components/product/Lights'
import { Puff } from '@/components/Puff'
import { say } from '@/components/ui/Over'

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

/** Copies the answer, as the real window does. */
function Take({ text }: { text: string }) {
  const [done, setDone] = useState(false), Icon = done ? Check : Copy
  const copy = async () => {
    try { await navigator.clipboard.writeText(text) } catch { return say('Your browser did not allow it. Select the text and copy it yourself.', 'bad') }
    setDone(true)
    setTimeout(() => setDone(false), 1600)
  }
  return <button type="button" onClick={copy} title="Copy" className="appear group/t grid size-9 shrink-0 place-items-center rounded-full bg-(--chip) text-soft transition hover:bg-(--chip-lit) hover:text-ink"><Icon size={15} className="transition-transform duration-200 ease-spring group-active/t:scale-75" /><span aria-live="polite" className="sr-only">{done ? 'Copied' : 'Copy'}</span></button>
}

const STATUS: Record<Phase, string> = { listening: 'Listening', hearing: 'Hearing a question', thinking: 'Thinking', answering: 'Answering', done: 'Groq' }

/** The small window Dash opens over other apps. */
export function Overlay({ phase, ask, heard = Infinity, answer, shown = Infinity, from, status, className = '', style, plain, clear }: { plain?: boolean; clear?: boolean; phase: Phase; ask: string; heard?: number; answer: string; shown?: number; from?: string; status?: string; className?: string; style?: CSSProperties }) {
  const early = phase === 'listening' || phase === 'hearing', words = ask.split(' '), long = useLong(phase === 'thinking', 3000)
  return (
    <div ref={clear ? lens : undefined} data-theme="dark" style={style} className={`answer-window ${clear ? 'glass' : ''} pane relative isolate overflow-hidden bg-panel/96 text-[0.97rem] leading-[1.6] text-ink ${className}`}>
      {!plain && <><VoiceLight on={phase === 'hearing'} />
      <WorkLight on={long} /></>}
      <div className="flex h-[58px] items-center gap-2.5 pl-3.5 pr-[13px] text-soft">
        <Puff size={32} mood={phase === 'done' ? 'idle' : phase} className="shrink-0" />
        <Doing busy={phase === 'thinking'} className="flex-1 text-[0.92rem]">{status ?? STATUS[phase]}</Doing>
        {phase === 'done' && <Take text={answer.replaceAll('**', '')} />}
      </div>
      <div className="px-[18px] pb-5">
        <p key={ask} className="min-h-[1.6em] text-faint">{words.map((word, i) => <span key={i} data-word className="transition-opacity duration-200" style={{ opacity: phase === 'listening' ? 0 : i < heard ? 1 : 0 }}>{word} </span>)}</p>
        <div className="mt-2.5" aria-hidden={early || phase === 'thinking'}><Rich key={answer} text={answer} shown={phase === 'answering' ? shown : phase === 'done' ? Infinity : 0} /></div>
        <p className={`mt-3.5 inline-flex items-center gap-2 rounded-full bg-(--chip) px-3 py-1 text-[0.82rem] text-soft transition-opacity duration-300 ${from ? '' : 'invisible'} ${phase === 'done' ? 'opacity-100' : 'opacity-0'}`}>{from ?? 'No notes used'}</p>
      </div>
    </div>
  )
}
