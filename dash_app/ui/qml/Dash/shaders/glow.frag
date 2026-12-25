#version 440
// Coloured light along the lower edge of a field, under a bright band that a voice lifts.
// Blurs are solved for each shape instead of drawn in extra passes. Parts are under the MIT licence.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    mat4 tone;
    vec4 l0; vec4 l1; vec4 l2; vec4 l3;      // place and height of the seven colours, two by two
    vec4 inner; vec4 stroke; vec4 bloom;     // width, height, strength, fade (or the white core)
    vec4 range; vec4 band; vec4 bell; vec4 line; vec4 wash; vec4 warp;
    vec2 box;
    float corner;
    float dark;
    float high;
};
const vec2 SIZE[7] = vec2[7](vec2(74, 46), vec2(54, 40), vec2(54, 40), vec2(48, 32), vec2(48, 32), vec2(42, 26), vec2(42, 26));
const vec3 NIGHT[7] = vec3[7](vec3(255, 70, 120), vec3(60, 190, 255), vec3(175, 70, 255), vec3(60, 220, 130), vec3(255, 150, 40), vec3(90, 100, 255), vec3(40, 200, 190));
const vec3 DAY[7] = vec3[7](vec3(255, 201, 21), vec3(126, 196, 255), vec3(180, 40, 230), vec3(235, 100, 160), vec3(255, 176, 122), vec3(154, 160, 255), vec3(127, 217, 238));

float below(float x) { float t = 1.0 / (1.0 + 0.2316419 * abs(x)); float q = 0.39894228 * exp(-0.5 * x * x) * t * (0.31938153 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429)))); return x > 0.0 ? 1.0 - q : q; }
vec4 over(vec4 top, vec4 under) { return top + under * (1.0 - top.a); }
vec3 toned(vec3 c) { return clamp(mat3(tone) * c, 0.0, 1.0); }
float rounded(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
float window(float d, float mid, float tail) {
    if (d >= 1.0) return 0.0;
    if (d <= mid) return mix(1.0, 0.5, d / mid);
    if (tail < 0.0) return mix(0.5, 0.0, (d - mid) / (1.0 - mid));
    return d <= 0.85 ? mix(0.5, tail, (d - mid) / (0.85 - mid)) : mix(tail, 0.0, (d - 0.85) / 0.15);
}
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }

// The bright line, as a height above its base.
float curve(float x) {
    float t = clamp((x - box.x * 0.5) / band.x, -1.0, 1.0), s = max(0.05, bell.x * (t < 0.0 ? 0.88 : 1.12));
    float end = exp(-pow(1.0 / s, band.w)), y = max(0.0, (exp(-pow(max(abs(t), 0.0001) / s, band.w)) - end) / (1.0 - end));
    if (bell.y > 0.001) { float edge = box.x * 0.5 + bell.z; y += bell.y * pow(clamp((abs(x - box.x * 0.5) - edge * 0.67) / (edge * 0.33), 0.0, 1.0), 2.4); }
    return band.z - band.y * y;
}
// The colours of one layer, first on top. `blur` in units softens each of them.
vec4 colours(vec2 p, vec4 layer, float down, float alpha, float blur) {
    vec2 lobe[7] = vec2[7](l0.xy, l0.zw, l1.xy, l1.zw, l2.xy, l2.zw, l3.xy);
    vec4 sum = vec4(0.0);
    for (int i = 6; i >= 0; i--) {
        vec2 r = SIZE[i] * layer.xy * vec2(1.0, lobe[i].y);
        if (r.y < 0.5) continue;
        float d = length((p - vec2(box.x * 0.5 + lobe[i].x, box.y + down)) / r) / layer.w, u = 1.0 - d;
        if (blur > 0.0) { float s = blur / sqrt(r.x * r.y) / layer.w; u = 1.0 - sqrt(d * d + 1.57 * s * s); u = u * below(u / s) + s * 0.39894 * exp(-0.5 * u * u / (s * s)); }
        float a = alpha * max(0.0, u);
        sum = over(vec4(toned(mix(DAY[i], NIGHT[i], dark) / 255.0), 1.0) * a, sum);
    }
    return sum;
}
float ridge(vec2 p, vec2 shift, float wide, float soft) {
    float y = curve(p.x - shift.x), slope = curve(p.x - shift.x + 1.0) - y, far = (p.y - y - shift.y) / sqrt(1.0 + slope * slope);
    return below((far + wide * 0.5) / soft) - below((far - wide * 0.5) / soft);
}

