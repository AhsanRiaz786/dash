// Balls made of paths: working (orbits), connecting (a web), weaving (three strands), composing (a band) and breathing (a ring).
// Under the MIT licence, see packaging/licences/light-and-dots.txt.
import { fibDir, finalizeFrame, frac, hashD, lerp, makeProj, radiusScale, vnoise } from './core.mjs'

export const frameOrbits = (size, t, o) => {
    var _a, _b, _c, _d, _e, _f, _g, _h;
    const cx = size / 2;
    const cy = size / 2;
    const R = (size / 2) * 0.82;
    const pt = makeProj(t * 0.12, 0.3, cx, cy, 1);
    const rs = radiusScale(size, (_a = o.rsPow) !== null && _a !== void 0 ? _a : 0.6);
    const dots = [];
    const orbitN = (_b = o.orbitN) !== null && _b !== void 0 ? _b : 12;
    const ghostN = (_c = o.ghostN) !== null && _c !== void 0 ? _c : 40;
    const particles = (_d = o.particles) !== null && _d !== void 0 ? _d : 3;
    for (let orb = 0; orb < orbitN; orb++) {
        const h1 = hashD(orb, 1.7);
        const h2 = hashD(orb, 5.2);
        const h3 = hashD(orb, 8.9);
        const ro = R * (0.45 + 0.52 * h1);
        const th = h1 * 2 * Math.PI;
        const phi = Math.acos(2 * h2 - 1);
        const nx = Math.sin(phi) * Math.cos(th);
        const ny = Math.cos(phi);
        const nz = Math.sin(phi) * Math.sin(th);
        let ux = -ny;
        let uy = nx;
        const uz = 0;
        const ul = Math.max(1e-6, Math.sqrt(ux * ux + uy * uy));
        ux /= ul;
        uy /= ul;
        const vx = ny * uz - nz * uy;
        const vy = nz * ux - nx * uz;
        const vz = nx * uy - ny * ux;
        const speed = (0.25 + 0.55 * h3) * (h3 > 0.5 ? 1 : -1);
        for (let k = 0; k < ghostN; k++) {
            const a = (k / ghostN) * 2 * Math.PI;
            const [px, py, z] = pt((ux * Math.cos(a) + vx * Math.sin(a)) * ro, (uy * Math.cos(a) + vy * Math.sin(a)) * ro, (uz * Math.cos(a) + vz * Math.sin(a)) * ro);
            const depth = (z / ro + 1) / 2;
            dots.push({
                x: px,
                y: py,
                z,
                r: ((_e = o.ghostR) !== null && _e !== void 0 ? _e : 0.9) * rs,
                white: 0.72,
                a: ((_f = o.ghostA) !== null && _f !== void 0 ? _f : 0.5) * (0.4 + 0.6 * depth)
            });
        }
        for (let m = 0; m < particles; m++) {
            const a = t * speed + (m / particles) * 2 * Math.PI + h2 * 6;
            const [px, py, z] = pt((ux * Math.cos(a) + vx * Math.sin(a)) * ro, (uy * Math.cos(a) + vy * Math.sin(a)) * ro, (uz * Math.cos(a) + vz * Math.sin(a)) * ro);
            const depth = (z / ro + 1) / 2;
            dots.push({
                x: px,
                y: py,
                z,
                r: (((_g = o.partR) !== null && _g !== void 0 ? _g : 1.2) + ((_h = o.partRDepth) !== null && _h !== void 0 ? _h : 1.6) * depth) * rs,
                white: 0.3 - 0.22 * depth
            });
        }
    }
    return finalizeFrame(dots, [], o.rMin);
};
export const frameWeb = (size, t, o) => {
    var _a, _b, _c, _d, _e, _f, _g, _h;
    const cx = size / 2;
    const cy = size / 2;
    const R = (size / 2) * 0.8 * ((_a = o.spread) !== null && _a !== void 0 ? _a : 1);
    const pt = makeProj(t * 0.12, 0.32, cx, cy, R);
    const rs = radiusScale(size, (_b = o.rsPow) !== null && _b !== void 0 ? _b : 0.6);
    const nodeN = (_c = o.nodeN) !== null && _c !== void 0 ? _c : 30;
    const thr = (_d = o.thr) !== null && _d !== void 0 ? _d : 0.72;
    const nodeR = (_e = o.nodeR) !== null && _e !== void 0 ? _e : 1.4;
    const nodeRDepth = (_f = o.nodeRDepth) !== null && _f !== void 0 ? _f : 1.8;
    const nodes = [];
    for (let i = 0; i < nodeN; i++) {
        const d = fibDir(i, nodeN);
        const x = d[0] + 0.3 * (vnoise(i * 0.31 + 9, t * 0.24) - 0.5) * 2;
        const y = d[1] + 0.3 * (vnoise(i * 0.53 + 27, t * 0.21) - 0.5) * 2;
        const z = d[2] + 0.3 * (vnoise(i * 0.77 + 55, t * 0.27) - 0.5) * 2;
        const l = Math.sqrt(x * x + y * y + z * z);
        nodes.push([x / l, y / l, z / l]);
    }
    const lines = [];
    const dots = [];
    for (let i = 0; i < nodeN; i++) {
        for (let j = i + 1; j < nodeN; j++) {
            const dx = nodes[i][0] - nodes[j][0];
            const dy = nodes[i][1] - nodes[j][1];
            const dz = nodes[i][2] - nodes[j][2];
            const dist = Math.sqrt(dx * dx + dy * dy + dz * dz);
            if (dist >= thr)
                continue;
            const [x1, y1, z1] = pt(nodes[i][0], nodes[i][1], nodes[i][2]);
            const [x2, y2, z2] = pt(nodes[j][0], nodes[j][1], nodes[j][2]);
            const depth = ((z1 + z2) / 2 + 1) / 2;
            lines.push({
                x1,
                y1,
                x2,
                y2,
                white: 0.42,
                a: (1 - dist / thr) * (0.3 + 0.55 * depth),
                w: Math.max(0.6, ((_g = o.lineW) !== null && _g !== void 0 ? _g : 0.8) * rs)
            });
        }
    }
    for (let i = 0; i < nodeN; i++) {
        const [px, py, z] = pt(nodes[i][0], nodes[i][1], nodes[i][2]);
        const depth = (z + 1) / 2;
        const pulse = 1 + 0.25 * Math.sin(t * 1.4 + i * 2.7);
        dots.push({
            x: px,
            y: py,
            z,
            r: (nodeR + nodeRDepth * depth) * pulse * rs,
            white: 0.55 - 0.45 * depth
        });
    }
    const signals = (_h = o.signals) !== null && _h !== void 0 ? _h : 5;
    for (let s = 0; s < signals; s++) {
        const seg = Math.floor(t * 0.55 + s * 7.31);
        const a = Math.floor(hashD(seg, s * 3.1 + 1.7) * nodeN);
        const b = Math.floor(hashD(seg, s * 5.7 + 4.2) * nodeN);
        if (a === b)
            continue;
        const f = frac(t * 0.55 + s * 7.31);
        const x = lerp(nodes[a][0], nodes[b][0], f);
        const y = lerp(nodes[a][1], nodes[b][1], f);
        const z = lerp(nodes[a][2], nodes[b][2], f);
        const l = Math.max(1e-6, Math.sqrt(x * x + y * y + z * z));
        const [px, py, zr] = pt(x / l, y / l, z / l);
        const depth = (zr + 1) / 2;
        dots.push({
            x: px,
            y: py,
            z: zr,
            r: (nodeR * 1.5 + nodeRDepth * depth) * rs,
            white: 0.05,
            a: 0.5 + 0.5 * depth
        });
    }
    return finalizeFrame(dots, lines, o.rMin);
};
export const frameBraid = (size, t, o) => {
    var _a, _b, _c, _d, _e, _f;
    const cx = size / 2;
    const cy = size / 2;
    const R = (size / 2) * 0.76;
    const pt = makeProj(t * 0.4, 0.3, cx, cy, 1);
    const rs = radiusScale(size, (_a = o.rsPow) !== null && _a !== void 0 ? _a : 0.6);
    const dots = [];
    const ghostN = (_b = o.ghostN) !== null && _b !== void 0 ? _b : 150;
    for (let i = 0; i < ghostN; i++) {
        const d = fibDir(i, ghostN);
        const [px, py, z] = pt(d[0] * R, d[1] * R, d[2] * R);
        const depth = (z / R + 1) / 2;
        dots.push({ x: px, y: py, z, r: 0.8 * rs, white: 0.78, a: 0.1 + 0.22 * depth });
    }
    const strandN = (_c = o.strandN) !== null && _c !== void 0 ? _c : 52;
    const turns = (_d = o.turns) !== null && _d !== void 0 ? _d : 3;
    for (let s = 0; s < 3; s++) {
        const phase = (s / 3) * 2 * Math.PI;
        for (let i = 0; i < strandN; i++) {
            const u = (frac(i / strandN + t * 0.045) * 2 - 1) * 0.96;
            const surf = Math.sqrt(Math.max(0, 1 - u * u));
            const endFade = Math.min(1, (1 - Math.abs(u)) / 0.1);
            const a = u * Math.PI * turns + phase;
            const weave = 1 + 0.075 * Math.sin(u * Math.PI * turns * 2 + phase * 2 + t * 0.8);
            const rr = surf * R * weave;
            const [px, py, zr] = pt(Math.cos(a) * rr, u * R * weave, Math.sin(a) * rr);
            const depth = (zr / R + 1) / 2;
            dots.push({
                x: px,
                y: py,
                z: zr,
                r: (((_e = o.rBase) !== null && _e !== void 0 ? _e : 1.2) + ((_f = o.rDepth) !== null && _f !== void 0 ? _f : 1.8) * depth) * rs,
                white: 0.55 - 0.45 * depth,
                a: endFade * (0.45 + 0.55 * depth)
            });
        }
    }
    return finalizeFrame(dots, [], o.rMin);
};
export const frameRibbon = (size, t, o) => {
    var _a, _b, _c, _d, _e, _f, _g, _h, _j, _k;
    const cx = size / 2;
    const cy = size / 2;
    const R = (size / 2) * 0.78;
    const spin = (_a = o.spin) !== null && _a !== void 0 ? _a : 1;
    const camTilt = 0.3;
    const pt = makeProj(t * 0.1 * spin, camTilt, cx, cy, 1);
    const rs = radiusScale(size, (_b = o.rsPow) !== null && _b !== void 0 ? _b : 0.6);
    const dots = [];
    const ghostN = (_c = o.ghostN) !== null && _c !== void 0 ? _c : 150;
    for (let i = 0; i < ghostN; i++) {
        const d = fibDir(i, ghostN);
        const [px, py, z] = pt(d[0] * R, d[1] * R, d[2] * R);
        const depth = (z / R + 1) / 2;
        dots.push({ x: px, y: py, z, r: 0.8 * rs, white: 0.78, a: 0.1 + 0.22 * depth });
    }
    const ya = t * 0.24 * spin;
    const ta = o.faceOn ? -camTilt : 0.55 + 0.3 * Math.sin(t * 0.18) * spin;
    const ux = Math.cos(ya);
    const uy = 0;
    const uz = Math.sin(ya);
    const vx = -uz * Math.sin(ta);
    const vy = Math.cos(ta);
    const vz = ux * Math.sin(ta);
    const nx = uy * vz - uz * vy;
    const ny = uz * vx - ux * vz;
    const nz = ux * vy - uy * vx;
    const wobAmp = 0.23 * ((_d = o.wobMul) !== null && _d !== void 0 ? _d : 1);
    const baseR = o.faceOn ? R / (1 + 0.85 * wobAmp) : R;
    const baseLanes = (_e = o.lanes) !== null && _e !== void 0 ? _e : 5;
    const segs = (_f = o.segs) !== null && _f !== void 0 ? _f : 88;
    const lanes = Math.max(1, Math.round(baseLanes * ((_g = o.bandMul) !== null && _g !== void 0 ? _g : 1)));
    for (let w = 0; w < lanes; w++) {
        const laneOff = (w - (lanes - 1) / 2) * 0.075;
        const edge = Math.abs(w - (lanes - 1) / 2) / Math.max(1, (lanes - 1) / 2);
        for (let k = 0; k < segs; k++) {
            const a = (k / segs) * 2 * Math.PI;
            const wob = (0.16 * Math.sin(a * 3 - t * 1.7 + w * 0.22) + 0.07 * Math.sin(a * 5 + t * 1.1)) * ((_h = o.wobMul) !== null && _h !== void 0 ? _h : 1);
            const radial = o.faceOn ? 1 + wob : 1;
            const off = o.faceOn ? laneOff : laneOff + wob;
            const x = ux * Math.cos(a) + vx * Math.sin(a) + nx * off;
            const y = uy * Math.cos(a) + vy * Math.sin(a) + ny * off;
            const z = uz * Math.cos(a) + vz * Math.sin(a) + nz * off;
            const l = Math.sqrt(x * x + y * y + z * z);
            const rr = baseR * radial;
            const [px, py, zr] = pt((x / l) * rr, (y / l) * rr, (z / l) * rr);
            const depth = (zr / R + 1) / 2;
            dots.push({
                x: px,
                y: py,
                z: zr,
                r: (((_j = o.rBase) !== null && _j !== void 0 ? _j : 1.1) + ((_k = o.rDepth) !== null && _k !== void 0 ? _k : 1.7) * depth) * (1 - 0.25 * edge) * rs,
                white: 0.52 - 0.44 * depth + 0.18 * edge,
                a: 0.4 + 0.6 * depth
            });
        }
    }
    return finalizeFrame(dots, [], o.rMin);
};
