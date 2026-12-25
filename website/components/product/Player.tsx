'use client'
import { Captions, CaptionsOff, Maximize, Pause, Play, RotateCcw, Volume2, VolumeX } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Slider } from 'radix-ui'

const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`
const KEY = 'grid size-10 shrink-0 place-items-center rounded-[12px] text-white transition hover:bg-white/15 active:scale-90'

/** Loads nothing but the poster until someone presses play. */
export function Player({ src, poster, words }: { src: string; poster?: string; words?: string }) {
  const video = useRef<HTMLVideoElement>(null), frame = useRef<HTMLDivElement>(null)
  const [state, setState] = useState<'still' | 'waiting' | 'playing' | 'paused' | 'ended' | 'failed'>('still'), [at, setAt] = useState(0), [length, setLength] = useState(0), [quiet, setQuiet] = useState(false), [said, setSaid] = useState(true)
  useEffect(() => { const track = video.current?.textTracks[0]; if (track) track.mode = said ? 'showing' : 'hidden' }, [said, state])
  useEffect(() => {
    if (!video.current) return
    const seen = new IntersectionObserver(([entry]) => { if (!entry.isIntersecting) video.current?.pause() })
    seen.observe(video.current)
    return () => seen.disconnect()
  }, [])
  const turn = () => {
    const film = video.current!
    if (!film.paused) return film.pause()
    if (state === 'still' || state === 'failed') { setState('waiting'); if (state === 'failed') film.load() }
    film.play().catch(() => setState('failed'))
  }
  const seek = (to: number) => { video.current!.currentTime = to; setAt(to) }
  const running = state === 'playing' || state === 'waiting', Icon = running ? Pause : state === 'ended' ? RotateCcw : Play
  return (
    <div ref={frame} role="group" aria-label="Product film" onKeyDown={event => { if (event.key === 'k' || (event.key === ' ' && event.target === event.currentTarget)) { event.preventDefault(); turn() } }} className="group relative overflow-hidden rounded-[30px] border border-line bg-[#17120f] shadow-[0_40px_90px_-50px_rgb(26_22_19/0.6)]">
      <video ref={video} src={src} poster={poster} preload="none" playsInline onClick={turn} onPlaying={() => setState('playing')} onWaiting={() => setState('waiting')} onPause={() => setState(now => (now === 'ended' ? now : 'paused'))} onEnded={() => setState('ended')} onError={() => state !== 'still' && setState('failed')} onTimeUpdate={event => setAt(event.currentTarget.currentTime)} onLoadedMetadata={event => setLength(event.currentTarget.duration)} className="aspect-video w-full cursor-pointer object-cover">
        {words && <track kind="captions" src={words} srcLang="en" label="English" default />}
      </video>
      {!running && (
        <button type="button" onClick={turn} aria-label={state === 'ended' ? 'Play the film again' : 'Play the film'} className="appear absolute left-1/2 top-1/2 grid size-20 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full bg-[#ff6a2b] text-[#260e03] shadow-[inset_0_1px_0_rgb(255_255_255/0.4),0_20px_50px_-14px_rgb(0_0_0/0.7)] transition-transform duration-300 ease-spring hover:scale-108 active:scale-95"><Icon size={30} fill={state === 'ended' ? 'none' : 'currentColor'} className={state === 'ended' ? '' : 'translate-x-0.5'} /></button>
      )}
      {state === 'failed' && <p role="alert" className="absolute inset-x-0 bottom-20 text-center text-white">The film did not load. Check your connection, then press play.</p>}
      {state !== 'still' && (
        <div className={`absolute inset-x-3 bottom-3 flex items-center gap-1.5 rounded-[18px] bg-[#17120f]/85 p-1.5 pr-2 backdrop-blur-md transition-opacity duration-200 focus-within:opacity-100 group-hover:opacity-100 ${state === 'playing' ? 'opacity-0 max-md:opacity-100' : ''}`}>
          <button type="button" onClick={turn} aria-label={running ? 'Pause' : 'Play'} className={KEY}><Icon size={18} fill={state === 'ended' ? 'none' : 'currentColor'} /></button>
          <span className="tnum shrink-0 px-1 text-[0.85rem] text-white/80">{clock(at)} / {clock(length)}</span>
          <Slider.Root value={[at]} max={length || 1} step={0.1} onValueChange={([to]) => seek(to)} className="relative flex h-10 min-w-0 flex-1 touch-none items-center"><Slider.Track className="relative h-1 flex-1 rounded-full bg-white/25"><Slider.Range className="absolute h-full rounded-full bg-[#ff6a2b]" /></Slider.Track><Slider.Thumb aria-label="Place in the film" className="block size-4 rounded-full bg-white shadow" /></Slider.Root>
          {words && <button type="button" aria-pressed={said} aria-label="Captions" onClick={() => setSaid(!said)} className={KEY}>{said ? <Captions size={19} /> : <CaptionsOff size={19} />}</button>}
          <button type="button" aria-pressed={quiet} aria-label="Mute" onClick={() => { video.current!.muted = !quiet; setQuiet(!quiet) }} className={KEY}>{quiet ? <VolumeX size={19} /> : <Volume2 size={19} />}</button>
          <button type="button" aria-label="Full screen" onClick={() => (document.fullscreenElement ? document.exitFullscreen() : (video.current as HTMLVideoElement).requestFullscreen?.())} className={KEY}><Maximize size={18} /></button>
        </div>
      )}
    </div>
  )
}
