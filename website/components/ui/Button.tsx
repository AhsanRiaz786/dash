'use client'
import Link from 'next/link'
import { ArrowUp, Check, ChevronRight, Copy, ExternalLink, Square, type LucideIcon } from 'lucide-react'
import { useEffect, useRef, useState, type ComponentProps, type ReactNode } from 'react'
import { say } from './Over'

export type Kind = 'main' | 'plain' | 'ghost' | 'dark'
const KINDS: Record<Kind, string> = {
  main: 'bg-brand text-over shadow-[inset_0_1px_0_rgb(255_255_255/0.28),0_1px_2px_rgb(26_22_19/0.2)] hover:brightness-[1.07]',
  plain: 'border border-line bg-raised text-ink shadow-[inset_0_1px_0_var(--gleam),0_1px_2px_rgb(26_22_19/0.05)] hover:border-faint/50',
  ghost: 'text-ink hover:bg-ink/[0.06]',
  dark: 'bg-graphite text-white shadow-[inset_0_1px_0_rgb(255_255_255/0.12)] hover:brightness-110',
}
const SIZES = { small: 'h-9 px-3.5 text-[0.88rem] gap-1.5 rounded-[11px]', normal: 'h-11 px-[18px] text-[0.96rem] gap-2 rounded-[13px]', large: 'h-[54px] px-6 text-[1.05rem] gap-2.5 rounded-[16px]' }
const BASE = 'group/b relative inline-flex shrink-0 select-none items-center justify-center whitespace-nowrap font-[550] transition-[transform,filter,background-color,border-color,opacity] duration-200 active:scale-[0.965] active:duration-75 disabled:pointer-events-none disabled:opacity-45 aria-disabled:pointer-events-none aria-disabled:opacity-45'

export const Dots = () => <span className="inline-flex gap-1" aria-hidden>{[0, 1, 2].map(i => <span key={i} className="size-1.5 rounded-full bg-current" style={{ animation: 'dots 1s infinite', animationDelay: `${i * 0.13}s` }} />)}</span>

type Common = { kind?: Kind; size?: keyof typeof SIZES; icon?: LucideIcon; next?: boolean; busy?: boolean; className?: string; children: ReactNode }
type Props = Common & (({ href: string } & Omit<ComponentProps<'a'>, keyof Common | 'href'>) | ({ href?: undefined } & Omit<ComponentProps<'button'>, keyof Common>))

export function Button({ kind = 'plain', size = 'normal', icon: Icon, next, busy, className = '', children, ...rest }: Props) {
  const side = size === 'small' ? 15 : size === 'large' ? 19 : 17
  const away = rest.href?.startsWith('http')
  const inside = (
    <>
      {busy ? <Dots /> : Icon && <Icon size={side} strokeWidth={2.1} className="transition-transform duration-300 ease-spring group-hover/b:-rotate-6 group-hover/b:scale-110" />}
      <span>{children}</span>
      {next && !away && <ChevronRight size={side} strokeWidth={2.3} className="-mr-1 transition-transform duration-300 ease-spring group-hover/b:translate-x-1" />}
      {away && <ExternalLink size={side - 2} strokeWidth={2.1} className="-mr-0.5 opacity-70 transition-transform duration-300 ease-spring group-hover/b:-translate-y-0.5 group-hover/b:translate-x-0.5" />}
    </>
  )
  const look = `${BASE} ${SIZES[size]} ${KINDS[kind]} ${className}`
  if (rest.href === undefined) return <button type="button" disabled={busy} aria-busy={busy} className={look} {...rest as ComponentProps<'button'>}>{inside}</button>
  if (away || rest.href.startsWith('#') || rest.download !== undefined) return <a className={look} {...(away && { target: '_blank', rel: 'noreferrer' })} {...rest as ComponentProps<'a'>}>{inside}</a>
  return <Link className={look} {...rest as ComponentProps<typeof Link>}>{inside}</Link>
}

