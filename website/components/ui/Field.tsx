'use client'
import { CircleAlert, CircleCheck, Search, X, type IconType } from '@/components/icons'
import { useEffect, useId, useRef, useState, type ComponentProps, type ReactNode, type Ref } from 'react'
import { WorkLight } from '@/components/product/Lights'
import { useStill } from '@/lib/motion'

export const BOX = 'rounded-[13px] border bg-raised shadow-[inset_0_1px_2px_rgb(26_22_19/0.04)] transition-[border-color,box-shadow] duration-200'
export const edge = (error?: string, good?: string) => (error ? 'border-bad focus-within:ring-4 focus-within:ring-bad/15' : good ? 'border-good focus-within:ring-4 focus-within:ring-good/15' : 'border-line hover:border-faint/50 focus-within:border-brand focus-within:ring-4 focus-within:ring-brand/12')

function Frame({ id, label, note, error, good, children }: { id: string; label?: string; note?: string; error?: string; good?: string; children: ReactNode }) {
  const said = error || good || note
  return (
    <div className="w-full">
      {label && <label htmlFor={id} className="mb-1.5 block text-[0.92rem] font-[550]">{label}</label>}
      {children}
      {said && (
        <p id={`${id}-note`} role={error ? 'alert' : undefined} className={`appear mt-1.5 flex items-start gap-1.5 text-[0.86rem] ${error ? 'text-bad' : good ? 'text-good' : 'text-faint'}`} key={said}>
          {error ? <CircleAlert size={15} className="mt-[3px] shrink-0" /> : good ? <CircleCheck size={15} className="mt-[3px] shrink-0" /> : null}{said}
        </p>
      )}
    </div>
  )
}

type More = { label?: string; note?: string; error?: string; good?: string }

export function Field({ label, note, error, good, icon: Icon, after, className = '', ref, ...rest }: More & { icon?: IconType; after?: ReactNode; ref?: Ref<HTMLInputElement> } & ComponentProps<'input'>) {
  const made = useId(), id = rest.id ?? made
  return (
    <Frame {...{ id, label, note, error, good }}>
      <div className={`flex h-11 items-center gap-2.5 px-3.5 ${BOX} ${edge(error, good)} ${rest.disabled ? 'opacity-50' : ''} ${className}`}>
        {Icon && <Icon size={17} className="shrink-0 text-faint" />}
        <input {...rest} ref={ref} id={id} aria-invalid={!!error} aria-describedby={error || good || note ? `${id}-note` : undefined} className="h-full min-w-0 flex-1 bg-transparent text-base outline-none sm:text-[0.98rem] placeholder:text-faint" />
        {after}
      </div>
    </Frame>
  )
}

export function Area({ label, note, error, good, ...rest }: More & ComponentProps<'textarea'>) {
  const made = useId(), id = rest.id ?? made
  return (
    <Frame {...{ id, label, note, error, good }}>
      <textarea rows={3} {...rest} id={id} aria-invalid={!!error} aria-describedby={error || good || note ? `${id}-note` : undefined}
        className={`field-sizing-content block max-h-64 min-h-24 w-full resize-none rounded-[20px]! px-4 pb-3.5 pt-[15px] text-base outline-none sm:text-[0.98rem] placeholder:text-faint disabled:opacity-50 ${BOX} ${edge(error, good)}`} />
    </Frame>
  )
}

const typing = (element: Element | null) => !!element?.closest('input, textarea, select, [contenteditable]')

/** A search field that is awake: examples pass by, its edge lights up in use, and the slash key opens the one on screen. */
export function SearchBox({ value, onValue, hints, label, count }: { value: string; onValue: (value: string) => void; hints?: string[]; label: string; count?: string }) {
  const box = useRef<HTMLInputElement>(null), [on, setOn] = useState(false), [at, setAt] = useState(0), still = useStill()
  useEffect(() => {
    if (!hints || value || still) return
    const next = setInterval(() => setAt(now => (now + 1) % hints.length), 2400)
    return () => clearInterval(next)
  }, [hints, value, still])
  useEffect(() => {
    const press = (event: KeyboardEvent) => {
      const place = box.current?.getBoundingClientRect()
      if (event.key !== '/' || event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented || typing(document.activeElement) || !place || place.top < 0 || place.bottom > innerHeight) return
      event.preventDefault()
      box.current!.focus({ preventScroll: true })
    }
    addEventListener('keydown', press)
    return () => removeEventListener('keydown', press)
  }, [])
  return (
    <div role="search" className="search relative isolate" data-on={on} data-full={!!value} onClick={() => box.current?.focus()}>
      <WorkLight on={on} corner={26} />
      <span className="search-eye grid size-9 shrink-0 place-items-center rounded-full"><Search key={value.length} size={19} className={value ? 'search-tick' : ''} /></span>
      <span className="relative flex h-full min-w-0 flex-1 items-center">
        <input ref={box} type="text" enterKeyHint="search" autoComplete="off" aria-label={label} value={value} onFocus={() => setOn(true)} onBlur={() => setOn(false)} onChange={event => onValue(event.target.value)} onKeyDown={event => event.key === 'Escape' && (value ? onValue('') : box.current?.blur())} className="h-full w-full min-w-0 bg-transparent text-[1.02rem] outline-none" />
        {!value && <span aria-hidden className="pointer-events-none absolute inset-y-0 left-0 flex max-w-full items-center gap-[0.32em] overflow-hidden whitespace-nowrap text-[1.02rem] text-faint">Search{hints && <span key={at} className="search-hint">{[...`“${hints[at]}”`].map((letter, i) => <span key={i} style={{ '--n': i } as React.CSSProperties}>{letter}</span>)}</span>}</span>}
      </span>
      {count && value && <span key={count} className="search-count tnum shrink-0 rounded-full px-2.5 py-1 text-[0.84rem] font-[600]" aria-live="polite">{count}</span>}
      {value ? <button type="button" aria-label="Clear the search" onClick={() => { onValue(''); box.current?.focus() }} className="group/b tap appear relative grid size-9 shrink-0 place-items-center rounded-full text-soft transition hover:rotate-90 hover:text-brand active:scale-90"><X size={16} /></button> : <kbd aria-hidden className="mr-1.5 transition-opacity duration-200 pointer-coarse:hidden" style={{ opacity: on ? 0 : 1 }}>/</kbd>}
    </div>
  )
}
