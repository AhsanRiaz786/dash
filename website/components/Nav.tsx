'use client'
import { AudioLines, ChevronDown, ChevronRight, CircleHelp, Crop, Download, FileText, ListChecks, Menu as MenuIcon, MessagesSquare, Sparkle, type LucideIcon } from 'lucide-react'
import { motion } from 'motion/react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { NavigationMenu as N } from 'radix-ui'
import { useEffect, useState } from 'react'
import { GLIDE, useStill } from '@/lib/motion'
import { NAV, REPO, type NavItem } from '@/lib/site'
import { ThemeButton } from './Client'
import { Mark } from './Mark'
import { Button, IconButton } from './ui/Button'
import { Sheet } from './ui/Over'

const ICONS: Record<string, LucideIcon> = { AudioLines, Crop, FileText, MessagesSquare, ListChecks, CircleHelp, Sparkle }

function Row({ item, on, onEnter }: { item: NavItem; on: boolean; onEnter: () => void }) {
  const Icon = ICONS[item.icon], still = useStill()
  return (
    <N.Link asChild>
      <Link href={item.href} onPointerEnter={onEnter} onFocus={onEnter} className="group relative flex items-start gap-3.5 rounded-[14px] p-3">
        {on && <motion.span layoutId="nav-row" transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 rounded-[14px] bg-sunk" />}
        <span className="relative grid size-10 shrink-0 place-items-center rounded-[12px] bg-brand/12 text-brand"><Icon size={19} className="transition-transform duration-300 ease-spring group-hover:scale-110" /></span>
        <span className="relative"><span className="block font-[600]">{item.title}</span><span className="block text-[0.9rem] text-soft">{item.line}</span></span>
      </Link>
    </N.Link>
  )
}

export function Nav() {
  const path = usePathname(), [open, setOpen] = useState(false), [row, setRow] = useState(''), [moved, setMoved] = useState(false)
  useEffect(() => setOpen(false), [path])
  useEffect(() => {
    const look = () => setMoved(scrollY > 24)
    look()
    addEventListener('scroll', look, { passive: true })
    return () => removeEventListener('scroll', look)
  }, [])
  return (
    <header className="pointer-events-none fixed inset-x-0 top-0 z-40 px-3 pt-3 sm:px-5 sm:pt-4">
      <a href="#main" className="pointer-events-auto absolute left-6 top-5 z-10 -translate-y-24 rounded-xl bg-brand px-4 py-2 text-over focus:translate-y-0">Skip to the page</a>
      <div className={`pointer-events-auto relative mx-auto flex h-[60px] max-w-[1160px] items-center gap-2 rounded-[20px] border pl-4 pr-2 transition-[background-color,border-color,box-shadow] duration-300 ${moved ? 'border-line bg-panel/95 shadow-[inset_0_1px_0_var(--gleam),0_10px_30px_-18px_rgb(0_0_0/0.35)] backdrop-blur-xl' : 'border-line/70 bg-panel/80 backdrop-blur-xl'}`}>
        <Link href="/" aria-label="Dash, home" className="group mr-3 flex items-center gap-2.5 rounded-lg [&_rect]:transition-transform [&_rect]:duration-500 [&_rect]:ease-spring hover:[&_rect:nth-child(2)]:scale-y-125 hover:[&_rect:nth-child(3)]:scale-y-75 hover:[&_rect:nth-child(4)]:scale-y-125">
          <Mark size={29} /><span className="font-display text-[1.3rem] font-[600] tracking-[-0.03em]">Dash</span>
        </Link>
        <N.Root delayDuration={60} className="relative hidden flex-1 md:block">
          <N.List className="flex gap-0.5">
            {NAV.map(({ title, href, items }) => {
              const here = path === href
              const look = `flex h-10 items-center gap-1 rounded-[12px] px-3.5 text-[0.95rem] font-[540] transition-colors ${here ? 'text-ink' : 'text-soft'} hover:text-ink data-[state=open]:bg-ink/[0.06] data-[state=open]:text-ink`
              if (!items) return <N.Item key={title}><N.Link asChild active={here}><Link href={href} className={`${look} hover:bg-ink/[0.06]`}>{title}</Link></N.Link></N.Item>
              return (
                <N.Item key={title}>
                  <N.Trigger className={`group ${look}`}>{title}<ChevronDown size={15} className="transition-transform duration-300 ease-spring group-data-[state=open]:rotate-180" /></N.Trigger>
                  <N.Content className="nav-content absolute left-0 top-0 w-max p-2">
                    <div className={`grid gap-0.5 ${items.length > 3 ? 'w-[620px] grid-cols-2' : 'w-[320px]'}`} onPointerLeave={() => setRow('')}>
                      {items.map(item => <Row key={item.href} item={item} on={row === item.href} onEnter={() => setRow(item.href)} />)}
                    </div>
                  </N.Content>
                </N.Item>
              )
            })}
          </N.List>
          <div className="absolute left-0 top-full pt-3">
            <N.Viewport className="nav-view relative h-[var(--radix-navigation-menu-viewport-height)] w-[var(--radix-navigation-menu-viewport-width)] origin-top-left overflow-hidden rounded-[20px] border border-line bg-panel shadow-[inset_0_1px_0_var(--gleam),0_24px_50px_-22px_rgb(0_0_0/0.4)]" />
          </div>
        </N.Root>
        <div className="ml-auto flex items-center gap-1">
          <span className="hidden sm:block"><ThemeButton /></span>
          <span className="hidden lg:block"><Button href={REPO} kind="ghost" size="small">Source</Button></span>
          <Button href="/download/" kind="main" icon={Download} size="small" className="h-10! rounded-[13px]!">Get Dash</Button>
          <IconButton icon={MenuIcon} label="Open the menu" size={44} className="md:hidden" onClick={() => setOpen(true)} aria-expanded={open} />
        </div>
      </div>
      <Sheet open={open} onOpen={setOpen} title="Menu" side="full">
        <nav aria-label="Pages" className="flex flex-1 flex-col">
          {[{ title: 'What it does', href: '/features/' }, { title: 'Practice', href: '/practice/' }, { title: 'Privacy', href: '/privacy/' }, { title: 'Set up Dash', href: '/setup/' }, { title: 'Questions', href: '/questions/' }, { title: "What's new", href: '/whats-new/' }].map(({ title, href }, i) => (
            <Link key={href} href={href} onClick={() => setOpen(false)} aria-current={path === href ? 'page' : undefined} className="appear flex items-center justify-between border-b border-line py-4 font-display text-[1.7rem] font-[600] tracking-[-0.03em] active:text-brand aria-[current]:text-brand" style={{ '--i': i + 1 } as React.CSSProperties}>{title}<ChevronRight size={22} className="text-faint" /></Link>
          ))}
          <div className="mt-auto grid gap-3 pt-10">
            <div className="flex items-center justify-between text-soft"><span>Colours</span><ThemeButton /></div>
            <Button href="/download/" kind="main" size="large" icon={Download} onClick={() => setOpen(false)}>Get Dash</Button>
            <Button href={REPO} size="large">See the source</Button>
          </div>
        </nav>
      </Sheet>
    </header>
  )
}
