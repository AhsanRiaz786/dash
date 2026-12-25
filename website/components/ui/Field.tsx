'use client'
import { CircleAlert, CircleCheck, Search, X, type IconType } from '@/components/icons'
import { useId, useRef, type ComponentProps, type ReactNode, type Ref } from 'react'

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
        {Icon && <Icon size={Icon === Search ? 20 : 17} className={`shrink-0 ${Icon === Search ? 'opacity-40' : 'text-faint'}`} />}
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

export function SearchBox({ value, onValue, placeholder = 'Search', label, count }: { value: string; onValue: (value: string) => void; placeholder?: string; label: string; count?: string }) {
  const box = useRef<HTMLInputElement>(null)
  return (
    <div role="search">
      <Field ref={box} type="text" className="h-[42px]! rounded-[20px]! px-[13px]!" enterKeyHint="search" aria-label={label} icon={Search} placeholder={placeholder} value={value} onChange={event => onValue(event.target.value)} onKeyDown={event => event.key === 'Escape' && onValue('')}
        after={<>
          {count && value && <span className="tnum shrink-0 text-[0.86rem] text-faint" aria-live="polite">{count}</span>}
          {value && <button type="button" aria-label="Clear the search" onClick={() => { onValue(''); box.current?.focus() }} className="appear grid size-7 place-items-center rounded-full text-faint transition active:scale-90 hover:bg-ink/[0.07] hover:text-ink"><X size={15} /></button>}
        </>} />
    </div>
  )
}
