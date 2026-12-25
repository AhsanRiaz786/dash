#version 440
// A chip in one go: its fill, a wash while the pointer is on it, a line of light along the top and a ring.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float corner;
    vec2 box;
    vec4 fill;
    vec4 line;
    vec4 gleam;
    vec4 wash;
};
float rounded(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
vec4 over(vec4 a, vec4 b) { return a + b * (1.0 - a.a); }

void main() {
    vec2 p = (qt_TexCoord0 - 0.5) * box;
    float edge = rounded(p, box * 0.5, corner), inside = 1.0 - smoothstep(-0.5, 0.5, edge);
    float under = 1.0 - smoothstep(-0.5, 0.5, rounded(p - vec2(0.0, 1.0), box * 0.5, corner));
    float ring = inside - (1.0 - smoothstep(-0.5, 0.5, edge + 1.0));
    vec4 sum = over(wash, over(line * ring, over(gleam * max(0.0, inside - under), fill)));
    fragColor = sum * inside * qt_Opacity;
}
