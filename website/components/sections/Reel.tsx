'use client'
import Link from 'next/link'
import { useEffect, useRef, useState, type CSSProperties, type PointerEvent } from 'react'
import { Letters } from '@/components/Letters'
import { Words } from '@/components/Rise'
import { isStill, whileScrolling } from '@/lib/motion'

type Shot = { id: string; title: string; href: string; about: string }
const SHOTS: Shot[] = [
  { id: 'answer', title: 'Your answer', href: '/features/#live', about: 'A question is asked, and the answer is written below it.' },
  { id: 'memo', title: 'Your memo', href: '/features/#notes', about: 'Two tasks from a meeting are ticked off.' },
  { id: 'practice', title: 'Your practice', href: '/practice/', about: 'An answer is typed, and Dash says what worked and what to change.' },
  { id: 'looks', title: 'Your look', href: '/whats-new/', about: 'The app changes from one theme to the next.' },
]
const clamp = (n: number) => Math.min(1, Math.max(0, n))

/** One screen of the app. It stands up out of its card and plays while it is pointed at, or while it is in the middle of a phone. */
function Card({ id, title, href, about }: Shot) {
  const card = useRef<HTMLLIElement>(null), film = useRef<HTMLVideoElement>(null), [on, setOn] = useState(false), [runs, setRuns] = useState(false)
  useEffect(() => {
    if (isStill()) return
    const element = card.current!
    const stop = whileScrolling(element, at => element.style.setProperty('--away', (1 - clamp((innerHeight * 1.02 - at.top) / (innerHeight * 0.62))).toFixed(4)))
    if (matchMedia('(hover: hover)').matches) return stop
    const middle = new IntersectionObserver(([entry]) => setOn(entry.isIntersecting), { rootMargin: '-46% 0px -46% 0px' })
    middle.observe(element)
    return () => { stop(); middle.disconnect() }
  }, [])
  useEffect(() => {
    const video = film.current!
    if (on) { video.currentTime = 0; video.play().catch(() => {}); return }
    setRuns(false)
    const later = setTimeout(() => video.pause(), 400)
    return () => clearTimeout(later)
  }, [on])
  const lean = (event: PointerEvent) => {
    if (event.pointerType !== 'mouse') return
    const box = card.current!.getBoundingClientRect(), x = (event.clientX - box.left) / box.width - 0.5, y = (event.clientY - box.top) / box.height - 0.5
    card.current!.style.setProperty('--x', x.toFixed(3)); card.current!.style.setProperty('--y', y.toFixed(3))
  }
  const wake = (now: boolean) => () => { if (!isStill() && matchMedia('(hover: hover)').matches) setOn(now) }
  return (
    <li ref={card} className="reel-card" data-shot={id} data-on={on} style={{ '--x': 0, '--y': 0 } as CSSProperties}>
      <Link href={href} onPointerEnter={wake(true)} onPointerLeave={wake(false)} onPointerMove={lean} onFocus={wake(true)} onBlur={wake(false)}>
        <span className="reel-field">
          <span className="reel-screen">
            <video data-soon ref={film} muted loop playsInline preload="none" width={1252} height={782} poster={`/media/reel-${id}.jpg`} src={`/media/reel-${id}.mp4`} aria-label={about} tabIndex={-1} onPlaying={() => setRuns(true)} />
            {/* Stays on top until the film really moves, so nothing blinks. */}
            <img src={`/media/reel-${id}.jpg`} alt="" width={1252} height={782} loading="lazy" data-gone={runs} />
          </span>
        </span>
        <span className="reel-title"><svg viewBox="0 0 24 24" aria-hidden><path d="M3 12h17M13 5l7 7-7 7" /></svg><Letters>{title}</Letters></span>
      </Link>
    </li>
  )
}

export const Reel = () => (
  <section className="wrap reel" aria-label="Dash in use">
    <Words className="h-one">Straight from the app.</Words>
    <ul>{SHOTS.map(shot => <Card key={shot.id} {...shot} />)}</ul>
  </section>
)
