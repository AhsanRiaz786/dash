'use client'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { isStill } from '@/lib/motion'
import { HEART, INNER, MIDDLE, OUTER, PLAIN, SIDES, SMALL, SMALL_HEART } from './puff-shapes'

export type Mood = 'idle' | 'listening' | 'hearing' | 'thinking' | 'answering' | 'success' | 'worried' | 'asleep' | 'gloomy' | 'crying'

const REST = { turn: 0, lift: 0, squash: 0, swell: 1, long: 1, side: 1, wag: 0, droop: 0, look: [0, 0], shut: 0, open: 1, big: 1, brow: 0, wide: 11, high: 18, drop: 13, gap: 0, blush: 0 }
const EARS = { turn: 9, lift: 2, swell: 1.03, long: 1.14, look: [3, 0], wide: 7, drop: 8, big: 1.08 }
const POSES: Record<Mood, Partial<typeof REST>> = {
  idle: {}, listening: EARS, hearing: EARS,
  thinking: { turn: -5, long: 0.9, wag: -8, look: [5, -9], wide: 7, drop: 4 },
  answering: { turn: 4, long: 1.05, look: [3, 1], gap: 1, drop: 20 },
  success: { turn: 6, lift: -10, swell: 1.04, long: 1.1, wag: 8, shut: -17, wide: 15, high: 14, gap: 1, drop: 24, blush: 1 },
  worried: { turn: -6, long: 0.86, side: 0.45, droop: -14, look: [0, 2], brow: 1, wide: 8, high: 25, drop: -7 },
  asleep: { lift: 8, squash: 0.06, long: 0.74, side: 0.4, droop: -16, shut: 13, wide: 6, high: 19, drop: 6 },
  gloomy: { turn: -9, lift: 7, squash: 0.03, long: 0.78, side: 0.35, droop: -24, look: [-3, 7], open: 0.74, brow: 1, wide: 9, high: 25, drop: -9 },
  crying: { turn: -3, lift: 9, squash: 0.05, long: 0.7, side: 0.3, droop: -28, look: [0, 3], shut: 14, brow: 1, wide: 12, high: 29, drop: -15, blush: 0.8 },
}
const HOT = '#ff6a2b', INK = '#2b130a'
const move = (transform: string, origin: string): CSSProperties => ({ transform, transformOrigin: origin })

/** One closed line that opens into a mouth. */
function mouth({ wide, high, drop, gap }: typeof REST) {
  const top = drop + (4 - drop) * gap, low = top / 2 + (drop - top / 2) * gap, out = wide * (0.5 + 0.4 * gap)
  return `M${-wide} ${high}Q0 ${high + top} ${wide} ${high}Q${out} ${high + low} 0 ${high + low}Q${-out} ${high + low} ${-wide} ${high}`
}

