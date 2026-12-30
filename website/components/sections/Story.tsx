'use client'
import { useEffect, useRef, useState } from 'react'
import { Stern } from '@/components/Stern'
import { Clicks } from '@/components/Clicks'
import { Tick } from '@/components/ui/Tick'
import { isStill, whileScrolling } from '@/lib/motion'
import { calm } from '@/lib/calm'
import { covered, need } from '@/lib/ready'
import { melt } from '@/lib/blocks'
import { dread, marks, mood, silence, sound, type Sound } from '@/lib/sound'

// What is heard on the way: the words fly past, questions pop up, the sentence breaks and comes back.
const HEARD: [number, Sound][] = [[0.015, 'rush'], ...Array.from({ length: 13 }, (_, i): [number, Sound] => [0.2 + i * 0.021, 'pop']), [0.5, 'arrive'], [0.584, 'dust'], [0.775, 'gather'], [0.905, 'land']]
/** The moment that plays by itself: talking in colour, everything stands still, the mascot falls into dots, the face, its line, the empty eyes, and the same way back. Then it closes, and is not shown again. */
type Act = 'no' | 'walk' | 'talk' | 'hold' | 'cut' | 'face' | 'dark' | 'hollow' | 'back'
/** How far the story is for a place in the scroll. Once the moment has been played, its share of the scroll goes to the rest. */
const far = (q: number, brief: boolean) => { const at = q * (brief ? 306 : 361), rest = brief ? 29 : 84; return at < 29 ? at / 341 : at < rest ? 0.085 + (at - 29) / 550 : 0.185 + (at - rest) / 340 }
const step = (p: number, from: number, to: number) => { const t = Math.min(1, Math.max(0, (p - from) / (to - from))); return t * t * (3 - 2 * t) }

/**
 * What happens without preparation, told by the scroll: a hail of questions, and the one sentence that
 * mattered falling to dust. Then the same grains land as the memo. Without motion it is three plain lines and the memo.
 */
