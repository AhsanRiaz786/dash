'use client'
import { useEffect, useRef, useState } from 'react'
import { Clicks } from '@/components/Clicks'
import { Tick } from '@/components/ui/Tick'
import { isStill, whileScrolling } from '@/lib/motion'
import { calm } from '@/lib/calm'
import { dread, marks, mood, sound, type Sound } from '@/lib/sound'

// What is heard on the way: the words fly past, the warning speaks, questions pop up, the sentence breaks and comes back.
const HEARD: [number, Sound][] = [[0.015, 'rush'], [0.12, 'slam'], [0.148, 'ignite'], ...Array.from({ length: 13 }, (_, i): [number, Sound] => [0.2 + i * 0.021, 'pop']), [0.5, 'arrive'], [0.584, 'dust'], [0.775, 'gather'], [0.905, 'land']]
// The warning comes in three steps, and each one is heard and felt.
const STEPS = [['No notes.', ''], ['No plan.', ''], ['You’re gonna have a bad time.', 'bad']], PULSE = [980, 760, 540]
/** The warning gets more of the scroll than its share, so that there is time to read it. The rest keeps its pace. */
const slow = (q: number) => { const at = q * 431; return at < 29 ? at / 341 : at < 154 ? 0.085 + (at - 29) / 1250 : 0.185 + (at - 154) / 340 }
const step = (p: number, from: number, to: number) => { const t = Math.min(1, Math.max(0, (p - from) / (to - from))); return t * t * (3 - 2 * t) }

/**
 * What happens without preparation, told by the scroll: a warning, a hail of questions, and the one sentence that
 * mattered falling to dust. Then the same grains land as the memo. Without motion it is three plain lines and the memo.
 */
export function Story() {
  const box = useRef<HTMLElement>(null), view = useRef<HTMLDivElement>(null), sheet = useRef<HTMLCanvasElement>(null), [said, setSaid] = useState(-1), [landed, setLanded] = useState(false), [live, setLive] = useState(false)
  useEffect(() => { if (!isStill()) setLive(true); else { setSaid(2); setLanded(true) } }, [])
  useEffect(() => {
    if (!live) return
    const root = box.current!, stage = view.current!
    let stop = () => {}, left = false, says = -1, land = false
    const hear = marks(HEARD)
    const goal = () => { const at = root.getBoundingClientRect(); return slow(Math.min(1, Math.max(0, -at.top / Math.max(1, at.height - innerHeight)))) }
    const tell = (p: number) => {
      const set = (name: string, value: number) => stage.style.setProperty(name, value.toFixed(4))
      set('--fly', step(p, 0, 0.085)); set('--box', step(p, 0.075, 0.1) * (1 - step(p, 0.18, 0.205))); set('--storm', step(p, 0.18, 0.26) * (1 - step(p, 0.45, 0.52)))
      set('--point', step(p, 0.49, 0.525) * (1 - step(p, 0.566, 0.582))); set('--gone', step(p, 0.645, 0.675) * (1 - step(p, 0.73, 0.76))); set('--sheet', step(p, 0.77, 0.87)); set('--memo', step(p, 0.885, 0.92)); set('--kept', step(p, 0.85, 0.9))
      const now = p < 0.085 || p > 0.205 ? -1 : p < 0.116 ? 0 : p < 0.148 ? 1 : 2
      if (says !== now) { says = now; setSaid(now) }
      dread(step(p, 0.04, 0.085) * (1 - step(p, 0.19, 0.21)) * (now < 1 ? 0.45 : now < 2 ? 0.7 : 1))
      if (land !== p > 0.905) { land = p > 0.905; setLanded(land) }
      hear(p); mood(step(p, 0.18, 0.26) * (1 - step(p, 0.77, 0.9)))
    }
    tell(goal())
    // Until the picture is ready, the words follow the scroll by themselves.
    const alone = whileScrolling(root, () => tell(goal()))
    let begun = false
    const begin = () => {
      if (begun || left) return
      begun = true; near.disconnect(); clearTimeout(early)
      import('../story-scene').then(({ story }) => story(sheet.current!, stage, goal, tell)).then(end => { alone(); if (left) end(); else stop = end }).catch(() => { if (!left) { setLive(false); setSaid(2); setLanded(true) } })
    }
    const near = new IntersectionObserver(([entry]) => { if (entry.isIntersecting) begin() }, { rootMargin: '1400px 0px' })
    // On a large screen it is made ready while the opening is still being read.
    const early = innerWidth > 900 ? window.setTimeout(() => calm(400, 9000).then(begin), 1600) : 0
    near.observe(root)
    return () => { left = true; alone(); near.disconnect(); clearTimeout(early); stop() }
  }, [live])
  // A heart that beats faster with every step.
  useEffect(() => {
    if (!live || said < 0) return
    const beat = () => { sound('heart'); view.current?.querySelector('.story-dark')?.animate([{ opacity: 0.55 }, { opacity: 1, offset: 0.18 }, { opacity: 0.55 }], { duration: 460, easing: 'ease-out' }) }
    beat()
    const timer = setInterval(beat, PULSE[said])
    return () => clearInterval(timer)
  }, [live, said])
  const line = (who: string, what: string, when: string, tick: boolean) => (
    <li><span className="memo-mark">{tick && landed && <Tick size={26} />}</span><p><small data-ink="memo">{who}</small><b data-ink="memo">{what}</b></p>{when && <em data-ink="memo">{when}</em>}</li>
  )
  return (
    <section ref={box} data-theme="dark" data-live={live || undefined} aria-labelledby="story" className="story">
      <div ref={view} className="story-view">
        <div aria-hidden className="story-ring" />
        <canvas ref={sheet} aria-hidden />
        {live && <div aria-hidden data-step={said} className="story-dark" />}
        <h2 id="story" className="story-first">{['Walked', 'in', 'without', 'prep?'].map((word, i) => <span key={i} style={{ '--i': i - 1.5 } as React.CSSProperties}>{word}{i < 3 && '\u00a0'}</span>)}</h2>
        <div className="story-box" data-step={said}>{live ? said >= 0 && <Clicks key={said} text={STEPS[said][0]} heavy={STEPS[said][1]} step={said} /> : <p>You’re gonna have a bad time.</p>}</div>
        <div className="story-point"><small>The one thing to remember from the call</small><p data-ink="point">The budget stays the same.</p></div>
        <p className="story-gone">You forget the main point.</p>
        <div className="story-end">
          <div className="memo" data-landed={landed}>
            <header><b data-ink="memo">Monday call</b><small data-ink="memo">Your memo</small></header>
            <ul>{line('Decided', 'The budget stays the same', '', true)}{line('You', 'Call the printer', 'Tomorrow', true)}{line('Mia', 'Send the new plan', 'Friday', true)}</ul>
          </div>
          <p className="story-kept">Dash doesn&rsquo;t.</p>
        </div>
      </div>
    </section>
  )
}
