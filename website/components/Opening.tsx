'use client'
import { useEffect, useRef, useState } from 'react'
import { Letter, Pixels, PUFF } from '@/components/ui/Pixels'
import { fallApart } from '@/lib/blocks'
import { isStill } from '@/lib/motion'
import { howFar, isOpen, need, onReady, setOpen } from '@/lib/ready'
import { hush, sound, tune, waits } from '@/lib/sound'

const BLOCKS = 14, LATEST = 15000, ASKS = 5000
/** Lights that are fetched on their own, and the short films of the page. */
const fetched = () => Promise.allSettled([import('voice-ring'), import('voice-glow'), import('border-beam'), import('thinking-orbs')])
const film = (video: HTMLVideoElement) => new Promise<void>(go => { video.addEventListener('canplaythrough', () => go(), { once: true }); video.addEventListener('error', () => go(), { once: true }); video.preload = 'auto' })

/** Goes through the whole page once, unseen behind the black, so that every part of it has been drawn before somebody scrolls. */
async function tour(tell: (far: number) => void, over: () => boolean) {
  const home = scrollY, end = document.documentElement.scrollHeight - innerHeight, go = (top: number) => new Promise(next => { scrollTo({ top, behavior: 'instant' }); requestAnimationFrame(() => requestAnimationFrame(next)) })
  for (let top = 0; top < end && !over(); top += innerHeight * 0.6) { await go(top); tell(top / end) }
  // The page may have grown since a link into the middle of it was followed.
  const aim = location.hash.length > 1 ? document.getElementById(decodeURIComponent(location.hash.slice(1))) : null
  for (let i = 0; i < 2; i++) { await go(home); if (aim) { aim.scrollIntoView({ behavior: 'instant' }); await go(scrollY) } }
}

/**
 * The screen before the first page. It stays until the scenes, the sound, the lights and the pictures are ready, so that nothing
 * is prepared while somebody scrolls. A press opens the page with sound, because a browser allows none before that. Without a press it opens by itself.
 */
export function Opening() {
  const [here, setHere] = useState(!isOpen()), [ready, setReady] = useState(false), root = useRef<HTMLDivElement>(null), ground = useRef<HTMLCanvasElement>(null), start = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    const cover = root.current
    if (!cover) return
    const page = document.documentElement, began = performance.now(), wheel = { passive: false, capture: true } as const
    let asked = false, left = false, toured = isStill() ? 1 : 0, touring = false, asks = 0, fall = () => {}
    const loud = hush()
    // What moves in at the start does so once behind the black, where it is prepared, and again from its beginning when the page opens.
    const entries = document.getAnimations().filter(one => one instanceof CSSAnimation && ['appear', 'line-in', 'hero-in'].includes(one.animationName))
    page.dataset.covered = ''
    void document.fonts.ready.then(need(4000)); void fetched().then(need(8000)); void tune().then(need(6000), need(1))
    if (!isStill() && !(navigator as { connection?: { saveData?: boolean } }).connection?.saveData) document.querySelectorAll<HTMLVideoElement>('video[data-soon]').forEach(video => { void film(video).then(need(5000)) })
    const leave = () => {
      if (left) return
      left = true; clearTimeout(asks); loud(); delete page.dataset.covered; delete cover.dataset.up; if (!isStill()) for (const one of entries) { one.currentTime = 0; one.play() }
      setOpen()
      setTimeout(() => sound('flood'), 60)
      if (isStill()) { setHere(false); return }
      fall = fallApart(ground.current!, 620, () => setHere(false))
    }
    const look = () => {
      if (left) return
      const late = performance.now() - began > LATEST, all = howFar(), far = all * 0.7 + toured * 0.3
      cover.style.setProperty('--far', String(Math.round(far * BLOCKS) / BLOCKS))
      if (all === 1 && !touring && !toured) { touring = true; void tour(at => { toured = Math.min(0.99, at); look() }, () => left || performance.now() - began > LATEST).then(() => { toured = 1; look() }) }
      if (asked || (far < 0.9999 && !late)) return
      asked = true
      // Nothing to ask when the sound is off, or already allowed.
      if (late || !waits()) { leave(); return }
      setReady(true); asks = window.setTimeout(leave, ASKS)
    }
    const hold = (event: Event) => { event.preventDefault(); if (asked) leave() }
    const key = (event: KeyboardEvent) => { if (['Tab', 'Shift', 'Control', 'Alt', 'Meta'].includes(event.key) || event.ctrlKey || event.metaKey || event.altKey) return; if (event.key === ' ' || event.key.startsWith('Arrow') || event.key.startsWith('Page')) event.preventDefault(); if (asked) setTimeout(leave) }
    const press = () => { if (asked) leave() }
    // The other parts of the page announce themselves first.
    let off = () => {}
    const first = setTimeout(() => { off = onReady(look); look() }, 260), last = setTimeout(look, LATEST + 50)
    addEventListener('wheel', hold, wheel); addEventListener('touchmove', hold, wheel); addEventListener('keydown', key); cover.addEventListener('click', press)
    const free = () => { removeEventListener('wheel', hold, wheel); removeEventListener('touchmove', hold, wheel); removeEventListener('keydown', key) }, opened = onReady(() => { if (isOpen()) free() })
    return () => { clearTimeout(first); clearTimeout(last); clearTimeout(asks); fall(); off(); opened(); free(); cover.removeEventListener('click', press); delete page.dataset.covered; if (!left) { loud(); setOpen() } left = true }
  }, [])
  useEffect(() => { if (ready) start.current?.focus({ preventScroll: true }) }, [ready])
  if (!here) return null
  return (
    <div ref={root} id="opening" data-up="" data-ready={ready} suppressHydrationWarning>
      <canvas ref={ground} aria-hidden />
      <div className="opening-in">
        <Pixels rows={PUFF} className="opening-puff" />
        <div role="status" className="opening-bar"><span className="sr-only">{ready ? 'Ready' : 'Dash is loading'}</span><i /></div>
        <button ref={start} type="button" tabIndex={ready ? 0 : -1} aria-label="Start" className="opening-start"><svg aria-hidden viewBox="0 0 5 9" shapeRendering="crispEdges"><path d="M0 0h1v9h-1zM1 1h1v7h-1zM2 2h1v5h-1zM3 3h1v3h-1zM4 4h1v1h-1z" /></svg><span>{[...'Start'].map((one, i) => <Letter key={i} of={one} />)}</span></button>
      </div>
    </div>
  )
}
