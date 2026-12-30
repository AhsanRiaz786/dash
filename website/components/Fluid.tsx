'use client'
import { useEffect, useRef } from 'react'
import { colour, onTheme, program, whileSeen } from '@/lib/draw'
import { isStill } from '@/lib/motion'

const FLAT = 'in vec2 p; out vec2 v; void main(){ v = p * .5 + .5; gl_Position = vec4(p, 0, 1); }'
const HEAD = 'in vec2 v; out vec4 o; uniform sampler2D a, b; uniform vec2 px; uniform float dt, k; '
/** Adds a drop of light or of movement along the way the pointer went. */
const DROP = `${HEAD} uniform vec2 from, to; uniform vec3 what; uniform float wide, side;
  void main(){ vec2 s = vec2(side, 1), q = (v - from) * s, d = (to - from) * s; float h = clamp(dot(q, d) / max(dot(d, d), 1e-6), 0., 1.); o = texture(a, v) + vec4(what * exp(-dot(q - d * h, q - d * h) / wide), 0); }`
/** Carries what is in a along the movement in b. */
const CARRY = `${HEAD} void main(){ o = texture(a, v - dt * texture(b, v).xy) * k; }`
/** Small whirls that would get lost are given back. */
const WHIRL = `${HEAD} float c(vec2 at){ return texture(a, at + vec2(px.x, 0)).y - texture(a, at - vec2(px.x, 0)).y - texture(a, at + vec2(0, px.y)).x + texture(a, at - vec2(0, px.y)).x; }
  void main(){ float m = c(v); vec2 n = vec2(abs(c(v + vec2(0, px.y))) - abs(c(v - vec2(0, px.y))), abs(c(v - vec2(px.x, 0))) - abs(c(v + vec2(px.x, 0)))); n /= length(n) + 1e-4; o = vec4(texture(a, v).xy + n * m * k * dt, 0, 1); }`
const SPREAD = `${HEAD} void main(){ o = vec4(.5 * (texture(a, v + vec2(px.x, 0)).x - texture(a, v - vec2(px.x, 0)).x + texture(a, v + vec2(0, px.y)).y - texture(a, v - vec2(0, px.y)).y), 0, 0, 1); }`
const PRESS = `${HEAD} void main(){ o = vec4(.25 * (texture(a, v + vec2(px.x, 0)).x + texture(a, v - vec2(px.x, 0)).x + texture(a, v + vec2(0, px.y)).x + texture(a, v - vec2(0, px.y)).x - texture(b, v).x), 0, 0, 1); }`
const EVEN = `${HEAD} void main(){ o = vec4(texture(a, v).xy - .5 * vec2(texture(b, v + vec2(px.x, 0)).x - texture(b, v - vec2(px.x, 0)).x, texture(b, v + vec2(0, px.y)).x - texture(b, v - vec2(0, px.y)).x), 0, 1); }`
const SHOW = `${HEAD} float r(vec2 q){ return fract(sin(dot(q, vec2(12.9898, 78.233))) * 43758.5453); }
  void main(){ vec3 c = texture(a, v).rgb; float m = max(max(c.r, max(c.g, c.b)), 1e-4), s = 1. - exp(-m); o = vec4(c / m * s * k, s * k * dt) + (r(v) - .5) / 255.; }`

type Cell = { tex: WebGLTexture; frame: WebGLFramebuffer; w: number; h: number }

/**
 * Light that behaves like a liquid: the pointer stirs it, and it drifts by itself when nobody does.
 * It stands still under a soft gradient for people who asked for less motion, and on computers that can't draw it.
 */
