'use client'

/** Runs a picture only while it is on the screen and the tab is in front. The first number is seconds, the second the time since the last picture. */
export function whileSeen(element: Element, draw: (now: number, since: number) => void) {
  let frame = 0, last = 0, seen = false
  const step = (now: number) => { frame = requestAnimationFrame(step); draw(now / 1000, Math.min(0.05, (now - last) / 1000)); last = now }
  const decide = () => {
    cancelAnimationFrame(frame)
    if (seen && !document.hidden) { last = performance.now(); frame = requestAnimationFrame(step) }
  }
  const watch = new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; decide() }, { rootMargin: '80px' })
  watch.observe(element)
  document.addEventListener('visibilitychange', decide)
  return () => { watch.disconnect(); cancelAnimationFrame(frame); document.removeEventListener('visibilitychange', decide) }
}

/** Builds one program for the graphics card, or nothing if the computer can't. */
export function program(gl: WebGL2RenderingContext, vertex: string, fragment: string) {
  const made = gl.createProgram()!
  for (const [kind, text] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]] as const) {
    const part = gl.createShader(kind)!
    gl.shaderSource(part, `#version 300 es\nprecision highp float;\n${text}`)
    gl.compileShader(part)
    gl.attachShader(made, part)
  }
  gl.linkProgram(made)
  if (!gl.getProgramParameter(made, gl.LINK_STATUS)) return
  const places = new Map<string, WebGLUniformLocation | null>()
  const at = (name: string) => { if (!places.has(name)) places.set(name, gl.getUniformLocation(made, name)); return places.get(name)! }
  return { made, at }
}

const brush = () => document.createElement('canvas').getContext('2d', { willReadFrequently: true })!
let pot: CanvasRenderingContext2D | undefined
/** A colour of the theme as three numbers from 0 to 1. */
export function colour(element: Element, name: string): [number, number, number] {
  pot ??= brush()
  pot.canvas.width = pot.canvas.height = 1
  pot.fillStyle = getComputedStyle(element).getPropertyValue(name).trim() || '#ff6a2b'
  pot.fillRect(0, 0, 1, 1)
  const [r, g, b] = pot.getImageData(0, 0, 1, 1).data
  return [r / 255, g / 255, b / 255]
}
/** Tells when the theme changes, so that a picture can take the new colours. */
export function onTheme(tell: () => void) {
  const watch = new MutationObserver(tell)
  watch.observe(document.documentElement, { attributeFilter: ['data-theme'] })
  return () => watch.disconnect()
}
