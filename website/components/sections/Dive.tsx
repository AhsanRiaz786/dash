'use client'
import { useEffect, useRef, type CSSProperties } from 'react'
import { Puff } from '@/components/Puff'
import { colour, onTheme, whileSeen } from '@/lib/draw'
import { isStill } from '@/lib/motion'
import { sound } from '@/lib/sound'

/** Everything that is said in a meeting. Only the three lines matter in the end. */
const TALK = 'so um can everyone hear me yes hello sorry I was on mute okay let’s start who has the slides one second right so the spring campaign I mean we could but honestly maybe next week no wait um what about print it is quite a lot true and the designers did anyone ask them not yet okay well let’s see how was lunch by the way ha good anyway back to the point where were we the numbers ah yes sounds good to me sorry you go first no you okay so um exactly right hm I think so too can you share your screen it’s loading great thanks everyone'.split(' ')
const KEEP = [['Call the printer', 'You, tomorrow'], ['Send the new split', 'Mia, by Friday'], ['The total stays the same', 'Decided']]
const PEOPLE = [['Sam', '#ffb48f'], ['Mia', '#f6c667'], ['You', '#a9c8f5'], ['Lena', '#cdb4f0']]
const DEEP = 9, SIZE = 64, CRISP = 1.8
const clamp = (x: number) => Math.min(1, Math.max(0, x)), soft = (x: number) => { const t = clamp(x); return t * t * (3 - 2 * t) }

type Word = { text: string; turn: number; far: number; z: number; tilt: number; wide: number; row: number; x: number; lit: boolean; looks: Map<string, HTMLCanvasElement> }

/**
 * The page goes into the call: the picture grows until it fills the window, every spoken word flies past,
 * and the few that matter come together as three lines. The scroll is the only thing that moves it on.
 */