/** Dash's puff. It shows what Dash is doing, blinks now and then, and looks at the pointer. A tiny one has no trail and a bigger face. */
export function Puff({ mood = 'idle', size = 96, className = '', style }: { mood?: Mood; size?: number; className?: string; style?: CSSProperties }) {
  const svg = useRef<SVGSVGElement>(null), [blinks, setBlinks] = useState(0), pose = { ...REST, ...POSES[mood] }
  const tiny = size <= 32, plain = size <= 44, k = tiny ? 1.4 : plain ? 1.16 : 1, middle = tiny ? '128px 128px' : '150px 130px', shut = pose.shut !== 0

  useEffect(() => {
    const element = svg.current
    if (!element || isStill()) return
    let timer = 0, frame = 0
    const blink = () => { setBlinks(n => n + 1); timer = window.setTimeout(blink, 5200 + Math.random() * 6000) }
    const look = (event: PointerEvent) => {
      frame ||= requestAnimationFrame(() => {
        frame = 0
        const box = element.getBoundingClientRect(), near = (far: number, reach: number) => Math.max(-1, Math.min(1, far / reach))
        element.style.setProperty('--gx', String(near(event.clientX - box.left - box.width * 0.6, 420) * 7))
        element.style.setProperty('--gy', String(near(event.clientY - box.top - box.height / 2, 320) * 6))
      })
    }
    const mouse = matchMedia('(hover: hover)').matches
    const seen = new IntersectionObserver(([entry]) => {
      clearTimeout(timer)
      removeEventListener('pointermove', look)
      if (!entry.isIntersecting) return
      timer = window.setTimeout(blink, 1600)
      if (mouse) addEventListener('pointermove', look, { passive: true })
    })
    seen.observe(element)
    return () => { seen.disconnect(); clearTimeout(timer); cancelAnimationFrame(frame); removeEventListener('pointermove', look) }
  }, [])

  return (
    <svg ref={svg} width={size} height={size} viewBox="0 0 256 256" aria-hidden data-mood={mood} className={`puff ${className}`} style={style}>
      <g style={move(`translateY(${pose.lift}px) rotate(${pose.turn}deg) scale(${1 + pose.squash}, ${1 - pose.squash})`, '150px 200px')}>
        {!tiny && <path d={SIDES} fill={HOT} style={move(`rotate(${pose.wag}deg) scaleX(${pose.long * pose.side})`, '120px 130px')} />}
        {!tiny && <path d={MIDDLE} fill={HOT} style={move(`rotate(${pose.wag + pose.droop}deg) scaleX(${pose.long})`, '120px 130px')} />}
        <g className="puff-down"><path d={tiny ? SMALL : OUTER} fill={HOT} style={move(`scale(${pose.swell})`, middle)} /></g>
        {!plain && <path d={INNER} fill="#ffb893" style={move(`scale(${(1 + pose.swell) / 2})`, '150px 130px')} />}
        <path d={tiny ? SMALL_HEART : plain ? PLAIN : HEART} fill="#fff5ec" />
        <g style={move(`translate(calc(${(tiny ? 137 : 163) + pose.look[0]}px + var(--gx, 0) * 1px), calc(${(tiny ? 122 : 131) + pose.look[1]}px + var(--gy, 0) * 1px)) scale(${k})`, '0 0')}>
          {[-1, 1].map(side => (
            <g key={side} style={move(`translateX(${side * 26}px)`, '0 0')}>
              <ellipse cx={18 * side} cy="20" rx="10.5" ry="6.5" className="puff-cheek" style={{ opacity: pose.blush }} />
              <g key={blinks} className={blinks && !shut ? 'puff-eye puff-blink' : 'puff-eye'} style={{ opacity: shut ? 0 : 1 }}><ellipse rx={11.6 * pose.big} ry={15.4 * pose.big * pose.open} fill={INK} /><circle cx="3.8" cy={-5.6 * pose.open} r="3.5" fill="#fff" /></g>
              <path d={`M-11 ${pose.shut < 0 ? 6 : 1}q11 ${pose.shut || 13} 22 0`} fill="none" stroke={INK} strokeWidth={plain ? 7.2 : 5.8} strokeLinecap="round" style={{ opacity: shut ? 1 : 0 }} />
              {mood === 'crying' && !tiny && [0, 1].map(n => <path key={n} className="puff-tear" style={{ '--side': side, animationDelay: `${n * -0.52}s` } as CSSProperties} d="M0 -9c4 6 7 9 7 13a7 7 0 0 1-14 0c0-4 3-7 7-13z" fill="#5fb4ec" />)}
              <rect x={side - 9} y="-2.5" width="18" height="5" rx="2.5" fill={INK} style={{ ...move(`translateY(${pose.brow ? -26 : -18}px) rotate(${side * 20}deg)`, `${side}px 0`), opacity: pose.brow }} />
            </g>
          ))}
          <g className="puff-mouth"><path d={mouth(pose)} fill={pose.gap ? INK : 'transparent'} stroke={INK} strokeWidth={plain ? 6.4 : 5} strokeLinecap="round" strokeLinejoin="round" /></g>
        </g>
      </g>
      {!tiny && <g className="puff-hearts">{[[58, 70, 0.9], [206, 44, 1.15], [238, 104, 0.75]].map(([x, y, k], i) => <path key={x} style={{ '--i': i } as CSSProperties} d={`M${x} ${y + 12 * k}c${-16 * k} ${-9 * k} ${-14 * k} ${-24 * k} ${-6 * k} ${-24 * k}q${5 * k} 0 ${6 * k} ${6 * k}q${k} ${-6 * k} ${6 * k} ${-6 * k}c${8 * k} 0 ${10 * k} ${15 * k} ${-6 * k} ${24 * k}z`} />)}</g>}
      {!tiny && <g className="puff-thoughts" fill={HOT}>{[[206, 30, 6], [226, 20, 8], [246, 9, 9]].map(([x, y, r]) => <circle key={x} cx={x} cy={y} r={r} />)}</g>}
    </svg>
  )
}
