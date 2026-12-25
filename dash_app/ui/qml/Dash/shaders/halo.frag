#version 440
// A soft light that comes in from the edges of a card, 50 units wide.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float corner;
    vec2 box;
    vec4 ink;
};
float below(float x) { return 0.5 + 0.5 * sign(x) * sqrt(1.0 - exp(-0.6366 * x * x)); }
float rounded(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }

void main() {
    vec2 p = qt_TexCoord0 * box;
    vec2 hole = vec2(below(p.x / 25.0) - below((p.x - box.x) / 25.0), below(p.y / 25.0) - below((p.y - box.y) / 25.0));
    float inside = 1.0 - smoothstep(-0.5, 0.5, rounded(p - box * 0.5, box * 0.5, corner));
    fragColor = ink * (1.0 - hole.x * hole.y) * inside * qt_Opacity;
}
