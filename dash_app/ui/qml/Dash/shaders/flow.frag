#version 440
// A page on its way in. Its middle is ahead and its sides hang back, like a sheet that is pulled.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float bend;      // how far the sides hang back, as a part of the page, with its direction
    float across;    // 1 when it comes from the side
};
layout(binding = 1) uniform sampler2D source;

void main() {
    vec2 at = qt_TexCoord0;
    float off = mix(at.x, at.y, across) - 0.5, back = bend * off * off * 4.0;
    at -= mix(vec2(0.0, back), vec2(back, 0.0), across);
    vec2 inside = step(vec2(0.0), at) * step(at, vec2(1.0));
    fragColor = texture(source, at) * inside.x * inside.y * qt_Opacity;
}
