'use client'
import Link from 'next/link'
import { ArrowUp, Check, ChevronRight, Copy, ExternalLink, Square, type IconType } from '@/components/icons'
import { useEffect, useRef, useState, type ComponentProps, type ReactNode } from 'react'
import { Letters } from '@/components/Letters'
import { say } from './Over'

export type Kind = 'main' | 'plain' | 'ghost' | 'dark'
const KINDS: Record<Kind, string> = {
  main: 'bg-brand text-over shadow-[inset_0_1px_0_rgb(255_255_255/0.28),0_1px_2px_rgb(26_22_19/0.2)] hover:brightness-[1.07]',
  plain: 'border border-line bg-raised text-ink shadow-[inset_0_1px_0_var(--gleam),0_1px_2px_rgb(26_22_19/0.05)] hover:border-faint/50',
  ghost: 'text-ink hover:bg-brand/8',
  dark: 'bg-graphite text-white shadow-[inset_0_1px_0_rgb(255_255_255/0.12)] hover:brightness-110',
}
const SIZES = { small: 'h-9 px-4 text-[0.88rem] gap-1.5', normal: 'h-10 px-5 text-[0.94rem] gap-2', large: 'h-[52px] px-7 text-[1.05rem] gap-2.5' }
const BASE = 'group/b press relative inline-flex shrink-0 select-none items-center justify-center whitespace-nowrap rounded-[48px] font-[550] transition-[transform,scale,filter,background-color,border-color,opacity] duration-200 active:scale-[0.96] active:duration-75 disabled:pointer-events-none disabled:opacity-45 aria-disabled:pointer-events-none aria-disabled:opacity-45'

export const Dots = () => <span className="inline-flex gap-1" aria-hidden>{[0, 1, 2].map(i => <span key={i} className="size-1.5 rounded-full bg-current" style={{ animation: 'dots 1s infinite', animationDelay: `${i * 0.13}s` }} />)}</span>

type Common = { kind?: Kind; size?: keyof typeof SIZES; icon?: IconType; next?: boolean; busy?: boolean; className?: string; children: ReactNode }
type Props = Common & (({ href: string } & Omit<ComponentProps<'a'>, keyof Common | 'href'>) | ({ href?: undefined } & Omit<ComponentProps<'button'>, keyof Common>))

export function Button({ kind = 'plain', size = 'normal', icon: Icon, next, busy, className = '', children, ...rest }: Props) {
  const side = size === 'small' ? 15 : size === 'large' ? 19 : 17
  const away = rest.href?.startsWith('http') && rest.download === undefined      // a file arrives, no page opens
  const inside = (
    <>
      {busy ? <Dots /> : Icon && <Icon size={side} />}
      {typeof children === 'string' ? <Letters>{children}</Letters> : <span>{children}</span>}
      {next && !away && <ChevronRight size={side} className="-mr-1" />}
      {away && <ExternalLink size={side - 2} className="-mr-0.5 opacity-70" />}
    </>
  )
  const look = `${BASE} ${SIZES[size]} ${KINDS[kind]} ${className}`
  if (rest.href === undefined) return <button type="button" disabled={busy} aria-busy={busy} className={look} {...rest as ComponentProps<'button'>}>{inside}</button>
  if (away || rest.href.startsWith('#') || rest.download !== undefined) return <a className={look} {...(away && { target: '_blank', rel: 'noreferrer' })} {...rest as ComponentProps<'a'>}>{inside}</a>
  return <Link className={look} {...rest as ComponentProps<typeof Link>}>{inside}</Link>
}

export function IconButton({ icon: Icon, label, on, size = 36, className = '', ...rest }: { icon: IconType; label: string; on?: boolean; size?: number } & Omit<ComponentProps<'button'>, 'children'>) {
  return (
    <button type="button" aria-label={label} aria-pressed={on} style={{ width: size, height: size }}
      className={`group/b press relative grid shrink-0 place-items-center rounded-full transition-[transform,scale,background-color,color] duration-150 hover:bg-(--chip-lit) active:scale-[0.96] disabled:pointer-events-none disabled:opacity-40 aria-disabled:pointer-events-none aria-disabled:opacity-40 ${on ? 'text-brand' : 'text-soft hover:text-ink'} ${className}`} {...rest}>
      <Icon size={Math.round(size * 0.44)} solid={on} />
    </button>
  )
}

/** A small pill that leads somewhere or picks something. */
export function LinkPill({ href, icon: Icon, children, chosen, onClick }: { href?: string; icon?: IconType; children: ReactNode; chosen?: boolean; onClick?: () => void }) {
  const look = `group/b chip ${chosen ? 'chosen' : 'text-soft hover:text-ink'}`
  const inside = <>{Icon && <Icon size={14} />}{children}{href && <ChevronRight size={14} className="-mr-1 opacity-60" />}</>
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
      className="group/b chip round chosen hover:brightness-110 disabled:pointer-events-none disabled:bg-(--chip)! disabled:text-faint!">
      <Icon key={String(working)} size={working ? 13 : 18} solid={working} className="appear" />
    </button>
  )
}
