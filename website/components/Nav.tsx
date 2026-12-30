'use client'
import { siGithub } from 'simple-icons'
import { AudioLines, ChevronDown, ChevronRight, CircleHelp, Crop, Download, FileText, ListChecks, Megaphone, Menu as MenuIcon, MessagesSquare, Sparkle, type IconType } from '@/components/icons'
import { motion } from 'motion/react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { NavigationMenu as N } from 'radix-ui'
import { useEffect, useRef, useState, type MouseEvent } from 'react'
import { GLIDE, useMedia, useStill } from '@/lib/motion'
import { CODE, NAV, type NavItem } from '@/lib/site'
import { OUT } from '@/lib/release'
import { NotOut } from './Get'
import { FeedbackLink } from './Feedback'
import { Letters } from './Letters'
import { Mark } from './Mark'
import { SoundButton } from './SoundButton'
import { ThemeMenu, ThemePicker } from './ThemeMenu'
import { Button, IconButton } from './ui/Button'
import { Sheet } from './ui/Over'

const ICONS: Record<string, IconType> = { AudioLines, Crop, FileText, MessagesSquare, ListChecks, CircleHelp, Sparkle, Download }

function Row({ item, on, onEnter }: { item: NavItem; on: boolean; onEnter: () => void }) {
  const Icon = ICONS[item.icon], still = useStill()
  return (
    <N.Link asChild>
      <Link href={item.href} onPointerEnter={onEnter} onFocus={onEnter} className="group relative flex items-start gap-3.5 rounded-[14px] p-3">
        {on && <motion.span aria-hidden layoutId="nav-row" transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[14px] bg-sunk" />}
        <span className="sign" style={{ '--side': '40px' } as React.CSSProperties}><Icon size={19} className="transition-transform duration-300 ease-spring group-hover:scale-110" /></span>
        <span className="relative"><span className="block font-[600]">{item.title}</span><span className="block text-[0.9rem] text-soft">{item.line}</span></span>
      </Link>
    </N.Link>
  )
}

/** Whether the bar is over a dark section, so that it can wear the same colours. */
function useOverDark(path: string) {
  const [dark, setDark] = useState(false)
  useEffect(() => {
    const under = new Set<Element>()
    let watch: IntersectionObserver | undefined
    const start = () => {
      watch?.disconnect()
      under.clear()
      watch = new IntersectionObserver(all => { all.forEach(one => one.isIntersecting ? under.add(one.target) : under.delete(one.target)); setDark(under.size > 0) }, { rootMargin: `-46px 0px ${48 - innerHeight}px 0px` })
      document.querySelectorAll('main .deep, footer.deep').forEach(part => { if (part.getBoundingClientRect().width > innerWidth * 0.86 && getComputedStyle(part).colorScheme === 'dark') watch!.observe(part) })
    }
    start()
    addEventListener('resize', start)
    // A theme can turn a dark part light.
    const themed = new MutationObserver(start)
    themed.observe(document.documentElement, { attributeFilter: ['data-theme'] })
    return () => { watch?.disconnect(); themed.disconnect(); removeEventListener('resize', start) }
  }, [path])
  return dark
}

export function Nav() {
  const path = usePathname(), dark = useOverDark(path), still = useStill(), [menu, setMenu] = useState(''), drop = useRef<HTMLDivElement>(null), held = useRef(''), wide = useMedia('(min-width: 768px)')
  // The panel opens under its own button, and slides over when the pointer moves to the other one.
  const turn = (to: string) => {
    const box = drop.current, bar = box?.parentElement, button = bar?.querySelector<HTMLElement>(`[data-menu="${to}"]`)
    if (box && bar && button) {
      // Never past the right edge of the window.
      const size = NAV.find(one => one.title === to)!.items!.length > 3 ? 638 : 338, room = document.documentElement.clientWidth - 12 - bar.getBoundingClientRect().left - size
      box.style.transition = menu ? 'transform .36s var(--ease-settle)' : 'none'
      box.style.transform = `translateX(${Math.min(button.offsetLeft, room)}px)`
    }
    if (!to) held.current = ''
    setMenu(to)
  }
  // Pointing already opened the panel, so the click that follows must not close it again.
  const press = (event: MouseEvent, title: string) => {
    if (menu === title && held.current !== title) event.preventDefault()
    held.current = title
  }
  const [open, setOpen] = useState(false), [row, setRow] = useState(''), [moved, setMoved] = useState(false)
  useEffect(() => setOpen(false), [path, wide])
  useEffect(() => {
    const look = () => setMoved(scrollY > 24)
    look()
    addEventListener('scroll', look, { passive: true })
    return () => removeEventListener('scroll', look)
  }, [])
  // On the practice page itself, the button leads to the question.
  const there = !OUT && path === '/practice/', goal = OUT ? '/download/' : there ? '#start' : '/practice/'
  const begin = () => { if (there && matchMedia('(hover: hover)').matches) setTimeout(() => document.getElementById('answer')?.focus({ preventScroll: true })) }
  return (
    <header className="pointer-events-none fixed inset-x-0 top-0 z-40 px-3 pt-3 sm:px-5 sm:pt-4">
      <a href="#main" className="pointer-events-auto absolute left-6 top-5 z-10 -translate-y-24 rounded-xl bg-brand px-4 py-2 text-over focus:translate-y-0">Skip to the page</a>
      <div data-theme={dark ? 'dark' : undefined} className={`bar pointer-events-auto relative mx-auto text-ink flex h-[60px] max-w-[1160px] items-center gap-2 rounded-[20px] border pl-4 pr-2 transition-[background-color,border-color,box-shadow,color] duration-300 ${moved ? 'border-line bg-panel/95 shadow-[inset_0_1px_0_var(--gleam),0_10px_30px_-18px_rgb(0_0_0/0.35)] backdrop-blur-xl' : 'border-line/70 bg-panel/80 backdrop-blur-xl'}`}>
        <Link href="/" aria-label="Dash, home" className="group mr-1 flex lg:mr-3 items-center gap-2 rounded-lg">
          <Mark size={40} /><span className="font-display text-[1.3rem] font-[600] tracking-[-0.03em]">Dash</span>
        </Link>
        <N.Root value={menu} onValueChange={turn} delayDuration={60} className="relative hidden flex-1 md:block">
          <N.List className="flex gap-0.5">
            {NAV.map(({ title, href, items }) => {
              const here = path === href
              const look = `flex h-10 items-center gap-1 whitespace-nowrap rounded-[12px] px-2.5 lg:px-3.5 text-[0.95rem] font-[540] transition-colors ${here ? 'text-ink' : 'text-soft'} hover:text-ink data-[state=open]:bg-brand/8 data-[state=open]:text-ink`
              if (!items) return <N.Item key={title}><N.Link asChild active={here}><Link href={href} className={`${look} hover:bg-brand/8`}><Letters>{title}</Letters></Link></N.Link></N.Item>
              return (
                <N.Item key={title} value={title}>
                  <N.Trigger data-menu={title} onClick={event => press(event, title)} className={`group ${look}`}><Letters>{title}</Letters><ChevronDown size={15} className="transition-transform duration-300 ease-spring group-data-[state=open]:rotate-180" /></N.Trigger>
                  <N.Content className="nav-content absolute left-0 top-0 w-max p-2">
                    <div className={`isolate grid gap-0.5 ${items.length > 3 ? 'w-[620px] grid-cols-2' : 'w-[320px]'}`} onPointerLeave={() => setRow('')}>
                      {items.map(item => <Row key={item.href} item={item} on={row === item.href} onEnter={() => setRow(item.href)} />)}
                      {title === 'Help' && <N.Link asChild><FeedbackLink kind="problem" onPointerEnter={() => setRow('feedback')} onFocus={() => setRow('feedback')} className="group relative col-span-2 flex items-center gap-3.5 rounded-[14px] p-3">
                        {row === 'feedback' && <motion.span aria-hidden layoutId="nav-row" transition={still ? { duration: 0 } : GLIDE} className="absolute inset-0 -z-10 rounded-[14px] bg-sunk" />}
                        <span className="sign" style={{ '--side': '40px' } as React.CSSProperties}><Megaphone size={19} /></span><span><span className="font-[600]">Report a problem</span><span className="block text-[0.9rem] text-soft">Opens the feedback page. Your note goes to the maker.</span></span>
                      </FeedbackLink></N.Link>}
                    </div>
                  </N.Content>
                </N.Item>
              )
            })}
          </N.List>
          <div ref={drop} className="absolute left-0 top-full pt-3">
            <N.Viewport className="nav-view relative h-[var(--radix-navigation-menu-viewport-height)] w-[var(--radix-navigation-menu-viewport-width)] origin-top-left overflow-hidden rounded-[20px] border border-line bg-panel shadow-[inset_0_1px_0_var(--gleam),0_24px_50px_-22px_rgb(0_0_0/0.4)]" />
          </div>
        </N.Root>
        <div className="ml-auto flex items-center gap-1">
          <span className="needs-js hidden min-[360px]:block"><SoundButton /></span>
          <span className="needs-js hidden sm:block"><ThemeMenu /></span>
          {OUT && <span className="hidden lg:block"><a href={CODE} target="_blank" rel="noreferrer" aria-label="Source code on GitHub" title="Source code" className="press tap grid size-10 place-items-center rounded-full transition-colors hover:bg-(--chip-lit)"><svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden><path d={siGithub.path} /></svg></a></span>}
          <Button href={goal} onClick={begin} kind={path === '/' ? 'plain' : 'main'} icon={OUT ? Download : MessagesSquare} size="small" className="h-10! px-5!">{OUT ? 'Get Dash' : 'Practise now'}</Button>
          <IconButton icon={MenuIcon} label="Open the menu" size={44} className="needs-js md:hidden" onClick={() => setOpen(true)} aria-expanded={open} />
        </div>
      </div>
      <Sheet open={open} onOpen={setOpen} title="Menu" side="full">
        <nav aria-label="Pages" className="flex flex-1 flex-col">
          {[{ title: 'What it does', href: '/features/' }, { title: 'Practice', href: '/practice/' }, { title: 'Privacy', href: '/privacy/' }, { title: 'Set up Dash', href: '/setup/' }, { title: 'Questions', href: '/questions/' }, { title: 'What’s new', href: '/whats-new/' }, { title: 'Get Dash', href: '/download/' }].map(({ title, href }, i) => (
            <Link key={href} href={href} onClick={() => setOpen(false)} aria-current={path === href ? 'page' : undefined} className="appear flex items-center justify-between border-b border-line py-4 font-display text-[1.7rem] font-[600] tracking-[-0.03em] active:text-brand aria-[current]:text-brand" style={{ '--i': i + 1 } as React.CSSProperties}>{title}<ChevronRight size={22} className="text-faint" /></Link>
          ))}
          <FeedbackLink kind="idea" onClick={() => setOpen(false)} className="appear flex items-center justify-between border-b border-line py-4 font-display text-[1.7rem] font-[600] tracking-[-0.03em] active:text-brand">Feedback<Megaphone size={22} className="text-faint" /></FeedbackLink>
          <div className="mt-auto grid gap-3 pt-10">
            <div className="mb-2"><p className="mb-2 text-soft">Colours</p><ThemePicker id="menu" /></div>
            <SoundButton words />
            <Button href={goal} kind="main" size="large" icon={OUT ? Download : MessagesSquare} onClick={() => { setOpen(false); begin() }}>{OUT ? 'Get Dash' : 'Practise now'}</Button>
            {OUT ? <Button href={CODE} size="large">See the source</Button> : <NotOut className="justify-self-center" />}
          </div>
        </nav>
      </Sheet>
    </header>
  )
}
