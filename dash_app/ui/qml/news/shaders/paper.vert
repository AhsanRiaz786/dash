#version 440
// A sheet that gives under the finger. The bend is one smooth curve over the
// whole sheet, so it can never tear or fold over itself.
layout(location = 0) in vec4 qt_Vertex;
layout(location = 1) in vec2 qt_MultiTexCoord0;
layout(location = 0) out vec2 uv;
layout(location = 1) out vec3 normal;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float press;
    float curl;
    float wide;
    float tall;
    vec2 finger;
};

float height(vec2 p) {
    vec2 d = (p - finger) * vec2(wide / tall, 1.0);
    float dent = -press * exp(-dot(d, d) / 0.16);
    float wave = curl * sin((p.x * 0.8 + p.y * 0.6) * 3.1416) * 0.5;
    return dent + wave;
}

void main() {
    uv = qt_MultiTexCoord0;
    float h = height(uv);
    float e = 0.02;
    float dx = height(uv + vec2(e, 0.0)) - height(uv - vec2(e, 0.0));
    float dy = height(uv + vec2(0.0, e)) - height(uv - vec2(0.0, e));
    normal = normalize(vec3(-dx * 4.5, -dy * 4.5, 1.0));
    vec4 at = qt_Vertex;
    // Points move towards the dent and closer or further from the eye.
    at.xy += vec2(dx, dy) * vec2(wide, tall) * -0.42;
    at.y += h * -12.0;
    at.x += (uv.x - 0.5) * h * 14.0;
    gl_Position = qt_Matrix * at;
}
