#version 440
// Three colours drifting through each other, waves low in the box, light that
// rises while something is being done, and a ring of colour from the finger.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float time;
    float heat;
    float ratio;
    float ripple;
    vec2 touch;
    vec4 one;
    vec4 two;
    vec4 three;
    vec4 warm;
};

vec3 glow(vec3 under, vec3 light, float amount) {
    return 1.0 - (1.0 - under) * (1.0 - light * amount);
}

float blob(vec2 p, vec2 at, float size) {
    return exp(-dot(p - at, p - at) / (size * size));
}

void main() {
    vec2 uv = qt_TexCoord0;
    vec2 p = vec2(uv.x * ratio, uv.y);
    float t = time * 6.2831853;

    // The space itself bends a little, so the colours never look like circles.
    p += 0.06 * vec2(sin(p.y * 4.0 + t * 3.0), cos(p.x * 3.0 - t * 2.0));
    vec3 colour = one.rgb;
    colour = mix(colour, two.rgb, 0.85 * blob(p, vec2(ratio * (0.24 + 0.16 * sin(t * 2.0)), 0.30 + 0.16 * cos(t * 3.0)), 0.62));
    colour = mix(colour, three.rgb, 0.70 * blob(p, vec2(ratio * (0.82 + 0.10 * cos(t * 2.0)), 0.18 + 0.12 * sin(t * 2.0)), 0.52));

    // Soft waves.
    for (int i = 0; i < 3; i++) {
        float n = float(i);
        float line = 0.80 + n * 0.075
            + 0.030 * sin(p.x * (2.6 + n * 0.7) + t * (4.0 + n * 2.0) + n * 1.7)
            + 0.014 * sin(p.x * (6.0 - n) - t * 6.0 + n);
        float inside = smoothstep(line - 0.10, line + 0.16, uv.y);
        colour = mix(colour, mix(two.rgb, three.rgb, 0.25 * n), inside * 0.26);
        colour += (1.0 - smoothstep(0.0, 0.012, abs(uv.y - line))) * 0.045;
    }

    // Light rising from the bottom.
    float rise = smoothstep(1.05 - heat * 0.75, 1.15, uv.y + 0.05 * sin(p.x * 3.0 + t * 5.0));
    colour = glow(colour, mix(three.rgb, vec3(1.0), 0.18), rise * heat * 0.72);

    // The wave that leaves the finger.
    float away = distance(vec2(uv.x * ratio, uv.y), vec2(touch.x * ratio, touch.y));
    float ring = exp(-pow((away - ripple * 1.5) / 0.11, 2.0)) * (1.0 - ripple) * step(0.001, ripple);
    colour = glow(colour, warm.rgb, ring * 0.62);

    // A little grain hides colour bands.
    colour += (fract(sin(dot(uv, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) * 0.012;
    fragColor = vec4(colour, 1.0) * qt_Opacity;
}