export function Fluid({ className = '', strength = 0.8, hues = ['--warm', '--stir'] }: { className?: string; strength?: number; hues?: [string, string] }) {
  const ref = useRef<HTMLCanvasElement>(null), [one, two] = hues
  useEffect(() => {
    const canvas = ref.current!
    if (isStill()) return
    // It is set up shortly before it comes into view, not with the page.
    let end: (() => void) | void, timer = 0
    const near = new IntersectionObserver(([entry]) => { if (entry.isIntersecting) { near.disconnect(); timer = window.setTimeout(() => { end = begin(canvas) }, 120) } }, { rootMargin: '900px' })
    near.observe(canvas)
    return () => { near.disconnect(); clearTimeout(timer); end?.() }

    function begin(canvas: HTMLCanvasElement) {
    const gl = canvas.getContext('webgl2', { alpha: true, antialias: false, depth: false, powerPreference: 'low-power' })
    if (!gl?.getExtension('EXT_color_buffer_float')) return
    const made = [DROP, CARRY, WHIRL, SPREAD, PRESS, EVEN, SHOW].map(text => program(gl, FLAT, text))
    if (made.some(p => !p)) return
    const [drop, carry, whirl, spread, press, even, show] = made as NonNullable<(typeof made)[number]>[]
    const page = gl.createBuffer()
    gl.bindBuffer(gl.ARRAY_BUFFER, page)
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)

    const cell = (w: number, h: number): Cell => {
      const tex = gl.createTexture()!, frame = gl.createFramebuffer()!
      gl.bindTexture(gl.TEXTURE_2D, tex)
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null)
      for (const [key, value] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, key, value)
      gl.bindFramebuffer(gl.FRAMEBUFFER, frame)
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0)
      return { tex, frame, w, h }
    }
    const drain = (cells: Cell[]) => cells.forEach(({ tex, frame }) => { gl.deleteTexture(tex); gl.deleteFramebuffer(frame) })
    let side = 1, flow: Cell[] = [], ink: Cell[] = [], push: Cell[] = [], gap: Cell[] = []
    const fit = () => {
      const { clientWidth: w, clientHeight: h } = canvas
      if (!w || !h) return
      drain([...flow, ...ink, ...push, ...gap])
      side = w / h
      // The light is soft, so half the sharpness of the screen is plenty.
      canvas.width = Math.min(960, Math.round(w / 2)); canvas.height = Math.round(canvas.width / side)
      const small = (n: number) => side > 1 ? [n, Math.round(n / side)] : [Math.round(n * side), n], [a, b] = small(144), [c, d] = small(420)
      flow = [cell(a, b), cell(a, b)]; push = [cell(a, b), cell(a, b)]; gap = [cell(a, b)]; ink = [cell(c, d), cell(c, d)]
    }
    /** One pass over the whole field. */
    const pass = (use: typeof drop, to: Cell | null, a: Cell, b?: Cell, set?: () => void) => {
      gl.useProgram(use.made)
      gl.bindFramebuffer(gl.FRAMEBUFFER, to ? to.frame : null)
      gl.viewport(0, 0, to ? to.w : canvas.width, to ? to.h : canvas.height)
      ;[a, b].forEach((from, i) => { if (!from) return; gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, from.tex); gl.uniform1i(use.at('ab'[i]), i) })
      gl.uniform2f(use.at('px'), 1 / a.w, 1 / a.h)
      set?.()
      const at = gl.getAttribLocation(use.made, 'p')
      gl.enableVertexAttribArray(at)
      gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0)
      gl.drawArrays(gl.TRIANGLES, 0, 3)
    }
    let warm = colour(canvas, one), cool = colour(canvas, two), veil = 0.5
    // On a dark ground the light adds itself, on a pale one it covers.
    const ground = () => { veil = Math.max(...colour(canvas, '--bg')) > 0.6 ? 1 : 0.5 }
    ground()
    const stir = (x0: number, y0: number, x1: number, y1: number, hue: number[], force: number, wide: number) => {
      const set = (what: number[], size: number) => () => { gl.uniform2f(drop.at('from'), x0, y0); gl.uniform2f(drop.at('to'), x1, y1); gl.uniform3f(drop.at('what'), what[0], what[1], what[2]); gl.uniform1f(drop.at('wide'), size); gl.uniform1f(drop.at('side'), side) }
      pass(drop, flow[1], flow[0], undefined, set([(x1 - x0) * force, (y1 - y0) * force, 0], wide)); flow.reverse()
      pass(drop, ink[1], ink[0], undefined, set(hue, wide * 0.7)); ink.reverse()
    }
    let hand: number[] | undefined, moves: number[][] = [], rested = -9
    const move = (event: PointerEvent) => {
      const box = canvas.getBoundingClientRect(), x = (event.clientX - box.left) / box.width, y = 1 - (event.clientY - box.top) / box.height
      if (x < -0.05 || x > 1.05 || y < -0.05 || y > 1.05) { hand = undefined; return }
      if (hand && moves.length < 8) moves.push([...hand, x, y])
      hand = [x, y]
    }
    addEventListener('pointermove', move, { passive: true })
    const sized = new ResizeObserver(fit)
    sized.observe(canvas)
    fit()
    const themed = onTheme(() => { warm = colour(canvas, one); cool = colour(canvas, two); ground() })
    const wander = (now: number, i: number) => [0.5 + 0.4 * Math.sin(now * (0.31 + i * 0.13) + i * 2.4), 0.46 + 0.34 * Math.sin(now * (0.43 - i * 0.09) + i * 1.3)]

    const stop = whileSeen(canvas, (now, since) => {
      if (!flow.length || gl.isContextLost()) return
      const dt = Math.max(0.008, since), light = (hue: number[], much: number) => hue.map(part => part * much)
      moves.forEach(([x0, y0, x1, y1], i) => { const far = Math.min(1, Math.hypot(x1 - x0, y1 - y0) * 24); stir(x0, y0, x1, y1, light(i % 2 ? cool : warm, 0.5 * far), 26, 0.0022); rested = now })
      moves = []
      // Two slow hands keep it alive, and leave more to the visitor's own.
      const calm = now - rested > 1.6 ? 1 : 0.35
      for (let i = 0; i < 2; i++) { const [x0, y0] = wander(now - dt, i), [x1, y1] = wander(now, i); stir(x0, y0, x1, y1, light(i ? cool : warm, dt * 2.4 * calm), 34 * calm, 0.006) }
      pass(whirl, flow[1], flow[0], undefined, () => { gl.uniform1f(whirl.at('dt'), dt); gl.uniform1f(whirl.at('k'), 9) }); flow.reverse()
      pass(spread, gap[0], flow[0])
      for (let i = 0; i < 12; i++) { pass(press, push[1], push[0], gap[0]); push.reverse() }
      pass(even, flow[1], flow[0], push[0]); flow.reverse()
      pass(carry, flow[1], flow[0], flow[0], () => { gl.uniform1f(carry.at('dt'), dt); gl.uniform1f(carry.at('k'), Math.exp(-dt * 0.55)) }); flow.reverse()
      pass(carry, ink[1], ink[0], flow[0], () => { gl.uniform1f(carry.at('dt'), dt); gl.uniform1f(carry.at('k'), Math.exp(-dt * 0.62)) }); ink.reverse()
      pass(show, null, ink[0], undefined, () => { gl.uniform1f(show.at('k'), strength); gl.uniform1f(show.at('dt'), veil) })
      canvas.dataset.live = ''
    })
    return () => { stop(); sized.disconnect(); themed(); removeEventListener('pointermove', move); drain([...flow, ...ink, ...push, ...gap]) }
    }
  }, [one, two, strength])
  return <canvas ref={ref} aria-hidden className={`fluid ${className}`} />
}
