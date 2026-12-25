#version 440
layout(location = 0) in vec2 at;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float curl;
    float level;
    float clock;
    float phase;
    float tilt;
    float radius;
    float thick;
    float strength;
    vec2 box;
    vec4 one;
    vec4 two;
    vec4 three;
    float inked;
};

// Three colours around a circle, without a seam.
vec3 round_(float u) {
    vec3 w = 0.5 + 0.5 * cos(6.2831853 * (u - vec3(0.0, 0.3333, 0.6667)));
    w *= w * w;
    return (one.rgb * w.x + two.rgb * w.y + three.rgb * w.z) / (w.x + w.y + w.z);
}

void main() {
    float d = abs(at.y * 2.0 - 1.0);
    float core = exp(-pow(d * thick / 1.35, 2.0));
    float bloom = pow(1.0 - d, 3.0) * 0.55 + exp(-d * 11.0) * 0.75;
    vec3 colour = round_(at.x * (0.35 + 0.65 * curl) + clock * 0.045 + phase * 0.11);
    // Soft ends while it is a line; none once the ring has closed.
    float ends = mix(smoothstep(0.0, 0.05, at.x) * smoothstep(0.0, 0.05, 1.0 - at.x), 1.0, smoothstep(0.9, 1.0, curl));
    vec3 light = colour * bloom * (0.55 + level * 0.9) + mix(colour, vec3(1.0), 0.45) * core * 0.9;
    if (inked > 0.5) {
        // Light can't be added to a light card, so there it is a clean line of colour.
        float line = (1.0 - smoothstep(1.7, 3.2, d * thick)) * (0.62 + 0.38 * strength) * ends;
        fragColor = vec4(colour * line, line) * qt_Opacity;
        return;
    }
    // No alpha: the rings add up like light does.
    fragColor = vec4(light * ends * strength, 0.0) * qt_Opacity;
}
