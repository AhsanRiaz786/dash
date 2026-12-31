'use client'
import { Dialog as D } from 'radix-ui'
import { useCallback, useEffect, useRef, useState } from 'react'
import { GetFor } from '@/components/Get'
import { MessagesSquare, Pause, Play, Users, Volume2, X } from '@/components/icons'
import { Player } from '@/components/product/Player'
import { Button } from '@/components/ui/Button'
import { lightRoom, playFlow, playScene, REST, wantsCalm } from '@/lib/filmScene'
import { lens } from '@/lib/lens'
import { MAC } from '@/lib/release'
import { useSystem } from '@/lib/system'

const PARTS = [
  { id: 'practice', say: 'The evening before, you practise.', more: 'Practise a question', href: '/practice/' },
  { id: 'call', say: 'In the call, it looks things up.', more: 'See what it does', href: '/features/' },
]
const LOOPS = ['um', 'practice', 'friday']

/**
 * The film as a place on the page. In a large window it grows to fill it while the page scrolls, in a small one it stays under the bar.
 * What the server sends is the plain version: heading, picture, words and keys. That is also what people get who asked for less motion.
 */
export function FilmScene({ words }: { words?: string }) {
  const mine = useSystem()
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
        <i aria-hidden data-theme="dark" className="fs-under" />
        <div className="fs-room">
          <span className="fs-ink" aria-hidden />
          <div className="fs-head"><h2 id="film-title" className="h-one">Watch it happen.</h2></div>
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
          {PARTS.map(({ id, say, more, href }, n) => (
            <div key={id} className="fs-part" onFocusCapture={event => { if (way === 'scene' && part !== n && event.target.matches(':focus-visible')) go(n, 'instant') }}>
              <div className="fs-say"><h3>{say}</h3><Button href={href} size="large" next className="fs-more">{more}</Button></div>
            </div>
          ))}
          <div ref={lens} className="fs-bar glass night">
            <div role="group" aria-label="Part of the film" className="fs-switch">
              {([['Before', MessagesSquare], ['In the call', Users]] as const).map(([name, Icon], n) => (
                <button key={name} type="button" onClick={() => go(n)} aria-pressed={part === n} className="fs-pick"><i ref={bar => { bars.current[n] = bar }} aria-hidden /><Icon size={18} /><span>{name}</span></button>
              ))}
            </div>
            <div className="fs-keys">
              {way && <button type="button" onClick={() => setPlays(!plays)} aria-label={plays ? 'Stop the moving pictures' : 'Let the pictures move'} className="fs-round press">{plays ? <Pause size={16} solid /> : <Play size={16} solid />}</button>}
              <button type="button" onClick={() => setSound(true)} aria-label="Watch the film with sound" title="Watch the film" className="fs-sound press"><Volume2 size={20} /></button>
              <GetFor system={MAC ? mine : 'windows'} lead to="#get" className="fs-get">Get Dash</GetFor>
            </div>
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
