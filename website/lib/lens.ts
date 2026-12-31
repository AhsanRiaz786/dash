/**
 * Real glass: what lies behind an element is bent at its edges, as a thick pane does.
 * A small picture says for every point how far to look aside. Browsers that can't do it show soft frosted glass instead (glass.css).
 */
const BEND = 26, PULL = 46      // how wide the bent edge is, and how far it reaches
let box: SVGSVGElement | undefined, count = 0
const NS = 'http://www.w3.org/2000/svg'
const can = () => 'userAgentData' in navigator && CSS.supports('backdrop-filter', 'url(#a)') && !matchMedia('(prefers-reduced-transparency: reduce)').matches

/** Half the size is enough: the picture holds nothing but soft slopes. */
function slopes(width: number, height: number, round: number) {
  const w = Math.max(2, Math.round(width / 2)), h = Math.max(2, Math.round(height / 2)), r = Math.min(round / 2, w / 2, h / 2), wide = Math.min(BEND / 2, h / 2)
  const canvas = document.createElement('canvas'), draw = canvas.getContext('2d')!
  canvas.width = w; canvas.height = h
  const image = draw.createImageData(w, h), data = image.data
  for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i += 4) {
    // How far this point is from the edge, and which way the edge lies.
    const px = x + 0.5 - w / 2, py = y + 0.5 - h / 2, qx = Math.abs(px) - w / 2 + r, qy = Math.abs(py) - h / 2 + r
    const ox = Math.max(qx, 0), oy = Math.max(qy, 0), far = Math.hypot(ox, oy), deep = r - far - Math.min(Math.max(qx, qy), 0)
    const nx = (far ? ox / far : qx > qy ? 1 : 0) * Math.sign(px), ny = (far ? oy / far : qx > qy ? 0 : 1) * Math.sign(py)
    const s = Math.max(0, 1 - deep / wide) ** 2 * 127
    data[i] = 128 - nx * s; data[i + 1] = 128 - ny * s; data[i + 2] = 128; data[i + 3] = 255
  }
  draw.putImageData(image, 0, 0)
  return canvas.toDataURL()
}

/** Use it as a ref: `<div ref={lens} className="glass">`. */
export function lens(element: HTMLElement | null) {
  if (!element || !can()) return
  if (!box) {
    box = document.createElementNS(NS, 'svg')
    box.setAttribute('aria-hidden', 'true')
    box.setAttribute('style', 'position:absolute;width:0;height:0;pointer-events:none')
    document.body.append(box)
  }
  const id = `lens-${++count}`, filter = document.createElementNS(NS, 'filter'), map = document.createElementNS(NS, 'feImage'), shift = document.createElementNS(NS, 'feDisplacementMap')
  const put = (on: Element, all: Record<string, string | number>) => Object.entries(all).forEach(([name, value]) => on.setAttribute(name, String(value)))
  put(filter, { id, x: 0, y: 0, width: '100%', height: '100%', 'color-interpolation-filters': 'sRGB' })
  put(map, { x: 0, y: 0, preserveAspectRatio: 'none', result: 'map' })
  put(shift, { in: 'SourceGraphic', in2: 'map', scale: PULL, xChannelSelector: 'R', yChannelSelector: 'G' })
  filter.append(map, shift); box.append(filter)
  let timer = 0, was = ''
  const fit = () => {
    const { offsetWidth: width, offsetHeight: height } = element, size = `${width} ${height}`
    if (!width || !height || size === was) return
    put(map, { width, height })
    clearTimeout(timer)
    const make = () => { put(map, { href: slopes(width, height, parseFloat(getComputedStyle(element).borderTopLeftRadius) || 0) }); element.style.setProperty('--lens', `url(#${id})`); element.dataset.lens = '' }
    // While it changes its size the old picture stretches along.
    if (was) timer = window.setTimeout(make, 90); else make()
    was = size
  }
  const watch = new ResizeObserver(fit)
  watch.observe(element); fit()
  return () => { watch.disconnect(); clearTimeout(timer); filter.remove(); delete element.dataset.lens; element.style.removeProperty('--lens') }
}
