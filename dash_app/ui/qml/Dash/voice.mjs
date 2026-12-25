// How the light follows a voice: a noise gate, soft saturation, a fast and a slow envelope,
// and the clocks that motion runs on. Parts are under the MIT licence, see the licence file.

const TAU = Math.PI * 2, SPIN = 2.1, SETTLE_MAX = 0.3, SOFT_ATTACK = 0.35, SOFT_RELEASE = 0.9
const one = v => v < 0 ? 0 : v > 1 ? 1 : v

export function shape(raw, threshold) {
    if (raw <= threshold) return 0
    const t = (raw - threshold) / Math.max(0.001, 1 - threshold)
    return one((1 - Math.exp(-3 * t)) / (1 - Math.exp(-3)))
}

// Fast up, slow down.
export function follow(prev, target, dt, attack, release) {
    return prev + (target - prev) * (1 - Math.exp(-dt / Math.max(0.001, target > prev ? attack : release)))
}

function hash(a, b) {
    const h = Math.sin(a * 12.9898 + b * 78.233) * 43758.5453
    return h - Math.floor(h)
}
const sinc = a => a < 1e-6 ? 1 : Math.sin(a) / a

// The six rings: where each one leans, and what their shared bend leaves over as size and shift.
export class Rings {
    constructor() {
        this.clock = 0; this.t = 0; this.drive = 0; this.level = 0; this.bands = [0, 0, 0]
        this.heard = 0; this.proc = 0; this.spin = 0
        this.out = { level: 0, bands: [0, 0, 0], soft: 0, softBands: [0, 0, 0] }
    }

    get quiet() { return this.proc < 0.004 && this.level < 0.004 && this.heard < 0.004 && this.out.soft < 0.104 }

    // `level` is 0 to 1. `hears` is false while nothing listens, `works` while an answer is made.
    step(dt, level, hears, works, still) {
        const raw = hears ? one(level) * 0.85 : 0, threshold = 0.04, attack = 0.06, release = 0.32
        const p = this.proc = follow(this.proc, works ? 1 : 0, dt, 0.35, 0.5)
        const pace = 0.4 + 0.6 * Math.min(1, Math.max(this.heard * 2.5, p)), rate = 1.6
        const given = [raw, raw * (0.72 + 0.28 * Math.sin(this.clock * 2.3)), raw * (0.6 + 0.4 * Math.sin(this.clock * 3.7 + 2))]
        if (!still) { this.clock += dt; this.t += dt * rate * pace * (1 + 0.5 * p) }
        this.level = follow(this.level, shape(raw, threshold), dt, attack, release)
        this.heard = follow(this.heard, this.level, dt, SOFT_ATTACK, SOFT_RELEASE)
        for (let b = 0; b < 3; b++) this.bands[b] = follow(this.bands[b], shape(given[b], threshold * 0.6), dt, attack, release * 1.15)
        // A slow breath under the voice, gone while an answer is made.
        const breathe = still ? 0.5 : 0.5 + 0.5 * Math.sin(TAU * this.clock / 6)
        const lift = 0.1 * breathe * (1 - p), out = this.out
        out.level = this.level + (1 - this.level) * lift
        for (let b = 0; b < 3; b++) out.bands[b] = this.bands[b] + (1 - this.bands[b]) * lift * 0.6
        out.soft = follow(out.soft, out.level, dt, SOFT_ATTACK, SOFT_RELEASE)
        for (let b = 0; b < 3; b++) out.softBands[b] = follow(out.softBands[b], out.bands[b], dt, SOFT_ATTACK, SOFT_RELEASE)
        if (still) return
        this.drive += dt * rate * (pace + 1.8 * this.level + 1.3 * p)
        const home = Math.ceil(this.spin / TAU - 1e-6) * TAU
        this.spin += dt * (SPIN * rate * p + Math.min(SETTLE_MAX, (home - this.spin) * 0.6) * (1 - p))
    }

