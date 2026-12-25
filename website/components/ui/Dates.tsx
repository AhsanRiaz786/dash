'use client'
import { CalendarDays, ChevronLeft, ChevronRight, Clock } from '@/components/icons'
import { motion } from 'motion/react'
import { Popover } from 'radix-ui'
import { useId, useRef, useState, useSyncExternalStore, type KeyboardEvent } from 'react'
import { flushSync } from 'react-dom'
import { GLIDE, useStill } from '@/lib/motion'
import { IconButton } from './Button'
import { BOX, edge } from './Field'

const same = (a?: Date, b?: Date) => a?.toDateString() === b?.toDateString()
const long = new Intl.DateTimeFormat('en', { day: 'numeric', month: 'long', year: 'numeric' })
const month = new Intl.DateTimeFormat('en', { month: 'long', year: 'numeric' })

/** A month with one gliding mark. Dots show days with something on them. */
export function Calendar({ value, onPick, marks = [], earliest }: { value?: Date; onPick: (day: Date) => void; marks?: number[]; earliest?: Date }) {
  const [shown, setShown] = useState(() => value ?? new Date()), [focused, setFocused] = useState<Date>(), group = useId(), still = useStill(), grid = useRef<HTMLDivElement>(null)
  const first = new Date(shown.getFullYear(), shown.getMonth(), 1), lead = (first.getDay() + 6) % 7
  const days = Array.from({ length: 42 }, (_, i) => new Date(shown.getFullYear(), shown.getMonth(), 1 - lead + i)).filter((_, i, all) => i < 35 || all[35].getMonth() === shown.getMonth())
  // A page made yesterday must not decide what today is, so the month is drawn in the browser.
  const here = useSyncExternalStore(() => () => {}, () => true, () => false)
  const today = new Date(), closed = (day: Date) => !!earliest && day < earliest && !same(day, earliest)
  const inMonth = (day: Date) => day.getMonth() === shown.getMonth(), stop = days.find(d => same(d, focused)) ?? days.find(d => inMonth(d) && same(d, value)) ?? days.find(d => inMonth(d) && !closed(d)) ?? first
  const from = earliest ?? new Date(today.getFullYear() - 1, today.getMonth(), 1), until = new Date(today.getFullYear() + 1, today.getMonth() + 1, 0)
  const ends = [first <= from, new Date(shown.getFullYear(), shown.getMonth() + 1, 1) > until]
  const turn = (by: 1 | -1) => { if (!ends[by > 0 ? 1 : 0]) setShown(new Date(shown.getFullYear(), shown.getMonth() + by, 1)) }
  const keys = (event: KeyboardEvent, day: Date) => {
    const week = (day.getDay() + 6) % 7, by = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 7, ArrowUp: -7, Home: -week, End: 6 - week, PageUp: 0, PageDown: 0 }[event.key]
    if (by === undefined) return
    event.preventDefault()
    let to = new Date(day.getFullYear(), day.getMonth(), day.getDate() + by)
    if (event.key.startsWith('Page')) {
      const month = day.getMonth() + (event.key === 'PageUp' ? -1 : 1)
      to = new Date(day.getFullYear(), month, Math.min(day.getDate(), new Date(day.getFullYear(), month + 1, 0).getDate()))
    }
    // The long jumps stop at the first and the last day that can be chosen.
    if (!event.key.startsWith('Arrow')) { if (closed(to)) to = earliest!; if (to > until) to = until }
    if (closed(to) || to > until) return
    // Drawn at once, so that a held key never lands on the page in between.
    if (to.getMonth() !== shown.getMonth()) flushSync(() => setShown(new Date(to.getFullYear(), to.getMonth(), 1)))
    grid.current?.querySelector<HTMLElement>(`[data-day="${to.toDateString()}"]`)?.focus()
  }
  if (!here) return <div aria-hidden className="h-[280px] w-[308px] max-w-full" />
  return (
    <div className="w-[308px] max-w-full">
      <div className="flex items-center justify-between pb-2">
        <IconButton icon={ChevronLeft} label="Earlier month" size={36} aria-disabled={ends[0]} onClick={() => turn(-1)} />
        <p aria-live="polite" className="font-[600]">{month.format(shown)}</p>
        <IconButton icon={ChevronRight} label="Later month" size={36} aria-disabled={ends[1]} onClick={() => turn(1)} />
      </div>
      <div className="grid grid-cols-7 text-center text-[0.78rem] text-faint" aria-hidden>{['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su'].map(d => <span key={d} className="py-1.5">{d}</span>)}</div>
      <div ref={grid} key={shown.getMonth()} role="group" aria-label={month.format(shown)} className="appear isolate grid grid-cols-7">
        {days.map(day => {
          const chosen = same(day, value), outside = !inMonth(day)
          return (
            <button key={day.toDateString()} data-day={day.toDateString()} type="button" disabled={closed(day)} aria-label={long.format(day)} aria-pressed={chosen} aria-current={same(day, today) ? 'date' : undefined} tabIndex={same(day, stop) ? 0 : -1} onFocus={() => setFocused(day)} onClick={() => onPick(day)} onKeyDown={event => keys(event, day)}
              className={`tnum group relative mx-auto grid size-10 place-items-center rounded-[12px] text-[0.92rem] transition-colors duration-150 disabled:opacity-35 ${chosen ? 'text-over' : outside ? 'text-faint/70 hover:bg-sunk' : 'hover:bg-sunk'} ${same(day, today) && !chosen ? 'font-[700] text-brand' : ''}`}>
              {chosen && <motion.span layoutId={group} transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[12px] bg-brand" />}
              <span className="transition-transform duration-150 group-active:scale-90">{day.getDate()}</span>
              {!outside && marks.includes(day.getDate()) && <span className={`absolute bottom-1 size-1 rounded-full ${chosen ? 'bg-over' : 'bg-warm'}`} />}
            </button>
          )
        })}
      </div>
    </div>
  )
}

