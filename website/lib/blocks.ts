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

const DAY = [[255, 240, 226], [255, 199, 159], [255, 141, 79]]
/** Breaks a picture on the bright ground into larger and larger dots, drains it of its colour, and leaves a white shape on black. It goes in jumps. */
export function melt(sheet: HTMLCanvasElement, picture: HTMLCanvasElement, dot: number, done: () => void) {
  const wide = sheet.clientWidth, high = sheet.clientHeight, c = sheet.getContext('2d', { willReadFrequently: true })!, STEPS: [size: number, grey: number, night: number][] = [[0.45, 0, 0.1], [0.75, 0.15, 0.3], [1.15, 0.45, 0.55], [1.6, 0.8, 0.8], [1.25, 1, 0.94], [1, 1, 1], [1, 1, 1]]
  let at = 0, timer = 0
  const next = () => {
    if (at === STEPS.length) { done(); requestAnimationFrame(() => c.clearRect(0, 0, sheet.width, sheet.height)); return }
    const [size, grey, night] = STEPS[at], last = night === 1, w = sheet.width = Math.ceil(wide / (dot * size)), h = sheet.height = Math.ceil(high / (dot * size)), far = Math.hypot(w / 2, h * 0.6)
    c.imageSmoothingQuality = 'high'; c.drawImage(picture, 0, 0, w, h)
    const all = c.getImageData(0, 0, w, h), d = all.data
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4, solid = d[i + 3] / 255, light = (d[i] * 0.3 + d[i + 1] * 0.59 + d[i + 2] * 0.11), t = Math.hypot(x - w / 2, y - h * 0.4) / far, [from, to] = t < 0.42 ? [DAY[0], DAY[1]] : [DAY[1], DAY[2]], k = t < 0.42 ? t / 0.42 : Math.min(1, (t - 0.42) / 0.58)
      for (let n = 0; n < 3; n++) {
        const back = (from[n] + (to[n] - from[n]) * k) * (1 - night), own = last ? (light > 92 ? 255 : 0) : d[i + n] + (light * 1.12 - d[i + n]) * grey
        d[i + n] = last ? (solid > 0.5 ? own : 0) : back + (own - back) * solid
      }
      d[i + 3] = 255
    }
    c.putImageData(all, 0, 0)
    at++; timer = window.setTimeout(next, last ? 170 : 105)
  }
  next()
  return () => { clearTimeout(timer); c.clearRect(0, 0, sheet.width, sheet.height) }
}
