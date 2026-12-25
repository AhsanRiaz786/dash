// Which ball belongs to which kind of work, at the two sizes it is drawn for.
// Under the MIT licence, see packaging/licences/light-and-dots.txt.
import { paintFrame } from './core.mjs'
import { frameGlobe, frameRubik, frameWave } from './lattice.mjs'
import { frameBraid, frameOrbits, frameRibbon, frameWeb } from './strands.mjs'

const KINDS = {
    'working-64': [frameOrbits, 1.885, { orbitN: 12, ghostN: 40, ghostR: 0.9, ghostA: 0.5, particles: 3, partR: 1.2, partRDepth: 1.6, rsPow: 0.6, rMin: 0.3 }],
    'working-20': [frameOrbits, 3.9, { orbitN: 3, ghostN: 10, ghostR: 2.16, ghostA: 0.5, particles: 3, partR: 2.88, partRDepth: 3.84, rsPow: 0.6, rMin: 0.3 }],
    'searching-64': [frameGlobe, 2.015, { latRings: 11, lonDensity: 29, rBase: 0.69, rDepth: 1.955, rBoost: 1, inkFar: 0.62, inkSpan: 0.54, rsPow: 0.6, rMin: 0.3, scanMul: 4.08, dimBase: 0.45 }],
    'searching-20': [frameGlobe, 2.665, { latRings: 6, lonDensity: 14, rBase: 1.05, rDepth: 2.975, rBoost: 1, inkFar: 0.62, inkSpan: 0.54, rsPow: 0.6, rMin: 0.3, scanMul: 4.335, dimBase: 0.45 }],
    'solving-64': [frameRubik, 1.82, { latRings: 9, lonDensity: 24, moveCount: 14, rBase: 0.63, rDepth: 1.785, rActive: 0.315, inkFar: 0.62, inkSpan: 0.54, rsPow: 0.6, rMin: 0.3 }],
    'solving-20': [frameRubik, 1.95, { latRings: 4, lonDensity: 12, moveCount: 14, rBase: 1.14, rDepth: 3.23, rActive: 0.57, inkFar: 0.62, inkSpan: 0.54, rsPow: 0.6, rMin: 0.3 }],
    'listening-64': [frameWave, 4.388, { rings: 9, lonDensity: 23, rBase: 0.6, rDepth: 1.7, rsPow: 0.6, rMin: 0.3 }],
    'listening-20': [frameWave, 3.998, { rings: 5, lonDensity: 13, rBase: 0.96, rDepth: 2.72, rsPow: 0.6, rMin: 0.3 }],
    'connecting-64': [frameWeb, 3.315, { nodeN: 41, thr: 0.72, signals: 7, nodeR: 1.33, nodeRDepth: 1.71, lineW: 0.8, rsPow: 0.6, rMin: 0.3 }],
    'connecting-20': [frameWeb, 6.63, { nodeN: 8, thr: 0.72, signals: 1, nodeR: 2.128, nodeRDepth: 2.736, lineW: 0.8, rsPow: 0.6, rMin: 0.3 }],
    'weaving-64': [frameBraid, 1.625, { strandN: 26, turns: 3, ghostN: 75, rBase: 1.2, rDepth: 1.8, rsPow: 0.6, rMin: 0.3 }],
    'weaving-20': [frameBraid, 2.75, { strandN: 6, turns: 3, ghostN: 17, rBase: 1.632, rDepth: 2.448, rsPow: 0.6, rMin: 0.3 }],
    'composing-64': [frameRibbon, 2.34, { lanes: 3, segs: 44, ghostN: 38, rBase: 0.935, rDepth: 1.445, rsPow: 0.6, rMin: 0.3, spin: 0, bandMul: 3.9, wobMul: 1 }],
    'composing-20': [frameRibbon, 3.12, { lanes: 2, segs: 20, ghostN: 8, rBase: 1.1803, rDepth: 1.8241, rsPow: 0.6, rMin: 0.3, spin: 0, bandMul: 4.94, wobMul: 1 }],
    'breathing-64': [frameRibbon, 3.24, { lanes: 3, segs: 44, ghostN: 0, faceOn: 1, rBase: 1.0516, rDepth: 1.6252, rsPow: 0.6, rMin: 0.3, spin: 0, bandMul: 3.627, wobMul: 0.368 }],
    'breathing-20': [frameRibbon, 3.78, { lanes: 2, segs: 15, ghostN: 0, faceOn: 1, rBase: 1.7842, rDepth: 2.7574, rsPow: 0.6, rMin: 0.3, spin: 0, bandMul: 3.968, wobMul: 0.565 }]
}

const found = (kind, size) => KINDS[kind + (size > 40 ? '-64' : '-20')] || KINDS['working-20']

export function frame(kind, size, time) { const one = found(kind, size); return one[0](size > 40 ? 64 : 20, time, one[2]) }
export function speed(kind, size) { return found(kind, size)[1] }
export function paint(ctx, kind, size, seconds, dark, ink) {
    paintFrame(ctx, frame(kind, size, seconds ? seconds * speed(kind, size) : 0.6), dark, ink)
}
