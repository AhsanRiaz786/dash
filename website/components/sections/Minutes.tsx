'use client'
import { motion } from 'motion/react'
import { useEffect, useRef, useState } from 'react'
import { ListChecks, RotateCcw } from '@/components/icons'
import { Rise, Words } from '@/components/Rise'
import { LinkPill } from '@/components/ui/Button'
import { onceSeen, SOFT, useStill } from '@/lib/motion'
import { Tick } from '@/components/ui/Tick'

/** What is said, with the words that matter between bars. */
const TALK = [
  { time: '0:12', who: 'Lena', text: 'So, the spring campaign. |We keep the total the same| and spend less on print.' },
  { time: '0:31', who: 'Tom', text: 'Good. |Mia, can you send the new split by Friday?|' },
  { time: '0:48', who: 'You', text: '|I’ll call the printer tomorrow| and cancel the second order.' },
  { time: '1:05', who: 'Lena', text: 'Great, thanks. Did you all get lunch, by the way?' },
  { time: '1:20', who: 'Tom', text: 'One more thing. |Who talks to the designers?|' },
]
const NOTES = [
  { id: 'mine', group: 'For you', text: 'Call the printer and cancel the second order', more: 'Tomorrow', line: 2, task: true },
  { id: 'mia', group: 'For others', text: 'Send the new split', more: 'Mia, by Friday', line: 1, task: true },
  { id: 'total', group: 'Decided', text: 'The total stays the same, with less for print', more: '', line: 0, task: false },
  { id: 'open', group: 'Still open', text: 'Who talks to the designers?', more: '', line: 4, task: false },
]

/** A short meeting that turns into notes. Press a note to see who said it. */
export function Talk() {
  const box = useRef<HTMLDivElement>(null), still = useStill()
  const [step, setStep] = useState(0), [at, setAt] = useState(-1), [done, setDone] = useState<string[]>([]), [run, setRun] = useState(0)
  const shown = still ? NOTES.length : step
  useEffect(() => {
    if (still) return
    let timers: number[] = []
    const stop = onceSeen(box.current!, () => { timers = NOTES.map((_, i) => window.setTimeout(() => setStep(i + 1), 700 + i * 620)) })
    return () => { stop?.(); timers.forEach(clearTimeout) }
  }, [still, run])
  const again = () => { setStep(0); setAt(-1); setDone([]); setRun(run + 1) }
  return (
    <div ref={box} className="minutes grid gap-4 lg:grid-cols-[1fr_1.08fr] lg:gap-6">
      <ul className="grid content-start gap-2.5" aria-label="What was said">
        {TALK.map(({ time, who, text }, i) => {
          const [before, key, after] = text.split('|'), note = NOTES.findIndex(n => n.line === i), lit = note >= 0 && note < shown
          return (
            <li key={time} data-at={at === i} data-lit={lit} data-you={who === 'You'} className="said">
              <span className="tnum text-[0.82rem] text-faint">{time}</span>
              <p><strong className="font-[600]">{who}</strong><br />{before}{key && <mark>{key}</mark>}{after}</p>
            </li>
          )
        })}
      </ul>
      <div className="card flex flex-col p-5 sm:p-7">
        <div className="flex items-center gap-3"><span className="sign" style={{ '--side': '36px' } as React.CSSProperties}><ListChecks size={20} /></span><p className="font-[600]">Spring campaign</p></div>
        <ul className="mt-3 grid min-h-[372px] content-start" aria-label="The notes">
          {NOTES.slice(0, shown).map(({ id, group, text, more, line, task }) => {
            const ticked = done.includes(id)
            return (
              <motion.li key={id} initial={still ? false : { opacity: 0, x: -28 }} animate={{ opacity: 1, x: 0 }} transition={SOFT} className="border-b border-line py-3 last:border-0">
                <p className="text-[0.86rem] font-[550] text-brand">{group}</p>
                <div className="mt-1 flex items-start gap-3">
                  {task ? <button type="button" role="checkbox" aria-checked={ticked} aria-label={`Done: ${text}`} onClick={() => setDone(ticked ? done.filter(d => d !== id) : [...done, id])} className="note-tick tap">{ticked && <Tick size={20} seal={false} />}</button> : <span aria-hidden className="mx-[7px] mt-[9px] size-2 shrink-0 rounded-full bg-warm" />}
                  <button type="button" aria-pressed={at === line} onClick={() => setAt(at === line ? -1 : line)} className="group flex min-w-0 flex-1 items-start justify-between gap-3 text-left">
                    <span><span className={`transition-opacity duration-200 ${ticked ? 'line-through opacity-55' : ''}`}>{text}</span>{more && <span className="block text-[0.88rem] text-soft">{more}</span>}</span>
                    <span className="tnum shrink-0 rounded-full bg-sunk px-2.5 py-0.5 text-[0.82rem] text-soft transition-colors duration-200 group-hover:bg-(--picked) group-hover:text-(--picked-ink) group-aria-pressed:bg-(--picked) group-aria-pressed:text-(--picked-ink)">{TALK[line].time}</span>
                  </button>
                </div>
              </motion.li>
            )
          })}
        </ul>
        <div className="mt-auto flex flex-wrap items-center justify-between gap-3 border-t border-line pt-4"><p className="text-[0.9rem] text-soft">Press a time to see why.</p>{!still && <LinkPill icon={RotateCcw} onClick={again}>Play again</LinkPill>}</div>
      </div>
    </div>
  )
}

export function Minutes() {
  return (
    <section className="band wrap">
      <div className="grid items-end gap-x-14 gap-y-5 lg:grid-cols-[1.05fr_0.95fr]">
        <Words className="h-two">Leave with your tasks written down.</Words>
        <Rise className="lead">Your own first, each with the words behind it.</Rise>
      </div>
      <Rise i={1} className="zoom mt-10"><Talk /></Rise>
      <Rise className="mt-7 max-w-3xl text-[0.95rem] text-soft">Off until you switch it on. Tell the others first.</Rise>
    </section>
  )
}
