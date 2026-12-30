/** Covers the screen in black that falls apart in blocks, from the middle to the sides. Gives back a way to stop it. */
export function fallApart(sheet: HTMLCanvasElement, long: number, done: () => void) {
  const size = Math.max(22, Math.round(innerWidth / 34)), w = sheet.width = Math.ceil(innerWidth / size), h = sheet.height = Math.ceil(innerHeight / size), c = sheet.getContext('2d')!, from = performance.now()
  const goes = Float32Array.from({ length: w * h }, (_, i) => 0.62 * Math.hypot((i % w) / w - 0.5, Math.floor(i / w) / h - 0.5) / 0.71 + Math.random() * 0.38)
  c.fillRect(0, 0, w, h)
  let frame = requestAnimationFrame(function fall(now) {
    const t = (now - from) / long
    goes.forEach((at, i) => { if (t > at) c.clearRect(i % w, Math.floor(i / w), 1, 1) })
    if (t < 1.02) frame = requestAnimationFrame(fall); else done()
  })
  return () => { cancelAnimationFrame(frame); c.clearRect(0, 0, w, h) }
}
