#version 440
// The haze above the light of a field: thin columns of colour, softened. Drawn small. Parts are under the MIT licence.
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
    vec2 pulse;          // the two slow beats of the columns
};
const vec3 NIGHT[7] = vec3[7](vec3(1.0, 0.2353, 0.3137), vec3(0.1569, 0.7451, 0.7059), vec3(0.3922, 0.2745, 1.0), vec3(1.0, 0.6667, 0.1569), vec3(0.1961, 0.7843, 0.3922), vec3(0.7843, 0.1961, 0.9412), vec3(0.1569, 0.549, 1.0));
const vec3 DAY[7] = vec3[7](vec3(0.7843, 0.1176, 0.2353), vec3(0.0784, 0.5882, 0.549), vec3(0.3137, 0.1961, 0.7843), vec3(0.8235, 0.5098, 0.0), vec3(0.1176, 0.6275, 0.2745), vec3(0.6275, 0.1176, 0.7451), vec3(0.1176, 0.3922, 0.7843));
const vec4 PLACES[7] = vec4[7](vec4(0.08, -2.0, 0.8, 0.0), vec4(0.22, -4.0, 10.0, 1.0), vec4(0.36, -3.0, 2.0, 2.0), vec4(0.5, -2.0, 14.0, 1.0), vec4(0.64, -4.0, 1.2, 3.0), vec4(0.78, -2.0, 7.0, 0.0), vec4(0.92, -3.0, 0.6, 2.0));
const vec4 NIGHT_FADE[7] = vec4[7](vec4(92.0, 1.0, 1.0, 0.3), vec4(35.0, 0.98, 0.49, 0.5), vec4(72.0, 1.0, 1.0, 0.4), vec4(28.0, 0.59, 0.29, 0.55), vec4(85.0, 1.0, 1.0, 0.35), vec4(45.0, 0.91, 0.45, 0.48), vec4(60.0, 1.0, 1.0, 0.42));
const vec4 DAY_FADE[7] = vec4[7](vec4(92.0, 1.0, 0.85, 0.3), vec4(35.0, 1.0, 0.7, 0.5), vec4(72.0, 1.0, 0.8, 0.4), vec4(28.0, 0.7, 0.46, 0.55), vec4(85.0, 1.0, 0.82, 0.35), vec4(45.0, 1.0, 0.7, 0.48), vec4(60.0, 1.0, 0.78, 0.42));
const float ENDS[7] = float[7](0.88, 0.95, 0.9, 0.96, 0.89, 0.94, 0.91);

vec4 over(vec4 top, vec4 under) { return top + under * (1.0 - top.a); }
vec4 toned(vec4 c) { return c.a > 0.0001 ? vec4(clamp(mat3(tone) * (c.rgb / c.a), 0.0, 1.0) * c.a, c.a) : vec4(0.0); }
float rounded(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }

const float SOFT = 8.0;
float fade(float d, float a, float b, float mid, float end) { return d < mid ? mix(a, b, d / mid) : d < end ? mix(b, 0.0, (d - mid) / (end - mid)) : 0.0; }
float bell(float x) { return exp(-0.5 * x * x) * 0.39894; }
// One softened shape: it is cut into slices as wide as itself, and each slice is spread out.
float column(vec2 from, vec2 r, vec4 stops, float end) {
    float sum = 0.0;
    for (int i = 0; i < 7; i++) {
        float y = from.y + (float(i) - 3.0) * SOFT * 0.75;
        if (y > 0.0) continue;
        float w = bell((float(i) - 3.0) * 0.75) * 0.75;
        for (int k = 0; k < 6; k++) {
            float x = (float(k) - 2.5) / 3.0;
            sum += w * fade(length(vec2(x, y / r.y)), stops.y, stops.z, stops.w, end) * bell((from.x - x * r.x) / SOFT) * r.x / 3.0 / SOFT;
        }
    }
    return sum;
}
void main() {
    vec2 p = qt_TexCoord0 * box, from = p - vec2(now.x * box.x, box.y);
    float d = length(from / (vec2(84.0, 110.0) * now.yz)), seen = d < 0.35 ? mix(1.0, 0.5, d / 0.35) : d < 1.0 ? mix(0.5, 0.0, (d - 0.35) / 0.65) : 0.0;
    vec4 sum = vec4(0.0);
    if (seen > 0.0) {
        // The white heart of the light comes last, so it lies under the columns.
        if (dark > 0.5) {
            sum = vec4(column(from, vec2(42.0 * now.y, 40.0 * now.z), vec4(0.0, 0.3, 0.12, 0.25), 0.8));
            sum = over(vec4(min(1.0, column(from - vec2(0.0, 1.0), vec2(21.0 * pulse.x, 15.0 * pulse.y), vec4(0.0, 1.0, 0.7, 0.35), 1.0))), sum);
        } else sum = vec4(vec3(0.0), column(from, vec2(50.0 * now.y, 32.0 * now.z), vec4(0.0, 0.5, 0.18, 0.3), 0.85));
        for (int i = 6; i >= 0; i--) {
            vec4 at = PLACES[i], stops = dark > 0.5 ? NIGHT_FADE[i] : DAY_FADE[i];
            float beat = at.w < 0.5 ? pulse.x : at.w < 1.5 ? pulse.y : at.w < 2.5 ? 2.0 - pulse.x : 2.0 - pulse.y;
            float a = min(1.0, column(p - vec2(at.x * box.x, box.y + at.y), vec2(at.z * beat, stops.x * now.z), stops, ENDS[i]));
            sum = over(vec4(mix(DAY[i], NIGHT[i], dark), 1.0) * a, sum);
        }
    }
    fragColor = toned(sum) * seen * mix(0.3, 0.8, dark) * now.w * qt_Opacity;
}
