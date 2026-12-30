'use client'
import { Check, ChevronDown, type IconType } from '@/components/icons'
import { motion } from 'motion/react'
import { Select as S, Slider, Switch } from 'radix-ui'
import { useId, useRef, type KeyboardEvent } from 'react'
import { GLIDE, useStill } from '@/lib/motion'
import { BOX, edge } from './Field'

type Option = { id: string; label: string; icon?: IconType }

/** Arrow keys move through a row of choices. */
export function useArrows(ids: string[], value: string, pick: (id: string) => void) {
  const refs = useRef<Record<string, HTMLElement | null>>({})
  const onKeyDown = (event: KeyboardEvent) => {
    const by = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key]
    const to = event.key === 'Home' ? 0 : event.key === 'End' ? ids.length - 1 : by ? (ids.indexOf(value) + by + ids.length) % ids.length : -1
    if (to < 0) return
    event.preventDefault()
    pick(ids[to])
    refs.current[ids[to]]?.focus()
  }
  return { onKeyDown, keep: (id: string) => (element: HTMLElement | null) => { refs.current[id] = element } }
}

/** One shape glides between the choices. `panel` turns the row into tabs for the element with that id. */
/** `fold` puts four choices in two rows on a small phone. */
export function Segments({ options, value, onPick, label, panel, fold, size = 'normal' }: { options: Option[]; value: string; onPick: (id: string) => void; label: string; panel?: string; fold?: boolean; size?: 'small' | 'normal' }) {
  const group = useId(), still = useStill(), { onKeyDown, keep } = useArrows(options.map(o => o.id), value, onPick)
  return (
    <div role={panel ? 'tablist' : 'radiogroup'} aria-label={label} onKeyDown={onKeyDown} className={`isolate inline-flex max-w-full gap-0.5 seg overflow-x-auto rounded-[16px] p-1 [scrollbar-width:none] ${fold ? 'max-sm:grid max-sm:grid-cols-2' : 'max-sm:flex'}`}>
      {options.map(({ id, label, icon: Icon }) => {
        const chosen = id === value
        return (
          <button key={id} ref={keep(id)} type="button" role={panel ? 'tab' : 'radio'} {...(panel ? { 'aria-selected': chosen, 'aria-controls': panel } : { 'aria-checked': chosen })} tabIndex={chosen ? 0 : -1} onClick={() => onPick(id)}
            data-on={chosen} className={`tap group relative inline-flex shrink-0 items-center gap-2 whitespace-nowrap rounded-[12px] font-[550] max-sm:flex-1 max-sm:justify-center max-sm:px-2 ${size === 'small' ? 'h-8 px-3 text-[0.86rem]' : 'h-10 px-4 text-[0.94rem]'} ${chosen ? '' : 'text-soft'}`}>
            {chosen && <motion.span layoutId={group} transition={still ? { duration: 0 } : GLIDE} className="seg-at absolute inset-0 -z-10 rounded-[12px]" />}
            {Icon && <Icon size={16} className={`transition-transform duration-200 group-active:scale-90 max-[440px]:hidden ${chosen ? 'scale-110' : ''}`} />}
            <span className="transition-transform duration-200 group-active:scale-[0.96]">{label}</span>
          </button>
        )
      })}
    </div>
  )
}

export function Toggle({ on, onSet, label, disabled }: { on: boolean; onSet: (on: boolean) => void; label: string; disabled?: boolean }) {
  return (
    <Switch.Root checked={on} onCheckedChange={onSet} disabled={disabled} aria-label={label} className="tap group relative h-[28px] w-[48px] shrink-0 rounded-full border border-line bg-sunk transition-colors duration-200 disabled:opacity-45 data-[state=checked]:border-transparent data-[state=checked]:bg-brand">
      <Switch.Thumb className="block size-[20px] translate-x-[3px] rounded-full bg-white shadow-[0_1px_3px_rgb(0_0_0/0.3)] transition-[transform,scale,width] duration-300 ease-spring group-active:w-[24px] data-[state=checked]:translate-x-[23px] group-active:data-[state=checked]:translate-x-[19px]"><span aria-hidden className="knob-eyes" /></Switch.Thumb>
    </Switch.Root>
  )
}

