'use client'
import { BellRing, ChevronRight, Download, MessagesSquare, Search } from '@/components/icons'
import { Button } from '@/components/ui/Button'
import { FILE, OUT } from '@/lib/release'

/** The one thing to do next: get the app, or practise here while it is not out yet. */
export const Main = ({ href = '/practice/' }: { href?: string }) => OUT
  ? <Button href={FILE} download kind="main" size="large" icon={Download}>Download for Windows</Button>
  : <Button href={href} kind="main" size="large" icon={MessagesSquare}>Practise a question now</Button>
export const Second = () => OUT
  ? <Button href="/practice/" size="large" icon={MessagesSquare}>Practise a question</Button>
  : <Button href="/download/" size="large" icon={BellRing}>Know when it is out</Button>
export const SearchQuestions = () => <Button href="/questions/" icon={Search}>Search the questions</Button>

/** Says plainly that the app cannot be downloaded yet. */
export const NotOut = ({ className = '', link }: { className?: string; link?: boolean }) => OUT ? null : (
  <p className={`inline-flex items-center gap-2.5 rounded-full border border-edge bg-tint py-1.5 pl-3 pr-4 text-[0.9rem] max-[379px]:gap-2 max-[379px]:pr-2.5 max-[379px]:text-[0.82rem] text-warm-ink ${className}`}><span aria-hidden className="h-0.5 w-3.5 shrink-0 rounded-full bg-warm" /><span>The app is not out yet. Practise here today.</span>{link && <ChevronRight size={15} className="-mr-1 shrink-0" />}</p>
)
