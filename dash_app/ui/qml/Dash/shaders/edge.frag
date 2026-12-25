#version 440
// A light that follows the pointer over a card: soft inside, bright along the part of the edge that is near.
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
};

void main() {
    vec2 at = qt_TexCoord0 * size;
    vec2 q = abs(at - size * 0.5) - size * 0.5 + radius;
    float outside = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
    float far = distance(at, point);
    float edge = (1.0 - smoothstep(0.35, 1.25, abs(outside + 0.75))) * exp(-far * far / (reach * reach));
    float wash = (1.0 - smoothstep(-1.5, -0.5, outside)) * inner * pow(max(0.0, 1.0 - far / 230.0), 2.0);
    float light = max(edge, wash) * ink.a * qt_Opacity;
    fragColor = vec4(ink.rgb * light, light);
}
