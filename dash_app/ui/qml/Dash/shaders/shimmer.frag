#version 440
// A band of light passes over words that describe work in progress. It is widest in its middle and gone after 0.4 of their width.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float pass;          // where the middle of the band is, in widths of the words
    float share;         // the box in widths of the words
    vec4 bright;
};
layout(binding = 1) uniform sampler2D source;

void main() {
    vec4 words = texture(source, qt_TexCoord0);
    float band = max(0.0, 1.0 - abs(qt_TexCoord0.x * share - pass) / 0.4);
    fragColor = mix(words, bright * words.a, band) * qt_Opacity;
}
