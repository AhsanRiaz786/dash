#version 440
// A strip of light that is a straight line at curl 0 and a closed ring at curl 1.
// It keeps its length while it bends, and a voice pushes it in and out.
layout(location = 0) in vec4 qt_Vertex;
layout(location = 1) in vec2 qt_MultiTexCoord0;
layout(location = 0) out vec2 at;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float curl;
    float level;
    float clock;
    float phase;
    float tilt;
    float radius;
    float thick;
    float strength;
    vec2 box;
    vec4 one;
    vec4 two;
    vec4 three;
    float inked;
};

const float TURN = 6.2831853;

vec2 along(float u) {
    float s = (u - 0.5) * TURN * radius;
    float bend = curl * TURN;
    vec2 p = vec2(s, 0.0);
    vec2 out_ = vec2(0.0, -1.0);
    if (bend > 0.02) {
        float r = TURN * radius / bend;
        out_ = vec2(sin(s / r), -cos(s / r));
        p = vec2(r * sin(s / r), r * (sin(bend * 0.5) / (bend * 0.5) - cos(s / r)));
    }
    float a = u * TURN;
    float voice = 0.58 * sin(2.0 * a + clock * 1.3 + phase) + 0.40 * sin(3.0 * a - clock * 1.9 + phase * 2.1)
        + 0.10 * sin(4.0 * a + clock * 2.7 - phase);
    p += out_ * (voice * (level * 0.22 + 0.018) * radius * curl);

    // Each ring leans its own way and turns slowly.
    float q = phase * 1.7 + clock * 0.16;
    mat2 to = mat2(cos(q), -sin(q), sin(q), cos(q));
    p = to * p;
    p.y *= mix(1.0, cos(tilt), curl);
    return transpose(to) * p;
}

void main() {
    at = qt_MultiTexCoord0;
    vec2 here = along(at.x), before = along(at.x - 0.006), after = along(at.x + 0.006);
    vec2 way = normalize(after - before);
    vec2 side = vec2(-way.y, way.x);
    // On the inside of a tight bend the light is squeezed, so the strip never folds over itself.
    vec2 a = here - before, b = after - here;
    float turn = (a.x * b.y - a.y * b.x) / max(length(a) * length(b) * length(after - before) * 0.5, 1e-5);
    float off = at.y * 2.0 - 1.0;
    float room = off * turn > 0.0 ? min(thick, 0.7 / max(abs(turn), 1e-5)) : thick;
    gl_Position = qt_Matrix * vec4(box * 0.5 + here + side * off * room, 0.0, 1.0);
}
