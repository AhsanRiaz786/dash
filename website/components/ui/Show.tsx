'use client'
import { ChevronsLeftRight, Star, type IconType } from '@/components/icons'
import { Puff, type Mood } from '@/components/Puff'
import { useRef, useState, type ComponentProps, type PointerEvent, type ReactNode } from 'react'
import { useArrows } from './Choice'
import { Tick } from '@/components/ui/Tick'

export const Card = ({ className = '', ...rest }: ComponentProps<'div'>) => <div className={`card lit p-6 ${className}`} {...rest} />

const TONES = { brand: 'bg-brand/14 text-brand', cool: 'bg-cool/14 text-cool', good: 'bg-good/14 text-good', bad: 'bg-bad/14 text-bad', plain: 'bg-ink/8 text-soft' }
export type Tone = keyof typeof TONES
export const Chip = ({ icon: Icon, tone = 'brand', big }: { icon: IconType; tone?: Tone; big?: boolean }) => <span className={`grid shrink-0 place-items-center ${big ? 'size-11 rounded-[13px]' : 'size-[26px] rounded-[8px]'} ${TONES[tone]}`}><Icon size={big ? 21 : 15} /></span>
export const Tag = ({ tone = 'brand', children }: { tone?: Tone; children: ReactNode }) => <span className={`inline-flex h-6 shrink-0 items-center gap-1.5 rounded-full px-2.5 text-[0.8rem] font-[600] ${TONES[tone]}`} style={{ color: 'color-mix(in srgb, currentColor 78%, var(--ink))' }}>{children}</span>

/** Nothing here yet: says why, and what to do about it. */
export const Empty = ({ mood = 'thinking', title, note, children }: { mood?: Mood; title: string; note: string; children?: ReactNode }) => (
  <div className="appear grid justify-items-center gap-2 px-6 py-12 text-center">
    <Puff mood={mood} size={104} className="-ml-4" /><p className="mt-2 max-w-full font-[600] [overflow-wrap:anywhere]">{title}</p><p className="max-w-xs text-[0.95rem] text-soft">{note}</p>
    {children && <div className="mt-3">{children}</div>}
  </div>
)
export const Bone = ({ className = '' }: { className?: string }) => <span aria-hidden className={`bone block ${className}`} />

export function Stars({ value, onRate, label }: { value: number; onRate?: (value: number) => void; label: string }) {
  const [over, setOver] = useState(0), ids = ['1', '2', '3', '4', '5']
  const { onKeyDown, keep } = useArrows(ids, String(value || 1), id => onRate?.(Number(id)))
  if (!onRate) return <span role="img" aria-label={`${label}: ${value} of 5`} className="inline-flex gap-1">{ids.map(id => <Star key={id} size={18} solid={Number(id) <= value} className={Number(id) <= value ? 'text-warm' : 'text-line'} />)}</span>
  return (
    <div role="radiogroup" aria-label={label} onKeyDown={onKeyDown} onPointerLeave={() => setOver(0)} className="inline-flex">
      {ids.map(id => {
        const n = Number(id), lit = n <= (over || value)
        return <button key={id} ref={keep(id)} type="button" role="radio" aria-checked={n === value} aria-label={`${id} of 5`} tabIndex={n === (value || 1) ? 0 : -1} onPointerEnter={() => setOver(n)} onClick={() => onRate(n)} className="grid size-9 place-items-center rounded-lg transition-transform duration-200 ease-spring hover:scale-120 active:scale-90"><Star size={22} solid={lit} style={{ transitionDelay: `${n * 18}ms` }} className={`transition-colors duration-150 ${lit ? 'text-warm' : 'text-line'}`} /></button>
      })}
    </div>
  )
}

