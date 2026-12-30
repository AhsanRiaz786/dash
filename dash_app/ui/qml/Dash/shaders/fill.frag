#version 440
// The colour of a chosen card. It spreads from where the card was pressed, and a streak of light runs over it once.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float radius;
    float spread;
    float streak;
    vec2 size;
    vec2 point;
    vec4 one;
    vec4 two;
};
void main() {
    vec2 at = qt_TexCoord0 * size;
    vec2 q = abs(at - size * 0.5) - size * 0.5 + radius;
    float outside = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
    float card = 1.0 - smoothstep(-0.8, 0.0, outside);
    float reach = spread * (length(max(point, size - point)) + 30.0);
    float far = distance(at, point);
    float grown = 1.0 - smoothstep(reach - 26.0, reach, far);
    vec3 hue = mix(one.rgb, two.rgb, smoothstep(0.1, 1.0, dot(at / size, vec2(0.42, 0.58))));
    float front = exp(-pow((far - reach + 22.0) / 12.0, 2.0)) * (1.0 - spread) * 0.5;
    float along = at.x + at.y * 0.5;
    float band = exp(-pow((along - mix(-90.0, size.x + size.y * 0.5 + 90.0, streak)) / 30.0, 2.0)) * 0.3;
    float rim = (1.0 - smoothstep(0.4, 1.8, -outside)) * (1.0 - at.y / size.y) * 0.4;
    hue += (1.0 - hue) * clamp(front + band + rim, 0.0, 1.0);
    fragColor = vec4(hue, 1.0) * card * grown * qt_Opacity;
}
