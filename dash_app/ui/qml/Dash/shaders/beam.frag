#version 440
// The light that travels round a card while Dash works on it. Parts are under the MIT licence.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    mat4 tone;
    vec2 box;
    float corner;
    float dark;
    float turn;          // 0 to 1, once round the card
};
const vec3 COLOURS[9] = vec3[9](vec3(1.0, 0.1961, 0.3922), vec3(0.1569, 0.549, 1.0), vec3(0.1961, 0.7843, 0.3137), vec3(0.1176, 0.7255, 0.6667), vec3(0.3922, 0.2745, 1.0), vec3(0.1569, 0.549, 1.0), vec3(1.0, 0.4706, 0.1569), vec3(0.9412, 0.1961, 0.7059), vec3(0.7059, 0.1569, 0.9412));
const vec4 PLACES[9] = vec4[9](vec4(0.33, -0.074, 70.0, 40.0), vec4(0.12, -0.05, 60.0, 35.0), vec4(0.021, 0.683, 40.0, 70.0), vec4(0.021, 0.683, 20.0, 35.0), vec4(0.744, 1.0, 180.0, 32.0), vec4(0.55, 1.0, 85.0, 26.0), vec4(0.939, 0.0, 74.0, 32.0), vec4(1.0, 0.271, 26.0, 42.0), vec4(1.0, 0.271, 52.0, 48.0));
const vec2 WINDOW[10] = vec2[10](vec2(0.0, 0.0), vec2(0.30, 0.0), vec2(0.36, 0.1), vec2(0.44, 0.35), vec2(0.52, 1.0), vec2(0.80, 1.0), vec2(0.86, 0.35), vec2(0.92, 0.1), vec2(0.95, 0.0), vec2(1.0, 0.0));

vec4 over(vec4 top, vec4 under) { return top + under * (1.0 - top.a); }
vec4 toned(vec4 c) { return c.a > 0.0001 ? vec4(clamp(mat3(tone) * (c.rgb / c.a), 0.0, 1.0) * c.a, c.a) : vec4(0.0); }
float rounded(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }

float at(vec2 p) { return fract(atan(p.x, -p.y) / 6.28318531 + 1.0 - turn); }
float window(float t) {
    float a = 0.0;
    for (int i = 1; i < 10; i++) if (t > WINDOW[i - 1].x) a = mix(WINDOW[i - 1].y, WINDOW[i].y, min(1.0, (t - WINDOW[i - 1].x) / (WINDOW[i].x - WINDOW[i - 1].x)));
    return a;
}
// The bright point of the light: one steep rise and fall.
float ramp(float x, vec4 a, vec4 b) { return x < 1.0 ? mix(a.x, a.y, x) : x < 2.0 ? mix(a.y, a.z, x - 1.0) : x < 3.0 ? mix(a.z, a.w, x - 2.0) : 0.0 * b.x + a.w; }
float point(float t) {
    float x = 4.0 - abs(t - 0.66) / 0.03;
    return x <= 0.0 ? 0.0 : x < 1.0 ? mix(0.0, mix(0.08, 0.1, dark), x) : ramp(x - 1.0, mix(vec4(0.08, 0.2, 0.4, 0.55), vec4(0.1, 0.3, 0.6, 0.75), dark), vec4(0.0));
}
float flare(float t) {
    float x = abs(t - 0.7025);
    float a = mix(0.6, 0.85, dark);
    return x < 0.0025 ? a : x < 0.0125 ? mix(a, 0.45, (x - 0.0025) / 0.01) : x < 0.0275 ? mix(0.45, 0.2, (x - 0.0125) / 0.015) : x < 0.05 ? mix(0.2, 0.06, (x - 0.0275) / 0.0225) : x < 0.12 ? mix(0.06, 0.0, (x - 0.05) / 0.07) : 0.0;
}
vec4 colours(vec2 p, float size, float alpha) {
    vec4 sum = vec4(0.0);
    for (int i = 8; i >= 0; i--) {
        float a = alpha * max(0.0, 1.0 - length((p - PLACES[i].xy * box) / (PLACES[i].zw * size)));
        sum = over(vec4(COLOURS[i], 1.0) * a, sum);
    }
    return sum;
}

void main() {
    vec2 p = qt_TexCoord0 * box, from = p - box * 0.5;
    float outer = rounded(from, box * 0.5, corner), inside = 1.0 - smoothstep(-1.0, 0.0, outer);
    float t = at(from), seen = window(t);
    // Inside, near the edges.
    vec2 v = max(vec2(0.0), max(1.0 - p / 28.0, 1.0 - (box - p) / 28.0));
    float rim = clamp(1.0 + outer / 10.0, 0.0, 1.0);
    vec4 soft = over(vec4(vec3(dark), 1.0) * mix(0.14, 0.27, dark) * rim * rim, colours(p, 0.9, 0.45));
    vec4 sum = toned(soft) * seen * min(1.0, v.x + v.y) * mix(0.26, 0.42, dark);
    // The edge itself.
    float ring = inside - (1.0 - smoothstep(-1.0, 0.0, rounded(from, box * 0.5 - 1.0, max(0.0, corner - 1.0))));
    if (ring > 0.0) sum = over(toned(over(vec4(vec3(dark), 1.0) * point(t), colours(p, 1.0, 1.0))) * ring * seen * mix(0.12, 0.26, dark), sum);
    // Its haze.
    vec2 along = normalize(vec2(-from.y, from.x) + 0.0001) * 7.0;
    float haze = (flare(t) * 2.0 + flare(at(from + along)) + flare(at(from - along))) * 0.25 * 0.0499 * exp(-outer * outer / 128.0) * mix(0.34, 0.24, dark);
    sum = over(vec4(vec3(dark), 1.0) * haze, sum);
    fragColor = sum * inside * qt_Opacity;
}