const PANEL = 'pop z-50 max-h-[var(--radix-popover-content-available-height)] overflow-y-auto rounded-[18px] border border-line bg-panel p-4 text-ink shadow-[0_22px_50px_-20px_rgb(0_0_0/0.4)]'

/** A panel opened from a dark section wears its colours. */
function usePanel() {
  const trigger = useRef<HTMLButtonElement>(null), [open, show] = useState(false), [deep, setDeep] = useState(false)
  const setOpen = (to: boolean) => { if (to) setDeep(!!trigger.current?.closest('.deep')); show(to) }
  return { trigger, open, setOpen, panel: deep ? `deep ${PANEL}` : PANEL }
}

/** `id` names the button. A message about it carries the same id with `-wrong` behind it. */
export function DatePicker({ id, value, onPick, label, error, earliest }: { id?: string; earliest?: Date; value?: Date; onPick: (day: Date) => void; label: string; error?: string }) {
  const { trigger, open, setOpen, panel } = usePanel()
  return (
    <Popover.Root open={open} onOpenChange={setOpen}>
      <Popover.Trigger ref={trigger} id={id} aria-label={`${label}: ${value ? long.format(value) : 'not chosen'}`} aria-describedby={error && id ? `${id}-wrong` : undefined} className={`inline-flex h-11 w-full items-center gap-2.5 px-3.5 text-[0.98rem] active:scale-[0.99] ${value ? '' : 'text-faint'} ${BOX} ${edge(error)}`}><CalendarDays size={17} className="text-faint" />{value ? long.format(value) : 'Pick a day'}</Popover.Trigger>
      <Popover.Portal><Popover.Content aria-label={label} onOpenAutoFocus={event => { event.preventDefault(); (event.currentTarget as HTMLElement).querySelector<HTMLElement>('[data-day][tabindex="0"]')?.focus({ preventScroll: true }) }} sideOffset={8} collisionPadding={10} align="start" className={panel}><Calendar value={value} earliest={earliest} onPick={day => { onPick(day); setOpen(false) }} /></Popover.Content></Popover.Portal>
    </Popover.Root>
  )
}

export const TIMES = Array.from({ length: 28 }, (_, i) => `${String(8 + Math.floor(i / 2)).padStart(2, '0')}:${i % 2 ? '30' : '00'}`)
const ACROSS = 4
export function TimePicker({ value, onPick, label, after = '' }: { value: string; onPick: (time: string) => void; label: string; after?: string }) {
  const { trigger, open, setOpen, panel } = usePanel(), [here, setHere] = useState(''), free = TIMES.filter(time => time > after), stop = [here, value].find(time => free.includes(time)) ?? free[0]
  const keys = (event: KeyboardEvent<HTMLElement>, time: string) => {
    const at = TIMES.indexOf(time), row = at % ACROSS, by = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: ACROSS, ArrowUp: -ACROSS, Home: -row, End: ACROSS - 1 - row }[event.key]
    if (by === undefined) return
    event.preventDefault()
    event.currentTarget.parentElement!.querySelector<HTMLElement>(`[data-time="${TIMES[at + by]}"]:enabled`)?.focus()
  }
  return (
    <Popover.Root open={open} onOpenChange={to => { setHere(''); setOpen(to) }}>
      <Popover.Trigger ref={trigger} aria-label={`${label}: ${value || 'not chosen'}`} className={`tnum inline-flex h-11 w-full items-center gap-2.5 px-3.5 text-[0.98rem] active:scale-[0.99] ${value ? '' : 'text-faint'} ${BOX} ${edge()}`}><Clock size={17} className="text-faint" />{value || 'Pick a time'}</Popover.Trigger>
      <Popover.Portal>
        <Popover.Content aria-label={label} onOpenAutoFocus={event => { event.preventDefault(); (event.currentTarget as HTMLElement).querySelector<HTMLElement>('[data-time][tabindex="0"]')?.focus({ preventScroll: true }) }} sideOffset={8} collisionPadding={10} align="start" className={panel}>
          <div role="group" aria-label={label} className="grid grid-cols-4 gap-1.5">
            {TIMES.map(time => <button key={time} data-time={time} type="button" tabIndex={time === stop ? 0 : -1} onFocus={() => setHere(time)} onKeyDown={event => keys(event, time)} aria-pressed={time === value} disabled={time <= after} onClick={() => { onPick(time); setOpen(false) }} className={`tnum h-9 w-[62px] rounded-[10px] text-[0.9rem] transition active:scale-90 disabled:opacity-35 ${time === value ? 'bg-brand text-over' : 'hover:bg-sunk'}`}>{time}</button>)}
          </div>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  )
}
