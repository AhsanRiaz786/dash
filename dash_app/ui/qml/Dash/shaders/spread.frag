#version 440
// The old look of the window, with a round hole that grows from where someone pressed.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float reach;
    vec2 size;
    vec2 from;
};
layout(binding = 1) uniform sampler2D source;

void main() {
    float far = distance(qt_TexCoord0 * size, from);
    fragColor = texture(source, qt_TexCoord0) * smoothstep(reach - 1.0, reach + 1.0, far) * qt_Opacity;
}
