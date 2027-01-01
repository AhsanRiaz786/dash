#version 440
// Drops of liquid that drift behind the window, and the glass in front of them. The same drawing does
// both, so a card knows what is behind it without a picture of it: it looks the drops up where its
// curved edge bends the view to, a little blurred, and once for each colour.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float time;
    float dots;       // pixels of the screen for each one of the window
    float radius;
    float lens;       // how wide the curved edge is, 0 without glass
    float frost;      // how blurred the view is
    float much;       // how strong the colours are
    float fade;       // 1 lets it vanish from top to bottom
    float wave;       // the age of the ring that a press sends out, in seconds
    float shine;
    float life;       // 0 without the small bubbles
    vec2 size;
    vec2 origin;      // where the picture begins that this is drawn in
    float tall;       // OpenGL counts rows from the bottom: the height to turn them round with, or 0
    vec2 whole;       // the size of the window. Not "all", which OpenGL keeps for itself
    vec2 near;        // the drop that follows the pointer
    vec2 poke;        // where the press was
    vec4 ground;
    vec4 tint;        // the colour of the glass, and how much of it
    vec4 one;
    vec4 two;
    vec4 three;
};

// One bubble of water: it bends the view behind it, has a bright rim and a small spot of light.
void bubble(inout vec2 p, inout vec4 glow, vec2 c, float r, float there, float sway) {
    vec2 d = (p - c) * vec2(1.0 + sway, 1.0 - sway);
    float far = length(d) / r;
    if (far > 1.12 || there <= 0.0) return;
    float inside = (1.0 - smoothstep(-0.9, 0.9, (far - 1.0) * r)) * there;
    vec2 to = d / max(length(d), 0.001);
    float rim = smoothstep(0.55, 1.0, far) * inside, turn = dot(to, vec2(0.55, 0.83));
    // A soap film shimmers from one colour to the next along its edge.
    vec3 film = 0.62 + 0.38 * cos(6.283 * (turn * 0.6 + far * 0.5 + vec3(0.0, 0.33, 0.67)));
    float spot = exp(-dot(d / r + vec2(0.36, 0.42), d / r + vec2(0.36, 0.42)) * 46.0) * inside;
    glow += vec4(film * rim * rim * (0.16 + 0.5 * turn * turn) + spot * 0.85, 0.0);
    p += to * r * far * far * far * 1.5 * inside;
}

vec3 pond(vec2 p, float soft) {
    vec4 glow = vec4(0.0);
    if (life > 0.0) {
        for (int i = 0; i < 9; i++) {
            float n = float(i), own = fract(n * 0.618 + 0.21);
            float age = fract(time * (0.021 + 0.013 * own) + n * 0.371), end = 0.62 + 0.3 * fract(n * 0.47);
            float pop = clamp((age - end) / 0.006, 0.0, 1.0);
            float r = (7.0 + 21.0 * fract(n * 0.733 + 0.1)) * (0.55 + 0.45 * smoothstep(0.0, 0.25, age)) * (1.0 + 0.45 * pop);
            vec2 c = vec2(whole.x * (0.04 + 0.92 * own) + sin(time * (0.7 + 0.3 * own) + n * 2.1) * (9.0 + r * 0.6), whole.y * (1.06 - 1.2 * age));
            bubble(p, glow, c, r, (1.0 - pop) * life, 0.06 * sin(time * (2.3 + own) + n));
        }
        // A press throws a few droplets, which fall back.
        if (wave > 0.0 && wave < 0.9) for (int i = 0; i < 7; i++) {
            float n = float(i), a = n * 0.898 + 0.4, push = 90.0 + 70.0 * fract(n * 0.618);
            vec2 c = poke + vec2(cos(a), sin(a)) * push * (1.0 - exp(-wave * 5.0)) + vec2(0.0, 210.0 * wave * wave);
            bubble(p, glow, c, (4.0 + 5.0 * fract(n * 0.37 + 0.2)) * (1.0 - wave), life, 0.1 * sin(wave * 26.0 + n));
        }
    }
    // The ring of a press moves what it passes, and dies out.
    vec2 off = p - poke;
    float far = length(off) + 0.001, front = far - wave * 620.0;
    p -= off / far * sin(front * 0.045) * exp(-front * front / 9000.0) * 26.0 * exp(-wave * 2.6) * step(0.0001, wave);

    float s = min(whole.x, whole.y), sum = 0.0;
    vec3 paint = vec3(0.0);
    vec2 slope = vec2(0.0);
    for (int i = 0; i < 6; i++) {
        float n = float(i);
        vec2 c = whole * (0.5 + vec2(0.46, 0.44) * vec2(sin(time * (0.11 + 0.017 * n) + n * 2.4), cos(time * (0.09 + 0.021 * n) + n * 1.7)));
        float r = s * (0.13 + 0.05 * sin(n * 1.9 + 0.6) + 0.012 * sin(time * 0.7 + n));
        if (i == 5) { c = near; r = s * 0.055; }
        vec2 d = p - c;
        float q = dot(d, d) + 1.0, w = r * r / q;
        vec3 ink = i == 0 || i == 3 || i == 5 ? one.rgb : i == 1 ? two.rgb : three.rgb;
        sum += w; paint += ink * w; slope -= 2.0 * w * d / q;
    }
    paint /= max(sum, 1e-6);
    float drop = smoothstep(1.0 - soft, 1.0 + soft, sum);
    float rim = drop * (1.0 - smoothstep(1.0, 1.7, sum));
    float light = pow(max(0.0, dot(normalize(slope + 1e-6), normalize(vec2(0.5, 0.85)))), 3.0);
    vec3 seen = mix(ground.rgb, paint, much * (0.42 * smoothstep(0.12, 1.0, sum) + 0.58 * drop));
    return seen + shine * (rim * light * (1.0 - soft) * 0.5 + glow.rgb * (1.0 - 0.72 * soft));
}

void main() {
    vec2 at = qt_TexCoord0 * size, p = gl_FragCoord.xy / dots;
    if (tall > 0.0) p.y = tall - p.y;
    p += origin;
    if (lens <= 0.0) {
        float some = (1.0 - fade * qt_TexCoord0.y) * qt_Opacity;
        fragColor = vec4(pond(p, 0.03) * some, some);
        return;
    }
    vec2 from = at - size * 0.5, q = abs(from) - size * 0.5 + radius;
    float outside = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
    vec2 n = (q.x > 0.0 && q.y > 0.0 ? normalize(q) : q.x > q.y ? vec2(1.0, 0.0) : vec2(0.0, 1.0)) * sign(from);
    float curve = pow(1.0 - clamp(-outside / lens, 0.0, 1.0), 2.5);
    vec2 bend = -n * curve * lens * 2.4;
    vec3 view = vec3(pond(p + bend * 0.86, frost).r, pond(p + bend, frost).g, pond(p + bend * 1.14, frost).b);
    // The middle is calm enough to read on. The edge lets more through.
    // The colour arrives already multiplied with its share.
    vec3 seen = mix(view, tint.rgb / max(tint.a, 0.001), tint.a * (1.0 - 0.45 * curve));
    float line = 1.0 - smoothstep(0.3, 1.2, abs(outside + 0.8));
    float lit = abs(dot(n, normalize(vec2(0.45, 0.9))));
    seen += shine * (line * (0.2 + 0.8 * lit * lit) + curve * 0.10);
    float body = (1.0 - smoothstep(-0.7, 0.3, outside)) * qt_Opacity;
    fragColor = vec4(min(seen, vec3(1.0)) * body, body);
}