export function Story() {
  const box = useRef<HTMLElement>(null), view = useRef<HTMLDivElement>(null), sheet = useRef<HTMLCanvasElement>(null), blocks = useRef<HTMLCanvasElement>(null), [act, setAct] = useState<Act>('no'), next = useRef({ say: (_letter: string) => {}, hush: () => {}, heavy: () => {}, end: () => {} }), [landed, setLanded] = useState(false), [live, setLive] = useState(false)
  useEffect(() => { if (!isStill()) setLive(true); else setLanded(true) }, [])
  useEffect(() => {
    if (!live) return
    const root = box.current!, stage = view.current!
    let stop = () => {}, left = false, land = false, playing = false, played = false, brief = false, armed = false, timer = 0, blink = 0, falling = () => {}, held: { picture?: HTMLCanvasElement } = {}, free = () => {}
    const hear = marks(HEARD)
    const goal = () => { const at = root.getBoundingClientRect(); return far(Math.min(1, Math.max(0, -at.top / Math.max(1, at.height - innerHeight))), brief) }
    // The page waits while it plays, for about fifteen seconds. A press goes on at once.
    const hold = () => {
      const page = document.documentElement, on = { passive: false, capture: true } as const
      const wait = (event: Event) => event.preventDefault(), press = () => finish()
      const key = (event: KeyboardEvent) => { if (['Escape', 'Enter'].includes(event.key)) finish(); else if (/^( |Arrow|Page|Home|End)/.test(event.key)) event.preventDefault() }
      // A swipe that is already under way can't be stopped by its events, so the page itself stands still.
      page.dataset.held = innerWidth > page.clientWidth ? 'bar' : ''
      addEventListener('wheel', wait, on); addEventListener('touchmove', wait, on); addEventListener('keydown', key, on); stage.addEventListener('click', press)
      return () => { delete page.dataset.held; removeEventListener('wheel', wait, on); removeEventListener('touchmove', wait, on); removeEventListener('keydown', key, on); stage.removeEventListener('click', press) }
    }
    // Someone who went back up while it played: its share of the page is taken out later, in a moment without scrolling. What is on the screen stays where it is.
    let idle = 0
    const shorten = () => {
      if (!played || playing || brief || goal() < 0.23) return
      const page = document.documentElement, was = root.getBoundingClientRect().bottom
      page.style.overflowAnchor = 'none'; brief = true; root.dataset.brief = ''
      scrollBy({ top: root.getBoundingClientRect().bottom - was, behavior: 'instant' })
      setTimeout(() => { page.style.overflowAnchor = '' }, 100)
    }
    const rests = () => { clearTimeout(idle); if (played && !brief) idle = window.setTimeout(shorten, 240) }
    addEventListener('scroll', rests, { passive: true })
    // After it has been played the page moves on by itself: into the dark, to the mascot and the first question. The rest comes with the scroll.
    let gliding = 0, dusk = false
    const halt = () => { cancelAnimationFrame(gliding); for (const name of ['wheel', 'touchstart', 'keydown', 'pointerdown']) removeEventListener(name, halt) }
    const onward = () => {
      const page = document.documentElement, at = root.getBoundingClientRect(), from = performance.now()
      if (left || brief || at.top > 0 || at.bottom < innerHeight || goal() < 0.05 || goal() > 0.3) return
      page.style.overflowAnchor = 'none'; brief = dusk = true; root.dataset.brief = ''
      const track = root.offsetHeight - innerHeight, top = at.top + scrollY, to = (part: number) => scrollTo({ top: top + track * part, behavior: 'instant' })
      to(29.01 / 306)
      const move = (now: number) => { const t = Math.min(1, (now - from) / 1500); to((29.01 + 14.5 * t * t * (3 - 2 * t)) / 306); if (t < 1) gliding = requestAnimationFrame(move); else halt() }
      gliding = requestAnimationFrame(move); for (const name of ['wheel', 'touchstart', 'keydown', 'pointerdown']) addEventListener(name, halt, { passive: true })
      setTimeout(() => { page.style.overflowAnchor = '' }, 100)
    }
    const show = (to: Act) => { stage.dataset.act = to; setAct(to) }
    const dot = () => Math.max(4, Math.round(Math.min(innerHeight * 0.012, innerWidth * 0.021)))
    const close = () => { playing = false; falling(); free(); show('no'); silence(false); dread(0); onward() }
    const finish = () => {
      if (!playing) return
      const act = stage.dataset.act!
      clearTimeout(timer); clearTimeout(blink); falling()
      if (!held.picture || !['cut', 'face', 'dark', 'hollow'].includes(act)) { delete stage.dataset.out; close(); return }
      // It goes out once more, and comes home the way it went.
      stage.dataset.out = ''; dread(0)
      blink = window.setTimeout(() => { delete stage.dataset.out; show('back'); sound('mend'); falling = melt(blocks.current!, held.picture!, dot(), close, true) }, 240)
    }
    const play = () => {
      playing = played = true; free = hold(); show('walk'); sound('arrive')
      next.current = {
        say: letter => { stage.dataset.letter = letter },
        // Nothing is heard, the screen goes out, and then the mouth is gone.
        hush: () => dread(0),
        heavy: () => { stage.dataset.out = ''; blink = window.setTimeout(() => { delete stage.dataset.out; show('hollow'); sound('slam'); dread(1) }, 210) },
        end: () => {
          if (!playing) return
          if (stage.dataset.act === 'walk') timer = window.setTimeout(() => show('talk'), 620)
          else if (stage.dataset.act === 'talk') {
            const then = (steps: [number, () => void][]) => { const [first, ...rest] = steps; if (first) timer = window.setTimeout(() => { first[1](); then(rest) }, first[0]) }
            // It goes out and comes back in hard cuts, with a pause of its own each time. Three times and not faster, so that it never flickers.
            const off = () => { stage.dataset.out = '' }, on = () => { delete stage.dataset.out }
            const speak = () => { show('face'); off(); then([[300, on], [130, off], [90, on], [430, off], [560, () => { delete stage.dataset.out; dread(0.35) }], [640, () => show('dark')]]) }
            // It turns dark without a sound.
            const turn = () => { show('cut'); if (held.picture) falling = melt(blocks.current!, held.picture, dot(), speak); else speak() }
            then([[360, () => { silence(true); show('hold') }], [260, turn]])
          }
          else timer = window.setTimeout(finish, 1100)
        },
      }
    }
    const tell = (p: number) => {
      const set = (name: string, value: number) => stage.style.setProperty(name, value.toFixed(4))
      set('--fly', step(p, 0, 0.085)); set('--day', step(p, 0.045, 0.08) * (1 - step(p, 0.185, 0.225)) * (brief && !dusk ? 0 : 1)); set('--storm', step(p, 0.18, 0.26) * (1 - step(p, 0.45, 0.52)))
      set('--point', step(p, 0.49, 0.525) * (1 - step(p, 0.566, 0.582))); set('--gone', step(p, 0.645, 0.675) * (1 - step(p, 0.73, 0.76))); set('--sheet', step(p, 0.77, 0.87)); set('--memo', step(p, 0.885, 0.92)); set('--kept', step(p, 0.85, 0.9))
      if (p < 0.08) armed = true
      if (p > 0.225) dusk = false
      if (p > 0.1 && armed) {
        armed = false
        if (!played && p < 0.45 && !covered()) {
          // A fast swipe may have gone past it already. Then the page goes back to where it plays.
          const at = root.getBoundingClientRect(), track = at.height - innerHeight
          if (-at.top / track > 0.15) scrollTo({ top: at.top + scrollY + track * 0.13, behavior: 'instant' })
          play()
        }
      }
      if (playing && goal() < 0.05) finish()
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
      const done = need()
      import('../story-scene').then(({ story }) => story(sheet.current!, stage, goal, tell, held)).then(end => { alone(); if (left) end(); else stop = end }).catch(() => { if (!left) { setLive(false); setLanded(true) } }).then(done)
    }
    const near = new IntersectionObserver(([entry]) => { if (entry.isIntersecting) begin() }, { rootMargin: '1400px 0px' })
    // On a large screen it is made ready while the opening is still being read.
    const early = innerWidth > 900 && !covered() ? window.setTimeout(() => calm(400, 9000).then(begin), 1600) : 0
    if (covered()) begin(); else near.observe(root)
    return () => { left = true; alone(); near.disconnect(); clearTimeout(early); clearTimeout(timer); clearTimeout(blink); clearTimeout(idle); halt(); removeEventListener('scroll', rests); falling(); if (playing) { free(); silence(false); dread(0) } stop() }
  }, [live])
  const line = (who: string, what: string, when: string, tick: boolean) => (
    <li><span className="memo-mark">{tick && landed && <Tick size={26} />}</span><p><small data-ink="memo">{who}</small><b data-ink="memo">{what}</b></p>{when && <em data-ink="memo">{when}</em>}</li>
  )
  return (
    <section ref={box} data-theme="dark" data-live={live || undefined} aria-labelledby="story" className="story">
      <div ref={view} className="story-view">
        <div aria-hidden className="story-ring" />
        <canvas ref={sheet} aria-hidden />
        {live && <><div aria-hidden className="story-day" /><div aria-hidden className="story-dark">{(act === 'face' || act === 'dark' || act === 'hollow') && <Stern mute={act === 'hollow'} />}</div><canvas ref={blocks} aria-hidden className="story-blocks" /></>}
        <h2 id="story" className="story-first">{['Meeting', 'in', 'one', 'minute.'].map((word, i) => <span key={i} style={{ '--i': i - 1.5 } as React.CSSProperties}>{word}{i < 3 && '\u00a0'}</span>)}</h2>
        <div className="story-box">{!live ? <p>You’re gonna have a bad time.</p> : act === 'walk' ? <Clicks key="walk" text="You walked into a meeting without Dash." onSay={letter => next.current.say(letter)} onEnd={() => next.current.end()} /> : act === 'talk' || act === 'hold' ? <Clicks key="talk" text="No notes. No plan." onSay={letter => next.current.say(letter)} onEnd={() => next.current.end()} /> : (act === 'dark' || act === 'hollow') && <Clicks key="dark" text="You’re gonna have a bad time." heavy="bad time." onHush={() => next.current.hush()} onHeavy={() => next.current.heavy()} onEnd={() => next.current.end()} />}</div>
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