export function Dive() {
  const box = useRef<HTMLElement>(null), stage = useRef<HTMLDivElement>(null), sheet = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const root = box.current!, view = stage.current!, canvas = sheet.current!, c = canvas.getContext('2d')
    if (!c || isStill()) return
    root.dataset.live = ''
    let words: Word[] = [], broad = 0, w = 0, h = 0, sharp = 1, shown = -1, landed = false
    let ink = '', brand = '', faint = ''
    const css = (name: string) => `rgb(${colour(root, name).map(part => Math.round(part * 255)).join(' ')})`
    const dress = () => { ink = css('--ink'); brand = css('--dust'); faint = css('--soft') }
    const font = `500 ${SIZE}px "Host Grotesk Variable", sans-serif`
    const fill = () => {
      c.font = font
      const make = (text: string, i: number, row = -1): Word => ({ text, turn: i * 2.39996, far: 0.34 + ((i * 0.61803) % 1) * 0.9, z: ((i * 0.75487) % 1) * DEEP, tilt: (((i * 0.3247) % 1) - 0.5) * 0.5, wide: c.measureText(text).width, row, x: 0, lit: i % 7 === 0, looks: new Map() })
      words = TALK.map((text, i) => make(text, i))
      const space = c.measureText(' ').width
      broad = 0
      KEEP.forEach(([line], row) => { let x = 0; line.split(' ').forEach((text, i) => { const word = make(text, TALK.length + row * 6 + i, row); word.x = x; x += word.wide + space; words.push(word) }); broad = Math.max(broad, x) })
    }
    const fit = () => {
      w = view.clientWidth; h = view.clientHeight; sharp = Math.min(1.75, devicePixelRatio)
      canvas.width = w * sharp; canvas.height = h * sharp
    }
    /** A word is written once in each colour. After that it is only a picture, which is much quicker to place. */
    const look = (word: Word, hue: string) => {
      let made = word.looks.get(hue)
      if (!made) {
        made = Object.assign(document.createElement('canvas'), { width: Math.ceil((word.wide + 16) * CRISP), height: Math.ceil(SIZE * 1.5 * CRISP) })
        const pen = made.getContext('2d')!
        pen.scale(CRISP, CRISP); pen.font = font; pen.textBaseline = 'middle'; pen.fillStyle = hue
        pen.fillText(word.text, 8, SIZE * 0.75)
        word.looks.set(hue, made)
      }
      return made
    }
    // Some at a time while nothing else happens, so that the first look is smooth too.
    let ahead = 0, waiting = 0
    const prepare = () => { const end = Math.min(words.length, ahead + 6); for (; ahead < end; ahead++) { const word = words[ahead]; (word.lit ? [brand] : [ink, faint]).forEach(hue => look(word, hue)) } if (ahead < words.length) waiting = window.setTimeout(prepare, 24) }
    const again = () => { clearTimeout(waiting); ahead = 0; waiting = window.setTimeout(prepare, 700) }
    dress(); fit(); fill(); again()
    void document.fonts.load(font).then(() => { fill(); again() }).catch(() => {})
    const sized = new ResizeObserver(fit)
    sized.observe(view)
    const themed = onTheme(() => { dress(); words.forEach(word => word.looks.clear()); again() })
    const stop = whileSeen(root, now => {
      const at = root.getBoundingClientRect(), goal = clamp(-at.top / Math.max(1, at.height - innerHeight))
      // The picture follows the wheel a little later, so that it glides.
      shown = shown < 0 ? goal : shown + (goal - shown) * 0.16
      const p = shown, grow = soft(p / 0.24), order = soft((p - 0.6) / 0.24)
      view.style.setProperty('--grow', grow.toFixed(4))
      view.style.setProperty('--in', soft((p - 0.17) / 0.1).toFixed(3))
      view.style.setProperty('--order', order.toFixed(4))
      view.style.setProperty('--say', soft((p - 0.27) / 0.06).toFixed(3))
      view.style.setProperty('--gone', soft((p - 0.5) / 0.07).toFixed(3))
      if (order > 0.97 !== landed) { landed = order > 0.97; view.toggleAttribute('data-landed', landed); if (landed) sound('land') }
      c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, canvas.width, canvas.height)
      if (p < 0.17) return
      const come = soft((p - 0.17) / 0.1), camera = p * DEEP * 2.6 + now * 0.16, reach = Math.min(w, h * 1.5) * 0.62, line = Math.min(w * 0.072, h * 0.092, 84), k = line / SIZE, left = (w - broad * k + line * 1.18) / 2, step = Math.max(line * 1.86, 74), top = h / 2 - step
      for (const word of words) {
        const z = (((word.z - camera) % DEEP) + DEEP) % DEEP + 0.35, scale = 1 / z, turn = word.turn + now * 0.03
        let x = w / 2 + Math.cos(turn) * word.far * reach * scale * 1.5, y = h / 2 + Math.sin(turn) * word.far * reach * scale, size = scale * (w < 640 ? 0.5 : 0.82), tilt = word.tilt, shine = come * clamp((DEEP - z) / 3.4) * clamp((z - 0.35) / 0.35) * 0.95, hue = word.lit ? brand : z > 4 ? faint : ink
        if (word.row >= 0) {
          const t = soft(order * 1.9 - word.row * 0.24 - (word.x / 900) * 0.36)
          x += (left + word.x * k + (word.wide * k) / 2 - x) * t; y += (top + word.row * step - y) * t; size += (k - size) * t; tilt *= 1 - t; shine += (1 - shine) * t
          if (t > 0.5) hue = ink
        } else shine *= 1 - soft(order * 1.7)
        if (shine < 0.02) continue
        const cos = Math.cos(tilt) * size * sharp, sin = Math.sin(tilt) * size * sharp
        c.setTransform(cos, sin, -sin, cos, x * sharp, y * sharp)
        c.globalAlpha = shine
        c.drawImage(look(word, hue), -word.wide / 2 - 8, -SIZE * 0.75, word.wide + 16, SIZE * 1.5)
      }
      c.globalAlpha = 1
      view.style.setProperty('--left', `${left}px`); view.style.setProperty('--line', `${line}px`); view.style.setProperty('--top', `${top}px`); view.style.setProperty('--step', `${step}px`)
    })
    return () => { stop(); clearTimeout(waiting); sized.disconnect(); themed(); delete root.dataset.live }
  }, [])
  return (
    <section ref={box} aria-labelledby="dive" className="dive deep">
      <div ref={stage} className="dive-view">
        <div aria-hidden className="dive-call">
          {PEOPLE.map(([name, hue], i) => <div key={name} style={{ '--hue': hue, '--i': i } as CSSProperties}><span><b /><b /></span><small>{name}</small></div>)}
        </div>
        <div aria-hidden className="dive-ring" />
        <canvas ref={sheet} aria-hidden />
        <p aria-hidden className="dive-first h-one">Everyone talks.</p>
        <div className="dive-end">
          <div aria-hidden className="dive-puff"><Puff size={86} mood="success" /></div>
          <h2 id="dive" className="h-two">You keep what matters.</h2>
          <ul>{KEEP.map(([line, who], i) => <li key={line} style={{ '--i': i } as CSSProperties}><svg aria-hidden viewBox="0 0 40 40"><path d="M10 21l7 7 14-16" pathLength={1} /></svg><span>{line}</span><small>{who}</small></li>)}</ul>
        </div>
      </div>
    </section>
  )
}