/** Drag, or use the arrow keys, to compare two states of one thing. */
export function Compare({ before, after, label, names = ['Before', 'After'], start = 50 }: { before: ReactNode; after: ReactNode; label: string; names?: [string, string]; start?: number }) {
  const [at, setAt] = useState(start), box = useRef<HTMLDivElement>(null), input = useRef<HTMLInputElement>(null), held = useRef<{ x: number; y: number; on: boolean }>(undefined)
  const move = (event: PointerEvent) => { const area = box.current!.getBoundingClientRect(); setAt(Math.round(Math.max(0, Math.min(100, (event.clientX - area.left) / area.width * 100)))) }
  // A finger that goes up or down scrolls the page. Only one that goes sideways, or taps, moves the handle.
  const press = (event: PointerEvent) => {
    const touch = event.pointerType === 'touch'
    held.current = { x: event.clientX, y: event.clientY, on: !touch }
    if (touch) return
    event.preventDefault(); box.current!.setPointerCapture(event.pointerId); input.current!.focus({ preventScroll: true }); move(event)
  }
  const drag = (event: PointerEvent) => {
    const from = held.current
    if (!from) return
    if (!from.on && Math.abs(event.clientX - from.x) > 6 && Math.abs(event.clientX - from.x) > Math.abs(event.clientY - from.y)) { from.on = true; box.current!.setPointerCapture(event.pointerId) }
    if (from.on) move(event)
  }
  const release = (event: PointerEvent) => {
    const from = held.current
    if (from && !from.on && Math.hypot(event.clientX - from.x, event.clientY - from.y) < 6) move(event)
    held.current = undefined
  }
  const Name = ({ side }: { side: 0 | 1 }) => <span className={`transition-colors duration-200 ${(side ? at < 50 : at >= 50) ? 'font-[600] text-ink' : 'text-faint'}`}>{names[side]}</span>
  return (
    <div>
      <div ref={box} onPointerDown={press} onPointerMove={drag} onPointerUp={release} onPointerCancel={() => { held.current = undefined }} className="card relative isolate cursor-ew-resize touch-pan-y select-none overflow-hidden has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-brand">
        <div>{after}</div>
        <div className="absolute inset-0" style={{ clipPath: `inset(0 ${100 - at}% 0 0)` }}>{before}</div>
        <div aria-hidden className="pointer-events-none absolute inset-y-0 w-0.5 -translate-x-1/2 bg-warm" style={{ left: `${at}%` }}><span className="absolute left-1/2 top-1/2 grid size-10 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full bg-warm text-[#260e03] shadow-lg"><ChevronsLeftRight size={18} /></span></div>
        <input ref={input} type="range" min={0} max={100} value={at} onChange={event => setAt(Number(event.target.value))} aria-label={label} className="pointer-events-none absolute inset-0 h-full w-full opacity-0" />
      </div>
      <p aria-hidden className="mt-3 flex justify-between px-1 text-[0.92rem]"><Name side={0} /><Name side={1} /></p>
    </div>
  )
}

export type Step = { title: string; note: string; when?: string; state?: 'done' | 'now' | 'next' }
export const Timeline = ({ steps }: { steps: Step[] }) => (
  <ol className="relative">
    {steps.map(({ title, note, when, state = 'done' }, i) => (
      <li key={title} className="relative flex gap-4 pb-7 last:pb-0">
        {i < steps.length - 1 && <span aria-hidden className={`absolute left-[11px] top-7 h-[calc(100%-32px)] w-0.5 rounded-full ${state === 'done' ? 'bg-brand' : 'bg-line'}`} />}
        <span className={`mt-0.5 grid size-6 shrink-0 place-items-center rounded-full ${state === 'done' ? '' : state === 'now' ? 'border-2 border-brand' : 'border-2 border-line'}`}>{state === 'done' ? <Tick size={26} /> : state === 'now' && <span className="size-2 rounded-full bg-brand" />}</span>
        <div><p className="font-[600]">{title}{when && <span className="tnum ml-2 text-[0.86rem] font-normal text-faint">{when}</span>}</p><p className="mt-0.5 text-[0.95rem] text-soft">{note}</p></div>
      </li>
    ))}
  </ol>
)

/** A list of costs with a torn lower edge. */
export const Receipt = ({ title, rows, total }: { title: string; rows: { label: string; note?: string; value: string }[]; total: { label: string; value: string } }) => (
  <div className="receipt bg-raised px-6 pb-10 pt-7 text-ink">
    <p className="font-display text-[1.15rem] font-[600]">{title}</p>
    <dl className="mt-5 divide-y divide-dashed divide-line">
      {rows.map(({ label, note, value }) => <div key={label} className="flex items-baseline justify-between gap-6 py-3"><dt>{label}{note && <span className="block text-[0.86rem] text-faint">{note}</span>}</dt><dd className="tnum shrink-0 font-[550]">{value}</dd></div>)}
      <div className="flex items-baseline justify-between pt-4"><dt className="font-[600]">{total.label}</dt><dd className="tnum font-display text-[2rem] font-[600] leading-none">{total.value}</dd></div>
    </dl>
  </div>
)
