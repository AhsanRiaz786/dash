import { isStill } from '@/lib/motion'

/** Where each part of the scene can be read at rest, as a share of the way through it. */
export const REST = [0.36, 0.75]
const clamp = (x: number) => Math.min(1, Math.max(0, x))
/** From 0 to 1 while `p` goes from `a` to `b`, slow at both ends. */
const ease = (p: number, a: number, b: number) => { const t = clamp((p - a) / (b - a)); return t * t * (3 - 2 * t) }
const land = (p: number, a: number, b: number) => 1 - (1 - clamp((p - a) / (b - a))) ** 3
const LEAN = [[-2.2, 0], [1.6, -26], [-1.2, 10]]

/**
 * The film stands tilted on the page, grows until it fills the window, carries the two parts of the story, and shrinks again.
 * Everything follows the scroll with a soft delay, in both directions. Only transforms, opacity and one clip move.
 */
export function playScene(root: HTMLElement, tell: (part: number, share: number) => void) {
  const get = <T extends HTMLElement>(name: string) => root.querySelector<T>(name)!
  const all = (name: string, from: ParentNode = root) => [...from.querySelectorAll<HTMLElement>(name)]
  const track = get('.fs-track'), room = get('.fs-room'), head = get('.fs-head'), ink = get('.fs-ink'), glow = get('.fs-glow'), screen = get('.fs-screen')
  const films = all('.fs-film'), shades = all('.fs-shade'), says = all('.fs-say'), cards = all('.fs-cards').map(list => all('.fs-card', list))
  let at = -1, frame = 0, last = 0
  const goal = () => clamp(-track.getBoundingClientRect().top / (track.offsetHeight - room.offsetHeight))
  const draw = (p: number) => {
    const tall = innerHeight, leave = ease(p, 0.93, 1), grown = ease(p, 0.03, 0.2) - leave
    const size = p < 0.5 ? 0.62 + 0.38 * grown : 1 - 0.14 * leave
    screen.style.transform = `perspective(1400px) translate3d(0, ${((1 - ease(p, 0.03, 0.2)) * 0.15 * tall).toFixed(1)}px, 0) rotateX(${((1 - ease(p, 0.02, 0.17)) * 15).toFixed(2)}deg) scale(${size.toFixed(4)})`
    screen.style.clipPath = grown > 0.999 ? 'none' : `inset(0 round ${((1 - grown) * 34 / size).toFixed(1)}px)`
    head.style.transform = `translate3d(0, ${(-ease(p, 0.02, 0.15) * 0.3 * tall).toFixed(1)}px, 0)`
    head.style.opacity = (1 - ease(p, 0.03, 0.12)).toFixed(3)
    ink.style.opacity = (ease(p, 0.04, 0.17) - ease(p, 0.94, 1)).toFixed(3)
    glow.style.opacity = (grown > 0.98 ? 0 : 0.85 - 0.3 * leave).toFixed(3)
    glow.style.transform = `translate3d(0, ${((1 - grown) * 0.15 * tall).toFixed(1)}px, 0) scale(${(size * 1.12).toFixed(4)})`
    const second = ease(p, 0.53, 0.6), first = ease(p, 0.17, 0.24)
    ;[1, first, second].forEach((share, i) => { films[i].style.opacity = share.toFixed(3) })
    ;[first - ease(p, 0.53, 0.6), second - ease(p, 0.89, 0.95)].forEach((share, i) => { shades[i].style.opacity = share.toFixed(3) })
    ;[[0.19, 0.51], [0.58, 0.88]].forEach(([come, go], part) => {
      const here = ease(p, come, come + 0.06), gone = ease(p, go, go + 0.05)
      says[part].style.opacity = (here - gone).toFixed(3)
      says[part].style.transform = `translate3d(0, ${((1 - here) * 60 - gone * 90).toFixed(1)}px, 0)`
      says[part].style.visibility = here - gone < 0.01 ? 'hidden' : 'visible'
      cards[part].forEach((card, i) => {
        const start = come + 0.02 + i * 0.035, there = land(p, start, start + 0.08), off = ease(p, go + i * 0.008, go + 0.055 + i * 0.008)
        const [turn, aside] = LEAN[i]
        card.style.opacity = (Math.min(1, there * 1.6) * (1 - off)).toFixed(3)
        card.style.transform = `translate3d(${aside}px, ${((1 - there) * (0.55 + i * 0.08) * tall - off * (0.5 + i * 0.12) * tall).toFixed(1)}px, 0) rotate(${(turn + (1 - there) * 7).toFixed(2)}deg)`
        card.classList.toggle('is-in', there > 0.75 && off < 0.6)
      })
    })
    root.dataset.film = p < 0.2 ? '0' : p < 0.56 ? '1' : '2'
    const part = p < 0.55 ? 0 : 1
    tell(part, clamp(part ? (p - 0.55) / 0.38 : (p - 0.14) / 0.39))
  }
  const step = (now: number) => {
    const to = goal(), share = 1 - Math.exp(-Math.min(50, now - last) / 85)
    last = now
    at = at < 0 || Math.abs(to - at) > 0.4 ? to : at + (to - at) * share
    if (Math.abs(to - at) < 0.0002) at = to
    draw(at)
    frame = at === to ? 0 : requestAnimationFrame(step)
  }
  const ask = () => { if (!frame) { last = performance.now() - 16; frame = requestAnimationFrame(step) } }
  const near = new IntersectionObserver(([entry]) => { removeEventListener('scroll', ask); if (entry.isIntersecting) addEventListener('scroll', ask, { passive: true }); ask() })
  near.observe(track)
  addEventListener('resize', ask)
  return () => {
    near.disconnect(); cancelAnimationFrame(frame); removeEventListener('scroll', ask); removeEventListener('resize', ask)
    for (const one of [screen, head, ink, glow, ...films, ...shades, ...says, ...cards.flat()]) one.removeAttribute('style')
    cards.flat().forEach(card => card.classList.remove('is-in'))
  }
}

