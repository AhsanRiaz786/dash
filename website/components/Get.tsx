'use client'
import Link from 'next/link'
import { BellRing, ChevronRight, Download, MessagesSquare, Search } from '@/components/icons'
import { Letters } from '@/components/Letters'
import { Logo } from '@/components/Logos'
import { Button } from '@/components/ui/Button'
import { FILE, MAC, OUT } from '@/lib/release'
import { useSystem, type System } from '@/lib/system'

const NAMES = { windows: 'Windows', mac: 'Mac' }
const LOOK = 'get press group/b relative inline-flex h-[58px] select-none items-center justify-center gap-3 whitespace-nowrap rounded-[48px] px-7 text-[1.06rem] font-[600] active:scale-[0.97]'
const LEAD = 'lead-get bg-brand', PLAIN = 'plain-get bg-raised'

/** Gets the app for one kind of computer. A Mac has two files, so its button leads to the place where one chooses. */
export function GetFor({ system, lead, to = '/download/#mac', className = '', children }: { system: System; lead?: boolean; to?: string; className?: string; children?: React.ReactNode }) {
  const look = `${LOOK} ${lead ? LEAD : PLAIN} ${className}`
  const inside = <><span aria-hidden className="get-flood" /><Logo of={system} size={system === 'mac' ? 23 : 20} className={system === 'mac' ? '-mt-1' : ''} /><span>{children ?? <><span className="sr-only">{`Download for ${NAMES[system]}`}</span><span aria-hidden><Letters>{NAMES[system]}</Letters></span></>}</span>{!children && <Download size={18} className="opacity-70" />}</>
  if (system === 'windows') return <a href={FILE} download className={look}>{inside}</a>
  return to.startsWith('#') ? <a href={to} className={look}>{inside}</a> : <Link href={to} className={look}>{inside}</Link>
}

/** One file, with what it is for and how large it is. */
export const GetFile = ({ href, title, note, size }: { href: string; title: string; note: string; size: string }) => (
  <a href={href} download className="get press group/b relative flex min-h-[64px] items-center gap-4 plain-get rounded-[20px] bg-raised px-5 py-3 active:scale-[0.985]">
    <span aria-hidden className="get-flood" />
    <span className="min-w-0 grow"><span className="block font-[600]">{title}</span><span className="block text-[0.9rem] opacity-75">{note}</span></span>
    <span className="tnum shrink-0 text-[0.9rem] opacity-75">{size}</span><Download size={19} className="shrink-0" />
  </a>
)

/** Both systems side by side, the visitor's own one first. */
export function Both({ mac }: { mac?: string }) {
  const mine = useSystem(), first = MAC ? mine : 'windows', other = first === 'mac' ? 'windows' : 'mac'
  return <><GetFor key={first} system={first} lead to={mac} />{MAC && <GetFor key={other} system={other} to={mac} />}</>
}

/** The one thing to do next: get the app, or practise here while it is not out yet. */
export function Main({ href = '/practice/' }: { href?: string }) {
  const mine = useSystem()
  return OUT ? <GetFor system={MAC ? mine : 'windows'} lead /> : <Button href={href} kind="main" size="large" icon={MessagesSquare}>Practise a question now</Button>
}
export const Second = () => OUT
  ? <Button href="/practice/" size="large" icon={MessagesSquare} className="h-[58px]!">Practise a question</Button>
  : <Button href="/download/" size="large" icon={BellRing}>Know when it is out</Button>
export const SearchQuestions = () => <Button href="/questions/" icon={Search}>Search the questions</Button>

/** Says plainly that the app cannot be downloaded yet. */
export const NotOut = ({ className = '', link }: { className?: string; link?: boolean }) => OUT ? null : (
  <p className={`inline-flex items-center gap-2.5 rounded-full border border-edge bg-tint py-1.5 pl-3 pr-4 text-[0.9rem] max-[379px]:gap-2 max-[379px]:pr-2.5 max-[379px]:text-[0.82rem] text-warm-ink ${className}`}><span aria-hidden className="h-0.5 w-3.5 shrink-0 rounded-full bg-warm" /><span>The app is not out yet. Practise here today.</span>{link && <ChevronRight size={15} className="-mr-1 shrink-0" />}</p>
)