    // Everything the shader needs for one picture.
    frame(half) {
        const v = this.out, t = this.t, T = this.drive, P = this.proc, voice = 0.5 * v.level + 0.5 * v.soft
        const R = half * 0.56 * (1 + 0.17 * v.soft) * (1 - 0.06 * P)
        const lobe = 0.02 + (0.14 * v.softBands[0] + 0.06 * v.level) * 1.45
        const fine = 0.01 + (0.07 * v.softBands[1] + 0.03 * v.bands[2]) * 1.45
        const k = 1 / 1.75, p1 = 0.9 * T, p2 = -0.7 * T + 1.3, p3 = 2.1 * T, p4 = -1.6 * T
        const own = lobe * (0.55 * Math.sin(p1) * sinc(Math.hypot(2.1, 1.3) * k) + 0.45 * Math.sin(p2) * sinc(Math.hypot(1.9, 1.7) * k))
            + fine * 0.5 * (Math.cos(p3 - p4) * sinc(Math.hypot(1.4, 3.7, 3.1) * k) - Math.cos(p3 + p4) * sinc(Math.hypot(7.2, 3.7, 3.1) * k))
        const field = (x, y, z) => {
            x *= k; y *= k; z *= k
            return lobe * (0.55 * Math.sin(2.1 * x + 1.3 * y + p1) + 0.45 * Math.sin(1.7 * z - 1.9 * y + p2))
                + fine * Math.sin(4.3 * x - 3.1 * z + p3) * Math.sin(3.7 * y + 2.9 * x + p4) - own
        }
        const normals = [], seen = []
        let sum = 0
        for (let n = 0; n < 6; n++) {
            const way = n % 2 ? 1 : -1
            const lean = Math.max(0.02, 0.91 * (0.2 + 0.8 * hash(n, 3.1)) + 0.03 * Math.sin(t * 0.27 + n * 1.3) + 0.08 * Math.sin(T * 0.35 + n * 1.7))
            const dir = hash(n, 7.7) * TAU + t * 0.05 * way + T * 0.16 * (0.5 + hash(n, 2.1)) * way
            const nx = Math.sin(lean) * Math.cos(dir), ny = Math.sin(lean) * Math.sin(dir), nz = Math.cos(lean)
            normals.push([nx, ny, nz])
            const ul = Math.hypot(nx, nz), ux = nz / ul, uz = -nx / ul, vx = ny * uz, vy = nz * ux - nx * uz, vz = -ny * ux
            for (let i = 0; i < 40; i++) {
                const c = Math.cos(i / 40 * TAU), s = Math.sin(i / 40 * TAU), x = ux * c + vx * s, y = vy * s
                const f = field(x, y, uz * c + vz * s), l = Math.hypot(x, y) || 1
                seen.push([f, x / l, y / l]); sum += f
            }
        }
        const mean = sum / seen.length
        let c1 = 0, s1 = 0
        for (const [f, x, y] of seen) { c1 += (f - mean) * x; s1 += (f - mean) * y }
        const at = 2.3 + 0.25 * Math.sin(t * 0.21) + 2 * this.spin
        return {
            normals, waves: [p1, p2, p3, p4], bend: [lobe, fine, own + mean, k], shift: [2 * c1 / seen.length, 2 * s1 / seen.length], radius: R,
            line: Math.max(0.6, 1.85 * Math.sqrt(half / 100)),
            angle: -Math.PI / 2 - 0.35 + 0.5 * Math.sin(t * 0.07) + 0.4 * Math.sin(T * 0.2) + this.spin,
            intensity: (0.62 + 0.55 * voice + 0.5 * P) * 0.78, halo: 0.5 * (1 + 0.6 * P),
            spot: [Math.cos(at) * R, Math.sin(at) * R, R * (0.5 + 0.25 * P), (0.5 + 0.35 * voice + 0.4 * P) * 1.4],
            fringe: 0.016 + 0.012 * voice
        }
    }
}

const LOBES = [[0, 74, 46, 0], [-36, 54, 40, 1], [36, 54, 40, 1], [-72, 48, 32, 2], [72, 48, 32, 2], [-108, 42, 26, 1], [108, 42, 26, 1]]
const FIELD = { scale: 1, glowSize: 1, stroke: 1, inner: 1, idle: 0.18, reach: 1.2, spread: 1.05, flow: 48, bend: 60, bandStrength: 1.55, bandWidth: 2.15, bandCurve: 1.75,
    bandSpread: 0.87, bandOffset: -27, tail: 0.59, over: 15, warp: 0.62, detail: 2.3, glowWidth: 0.65, glowHeight: 1.25, spacing: 0.85, rangeWidth: 0.75, rangeHeight: 1,
    softness: 1.07, core: 1, wash: 0, strokeScale: 1, innerScale: 1, bloomScale: 1, bloomHeight: 1, bright: 1.15, vivid: 1.2 }
