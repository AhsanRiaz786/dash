'use client'
import { useEffect, useRef } from 'react'
import { isStill } from '@/lib/motion'

const VERTEX = `#version 300 es
// A strip of light that is a straight line at curl 0 and a closed ring at curl 1.
// It keeps its length while it bends, and a voice pushes it in and out.
layout(location = 0) in vec2 spot;
uniform vec2 view, centre;
uniform float curl, level, clock, phase, tilt, radius, thick;
out vec2 at;
const float TURN = 6.2831853;
vec2 along(float u) {
  float s = (u - 0.5) * TURN * radius, bend = curl * TURN;
  vec2 p = vec2(s, 0.0), away = vec2(0.0, -1.0);
  if (bend > 0.02) {
    float r = TURN * radius / bend;
    away = vec2(sin(s / r), -cos(s / r));
    p = vec2(r * sin(s / r), r * (sin(bend * 0.5) / (bend * 0.5) - cos(s / r)));
  }
  float a = u * TURN;
  float voice = 0.58 * sin(2.0 * a + clock * 1.3 + phase) + 0.40 * sin(3.0 * a - clock * 1.9 + phase * 2.1) + 0.10 * sin(4.0 * a + clock * 2.7 - phase);
  p += away * (voice * (level * 0.22 + 0.018) * radius * curl);
  float q = phase * 1.7 + clock * 0.16;
  mat2 turn = mat2(cos(q), -sin(q), sin(q), cos(q));
  p = turn * p;
  p.y *= mix(1.0, cos(tilt), curl);
  return transpose(turn) * p;
}
void main() {
  at = spot;
  vec2 here = along(at.x), before = along(at.x - 0.006), after = along(at.x + 0.006);
  vec2 way = normalize(after - before), side = vec2(-way.y, way.x);
  vec2 a = here - before, b = after - here;
  float turn = (a.x * b.y - a.y * b.x) / max(length(a) * length(b) * length(after - before) * 0.5, 1e-5);
  float off = at.y * 2.0 - 1.0;
  float room = off * turn > 0.0 ? min(thick, 0.7 / max(abs(turn), 1e-5)) : thick;
  vec2 p = (centre + here + side * off * room) / view * 2.0 - 1.0;
  gl_Position = vec4(p.x, -p.y, 0.0, 1.0);
}`

const FRAGMENT = `#version 300 es
precision highp float;
in vec2 at;
out vec4 light;
uniform float curl, level, clock, phase, thick, strength, flat_;
uniform vec3 one, two, three;
vec3 around(float u) {
  vec3 w = 0.5 + 0.5 * cos(6.2831853 * (u - vec3(0.0, 0.3333, 0.6667)));
  w *= w * w;
  return (one * w.x + two * w.y + three * w.z) / (w.x + w.y + w.z);
}
void main() {
  float d = abs(at.y * 2.0 - 1.0);
  float core = exp(-pow(d * thick / 1.35, 2.0));
  float bloom = pow(1.0 - d, 3.0) * 0.55 + exp(-d * 11.0) * 0.75;
  vec3 colour = around(at.x * (0.35 + 0.65 * curl) + clock * 0.045 + phase * 0.11);
  float ends = mix(smoothstep(0.0, 0.05, at.x) * smoothstep(0.0, 0.05, 1.0 - at.x), 1.0, smoothstep(0.9, 1.0, curl));
  if (flat_ > 0.5) {
    // Light can't be added to a light ground, so there it is a clean line of colour.
    float line = (1.0 - smoothstep(1.7, 3.2, d * thick)) * (0.62 + 0.38 * strength) * ends;
    light = vec4(colour * line, line);
    return;
  }
  vec3 sum = colour * bloom * (0.55 + level * 0.9) + mix(colour, vec3(1.0), 0.45) * core * 0.9;
  light = vec4(sum * ends * strength, 0.0);
}`

const STEPS = 260
const STRANDS = [{ phase: 0.4, tilt: 0.16, size: 1, strength: 1 }, { phase: 2.5, tilt: 0.52, size: 0.97, strength: 0.72 }, { phase: 4.4, tilt: 0.74, size: 0.93, strength: 0.5 }]
const NAMES = ['view', 'centre', 'curl', 'level', 'clock', 'phase', 'tilt', 'radius', 'thick', 'strength', 'flat_', 'one', 'two', 'three'] as const
const COLOURS = [['one', '--light-one', '#ff6a2b'], ['two', '--light-two', '#f2487a'], ['three', '--light-three', '#9ccbff']] as const

export type LightMode = 'line' | 'rest' | 'listening' | 'hearing' | 'working'

