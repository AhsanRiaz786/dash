'use client'
import Link from 'next/link'
import { Dialog as D } from 'radix-ui'
import { useCallback, useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { AudioLines, ChevronRight, Download, FileText, Hand, Headphones, ListChecks, MessagesSquare, Mic, Pause, Pencil, Play, Users, Volume2, X, type IconType } from '@/components/icons'
import { Player } from '@/components/product/Player'
import { Button } from '@/components/ui/Button'
import { lightRoom, playFlow, playScene, REST, wantsCalm } from '@/lib/filmScene'
import { FILE } from '@/lib/release'

const i = (n: number) => ({ '--i': n }) as CSSProperties
const row = (n: number) => Array.from({ length: n }, (_, k) => k)

/* The small drawings. Each one moves once when its card arrives, and again under the pointer. */
const Topics = () => <span className="fd fd-dots">{row(64).map(n => <i key={n} style={i((n % 8) + Math.floor(n / 8))} />)}</span>
const Voice = () => <span className="fd fd-voice">{row(13).map(n => <i key={n} style={i(n)} />)}</span>
const Fix = () => <span className="fd fd-fix"><span>So, <s>um,</s></span><span>I hit</span><span>reply all.</span></span>
const Hear = () => <span className="fd fd-hear">{row(3).map(n => <i key={n} style={i(n)} />)}<b>?</b></span>
const Note = () => <span className="fd fd-note">{row(4).map(n => <i key={n} style={i(n)} />)}<b>Refund rules</b></span>
const Hide = () => <span className="fd fd-hide"><i /><b><Hand size={17} /></b></span>

type Card = { icon: IconType; title: string; line: string; href: string; art: () => ReactNode }
const PARTS: { id: string; say: string; more: string; href: string; cards: Card[] }[] = [
  { id: 'practice', say: 'Get the bad take out tonight.', more: 'Practise a question', href: '/practice/', cards: [
    { icon: ListChecks, title: '64 questions', line: 'Eight topics. Paste a job ad and you get more.', href: '/practice/', art: Topics },
    { icon: Mic, title: 'Answer out loud', line: 'Or type, if the walls are thin.', href: '/practice/', art: Voice },
    { icon: Pencil, title: 'One thing to fix', line: 'You get the sentence to try next time.', href: '/features/', art: Fix },
  ] },
  { id: 'call', say: 'Friday, 08:59. Now it’s live.', more: 'See what it does', href: '/features/', cards: [
    { icon: Headphones, title: 'It hears the question', line: 'From your speakers or your mic.', href: '/features/', art: Hear },
    { icon: FileText, title: 'It reads your notes', line: 'And names the file it used.', href: '/features/', art: Note },
    { icon: Hand, title: 'One key hides it', line: 'And your screen is yours again.', href: '/features/', art: Hide },
  ] },
]
const LOOPS = ['um', 'practice', 'friday']

/**
 * The film as a place on the page. In a large window it grows to fill it while the page scrolls, in a small one it stays under the bar.
 * What the server sends is the plain version: heading, picture, cards and keys. That is also what people get who asked for less motion.
 */
export function FilmScene({ words }: { words?: string }) {
  const root = useRef<HTMLElement>(null), [way, setWay] = useState<'scene' | 'flow'>(), [part, setPart] = useState(0), [near, setNear] = useState(false), [plays, setPlays] = useState(true), [sound, setSound] = useState(false), bars = useRef<(HTMLElement | null)[]>([])
  const tell = useCallback((now: number, share: number) => { setPart(now); bars.current.forEach((bar, n) => bar?.style.setProperty('transform', `scaleX(${n === now ? share.toFixed(3) : n < now ? 1 : 0})`)) }, [])

  // The scene takes over before someone reaches it, never while they are in the middle of the plain version.
  useEffect(() => {
    if (wantsCalm()) return
    const large = matchMedia('(min-width: 900px) and (min-height: 600px)')
    let live = false
    const decide = () => {
      const box = root.current!.getBoundingClientRect()
      if (!live && box.top < 0 && box.bottom > 0) return
      live = true
      setWay(large.matches ? 'scene' : 'flow')
    }
    decide()
    addEventListener('scroll', decide, { passive: true }); large.addEventListener('change', decide)
    return () => { removeEventListener('scroll', decide); large.removeEventListener('change', decide) }
  }, [])
  useEffect(() => way && (way === 'scene' ? playScene : playFlow)(root.current!, tell), [way, tell])

  // Nothing of the films is asked for before the page is there and the scene is close.
  useEffect(() => {
    if (!way) return
    const seen = new IntersectionObserver(([entry]) => setNear(entry.isIntersecting), { rootMargin: '700px 0px' })
    const begin = () => seen.observe(root.current!)
    if (document.readyState === 'complete') begin(); else addEventListener('load', begin, { once: true })
    return () => { seen.disconnect(); removeEventListener('load', begin) }
  }, [way])
  const runs = Boolean(way) && near && plays && !sound
  useEffect(() => {
    const films = [...root.current!.querySelectorAll('video')]
    if (near) films.forEach((film, n) => { if (!film.getAttribute('src')) film.src = `/media/loop-${LOOPS[n]}.mp4` })
    films.forEach(film => (runs ? film.play().catch(() => {}) : film.pause()))
    if (runs) return lightRoom(root.current!)
  }, [near, runs, way])

  const go = (to: number, behavior: ScrollBehavior = 'smooth') => {
    const track = root.current!.querySelector<HTMLElement>('.fs-track')!, room = root.current!.querySelector<HTMLElement>('.fs-room')!, box = root.current!.querySelectorAll('.fs-part')[to].getBoundingClientRect()
    scrollTo({ behavior, top: scrollY + (way === 'scene' ? track.getBoundingClientRect().top + REST[to] * (track.offsetHeight - room.offsetHeight) : box.top - 110 - innerWidth * 0.5625) })
  }
  return (
    <section ref={root} id="film" className="fs" data-way={way} data-film="0" aria-labelledby="film-title">
      <div className="fs-track">
        <div className="fs-room">
          <span className="fs-ink" aria-hidden />
          <div className="fs-head"><h2 id="film-title" className="h-one">Say um here first.</h2><p className="lead">Better Dash hears it than the person hiring you.</p></div>
          <span className="fs-glow" aria-hidden><canvas width={32} height={18} /></span>
          <div className="fs-screen">
            {LOOPS.map((name, n) => (
              <div key={name} className="fs-film" data-i={n} aria-hidden>
                <img src={`/media/loop-${name}.jpg`} alt="" width={1280} height={720} loading="lazy" decoding="async" />
                <video muted loop playsInline preload="none" tabIndex={-1} width={1280} height={720} />
              </div>
            ))}
            <span className="fs-shade" /><span className="fs-shade" />
          </div>
          {PARTS.map(({ id, say, more, href, cards }, n) => (
            <div key={id} className="fs-part" onFocusCapture={event => { if (way === 'scene' && part !== n && event.target.matches(':focus-visible')) go(n, 'instant') }}>
              <div className="fs-say"><h3>{say}</h3><Button href={href} size="large" next className="fs-more">{more}</Button></div>
              <ul className="fs-cards">
                {cards.map(({ icon: Icon, title, line, href: to, art: Art }) => (
                  <li key={title} className="fs-card"><Link href={to}><span className="fs-icon"><Icon size={18} /></span><span className="fs-text"><b>{title}</b><span>{line}</span></span><span aria-hidden className="fs-art"><Art /></span><i aria-hidden className="fs-sheen" /></Link></li>
                ))}
              </ul>
            </div>
          ))}
          <div className="fs-bar">
            {([['Practice', 'Before it counts', MessagesSquare], ['In the call', 'Where help is allowed', Users]] as const).map(([name, line, Icon], n) => (
              <button key={name} type="button" onClick={() => go(n)} aria-pressed={part === n} className="fs-pick"><span className="fs-pick-icon"><Icon size={18} /></span><span><b>{name}</b><small>{line}</small></span><i ref={bar => { bars.current[n] = bar }} aria-hidden /></button>
            ))}
            <span className="fs-gap" />
            {way && <button type="button" onClick={() => setPlays(!plays)} aria-label={plays ? 'Stop the moving pictures' : 'Let the pictures move'} className="fs-round press">{plays ? <Pause size={17} solid /> : <Play size={17} solid />}</button>}
            <button type="button" onClick={() => setSound(true)} className="fs-sound press"><Volume2 size={18} />Watch with sound</button>
            <a href={FILE} download className="fs-get press"><Download size={17} />Get Dash<ChevronRight size={15} /></a>
          </div>
        </div>
      </div>
      <D.Root open={sound} onOpenChange={setSound}>
        <D.Portal>
          <D.Overlay className="fs-veil">
            <D.Content aria-describedby={undefined} onCloseAutoFocus={event => { event.preventDefault(); root.current?.querySelector<HTMLElement>('.fs-sound')?.focus({ preventScroll: true }) }} className="fs-player">
              <D.Title className="sr-only">The film, with sound</D.Title>
              <Player start src="/media/product-film.mp4" words={words}><img src="/media/product-film.jpg" alt="" className="film-still" /></Player>
              <D.Close aria-label="Close the film" className="fs-close press"><X size={20} /></D.Close>
            </D.Content>
          </D.Overlay>
        </D.Portal>
      </D.Root>
    </section>
  )
}