const SMALL = { scale: 0.45, glowSize: 0.95, stroke: 1.2, inner: 0.85, reach: 1.35, spread: 1.1, flow: 0, bend: 23, bandWidth: 1.85, bandCurve: 1.95, bandSpread: 0.38, bandOffset: -16,
    tail: 0, warp: 0.45, detail: 3, glowHeight: 0.95, spacing: 0.45, rangeWidth: 0.8, rangeHeight: 0.7, softness: 0.88, core: 0.25, strokeScale: 1.25, innerScale: 0.95,
    bloomScale: 1.05, bloomHeight: 2.25, bright: 1.35, vivid: 1.5 }
const SCALED = ["flow", "bend", "bandWidth", "bandOffset", "over", "glowWidth", "glowHeight", "spacing", "rangeWidth", "rangeHeight", "core", "glowSize"]

function tuned(small, dark) {
    const g = Object.assign({}, FIELD, small ? SMALL : {})
    if (!dark) Object.assign(g, small ? { bandStrength: 2, wash: 1.8 } : { reach: 1.8, spread: 0.8, wash: 1.8, bandStrength: 1.7 }, { bright: 0.95, vivid: 1.6 })
    for (const key of SCALED) g[key] *= g.scale
    return g
}

// The colour change of a turned, brightened and more vivid light, as the rows of a matrix.
export function tone(degrees, bright, vivid) {
    const c = Math.cos(degrees * Math.PI / 180), s = Math.sin(degrees * Math.PI / 180), R = 0.213, G = 0.715, B = 0.072, v = vivid
    const turn = [[R + c * (1 - R) - s * R, G - c * G - s * G, B - c * B + s * (1 - B)], [R - c * R + s * 0.143, G + c * (1 - G) + s * 0.14, B - c * B - s * 0.283],
        [R - c * R - s * (1 - R), G - c * G + s * G, B + c * (1 - B) + s * B]]
    const more = [[R + (1 - R) * v, G - G * v, B - B * v], [R - R * v, G + (1 - G) * v, B - B * v], [R - R * v, G - G * v, B + (1 - B) * v]]
    return more.map(row => [0, 1, 2].map(k => bright * (row[0] * turn[0][k] + row[1] * turn[1][k] + row[2] * turn[2][k])))
}
export const swing = phase => (1 - Math.cos(TAU * phase)) / 2

// The light along the lower edge of a field: seven colours that rise and flow with a voice, and the bright band above them.
export class Field {
    constructor(small, dark) { this.level = 0; this.bands = [0, 0, 0]; this.phase = 0; this.t = 0; this.tune(small, dark) }
    tune(small, dark) { this.g = tuned(small, dark); this.dark = dark }

    step(dt, level, still) {
        const g = this.g, raw = one(level), threshold = 0.015
        this.t += dt
        const given = [raw, raw * (0.72 + 0.28 * Math.sin(this.t * 9.1)), raw * (0.6 + 0.4 * Math.sin(this.t * 13.7 + 2))]
        this.level = follow(this.level, shape(raw, threshold), dt, 0.325, 0.86)
        for (let b = 0; b < 3; b++) this.bands[b] = follow(this.bands[b], shape(given[b], threshold * 0.6), dt, 0.325, 0.86 * 1.15)
        this.eff = this.level + (1 - this.level) * g.idle * (still ? 0.5 : 0.5 + 0.5 * Math.sin(TAU * this.t / 5.2))
        const span = 36 * 7 * g.spacing
        if (g.flow && !still) this.phase = (this.phase + g.flow * this.eff * dt) % span
        this.still = still
    }