export function IconButton({ icon: Icon, label, on, size = 40, className = '', ...rest }: { icon: LucideIcon; label: string; on?: boolean; size?: number } & Omit<ComponentProps<'button'>, 'children'>) {
  return (
    <button type="button" aria-label={label} aria-pressed={on} style={{ width: size, height: size }}
      className={`group/b grid shrink-0 place-items-center rounded-[12px] transition-[transform,background-color,color] duration-200 hover:bg-ink/[0.07] active:scale-90 active:duration-75 disabled:pointer-events-none disabled:opacity-40 aria-disabled:pointer-events-none aria-disabled:opacity-40 ${on ? 'text-brand' : 'text-soft hover:text-ink'} ${className}`} {...rest}>
      <Icon size={Math.round(size * 0.44)} strokeWidth={2} fill={on ? 'currentColor' : 'none'} className="transition-transform duration-300 ease-spring group-hover/b:scale-110" />
    </button>
  )
}

/** A small pill that leads somewhere or picks something. */
export function LinkPill({ href, icon: Icon, children, chosen, onClick }: { href?: string; icon?: LucideIcon; children: ReactNode; chosen?: boolean; onClick?: () => void }) {
  const look = `group/b inline-flex h-9 items-center gap-2 rounded-full border px-4 text-[0.9rem] font-[520] transition-[transform,background-color,border-color,color] duration-200 active:scale-95 active:duration-75 ${chosen ? 'border-transparent bg-brand text-over' : 'border-line bg-panel text-soft hover:border-faint/50 hover:text-ink'}`
  const inside = <>{Icon && <Icon size={14} strokeWidth={2.2} className="transition-transform duration-300 ease-spring group-hover/b:scale-115" />}{children}{href && <ChevronRight size={14} className="-mr-1 opacity-60 transition-transform duration-300 ease-spring group-hover/b:translate-x-0.5" />}</>
  if (!href) return <button type="button" aria-pressed={chosen} onClick={onClick} className={look}>{inside}</button>
  return href.startsWith('http') ? <a href={href} target="_blank" rel="noreferrer" className={look}>{inside}</a> : <Link href={href} className={look}>{inside}</Link>
}

export function CopyButton({ text, label = 'Copy', size = 'small', kind = 'plain' }: { text: string; label?: string; size?: 'small' | 'normal'; kind?: Kind }) {
  const [state, setState] = useState<'' | 'done' | 'failed'>('')
  const timer = useRef(0)
  useEffect(() => () => clearTimeout(timer.current), [])
  const copy = async () => {
    try { await navigator.clipboard.writeText(text); setState('done') } catch { setState('failed'); say('Your browser did not allow it. Select the text and copy it yourself.', 'bad') }
    clearTimeout(timer.current)
    timer.current = window.setTimeout(() => setState(''), 1800)
  }
  return <Button size={size} kind={kind} icon={state === 'done' ? Check : Copy} onClick={copy}><span aria-live="polite">{state === 'done' ? 'Copied' : state === 'failed' ? 'Not copied' : label}</span></Button>
}

export function SendButton({ working, disabled, onClick, onStop }: { working?: boolean; disabled?: boolean; onClick?: () => void; onStop?: () => void }) {
  const Icon = working ? Square : ArrowUp
  return (
    <button type={working || onClick ? 'button' : 'submit'} aria-label={working ? 'Stop' : 'Send'} disabled={disabled && !working} onClick={working ? onStop : onClick}
      className="group/b grid size-10 shrink-0 place-items-center rounded-[12px] bg-brand text-over shadow-[inset_0_1px_0_rgb(255_255_255/0.28)] transition-[transform,background-color,color] duration-200 hover:brightness-110 active:scale-90 active:duration-75 disabled:bg-sunk disabled:text-faint disabled:shadow-none">
      <Icon key={String(working)} size={working ? 14 : 19} strokeWidth={2.3} fill={working ? 'currentColor' : 'none'} className="appear transition-transform duration-300 ease-spring group-hover/b:-translate-y-0.5" />
    </button>
  )
}
