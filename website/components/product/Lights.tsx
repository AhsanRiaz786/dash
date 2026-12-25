'use client'
import dynamic from 'next/dynamic'
import { useCallback, useEffect, useState } from 'react'
import { useStill } from '@/lib/motion'

/* What moves while Dash hears and works. These parts load when they are needed and rest off screen.
   For people who want less movement they stand still, and without them the words still say what happens. */

/** Every surface knows whether it is light or dark. */
function useGround() {
  const [ground, setGround] = useState<'light' | 'dark'>()
  const at = useCallback((element: HTMLElement | null) => {
    if (!element) return
    const look = () => setGround(getComputedStyle(element).colorScheme.includes('dark') ? 'dark' : 'light')
    look()
    const themed = new MutationObserver(look)
    themed.observe(document.documentElement, { attributeFilter: ['data-theme'] })
    return () => themed.disconnect()
  }, [])
  return [at, ground] as const
}

/** True once something has lasted this long. */
export function useLong(on: boolean, ms: number) {
  const [past, setPast] = useState(false)
  useEffect(() => {
    if (!on) return
    const timer = setTimeout(() => setPast(true), ms)
    return () => { clearTimeout(timer); setPast(false) }
  }, [on, ms])
  return on && past
}

/** The rise and fall of someone speaking, for a prepared example. */
export const voice = () => 0.45 + 0.35 * Math.sin(performance.now() / 150) * Math.sin(performance.now() / 390)

const Circle = ({ size = 64 }: { size?: number }) => <span className="block rounded-full border border-current opacity-25" style={{ width: size * 0.6, height: size * 0.6, margin: size * 0.2 }} />
const Rings = dynamic(() => import('voice-ring').then(m => m.VoiceRing, () => Circle as never), { ssr: false })
const Glow = dynamic(() => import('voice-glow').then(m => m.VoiceBeam, () => (() => null) as never), { ssr: false })
const Edge = dynamic(() => import('border-beam').then(m => m.BorderBeam, () => (() => null) as never), { ssr: false })
const Orb = dynamic(() => import('thinking-orbs').then(m => m.ThinkingOrb, () => Circle as never), { ssr: false })

/** The ring of light in the middle of a voice screen. At rest it stands still until a pointer comes near. */
export function Ring({ state, size, level = voice, near = false, className = '' }: { state: 'idle' | 'listening' | 'speaking' | 'processing'; size: number; level?: number | (() => number); near?: boolean; className?: string }) {
  const [at, ground] = useGround(), still = useStill(), rested = useLong(state === 'idle' && !near, 1600)
  return <div ref={at} aria-hidden className={className} style={{ width: size, height: size }}>{ground && <Rings state={state} size={size} level={level} theme={ground} hoverBend paused={still || rested} className="appear pointer-events-none block" />}</div>
}

/** The light a voice lifts at the lower edge of a card, a field or a small pill. */
export function VoiceLight({ on, level = voice, pill, corner = 20 }: { on: boolean; level?: number | (() => number); pill?: boolean; corner?: number }) {
  const [at, ground] = useGround(), still = useStill(), [met, setMet] = useState(on)
  if (on && !met) setMet(true)
  return <div ref={at} aria-hidden className="under">{met && ground && <Glow active={on} type={pill ? 'pill' : 'default'} level={still ? 0.5 : level} theme={ground} borderRadius={corner} className="h-full!"><div className="h-full" style={{ borderRadius: corner }} /></Glow>}</div>
}

/** The light that runs round a card while it works, or along a field that waits for an answer. */
export function WorkLight({ on, along, corner = 20 }: { on: boolean; along?: boolean; corner?: number }) {
  const [at, ground] = useGround(), [met, setMet] = useState(on)
  if (on && !met) setMet(true)
  return <div ref={at} aria-hidden className="under">{met && ground && <Edge active={on} size={along ? 'line' : 'md'} theme={ground} borderRadius={corner} className="h-full!"><div className="h-full" style={{ borderRadius: corner }} /></Edge>}</div>
}

export const WORKS = ['searching', 'solving', 'connecting', 'composing', 'weaving', 'working', 'breathing', 'listening'] as const
export type Work = (typeof WORKS)[number]

/** A ball of dots that shows what kind of work goes on. */
export function Ball({ work, size = 20 }: { work: Work; size?: 20 | 64 }) {
  const [at, ground] = useGround()
  return <span ref={at} aria-hidden className="inline-block shrink-0" style={{ width: size, height: size }}>{ground && <Orb state={work} size={size} theme={ground} className="appear block" />}</span>
}

/** What Dash does right now, in words. When it takes more than two seconds, a ball of dots joins them. */
export function Doing({ busy, work = 'breathing', children, className = '' }: { busy: boolean; work?: Work; children: string; className?: string }) {
  const long = useLong(busy, 2000)
  return <span className={`flex min-w-0 items-center gap-2.5 ${className}`}>{long && <Ball work={work} />}<span className={`truncate ${busy ? 'shimmer' : ''}`} data-text={children}>{children}</span></span>
}
