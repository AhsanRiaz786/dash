#version 440
// A light that follows the pointer over a card: soft inside, bright along the part of the edge that is near.
// A spark runs round the edge meanwhile.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float radius;
    float inner;
    float reach;
    vec2 size;
    vec2 point;
    vec4 ink;
    float turn;
};

void main() {
    vec2 at = qt_TexCoord0 * size;
    vec2 q = abs(at - size * 0.5) - size * 0.5 + radius;
    float outside = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
    float far = distance(at, point);
    float line = 1.0 - smoothstep(0.35, 1.25, abs(outside + 0.75));
    vec2 from = (at - size * 0.5) / size;
    float behind = fract(turn - atan(from.y, from.x) / 6.2831853);
    float edge = line * max(exp(-far * far / (reach * reach)), exp(-behind * 9.0) + exp(-(1.0 - behind) * 60.0));
    float wash = (1.0 - smoothstep(-1.5, -0.5, outside)) * inner * pow(max(0.0, 1.0 - far / 230.0), 2.0);
    float light = max(edge, wash) * ink.a * qt_Opacity;
    fragColor = vec4(ink.rgb * light, light);
}