void main() {
    vec2 p = qt_TexCoord0 * box;
    float outer = rounded(p - box * 0.5, box * 0.5, corner), inside = 1.0 - smoothstep(-0.5, 0.5, outer);
    vec2 from = p - vec2(box.x * 0.5, box.y), q = p;
    float under = step(curve(p.x), p.y);
    if (warp.x > 0.0 && under > 0.5) {
        vec2 n = (p + vec2(8.0 * sin(warp.z * 0.9), 4.0 * sin(warp.z * 0.6 + 1.3))) * vec2(0.012, 0.05) * warp.y;
        q.x += warp.x * (noise(n) * 0.667 + noise(n * 2.0 + 7.0) * 0.333 - 0.5) * 0.6;
    }
    vec4 sum = vec4(0.0);
    // The light inside the field, strongest near its edges.
    float near = 28.0;
    vec2 v = max(vec2(0.0), max(1.0 - p / near, 1.0 - (box - p) / near));
    vec2 reach = vec2(170.0 * range.x, 64.0 * range.y + range.z);
    float cover = window(length(from / reach), 0.45, 0.3) * (v.y + v.x * (1.0 - v.y));
    vec4 soft = colours(q, inner, 0.0, 0.46, 0.0);
    float rim = mix(0.08, 0.1, dark) * (1.0 - smoothstep(-8.0, 10.0, -outer));
    soft = over(vec4(vec3(dark), 1.0) * rim, soft);
    sum = over(soft * cover * inner.z, sum);
    // The edge itself, with a hot core.
    float ring = inside - (1.0 - smoothstep(-0.5, 0.5, rounded(p - box * 0.5, box * 0.5 - 1.0, max(0.0, corner - 1.0))));
    if (ring > 0.0) {
        float d = length((p - vec2(box.x * 0.5, box.y + 2.0)) / vec2(warp.w, high));
        vec4 stop = mix(vec4(0.55, 0.35, 0.22, 0.70), vec4(0.45, 0.30, 0.14, 0.65), dark);
        float a = d <= stop.y ? mix(stop.x, stop.z, d / stop.y) : d < stop.w ? mix(stop.z, 0.0, (d - stop.y) / (stop.w - stop.y)) : 0.0;
        vec4 edge = over(vec4(vec3(dark), 1.0) * a, colours(p, vec4(stroke.xy, 1.0, inner.w), 2.0, 1.0, 0.0));
        sum = over(edge * ring * window(length(from / reach), 0.45, -1.0) * stroke.z, sum);
    }
    // The haze over everything.
    vec4 haze = colours(q, bloom, 0.0, mix(0.7, 0.9, dark), range.w) * below((box.y - p.y) / range.w);
    sum = over(haze * window(length(from / vec2(200.0 * range.x, 130.0 * range.y + range.z)), 0.35, -1.0) * bloom.z, sum);
    // The band: a wide halo, then red above, blue below and a white core.
    if (bell.w > 0.004) {
        float ends = bell.y > 0.001 ? 1.0 : 0.0, left = mix(box.x * 0.5 - band.x, -bell.z, ends), wideness = box.x - 2.0 * left, at = (p.x - left) / wideness, fade = mix(0.18, 0.015, ends);
        float show = bell.w * clamp(min(at, 1.0 - at) / fade, 0.0, 1.0);
        vec3 core = toned(mix(vec3(0.773, 0.545, 1.0), vec3(1.0), dark));
        sum = over(vec4(core, 1.0) * show * 0.3 * ridge(p, vec2(0.0), line.x * 2.2, line.y * 3.0), sum);
        vec3 tint[4] = vec3[4](toned(mix(vec3(1.0, 0.478, 0.714), vec3(1.0, 0.275, 0.314), dark)), toned(mix(vec3(0.494, 0.769, 1.0), vec3(0.353, 1.0, 0.588), dark)), toned(mix(vec3(0.176, 1.0, 0.671), vec3(0.314, 0.549, 1.0), dark)), core);
        vec3 place[4] = vec3[4](vec3(line.z, -line.w, 1.0), vec3(line.z, -line.w, 0.55) * vec3(0.35, 0.35, 1.0), vec3(-line.z, line.w, 1.0), vec3(0.0, 0.0, 0.9));
        vec2 ramp[4] = vec2[4](vec2(1.0, 0.16), vec2(0.72, 0.2), vec2(0.46, 0.26), vec2(0.22, 0.34));
        for (int i = 0; i < 4; i++) for (int k = 0; k < 4; k++)
            sum = over(vec4(tint[i], 1.0) * show * place[i].z * ramp[k].y * ridge(p, place[i].xy, line.x * ramp[k].x, line.y), sum);
    }
    if (wash.z > 0.004) {
        float d = length(from / wash.xy), b = min(1.0, wash.w), solid = 0.45 * b, mid = 0.4 + 0.25 * b, last = 0.72 + 0.14 * b, half_ = 0.55 + 0.35 * b;
        float a = d < solid ? 1.0 : d < mid ? mix(1.0, half_, (d - solid) / (mid - solid)) : d < last ? mix(half_, 0.0, (d - mid) / (last - mid)) : 0.0;
        sum = over(vec4(a * wash.z * below((p.y - curve(p.x)) / 8.0) * below((box.y - p.y) / 8.0)), sum);
    }
    fragColor = sum * inside * qt_Opacity;
}