    frame(wide, tall) {
        const g = this.g, eff = this.eff, h = 0.5 + g.reach * eff, w = 0.85 + g.spread * eff, glow = 0.15 + 0.85 * eff, lift = g.bend * eff, span = 36 * 7 * g.spacing
        const power = this.dark ? 1 : 0.8, share = this.dark ? [0.47, 1.16, 0.89] : [0.85, 1.2, 0.5], half = 170 * g.rangeWidth * w
        const lobes = LOBES.map(([x, , , band]) => {
            const at = ((x * g.spacing + this.phase + span / 2) % span + span) % span - span / 2, edge = at / (span / 2 + 4)
            return [at * w, (0.6 + 0.7 * this.bands[band]) * Math.max(0, 1 - edge * edge)]
        })
        const split = 0.89 * (0.35 + 0.65 * this.level), boost = Math.max(0, g.wash - 1), fade = Math.min(0.95, 0.7 * g.softness)
        return {
            lobes,
            inner: [g.glowWidth * 0.9 * g.innerScale * w, g.glowHeight * 0.9 * g.innerScale * h, Math.min(1, glow * power * share[0] * g.inner), fade],
            stroke: [g.glowWidth * g.strokeScale * w, g.glowHeight * g.strokeScale * h, Math.min(1, glow * power * share[1] * g.stroke), g.core],
            bloom: [g.glowWidth * 1.15 * g.bloomScale * w, g.glowHeight * 1.5 * g.bloomScale * g.bloomHeight * h, Math.min(1, glow * power * share[2]), Math.min(0.95, fade + 0.02)],
            range: [g.rangeWidth * w, g.rangeHeight * h, lift, 10 * g.glowSize],
            band: [half, Math.min(tall * 0.82 * Math.min(1, g.scale), (64 * g.rangeHeight * h + lift) * 0.35), tall - g.bandOffset, g.bandCurve],
            bell: [g.bandSpread, g.tail, g.over, Math.min(1, 0.6 * g.bandStrength * (g.bend > 0 ? Math.min(1, eff) : 0)) * (this.dark ? 0.42 : 0.4) * power],
            line: [14 * g.bandWidth * (1 + 0.35 * this.level), 1.75 * g.bandWidth, 4 * split * g.scale, (4 + 12 * split) * g.scale],
            wash: g.wash ? [120 * (1 + 0.3 * boost) * g.scale * w, 70 * (1 + 0.3 * boost) * g.scale * h + lift, Math.min(1, glow * (1.6 + 1.4 * boost)), boost] : [1, 1, 0, 0],
            warp: [this.still ? 0 : g.warp * 120 * g.scale * (0.15 + 0.85 * eff), g.detail / g.scale, this.t, w * g.core * (this.dark ? 30 : 40)],
            tone: tone(this.still ? 0 : this.dark ? -24 + 48 * swing(this.t / 12) : 5 - 40 + 80 * swing(this.t / 8.5), g.bright, g.vivid),
            high: 30 * g.core * h
        }
    }
}

// Where the light of a field is after `t` seconds: place, width, height, strength, and two slow beats.
function sample(table, p, eased) {
    for (let i = 1; i < table.length; i++) {
        if (p > table[i][0]) continue
        let f = (p - table[i - 1][0]) / (table[i][0] - table[i - 1][0])
        if (eased) { let lo = 0, hi = 1, u = f; for (let n = 0; n < 12; n++) { const m = 1 - u; if (1.26 * m * m * u + 1.74 * m * u * u + u * u * u < f) lo = u; else hi = u; u = (lo + hi) / 2 } f = u * u * (3 - 2 * u) }
        return table[i - 1][1] + (table[i][1] - table[i - 1][1]) * f
    }
    return table[table.length - 1][1]
}
const PLACE = [[0, 0.06], [10, 0.15], [20, 0.25], [30, 0.35], [40, 0.44], [50, 0.5], [60, 0.56], [70, 0.65], [80, 0.75], [90, 0.85], [100, 0.94]]
const WIDE = [[0, 0.5], [10, 0.8], [20, 1.1], [30, 1.3], [40, 1.45], [50, 1.5], [60, 1.45], [70, 1.3], [80, 1.1], [90, 0.8], [100, 0.5]]
const TALL = [[0, 0.8], [25, 1.25], [55, 0.85], [80, 1.3], [100, 0.8]], SEEN = [[0, 0], [12.5, 0], [32.5, 1], [67.5, 1], [87.5, 0], [100, 0]]
const BEAT = [[0, 0.8], [25, 1.3], [50, 0.9], [75, 1.4], [100, 0.8]], SLOW = [[0, 1.2], [25, 0.7], [50, 1.4], [75, 0.8], [100, 1.2]]
export function passing(t) {
    const at = scale => (t / (3.1 * scale)) % 1 * 100
    return [sample(PLACE, at(1)), sample(WIDE, at(1)), sample(TALL, at(1.3), true), sample(SEEN, at(1)), sample(BEAT, at(1.33), true), sample(SLOW, at(1.7), true)]
}
