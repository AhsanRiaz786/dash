#version 440
// The light that passes along the lower edge of a field while Dash works on what was asked. Parts are under the MIT licence.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    mat4 tone;
    vec2 box;
    float corner;
    float dark;
    vec4 now;            // place along the edge, width, height, strength
};
const vec3 NIGHT[9] = vec3[9](vec3(1.0, 0.1961, 0.3922), vec3(0.1569, 0.7059, 0.8627), vec3(0.1961, 0.7843, 0.3137), vec3(0.7059, 0.1569, 0.9412), vec3(1.0, 0.6275, 0.1176), vec3(0.3922, 0.2745, 1.0), vec3(0.1569, 0.549, 1.0), vec3(0.9412, 0.1961, 0.7059), vec3(0.1176, 0.7255, 0.6667));
const vec4 NIGHT_AT[9] = vec4[9](vec4(0.0, 2.0, 36.0, 36.0), vec4(39.0, 0.0, 30.0, 32.0), vec4(-36.0, 2.0, 33.0, 28.0), vec4(-54.0, 0.0, 29.0, 34.0), vec4(51.0, -1.0, 27.0, 30.0), vec4(21.0, 1.0, 36.0, 24.0), vec4(-21.0, 0.0, 30.0, 22.0), vec4(66.0, 1.0, 25.0, 28.0), vec4(-66.0, -1.0, 23.0, 30.0));
const vec3 DAY[9] = vec3[9](vec3(1.0, 0.1961, 0.3922), vec3(0.1569, 0.549, 1.0), vec3(0.1961, 0.7843, 0.3137), vec3(0.7059, 0.1569, 0.9412), vec3(0.1176, 0.7255, 0.6667), vec3(0.3922, 0.2745, 1.0), vec3(0.1569, 0.549, 1.0), vec3(1.0, 0.4706, 0.1569), vec3(0.9412, 0.1961, 0.7059));
const vec4 DAY_AT[9] = vec4[9](vec4(0.0, 2.0, 45.0, 36.0), vec4(65.0, 0.0, 35.0, 32.0), vec4(-60.0, 2.0, 40.0, 28.0), vec4(-90.0, 0.0, 35.0, 34.0), vec4(85.0, -1.0, 38.0, 30.0), vec4(35.0, 1.0, 50.0, 24.0), vec4(-35.0, 0.0, 40.0, 22.0), vec4(110.0, 1.0, 35.0, 28.0), vec4(-110.0, -1.0, 30.0, 30.0));
const vec4 SOFT[9] = vec4[9](vec4(1.0, 0.1961, 0.3922, 0.48), vec4(0.1569, 0.7059, 0.8627, 0.42), vec4(0.1961, 0.7843, 0.3137, 0.48), vec4(0.7059, 0.1569, 0.9412, 0.42), vec4(1.0, 0.6275, 0.1176, 0.5), vec4(0.3922, 0.2745, 1.0, 0.45), vec4(0.1569, 0.549, 1.0, 0.4), vec4(0.9412, 0.1961, 0.7059, 0.45), vec4(0.1176, 0.7255, 0.6667, 0.52));
const vec4 SOFT_AT[9] = vec4[9](vec4(0.0, 0.0, 33.0, 30.0), vec4(39.0, -3.0, 24.0, 26.0), vec4(-36.0, 0.0, 27.0, 24.0), vec4(-54.0, -2.0, 23.0, 28.0), vec4(51.0, -1.0, 24.0, 24.0), vec4(21.0, 0.0, 30.0, 20.0), vec4(-21.0, -2.0, 25.0, 18.0), vec4(66.0, 0.0, 21.0, 24.0), vec4(-66.0, -1.0, 18.0, 26.0));

vec4 over(vec4 top, vec4 under) { return top + under * (1.0 - top.a); }
vec4 toned(vec4 c) { return c.a > 0.0001 ? vec4(clamp(mat3(tone) * (c.rgb / c.a), 0.0, 1.0) * c.a, c.a) : vec4(0.0); }
float rounded(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }

vec4 one(vec2 from, vec4 place, vec3 colour, float alpha, vec4 sum) {
    float a = alpha * max(0.0, 1.0 - length((from - place.xy) / (place.zw * now.yz)));
    return over(vec4(colour, 1.0) * a, sum);
}
void main() {
    vec2 p = qt_TexCoord0 * box, from = p - vec2(now.x * box.x, box.y), c = p - box * 0.5;
    float d = length(from / (vec2(78.0, 60.0) * now.yz)), seen = d < 0.45 ? mix(1.0, 0.5, d / 0.45) : d < 1.0 ? mix(0.5, 0.0, (d - 0.45) / 0.55) : 0.0;
    float outer = rounded(c, box * 0.5, corner), inside = 1.0 - smoothstep(-1.0, 0.0, outer);
    vec4 sum = vec4(0.0);
    if (seen > 0.0) {
        vec4 soft = vec4(0.0), edge = vec4(0.0);
        for (int i = 8; i >= 0; i--) soft = one(from, SOFT_AT[i], SOFT[i].rgb, SOFT[i].a, soft);
        float rim = clamp(1.0 + outer / 10.0, 0.0, 1.0);
        soft = over(vec4(vec3(dark), 1.0) * mix(0.14, 0.1, dark) * rim * rim, soft);
        vec2 v = max(vec2(0.0), max(1.0 - p / 28.0, 1.0 - (box - p) / 28.0));
        sum = toned(soft) * min(1.0, v.x + v.y) * mix(0.32, 0.7, dark);
        float ring = inside - (1.0 - smoothstep(-1.0, 0.0, rounded(c, box * 0.5 - 1.0, max(0.0, corner - 1.0))));
        for (int i = 8; i >= 0; i--) edge = dark > 0.5 ? one(from, NIGHT_AT[i], NIGHT[i], 1.0, edge) : one(from, DAY_AT[i], DAY[i], 1.0, edge);
        float h = length((from - vec2(0.0, 2.0)) / (mix(vec2(35.0, 28.0), vec2(24.0, 28.0), dark) * now.yz));
        vec4 stop = mix(vec4(0.6, 0.35, 0.25, 0.70), vec4(0.38, 0.30, 0.12, 0.65), dark);
        float a = h < stop.y ? mix(stop.x, stop.z, h / stop.y) : h < stop.w ? mix(stop.z, 0.0, (h - stop.y) / (stop.w - stop.y)) : 0.0;
        edge = over(vec4(vec3(dark), 1.0) * a, edge);
        sum = over(toned(edge) * ring * mix(0.16, 1.0, dark), sum) * seen;
    }
    fragColor = sum * inside * now.w * qt_Opacity;
}
