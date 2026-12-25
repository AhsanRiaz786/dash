#version 440
// A soft light passes over words that describe work in progress.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float pass;
    vec4 bright;
};
layout(binding = 1) uniform sampler2D source;

void main() {
    vec4 words = texture(source, qt_TexCoord0);
    float band = exp(-pow((qt_TexCoord0.x - qt_TexCoord0.y * 0.06 - pass) / 0.16, 2.0));
    fragColor = mix(words * 0.72, bright * words.a, band) * qt_Opacity;
}
