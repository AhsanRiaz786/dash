'use client'
import { Captions, CaptionsOff, Maximize, Pause, Play, RotateCcw, Volume2, VolumeX } from '@/components/icons'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Slider } from 'radix-ui'
import { isStill } from '@/lib/motion'
import { hush } from '@/lib/sound'

const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`
const KEY = 'grid size-10 shrink-0 place-items-center rounded-[12px] text-white transition hover:bg-white/15 active:scale-90'

/**
 * The children are the poster. The film itself waits until it is near the screen. Then it runs without sound,
 * and starts again with sound when someone presses play. It stands still for people who asked for less movement or less data.
 */
export function Player({ src, words, start, children }: { src: string; words?: string; start?: boolean; children: ReactNode }) {
  const video = useRef<HTMLVideoElement>(null), frame = useRef<HTMLDivElement>(null)
  const [state, setState] = useState<'still' | 'preview' | 'waiting' | 'playing' | 'paused' | 'ended' | 'failed'>('still'), [at, setAt] = useState(0), [length, setLength] = useState(0), [quiet, setQuiet] = useState(false), [said, setSaid] = useState(false), [line, setLine] = useState(''), [awake, setAwake] = useState(false), rest = useRef(0), silent = useRef<'no' | 'yes' | 'over'>('no')
  // The words of the film are written by the page, so they can step up when the keys below them come.
  useEffect(() => {
    const track = video.current?.textTracks[0]
    if (!track) return
    const read = () => setLine(Array.from(track.activeCues ?? [], cue => (cue as VTTCue).text).join(' '))
    track.mode = 'hidden'
    track.addEventListener('cuechange', read)
    return () => track.removeEventListener('cuechange', read)
  }, [])
  useEffect(() => () => clearTimeout(rest.current), [])
  const speaks = state === 'playing' && !quiet
  useEffect(() => speaks ? hush() : undefined, [speaks])
  /** The keys are there while somebody moves, and leave the picture alone after that. */
  const wake = () => { setAwake(true); clearTimeout(rest.current); rest.current = window.setTimeout(() => setAwake(false), 2400) }
  /** Where the film is. The page keeps it to itself at first, because some browsers wait for a film before they call a page complete. */
  const give = () => { if (video.current && !video.current.getAttribute('src')) video.current.src = src }
  useEffect(() => {
    if (!video.current) return
    const seen = new IntersectionObserver(([entry]) => { if (!entry.isIntersecting) video.current?.pause() })
    const near = new IntersectionObserver(([entry]) => { if (entry.isIntersecting) { give(); near.disconnect() } }, { rootMargin: '500px' })
    // The page comes first: nothing of the film is asked for before all of it is there.
    const begin = () => { if (video.current) near.observe(video.current) }
    seen.observe(video.current)
    // Half of it on the screen: show what it is, without a sound.
    const thrift = (navigator as { connection?: { saveData?: boolean } }).connection?.saveData
    const shown = new IntersectionObserver(([entry]) => {
      const film = video.current
      if (!film || !entry.isIntersecting || silent.current === 'over' || !film.paused) return
      give()
      silent.current = 'yes'; film.muted = true; film.loop = true
      film.play().catch(() => { silent.current = 'no' })
    }, { threshold: 0.5 })
    if (!start && !isStill() && !thrift) shown.observe(video.current)
    if (document.readyState === 'complete') begin(); else window.addEventListener('load', begin, { once: true })
    return () => { seen.disconnect(); shown.disconnect(); near.disconnect(); window.removeEventListener('load', begin) }
  }, [])
  /** The silent showing ends. What comes next is the film itself. */
  const over = () => { const was = silent.current === 'yes', film = video.current!; silent.current = 'over'; film.loop = false; film.muted = quiet; return was }
  const hush = () => { over(); video.current!.pause(); setState('still') }
  const turn = () => {
    const film = video.current!
    give()
    if (over()) { film.currentTime = 0; setAt(0); if (!film.paused) { setState('playing'); wake(); return } }
    if (!film.paused) return film.pause()
    if (state === 'still' || state === 'failed') { setState('waiting'); if (state === 'failed' || film.error) film.load() }
    film.play().catch(() => setState('failed'))
  }
  // Opened by a press on play: it begins at once, with its sound.
  useEffect(() => { if (start && video.current?.paused) turn()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  const seek = (to: number) => { video.current!.currentTime = to; setAt(to) }
  const early = state === 'still' || state === 'preview', running = state === 'playing' || state === 'waiting', keys = !early && (state !== 'playing' || awake), Icon = running ? Pause : state === 'ended' ? RotateCcw : Play
  return (
    <div ref={frame} role="group" aria-label="Product film" data-busy={running} data-keys={keys} onPointerMove={event => event.pointerType === 'mouse' && wake()} onKeyDown={event => { wake(); if (event.key === 'k' || (event.key === ' ' && event.target === event.currentTarget)) { event.preventDefault(); turn() } }} className="film-box group">
      <video ref={video} preload="metadata" playsInline onClick={() => { const seen = keys || early; wake(); if (seen) turn() }} onPlaying={() => { if (silent.current === 'yes') return setState('preview'); setState('playing'); wake() }} onWaiting={() => silent.current !== 'yes' && setState('waiting')} onPause={() => silent.current !== 'yes' && setState(now => (now === 'ended' || now === 'failed' || now === 'still' ? now : 'paused'))} onEnded={() => setState('ended')} onError={() => state !== 'still' && setState('failed')} onTimeUpdate={event => setAt(event.currentTarget.currentTime)} onLoadedMetadata={event => setLength(event.currentTarget.duration)} className="aspect-video w-full cursor-pointer object-cover">
        {words && <track kind="captions" src={words} srcLang="en" label="English" default />}
      </video>
      <div aria-hidden inert className={`absolute inset-0 transition-opacity duration-500 ${state === 'still' ? '' : state === 'waiting' && !at ? 'pointer-events-none' : 'pointer-events-none opacity-0'}`}>{children}</div>
      {early && (
        <div className="film-start">
          <button type="button" onClick={turn} aria-label="Play the film with sound" title="Play" className="film-sound press"><Play size={26} solid /></button>
          {state === 'preview' && <button type="button" onClick={hush} aria-label="Stop the silent film" className="film-hush press"><Pause size={18} solid /></button>}
        </div>
      )}
      {!running && !early && (
        <button type="button" onClick={turn} aria-label={state === 'ended' ? 'Play the film again' : 'Play the film'} className={`appear absolute grid place-items-center rounded-full left-1/2 top-1/2 size-20 -translate-x-1/2 -translate-y-1/2 bg-[#ff6a2b] text-[#260e03] shadow-[inset_0_1px_0_rgb(255_255_255/0.4),0_20px_50px_-14px_rgb(0_0_0/0.7)] transition-transform duration-300 ease-spring hover:scale-108 active:scale-95`}><Icon size={30} solid={state !== 'ended'} className={state === 'ended' ? '' : 'translate-x-0.5'} /></button>
      )}
      {said && line && !early && <p className="film-line"><span>{line}</span></p>}
      {state === 'failed' && <p role="alert" className="absolute inset-x-0 bottom-20 text-center text-white">The film did not load. Check your connection, then press play.</p>}
      {!early && (
        <div className={`absolute inset-x-3 bottom-3 flex items-center gap-1.5 rounded-[18px] bg-[#17120f]/85 p-1.5 pr-2 backdrop-blur-md transition-[opacity,transform] duration-300 ease-settle has-focus-visible:translate-y-0 has-focus-visible:opacity-100 ${keys ? '' : 'pointer-events-none translate-y-3 opacity-0'}`}>
          <button type="button" onClick={turn} aria-label={running ? 'Pause' : 'Play'} className={KEY}><Icon size={18} solid={state !== 'ended'} /></button>
          <span className="tnum shrink-0 px-1 text-[0.85rem] text-white/80 @max-[480px]:hidden">{state === 'waiting' ? 'Loading' : `${clock(at)} / ${clock(length)}`}</span>
          <Slider.Root value={[at]} max={length || 1} step={0.1} onValueChange={([to]) => seek(to)} className="relative mx-1 flex h-10 min-w-0 flex-1 touch-none items-center"><Slider.Track className="relative h-1 flex-1 rounded-full bg-white/25"><Slider.Range className="absolute h-full rounded-full bg-[#ff6a2b]" /></Slider.Track><Slider.Thumb aria-label="Place in the film" className="block size-4 rounded-full bg-white shadow" /></Slider.Root>
          {words && <button type="button" aria-pressed={said} aria-label="Captions" onClick={() => setSaid(!said)} className={KEY}>{said ? <Captions size={19} /> : <CaptionsOff size={19} />}</button>}
          <button type="button" aria-pressed={quiet} aria-label="Mute" onClick={() => { video.current!.muted = !quiet; setQuiet(!quiet) }} className={KEY}>{quiet ? <VolumeX size={19} /> : <Volume2 size={19} />}</button>
          <button type="button" aria-label="Full screen" onClick={() => (document.fullscreenElement ? document.exitFullscreen() : (video.current as HTMLVideoElement).requestFullscreen?.())} className={KEY}><Maximize size={18} /></button>
        </div>
      )}
    </div>
  )
}