/** The line of light. It closes into a ring when Dash listens, and comes to rest when nothing happens. */
export function Light({ mode, radius, x = 0.5, y = 0.5, follow = false, className = '' }: { mode: LightMode; radius: number; x?: number; y?: number; follow?: boolean; className?: string }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const wish = useRef({ mode, radius, x, y, wake: () => {} })
  Object.assign(wish.current, { mode, radius, x, y })
  useEffect(() => wish.current.wake(), [mode, radius, x, y])

  useEffect(() => {
    const element = canvas.current
    const gl = element?.getContext('webgl2', { alpha: true, antialias: true, premultipliedAlpha: true })
    if (!element || !gl) return
    const program = gl.createProgram()
    for (const [kind, text] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]] as const) {
      const shader = gl.createShader(kind)!
      gl.shaderSource(shader, text)
      gl.compileShader(shader)
      gl.attachShader(program, shader)
    }
    gl.linkProgram(program)
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return
    gl.useProgram(program)
    const at = Object.fromEntries(NAMES.map(name => [name, gl.getUniformLocation(program, name)]))
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(Array.from({ length: (STEPS + 1) * 4 }, (_, i) => (i % 2 ? (i % 4 === 1 ? 0 : 1) : Math.floor(i / 4) / STEPS))), gl.STATIC_DRAW)
    gl.enableVertexAttribArray(0)
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0)
    gl.enable(gl.BLEND)
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA)

    const still = isStill()
    let curl = still && wish.current.mode !== 'line' ? 1 : 0, level = 0, pace = 0, clock = 2, touch = 0
    let frame = 0, last = 0, shown = false, worn = ''
    // The colours belong to the theme and are read again only when it changes.
    const dress = () => {
      worn = document.documentElement.dataset.theme ?? 'light'
      const css = getComputedStyle(element)
      for (const [name, key, usual] of COLOURS) {
        const hex = css.getPropertyValue(key).trim() || usual
        gl.uniform3f(at[name], ...[1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255) as [number, number, number])
      }
      gl.uniform1f(at.flat_, css.getPropertyValue('--light-flat').trim() === '1' ? 1 : 0)
    }
    const draw = () => {
      const share = Math.min(devicePixelRatio, 2), wide = element.clientWidth, tall = element.clientHeight
      if (element.width !== Math.round(wide * share) || element.height !== Math.round(tall * share)) {
        element.width = Math.round(wide * share)
        element.height = Math.round(tall * share)
        gl.viewport(0, 0, element.width, element.height)
      }
      if (worn !== document.documentElement.dataset.theme) dress()
      gl.clearColor(0, 0, 0, 0)
      gl.clear(gl.COLOR_BUFFER_BIT)
      const { radius, x, y } = wish.current, round = curl * curl * (3 - 2 * curl)
      gl.uniform2f(at.view, wide, tall)
      gl.uniform2f(at.centre, wide * x, tall * y)
      gl.uniform1f(at.curl, round)
      gl.uniform1f(at.level, Math.min(1, level + touch * 0.35))
      gl.uniform1f(at.clock, clock)
      gl.uniform1f(at.thick, 22 + radius * 0.2)
      for (const strand of STRANDS) {
        gl.uniform1f(at.phase, strand.phase)
        gl.uniform1f(at.tilt, strand.tilt)
        gl.uniform1f(at.radius, radius * strand.size)
        gl.uniform1f(at.strength, strand.strength * (0.45 + 0.55 * round))
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, (STEPS + 1) * 2)
      }
    }
    const step = (now: number) => {
      const passed = Math.min(0.05, (now - last) / 1000 || 0.016), { mode } = wish.current
      last = now
      const closed = mode === 'line' ? 0 : 1, busy = mode === 'listening' ? 0.8 : mode === 'hearing' ? 2.6 : mode === 'working' ? 3 : 0
      const loud = mode === 'hearing' ? 0.42 + 0.3 * Math.sin(now / 170) * Math.sin(now / 410) : mode === 'working' ? 0.16 : 0.03
      curl += Math.sign(closed - curl) * Math.min(Math.abs(closed - curl), passed / 0.85)
      level += (loud - level) * Math.min(1, passed * 7)
      pace += (busy + touch * 2 - pace) * Math.min(1, passed * 2.4)
      touch = Math.max(0, touch - passed * 0.8)
      clock += passed * pace
      draw()
      const resting = curl === closed && !busy && pace < 0.02 && touch === 0 && Math.abs(loud - level) < 0.004
      frame = shown && !resting ? requestAnimationFrame(step) : 0
    }
    const wake = () => {
      if (still) { curl = wish.current.mode === 'line' ? 0 : 1; draw(); return }
      if (shown && !frame) { last = 0; frame = requestAnimationFrame(step) }
    }
    wish.current.wake = wake
    const seen = new IntersectionObserver(([entry]) => { shown = entry.isIntersecting; if (shown) wake() })
    seen.observe(element)
    const size = new ResizeObserver(() => { draw(); wake() })
    size.observe(element)
    const themed = new MutationObserver(() => { draw(); wake() })
    themed.observe(document.documentElement, { attributeFilter: ['data-theme'] })
    // The ring notices a pointer that comes close.
    const host = element.closest('section') ?? element
    const near = (event: Event) => {
      const { clientX, clientY } = event as PointerEvent, box = element.getBoundingClientRect(), { x, y, radius, mode } = wish.current
      if (mode === 'line' || Math.hypot(clientX - box.left - box.width * x, clientY - box.top - box.height * y) > radius * 1.6) return
      touch = Math.min(1, touch + 0.06)
      wake()
    }
    const listens = follow && !still && matchMedia('(hover: hover)').matches
    if (listens) host.addEventListener('pointermove', near)
    return () => {
      cancelAnimationFrame(frame)
      seen.disconnect()
      size.disconnect()
      themed.disconnect()
      host.removeEventListener('pointermove', near)
      wish.current.wake = () => {}
    }
  }, [follow])
  return <canvas ref={canvas} aria-hidden className={`pointer-events-none ${className}`} />
}
