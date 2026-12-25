#version 440
// A ball of small dots that thinks. When it has something to say, the dots line up.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float clock;
    float line;     // 0 a ball, 1 a line
    float wave;     // how much the line moves
    float level;
    float grain;    // dot size
    float size;
    vec4 ink;
};

const int DOTS = 34;

void main() {
    vec2 p = (qt_TexCoord0 * 2.0 - 1.0) * 1.08;
    float soft = 2.4 / size;
    float a = 0.0;
    float turn = clock * 1.15, lean = 0.42 + 0.22 * sin(clock * 0.7);
    for (int i = 0; i < DOTS; i++) {
        float n = float(i);
        float y = 1.0 - 2.0 * (n + 0.5) / float(DOTS);
        float r = sqrt(1.0 - y * y);
        // Bands turn at their own pace, like a puzzle being worked out.
        float spin = n * 2.3999632 + turn * (1.0 + 0.35 * sign(sin(y * 7.0)));
        vec3 b = vec3(cos(spin) * r, y, sin(spin) * r) * (0.80 + 0.14 * level + 0.05 * sin(clock * 2.0 + n));
        b = vec3(b.x, b.y * cos(lean) - b.z * sin(lean), b.y * sin(lean) + b.z * cos(lean));
        float x = (mod(n * 13.0, float(DOTS)) / float(DOTS - 1)) * 2.0 - 1.0;
        vec3 l = vec3(x * 0.94, sin(x * 4.2 - clock * 4.0) * 0.34 * wave * (1.0 - x * x), 0.7);
        vec3 at = mix(b, l, line);
        float near = 0.5 + 0.5 * at.z;
        float dot_ = grain * mix(0.62, 1.15, near);
        a = max(a, (1.0 - smoothstep(dot_ - soft, dot_ + soft, distance(p, at.xy))) * mix(0.28, 1.0, near));
    }
    fragColor = vec4(ink.rgb * a, a) * ink.a * qt_Opacity;
}
