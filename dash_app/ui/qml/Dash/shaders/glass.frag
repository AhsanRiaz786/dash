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
    vec2 size;
    vec2 origin;      // where the picture begins that this is drawn in
    vec2 all;         // the size of the window
    vec2 near;        // the drop that follows the pointer
    vec2 poke;        // where the press was
    vec4 ground;
    vec4 tint;        // the colour of the glass, and how much of it
    vec4 one;
    vec4 two;
    vec4 three;
};

vec3 pond(vec2 p, float soft) {
    // The ring of a press moves what it passes, and dies out.
    vec2 off = p - poke;
    float far = length(off) + 0.001, front = far - wave * 620.0;
    p -= off / far * sin(front * 0.045) * exp(-front * front / 9000.0) * 26.0 * exp(-wave * 2.6) * step(0.0001, wave);

    float s = min(all.x, all.y), sum = 0.0;
    vec3 paint = vec3(0.0);
    vec2 slope = vec2(0.0);
    for (int i = 0; i < 6; i++) {
        float n = float(i);
        vec2 c = all * (0.5 + vec2(0.46, 0.44) * vec2(sin(time * (0.11 + 0.017 * n) + n * 2.4), cos(time * (0.09 + 0.021 * n) + n * 1.7)));
        float r = s * (0.13 + 0.05 * sin(n * 1.9 + 0.6) + 0.012 * sin(time * 0.7 + n));
        if (i == 5) { c = near; r = s * 0.055; }
        vec2 d = p - c;
        float q = dot(d, d) + 1.0, w = r * r / q;
        vec3 ink = i == 0 || i == 3 || i == 5 ? one.rgb : i == 1 ? two.rgb : three.rgb;
        sum += w; paint += ink * w; slope -= 2.0 * w * d / q;
    }
    paint /= sum;
    float drop = smoothstep(1.0 - soft, 1.0 + soft, sum);
    float rim = drop * (1.0 - smoothstep(1.0, 1.7, sum));
    float light = pow(max(0.0, dot(normalize(slope + 1e-6), normalize(vec2(0.5, 0.85)))), 3.0);
    vec3 seen = mix(ground.rgb, paint, much * (0.42 * smoothstep(0.12, 1.0, sum) + 0.58 * drop));
    return seen + shine * rim * light * (1.0 - soft) * 0.5;
}

void main() {
    vec2 at = qt_TexCoord0 * size, p = gl_FragCoord.xy / dots + origin;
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