/** On a small window the film stays under the bar while the cards pass over it. */
export function playFlow(root: HTMLElement, tell: (part: number, share: number) => void) {
  const parts = [...root.querySelectorAll<HTMLElement>('.fs-part')], cards = [...root.querySelectorAll<HTMLElement>('.fs-card')]
  let frame = 0
  const look = () => {
    frame = 0
    const tall = innerHeight, tops = parts.map(part => part.getBoundingClientRect())
    const part = tops[1].top < tall * 0.62 ? 1 : 0
    root.dataset.film = tops[0].top > tall * 0.7 ? '0' : part ? '2' : '1'
    cards.forEach(card => { const box = card.getBoundingClientRect(); card.classList.toggle('is-in', box.top < tall * 0.9 && box.bottom > 0) })
    tell(part, clamp((tall * 0.62 - tops[part].top) / tops[part].height))
  }
  const ask = () => { frame ||= requestAnimationFrame(look) }
  addEventListener('scroll', ask, { passive: true }); addEventListener('resize', ask); ask()
  return () => { cancelAnimationFrame(frame); removeEventListener('scroll', ask); removeEventListener('resize', ask); cards.forEach(card => card.classList.remove('is-in')) }
}

/** Ten times a second the colours of the film are read, very small, and light the room and the cards in front of it. */
export function lightRoom(root: HTMLElement) {
  const dots = document.createElement('canvas'), wide = 32, high = 18
  dots.width = wide; dots.height = high
  const read = dots.getContext('2d', { willReadFrequently: true }), mirror = root.querySelector<HTMLCanvasElement>('.fs-glow canvas')!.getContext('2d')
  if (!read || !mirror) return () => {}
  const cards = [...root.querySelectorAll<HTMLElement>('.fs-card')], seen = new Map<HTMLElement, number[]>()
  const look = () => {
    if (document.hidden) return
    const film = root.querySelector<HTMLVideoElement>(`.fs-film[data-i='${root.dataset.film}'] video`), screen = root.querySelector('.fs-screen')!.getBoundingClientRect()
    if (!film || film.readyState < 2 || screen.bottom < 0 || screen.top > innerHeight) return
    read.globalAlpha = 0.45
    read.drawImage(film, 0, 0, wide, high)
    mirror.drawImage(dots, 0, 0)
    const data = read.getImageData(0, 0, wide, high).data
    for (const card of cards) {
      const box = card.getBoundingClientRect()
      if (box.bottom < 0 || box.top > innerHeight) continue
      const from = (x: number, side: number, count: number) => Math.min(count - 1, Math.max(0, Math.floor(x / side * count)))
      const left = from(box.left - screen.left, screen.width, wide), right = from(box.right - screen.left, screen.width, wide), top = from(box.top - screen.top, screen.height, high), bottom = from(box.bottom - screen.top, screen.height, high)
      const sum = [0, 0, 0]
      let n = 0
      for (let y = top; y <= bottom; y++) for (let x = left; x <= right; x++) { const i = (y * wide + x) * 4; sum[0] += data[i]; sum[1] += data[i + 1]; sum[2] += data[i + 2]; n++ }
      const was = seen.get(card) ?? [120, 60, 30], is = was.map((v, i) => v + (sum[i] / n - v) * 0.35)
      seen.set(card, is)
      card.style.setProperty('--l', is.map(Math.round).join(' '))
    }
  }
  const id = setInterval(look, 100)
  return () => clearInterval(id)
}

export const wantsCalm = () => isStill() || Boolean((navigator as { connection?: { saveData?: boolean } }).connection?.saveData)
