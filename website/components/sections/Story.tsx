'use client'
import { useEffect, useRef, useState } from 'react'
import { Typed } from '@/components/Typed'
import { Tick } from '@/components/ui/Tick'
import { isStill, whileScrolling } from '@/lib/motion'
import { sound } from '@/lib/sound'

const step = (p: number, from: number, to: number) => { const t = Math.min(1, Math.max(0, (p - from) / (to - from))); return t * t * (3 - 2 * t) }

/**
 * What happens without preparation, told by the scroll: a warning, a hail of questions, and the one sentence that
 * mattered falling to dust. Then the same grains land as the memo. Without motion it is three plain lines and the memo.
 */
export function Story() {
  const box = useRef<HTMLElement>(null), view = useRef<HTMLDivElement>(null), sheet = useRef<HTMLCanvasElement>(null), [warned, setWarned] = useState(false), [landed, setLanded] = useState(false), [live, setLive] = useState(false)
  useEffect(() => { if (!isStill()) setLive(true); else { setWarned(true); setLanded(true) } }, [])
  useEffect(() => {
    if (!live) return
    const root = box.current!, stage = view.current!
    let stop = () => {}, left = false, warn = false, land = false
    const goal = () => { const at = root.getBoundingClientRect(); return -at.top / Math.max(1, at.height - innerHeight) }
    const tell = (p: number) => {
      const set = (name: string, value: number) => stage.style.setProperty(name, value.toFixed(4))
      set('--fly', step(p, 0, 0.085)); set('--box', step(p, 0.075, 0.1) * (1 - step(p, 0.18, 0.205))); set('--storm', step(p, 0.18, 0.26) * (1 - step(p, 0.45, 0.52)))
      set('--point', step(p, 0.49, 0.525) * (1 - step(p, 0.566, 0.582))); set('--gone', step(p, 0.645, 0.675) * (1 - step(p, 0.73, 0.76))); set('--sheet', step(p, 0.77, 0.87)); set('--memo', step(p, 0.885, 0.92)); set('--kept', step(p, 0.85, 0.9))
      if (warn !== p > 0.085) { warn = p > 0.085; setWarned(warn) }
      if (land !== p > 0.905) { land = p > 0.905; setLanded(land); if (land) sound('land') }
    }
    tell(goal())
    // Until the picture is ready, the words follow the scroll by themselves.
    const alone = whileScrolling(root, () => tell(goal()))
    const near = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return
      near.disconnect()
      import('../story-scene').then(({ story }) => story(sheet.current!, stage, goal, tell)).then(end => { alone(); if (left) end(); else stop = end }).catch(() => { if (!left) { setLive(false); setWarned(true); setLanded(true) } })
    }, { rootMargin: '1400px 0px' })
    near.observe(root)
    return () => { left = true; alone(); near.disconnect(); stop() }
  }, [live])
  const line = (who: string, what: string, when: string, tick: boolean) => (
    <li><span className="memo-mark">{tick && landed && <Tick size={26} />}</span><p><small data-ink="memo">{who}</small><b data-ink="memo">{what}</b></p>{when && <em data-ink="memo">{when}</em>}</li>
  )
  return (
    <section ref={box} data-theme="dark" data-live={live || undefined} aria-labelledby="story" className="story">
      <div ref={view} className="story-view">
        <div aria-hidden className="story-ring" />
        <canvas ref={sheet} aria-hidden />
        <h2 id="story" className="story-first">{['Walked', 'in', 'without', 'prep?'].map((word, i) => <span key={i} style={{ '--i': i - 1.5 } as React.CSSProperties}>{word}{i < 3 && '\u00a0'}</span>)}</h2>
        <div className="story-box"><Typed text="You’re gonna have a bad time." pace={26} on={warned} className="" /></div>
        <div className="story-point"><small>What everyone agreed</small><p data-ink="point">The total stays the same.</p></div>
        <p className="story-gone">You forget the main point.</p>
        <div className="story-end">
          <div className="memo" data-landed={landed}>
            <header><b data-ink="memo">Monday call</b><small data-ink="memo">Your memo</small></header>
            <ul>{line('Decided', 'The total stays the same', '', true)}{line('You', 'Call the printer', 'Tomorrow', true)}{line('Mia', 'Send the new split', 'Friday', true)}</ul>
          </div>
          <p className="story-kept">Dash doesn&rsquo;t.</p>
        </div>
      </div>
    </section>
  )
}
