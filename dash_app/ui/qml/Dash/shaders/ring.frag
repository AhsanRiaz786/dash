#version 440
// Six leaning rings of light that share one bend. The curve of a ring is solved for the angle of
// each pixel, so every pass of light is a distance to it. Parts are under the MIT licence.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 n0; vec4 n1; vec4 n2; vec4 n3; vec4 n4; vec4 n5;
    vec4 waves;          // where the four waves of the bend are
    vec4 bend;           // broad, fine, what to take out, scale
    vec4 light;          // angle, brightness, halo, fringe
    vec4 spot;           // the white spot: x, y, size, strength
    vec2 shift;
    float side;
    float radius;
    float line;
    float dark;
    float grain;         // device pixels per unit
};
const float TAU = 6.28318531;
const vec3 COLOURS[37] = vec3[37](
vec3(1.000, 0.588, 0.353),
vec3(1.000, 0.574, 0.340),
vec3(1.000, 0.536, 0.369),
vec3(1.000, 0.488, 0.414),
vec3(1.000, 0.443, 0.458),
vec3(1.000, 0.409, 0.496),
vec3(1.000, 0.376, 0.538),
vec3(1.000, 0.344, 0.584),
vec3(1.000, 0.321, 0.633),
vec3(0.990, 0.312, 0.687),
vec3(0.955, 0.313, 0.750),
vec3(0.912, 0.315, 0.818),
vec3(0.865, 0.316, 0.885),
vec3(0.815, 0.315, 0.943),
vec3(0.765, 0.314, 0.988),
vec3(0.714, 0.315, 1.000),
vec3(0.655, 0.318, 1.000),
vec3(0.591, 0.324, 1.000),
vec3(0.524, 0.331, 1.000),
vec3(0.459, 0.339, 1.000),
vec3(0.399, 0.349, 1.000),
vec3(0.347, 0.363, 1.000),
vec3(0.300, 0.387, 1.000),
vec3(0.250, 0.422, 1.000),
vec3(0.203, 0.459, 1.000),
vec3(0.176, 0.491, 1.000),
vec3(0.196, 0.512, 1.000),
vec3(0.271, 0.515, 1.000),
vec3(0.411, 0.476, 1.000),
vec3(0.543, 0.412, 1.000),
vec3(0.646, 0.358, 1.000),
vec3(0.732, 0.354, 0.944),
vec3(0.824, 0.371, 0.830),
vec3(0.909, 0.394, 0.703),
vec3(0.967, 0.440, 0.587),
vec3(0.991, 0.536, 0.454),
vec3(1.000, 0.588, 0.353)
);

float skin(vec3 p) {
    p *= bend.w;
    return bend.x * (0.55 * sin(2.1 * p.x + 1.3 * p.y + waves.x) + 0.45 * sin(1.7 * p.z - 1.9 * p.y + waves.y))
         + bend.y * sin(4.3 * p.x - 3.1 * p.z + waves.z) * sin(3.7 * p.y + 2.9 * p.x + waves.w) - bend.z;
}
// How much of a stroke `wide` lies over a point `far` from its middle, softened by `soft`.
float soft(float far, float wide, float soft) {
    float s = 1.95 * soft;
    return smoothstep(-s, s, far + wide * 0.5) - smoothstep(-s, s, far - wide * 0.5);
}
float hard(float far, float wide) { return clamp((wide * 0.5 - abs(far)) * grain + 0.5, 0.0, 1.0); }

void main() {
    vec2 p = (qt_TexCoord0 - 0.5) * side;
    float r = max(length(p), 0.001);
    vec2 e = vec2(p.x, -p.y) / r;
    float turn = fract((atan(p.y, p.x) - light.x) / TAU) * 36.0;
    int at = int(min(turn, 35.99));
    vec3 hue = mix(COLOURS[at], COLOURS[at + 1], turn - float(at)) * mix(0.82, 1.0, dark);
    float q = length(p - spot.xy) / spot.z;
    float white = q < 0.35 ? mix(1.0, 0.45, q / 0.35) : mix(0.45, 0.0, min(1.0, (q - 0.35) / 0.65));
    vec4 normals[6] = vec4[6](n0, n1, n2, n3, n4, n5);
    float faint = light.z * light.y * mix(0.2, 1.0, dark) / 6.0;
    float bloom = light.y * mix(0.6, 1.0, dark) * 0.55 * 0.81;
    float core = 0.7 * 0.81 * (0.75 + 0.25 * light.y);
    float glow = 0.0, clear = 1.0, outer = 0.0, inner = 0.0, shine = 0.0;
    for (int k = 0; k < 6; k++) {
        vec3 n = normals[k].xyz;
        float ul = length(n.xz);
        vec2 u = vec2(n.z, -n.x) / ul;
        vec3 v = vec3(n.y * u.y, n.z * u.x - n.x * u.y, -n.y * u.x);
        float s = e.y / v.y, c = (e.x - v.x * s) / u.x;
        float seen = 1.0 / length(vec2(c, s));       // a leaning ring looks shorter from the front
        vec2 cs = vec2(c, s) * seen;
        float own = seen * radius * (1.0 + 0.02 * (float(k) - 2.5)) * (1.0 + skin(vec3(u.x * cs.x + v.x * cs.y, v.y * cs.y, u.y * cs.x + v.z * cs.y)) - dot(shift, e));
        float d = r - own;
        float steep = max(1.0, length(vec2(dFdx(d), dFdy(d))) * grain);
        float far = d / steep;
        float a[7] = float[7](
            faint * 0.045 * soft(far, radius * 0.7, 3.7), faint * 0.075 * soft(far, radius * 0.42, 3.7),
            faint * 0.11 * soft(far, radius * 0.24, 3.7), faint * 0.16 * soft(far, radius * 0.12, 3.7),
            bloom * 0.05 * soft(far, line * 22.4, 3.7), bloom * 0.11 * soft(far, line * 11.2, 3.7), bloom * 0.2 * soft(far, line * 5.6, 3.7));
        for (int i = 0; i < 7; i++) { glow += a[i]; clear *= 1.0 - a[i]; }
        float ink = core * hard(far, line);
        glow += ink; clear *= 1.0 - ink;
        outer += hard((r - own * (1.0 + light.w)) / steep, line * 1.4);
        inner += hard((r - own * (1.0 - light.w)) / steep, line * 1.4);
        shine += hard(far, line * 2.2);
    }
    vec4 lit = vec4(hue, 1.0) * glow
             + vec4(0.471, 0.910, 0.835, 1.0) * outer * 0.16 * light.y * 0.81
             + vec4(0.251, 0.282, 1.0, 1.0) * inner * 0.22 * light.y * 0.81
             + vec4(1.0) * shine * min(1.0, spot.w * 0.81) * white;
    vec4 inked = vec4(hue, 1.0) * (1.0 - clear);
    // Every direction meets in the very middle, where there is never any light.
    fragColor = clamp(mix(inked, lit, dark), 0.0, 1.0) * smoothstep(0.08, 0.2, r / radius) * qt_Opacity;
}
