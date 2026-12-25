#version 440
// Light along the bottom edge. It rises with a voice; while Dash works, it gathers
// into one spot that travels from side to side.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float level;
    float sweep;
    float clock;
    float corner;
    float reach;
    vec2 box;
    vec4 one;
    vec4 two;
    vec4 three;
};

void main() {
    vec2 p = qt_TexCoord0 * box;
    vec2 q = abs(p - box * 0.5) - box * 0.5 + corner;
    float edge = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - corner;
    float inside = 1.0 - smoothstep(-1.0, 0.0, edge);

    float x = qt_TexCoord0.x;
    float up = box.y - p.y;
    float ripple = 0.72 + 0.28 * sin(x * 8.0 + clock * 2.2) * sin(x * 5.0 - clock * 1.4);
    float voice = exp(-pow((x - 0.5) / 0.36, 2.0)) * ripple * level;
    float spot = exp(-pow((x - 0.5 - 0.37 * sin(clock * 1.9)) / 0.17, 2.0)) * 0.62;
    float power = mix(voice, spot, sweep);
    float haze = exp(-up / max(3.0, reach * power)) * smoothstep(0.0, 0.25, power);
    float rim = exp(-pow((edge + 1.0) / 1.1, 2.0)) * smoothstep(0.45, 0.0, up / box.y) * smoothstep(0.02, 0.4, power);

    float along = x + 0.10 * sin(clock * 0.8);
    vec3 colour = mix(two.rgb, one.rgb, smoothstep(0.12, 0.5, along));
    colour = mix(colour, three.rgb, smoothstep(0.52, 0.92, along));
    // Orange turns to brown when it fades, so the light goes to pink as it rises.
    colour = mix(colour, two.rgb, smoothstep(0.0, 0.9, up / max(6.0, reach)) * 0.75);
    haze *= mix(haze, 1.0, 0.35);
    float a = clamp(haze * 0.82 + rim * 0.9, 0.0, 1.0) * inside;
    fragColor = vec4(mix(colour, vec3(1.0), rim * 0.35) * a, a) * qt_Opacity;
}
