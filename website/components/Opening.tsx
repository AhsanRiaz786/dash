'use client'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { Play } from '@/components/icons'
import { Puff } from '@/components/Puff'
import { Button } from '@/components/ui/Button'
import { isStill } from '@/lib/motion'
import { howFar, isOpen, need, onReady, setOpen } from '@/lib/ready'
import { hush, sound, tune, waits } from '@/lib/sound'

const LATEST = 15000, ASKS = 5000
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
  const [here, setHere] = useState(!isOpen()), [ready, setReady] = useState(false), root = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const cover = root.current
    if (!cover) return
    const page = document.documentElement, began = performance.now(), wheel = { passive: false, capture: true } as const
    let asked = false, left = false, toured = isStill() ? 1 : 0, touring = false, asks = 0, lift = 0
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
      // The mascot dashes off, and the screen lifts behind it.
      lift = window.setTimeout(() => setHere(false), 1000)
    }
    const look = () => {
      if (left) return
      const late = performance.now() - began > LATEST, all = howFar(), far = all * 0.7 + toured * 0.3
      cover.style.setProperty('--far', Math.max(0.05, far).toFixed(3))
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
    return () => { clearTimeout(first); clearTimeout(last); clearTimeout(asks); clearTimeout(lift); off(); opened(); free(); cover.removeEventListener('click', press); delete page.dataset.covered; if (!left) { loud(); setOpen() } left = true }
  }, [])
  useEffect(() => { if (ready) root.current?.querySelector('button')?.focus({ preventScroll: true }) }, [ready])
  if (!here) return null
  return (
    <div ref={root} id="opening" data-up="" data-ready={ready} suppressHydrationWarning>
      <div className="opening-sheet" />
      <div className="opening-in">
        <p aria-hidden className="opening-name">{[...'Dash'].map((letter, i) => <span key={i} style={{ '--i': i } as CSSProperties}>{letter}</span>)}</p>
        <div role="status" className="opening-way"><span className="sr-only">{ready ? 'Ready' : 'Dash is loading'}</span><div className="opening-trail"><i /></div><div className="opening-tip"><div><Puff mood={ready ? 'success' : 'idle'} size={256} className="size-full!" /></div></div></div>
        <div className="opening-start"><Button kind="dark" size="large" icon={Play}>Start</Button></div>
      </div>
    </div>
  )
}
