'use client'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { ListChecks, MessagesSquare, Users } from '@/components/icons'
import { Overlay, type Phase } from '@/components/product/Overlay'
import { Wave } from '@/components/product/Wave'
import { Puff } from '@/components/Puff'
import { Tick } from '@/components/ui/Tick'
import { isStill, whileScrolling } from '@/lib/motion'
import { marks } from '@/lib/sound'

const PARTS = [
  { id: 'before', word: 'Before', text: 'Practise the question you fear.', Icon: MessagesSquare },
  { id: 'during', word: 'During', text: 'The answer is already there.', Icon: Users },
  { id: 'after', word: 'After', text: 'Your tasks, and who said so.', Icon: ListChecks },
] as const
const ASK = 'Can you have it ready two weeks earlier?', SAY = 'Not all of it, but **the booking page can be ready on the 14th**.'
const SAID = [['Tom', 'Mia, can you send the new plan by Friday?', 'Send the new plan', 'Mia, Friday'], ['You', 'I’ll call the printer tomorrow.', 'Call the printer', 'You, tomorrow']]
const clamp = (v: number) => Math.min(1, Math.max(0, v)), soft = (v: number) => { const t = clamp(v); return t * t * (3 - 2 * t) }

/** Before, during and after a meeting. Each part floods the whole screen from the place where the last one ended. */
export function When() {
  const box = useRef<HTMLElement>(null), layers = useRef<(HTMLDivElement | null)[]>([]), [live, setLive] = useState(false), [part, setPart] = useState(0), [turn, setTurn] = useState(1)
  useEffect(() => setLive(!isStill()), [])
  // The big layers are painted before they are needed, and let go of again afterwards.
  useEffect(() => {
    const element = box.current!, near = new IntersectionObserver(([entry]) => element.toggleAttribute('data-near', entry.isIntersecting), { rootMargin: '900px 0px' })
    near.observe(element)
    return () => near.disconnect()
  }, [])
  useEffect(() => {
    if (!live) return
    const hear = marks([[0.8, 'flood'], [1.8, 'flood']])
    return whileScrolling(box.current!, at => {
      const p = clamp(-at.top / Math.max(1, at.height - innerHeight)) * PARTS.length
      hear(p)
      const grown = (i: number) => i ? soft((p - i + 0.24) / 0.36) : 1
      layers.current.forEach((layer, i) => {
        if (!layer) return
        // Once the next one covers it, a layer would only shine through as a thin line at the round corners.
        layer.style.opacity = i < PARTS.length - 1 && grown(i + 1) === 1 ? '0' : '1'
        // The first one is there when the section arrives. Every one is finished well before the next one starts.
        layer.style.setProperty('--in', grown(i).toFixed(4))
        layer.style.setProperty('--on', (i ? soft((p - i + 0.14) / 0.34) : soft((innerHeight * 0.8 - at.top) / (innerHeight * 0.7))).toFixed(4))
        layer.style.setProperty('--off', (i < PARTS.length - 1 ? soft((p - i - 0.72) / 0.4) : 0).toFixed(4))
      })
      setPart(Math.min(PARTS.length - 1, Math.floor(p + 0.12)))
      setTurn(clamp(p - 1 < 0 ? 0 : (p - 1) / 0.62))
    })
  }, [live])
  const go = (i: number) => { const at = box.current!.getBoundingClientRect(); scrollTo({ top: scrollY + at.top + (at.height - innerHeight) * ((i + 0.5) / PARTS.length), behavior: 'smooth' }) }
  const heard = live ? Math.round(clamp(turn / 0.4) * ASK.split(' ').length) : Infinity, phase: Phase = !live || turn > 0.95 ? 'done' : turn < 0.42 ? 'hearing' : turn < 0.55 ? 'thinking' : 'answering'
  const shown = Math.round(clamp((turn - 0.55) / 0.38) * SAY.split(' ').length)
  const things = [
    <div key="a" aria-hidden className="when-ask"><Puff size={150} mood="listening" className="when-puff" /><p className="when-bubble">What went wrong last time?</p><div className="when-you"><Wave on={live && part === 0} className="h-14" /></div></div>,
    <Overlay key="b" plain phase={phase} ask={ASK} heard={heard} answer={SAY} shown={shown} from="Looked up in Project plan.docx" className="when-window w-full" />,
    <ul key="c" className="when-said">{SAID.map(([who, said, task, more], i) => <li key={task} style={{ '--i': i } as CSSProperties}><q><b>{who}</b>{said}</q><p>{(!live || part === 2) && <Tick size={34} />}<span><b>{task}</b><small>{more}</small></span></p></li>)}</ul>,
  ]
  return (
    <section ref={box} id="when" data-live={live || undefined} aria-label="Before, during and after a meeting" className="when">
      <div className="when-view">
        {PARTS.map(({ id, word, text }, i) => (
          <div key={id} ref={layer => { layers.current[i] = layer }} data-part={id} data-now={part === i} className="when-part">
            <div className="when-words"><h2>{word}</h2><p>{text}</p></div>
            <div className="when-thing">{things[i]}</div>
          </div>
        ))}
        {live && <div role="group" aria-label="Part" className="when-steps" data-part={PARTS[part].id}>{PARTS.map(({ id, word, Icon }, i) => <button key={id} type="button" aria-label={word} title={word} aria-pressed={part === i} onClick={() => go(i)} className="press"><Icon size={20} solid={part === i} /></button>)}</div>}
      </div>
    </section>
  )
}
