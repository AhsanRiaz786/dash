'use client'
import { useEffect, useRef } from 'react'
import { colour, onTheme, program, whileSeen } from '@/lib/draw'
import { isStill } from '@/lib/motion'
import { SHAPES, type Paint, type Shape } from '@/lib/shapes'

const COUNT = 6500, HOLD = 2.7, TURN = 1.5
const MOVE = `in vec2 a, b; in vec4 r; uniform float at, now, size; uniform vec2 hand; uniform float near; out float hue;
  void main(){
    float k = smoothstep(0., 1., clamp(at * 1.55 - r.x * .55, 0., 1.)), way = sin(k * 3.14159), turn = r.y * 6.2832 + now * .4;
    vec2 p = mix(a, b, k) + vec2(cos(turn), sin(turn * 1.3)) * (way * (.12 + r.z * .5) + .006);
    p.y += way * (r.w - .3) * .34;
    vec2 d = p - hand; float push = near * exp(-dot(d, d) * 16.);
    p += normalize(d + 1e-4) * push * .3 + vec2(-d.y, d.x) * push * .9;
    hue = r.w; gl_Position = vec4(p * .8, 0, 1); gl_PointSize = size * (.7 + r.z * r.z * 2.1) * (1. + push);
  }`
const DOT = `in float hue; out vec4 o; uniform vec3 one, two; void main(){ float d = length(gl_PointCoord - .5), m = smoothstep(.5, .34, d); o = vec4(mix(one, two, step(.8, hue)), 1) * m; }`

/** Places inside a shape, as many as there are grains. */
function places(paint: Paint) {
  const side = 400, c = Object.assign(document.createElement('canvas'), { width: side, height: side }).getContext('2d', { willReadFrequently: true })!
  c.fillStyle = c.strokeStyle = '#fff'; c.lineCap = c.lineJoin = 'round'
  paint(c)
  const { data } = c.getImageData(0, 0, side, side), all: number[] = [], out = new Float32Array(COUNT * 2)
  for (let i = 3; i < data.length; i += 4) if (data[i] > 128) all.push((i - 3) / 4)
  for (let i = 0; i < COUNT; i++) {
    const spot = all[Math.floor(Math.random() * all.length)]
    out[i * 2] = ((spot % side) + Math.random()) / side * 2 - 1
    out[i * 2 + 1] = 1 - (Math.floor(spot / side) + Math.random()) / side * 2
  }
  return out
}

/** Dust that becomes one picture after the other, and gives way to the pointer. */
export function Dust({ shape, className = '' }: { shape: Shape; className?: string }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const canvas = ref.current!, gl = canvas.getContext('webgl2', { alpha: true, antialias: false, depth: false, powerPreference: 'low-power' })
    const use = gl && program(gl, MOVE, DOT)
    if (!gl || !use) return
    let over = false, stop = () => {}
    const still = isStill(), tidy: (() => void)[] = []
    // The letters are drawn in the font of the page, so it has to be there first.
    void document.fonts.load('600 100px "Host Grotesk Variable"').catch(() => {}).then(() => {
      if (over) return
      const all = (SHAPES[shape] as Paint[]).map(places), fill = (name: string, data: Float32Array, wide: number) => {
        const store = gl.createBuffer(), at = gl.getAttribLocation(use.made, name)
        const put = (to: Float32Array) => { gl.bindBuffer(gl.ARRAY_BUFFER, store); gl.bufferData(gl.ARRAY_BUFFER, to, gl.DYNAMIC_DRAW); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, wide, gl.FLOAT, false, 0, 0) }
        put(data)
        return put
      }
      const cloud = Float32Array.from({ length: COUNT * 2 }, () => (Math.random() * 2 - 1) * 1.2)
      gl.useProgram(use.made)
      const from = fill('a', still ? all[all.length - 1] : cloud, 2), to = fill('b', still ? all[all.length - 1] : all[0], 2)
      fill('r', Float32Array.from({ length: COUNT * 4 }, Math.random), 4)
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA)
      const paint = () => { gl.uniform3f(use.at('one'), ...colour(canvas, '--dust')); gl.uniform3f(use.at('two'), ...colour(canvas, '--dust-two')) }
      const fit = () => { const sharp = Math.min(2, devicePixelRatio), side = Math.round(canvas.clientWidth * sharp); canvas.width = canvas.height = side; gl.viewport(0, 0, side, side); gl.uniform1f(use.at('size'), Math.max(1.5, side / 230)) }
      paint(); fit()
      let hand = [9, 9], near = 0, goal = 0, n = 0, begun = -1
      const draw = (now: number, since = 0) => {
        if (gl.isContextLost()) return
        if (begun < 0) begun = now
        let share = (now - begun) / TURN
        if (share > 1 + HOLD / TURN && !still) { from(all[n]); n = (n + 1) % all.length; to(all[n]); begun = now; share = 0 }
        near += (goal - near) * Math.min(1, since * 7)
        gl.uniform1f(use.at('at'), still ? 1 : Math.min(1, share)); gl.uniform1f(use.at('now'), still ? 0 : now)
        gl.uniform2f(use.at('hand'), hand[0], hand[1]); gl.uniform1f(use.at('near'), near)
        gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArrays(gl.POINTS, 0, COUNT)
      }
      const move = (event: PointerEvent) => { const box = canvas.getBoundingClientRect(), x = (event.clientX - box.left) / box.width, y = (event.clientY - box.top) / box.height; goal = x > -0.1 && x < 1.1 && y > -0.1 && y < 1.1 ? 1 : 0; if (goal) hand = [(x * 2 - 1) / 0.8, (1 - y * 2) / 0.8] }
      const sized = new ResizeObserver(() => { fit(); if (still) draw(0) })
      sized.observe(canvas)
      tidy.push(() => sized.disconnect(), onTheme(() => { paint(); if (still) draw(0) }))
      if (still) return draw(0)
      addEventListener('pointermove', move, { passive: true })
      tidy.push(() => removeEventListener('pointermove', move))
      stop = whileSeen(canvas, draw)
    })
    return () => { over = true; stop(); tidy.forEach(run => run()) }
  }, [shape])
  return <canvas ref={ref} aria-hidden className={`dust ${className}`} />
}