export function Slide({ value, onValue, low = 0, high = 100, step = 1, unit = '', label, disabled }: { value: number; onValue: (value: number) => void; low?: number; high?: number; step?: number; unit?: string; label: string; disabled?: boolean }) {
  // A share is drawn from 0 to 100, so the handle stands where the number says.
  const share = unit === '%'
  return (
    <div className={`flex w-full items-center gap-4 ${disabled ? 'opacity-45' : ''}`}>
      <Slider.Root value={[value]} onValueChange={([to]) => onValue(Math.max(low, to))} min={share ? 0 : low} max={share ? 100 : high} step={step} disabled={disabled} className="relative flex h-6 flex-1 touch-none items-center">
        <Slider.Track className="relative h-1.5 flex-1 rounded-full bg-line"><Slider.Range className="absolute h-full rounded-full bg-brand" /></Slider.Track>
        <Slider.Thumb aria-label={label} className="block size-5 rounded-full border-2 border-brand bg-raised shadow-[0_1px_4px_rgb(0_0_0/0.2)] transition-transform duration-200 ease-spring hover:scale-115 active:scale-95" />
      </Slider.Root>
      <output className="tnum min-w-12 text-right text-[0.94rem] font-[550]">{value}{unit}</output>
    </div>
  )
}

export function ChoiceCards({ options, value, onPick, label, columns = 'sm:grid-cols-3' }: { options: (Option & { note: string; disabled?: boolean })[]; value: string; onPick: (id: string) => void; label: string; columns?: string }) {
  const { onKeyDown, keep } = useArrows(options.filter(o => !o.disabled).map(o => o.id), value, onPick)
  return (
    <div role="radiogroup" aria-label={label} onKeyDown={onKeyDown} className={`grid gap-3 ${columns}`}>
      {options.map(({ id, label, note, icon: Icon, disabled }) => {
        const chosen = id === value
        return (
          <button key={id} ref={keep(id)} type="button" role="radio" aria-checked={chosen} disabled={disabled} tabIndex={chosen ? 0 : -1} onClick={() => onPick(id)}
            className={`card lit relative isolate p-4 pr-11 text-left transition-[border-color,color,transform] duration-200 active:scale-[0.985] disabled:opacity-45 ${chosen ? 'border-brand! text-over' : 'hover:border-faint/50'}`}>
            {chosen && <span aria-hidden className="filled spreads absolute -inset-px -z-10 rounded-[inherit]" />}
            <span className="flex items-center gap-2 font-[600]">{Icon && <Icon size={17} className={chosen ? '' : 'text-brand'} />}{label}</span>
            <span className={`mt-1 block text-[0.9rem] leading-snug transition-colors ${chosen ? 'text-over' : 'text-soft'}`}>{note}</span>
            <span className={`absolute right-3.5 top-4 grid size-5 place-items-center rounded-full border transition-colors duration-200 ${chosen ? 'border-over bg-over text-brand' : 'border-line'}`}><Check size={12} className={`transition-transform duration-300 ease-spring ${chosen ? 'scale-100' : 'scale-0'}`} /></span>
          </button>
        )
      })}
    </div>
  )
}

export function Select({ options, value, onPick, label, placeholder = 'Choose one', error, disabled, wide }: { options: Option[]; value: string; onPick: (id: string) => void; label: string; placeholder?: string; error?: string; disabled?: boolean; wide?: boolean }) {
  return (
    <S.Root value={value} onValueChange={onPick} disabled={disabled}>
      <S.Trigger aria-label={label} className={`group inline-flex h-11 items-center justify-between gap-3 px-3.5 text-[0.98rem] active:scale-[0.99] disabled:opacity-50 data-[placeholder]:text-faint ${wide ? 'w-full' : 'min-w-48'} ${BOX} ${edge(error)}`}>
        <S.Value placeholder={placeholder} />
        <ChevronDown size={16} className="text-faint transition-transform duration-300 ease-spring group-data-[state=open]:rotate-180" />
      </S.Trigger>
      <S.Portal>
        <S.Content position="popper" sideOffset={6} className="pop z-50 max-h-72 w-[var(--radix-select-trigger-width)] overflow-hidden rounded-[14px] border border-line bg-panel p-1 text-ink shadow-[0_18px_40px_-16px_rgb(0_0_0/0.35)]">
          <S.Viewport>
            {options.map(({ id, label, icon: Icon }, i) => (
              <S.Item key={id} value={id} className="appear flex h-10 cursor-pointer select-none items-center gap-2.5 rounded-[10px] px-3 text-[0.95rem] outline-none transition-colors duration-100 data-[highlighted]:bg-sunk data-[state=checked]:bg-[#2a2421] data-[state=checked]:text-white" style={{ '--i': i } as React.CSSProperties}>
                {Icon && <Icon size={16} />}<S.ItemText>{label}</S.ItemText>
                <S.ItemIndicator className="ml-auto text-warm"><Check size={16} /></S.ItemIndicator>
              </S.Item>
            ))}
          </S.Viewport>
        </S.Content>
      </S.Portal>
    </S.Root>
  )
}
