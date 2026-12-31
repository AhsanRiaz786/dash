/** The water behind the glass theme: large drops that melt into each other, and bubbles that rise and pop. */
const WATER = `precision highp float;
uniform float time, wave, dots;
uniform vec2 all, near, poke;
const float much = 0.4, shine = 0.42;
const vec3 GROUND = vec3(0.031, 0.039, 0.071), ONE = vec3(0.78, 0.29, 0.09), TWO = vec3(0.62, 0.17, 0.38), THREE = vec3(0.17, 0.27, 0.78);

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
    {
        for (int i = 0; i < 9; i++) {
            float n = float(i), own = fract(n * 0.618 + 0.21);
            float age = fract(time * (0.021 + 0.013 * own) + n * 0.371), end = 0.62 + 0.3 * fract(n * 0.47);
            float pop = clamp((age - end) / 0.006, 0.0, 1.0);
            float r = (7.0 + 21.0 * fract(n * 0.733 + 0.1)) * (0.55 + 0.45 * smoothstep(0.0, 0.25, age)) * (1.0 + 0.45 * pop);
            vec2 c = vec2(all.x * (0.04 + 0.92 * own) + sin(time * (0.7 + 0.3 * own) + n * 2.1) * (9.0 + r * 0.6), all.y * (1.06 - 1.2 * age));
            bubble(p, glow, c, r, (1.0 - pop), 0.06 * sin(time * (2.3 + own) + n));
        }
        // A press throws a few droplets, which fall back.
        if (wave > 0.0 && wave < 0.9) for (int i = 0; i < 7; i++) {
            float n = float(i), a = n * 0.898 + 0.4, push = 90.0 + 70.0 * fract(n * 0.618);
            vec2 c = poke + vec2(cos(a), sin(a)) * push * (1.0 - exp(-wave * 5.0)) + vec2(0.0, 210.0 * wave * wave);
            bubble(p, glow, c, (4.0 + 5.0 * fract(n * 0.37 + 0.2)) * (1.0 - wave), 1.0, 0.1 * sin(wave * 26.0 + n));
        }
    }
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
        vec3 ink = i == 0 || i == 3 || i == 5 ? ONE : i == 1 ? TWO : THREE;
        sum += w; paint += ink * w; slope -= 2.0 * w * d / q;
    }
    paint /= sum;
    float drop = smoothstep(1.0 - soft, 1.0 + soft, sum);
    float rim = drop * (1.0 - smoothstep(1.0, 1.7, sum));
    float light = pow(max(0.0, dot(normalize(slope + 1e-6), normalize(vec2(0.5, 0.85)))), 3.0);
    vec3 seen = mix(GROUND, paint, much * (0.42 * smoothstep(0.12, 1.0, sum) + 0.58 * drop));
    return seen + shine * (rim * light * (1.0 - soft) * 0.5 + glow.rgb * (1.0 - 0.72 * soft));
}

void main() { gl_FragColor = vec4(pond(vec2(gl_FragCoord.x / dots, all.y - gl_FragCoord.y / dots), 0.03), 1.0); }`

/** Draws until the returned function is called. Nothing comes back where it can't be drawn. */
export function water(canvas: HTMLCanvasElement) {
  const gl = canvas.getContext('webgl', { alpha: false, antialias: false, powerPreference: 'low-power' })
  if (!gl) return
  const program = gl.createProgram()!
  for (const [kind, text] of [[gl.VERTEX_SHADER, 'attribute vec2 at; void main() { gl_Position = vec4(at, 0.0, 1.0); }'], [gl.FRAGMENT_SHADER, WATER]] as const) {
    const part = gl.createShader(kind)!
    gl.shaderSource(part, text); gl.compileShader(part); gl.attachShader(program, part)
  }
  gl.linkProgram(program)
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return
  gl.useProgram(program)
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)
  gl.enableVertexAttribArray(0); gl.bindAttribLocation(program, 0, 'at'); gl.vertexAttribPointer(gl.getAttribLocation(program, 'at'), 2, gl.FLOAT, false, 0, 0)
  const place = (name: string) => gl.getUniformLocation(program, name)
  const spots = { time: place('time'), wave: place('wave'), dots: place('dots'), all: place('all'), near: place('near'), poke: place('poke') }
  const to = { x: -400, y: 0 }, drop = { x: -400, y: 0 }
  let frame = 0, last = 0, time = 24, pressed = -9, dots = 1, live = true
  const fit = () => {
    // The drops are soft, so fewer points are enough on a sharp screen.
    dots = Math.min(devicePixelRatio, innerWidth > 900 ? 1.25 : 1.5)
    canvas.width = Math.round(innerWidth * dots); canvas.height = Math.round(innerHeight * dots)
    gl.viewport(0, 0, canvas.width, canvas.height)
  }
  const draw = (now: number) => {
    frame = requestAnimationFrame(draw)
    const step = (now - last) / 1000, wave = now / 1000 - pressed
    // Calm water needs half the pictures. A press or the pointer brings back all of them.
    if (step < 0.03 && wave > 1.4 && Math.hypot(to.x - drop.x, to.y - drop.y) < 1) return
    last = now; time += Math.min(step, 0.1)
    const pull = 1 - Math.exp(-Math.min(step, 0.1) * 7)
    drop.x += (to.x - drop.x) * pull; drop.y += (to.y - drop.y) * pull
    gl.uniform1f(spots.time, time); gl.uniform1f(spots.wave, wave < 2.2 ? wave + 0.001 : 0); gl.uniform1f(spots.dots, dots)
    gl.uniform2f(spots.all, innerWidth, innerHeight); gl.uniform2f(spots.near, drop.x, drop.y)
    gl.drawArrays(gl.TRIANGLES, 0, 3)
  }
  const move = (event: PointerEvent) => { if (event.pointerType !== 'mouse') return; if (drop.x < -300) { drop.x = event.clientX; drop.y = event.clientY } to.x = event.clientX; to.y = event.clientY }
  const press = (event: PointerEvent) => { pressed = performance.now() / 1000; gl.uniform2f(spots.poke, event.clientX, event.clientY) }
  const rest = () => { cancelAnimationFrame(frame); if (live && !document.hidden) { last = performance.now(); frame = requestAnimationFrame(draw) } }
  const lost = (event: Event) => { event.preventDefault(); end(); canvas.dataset.on = '' }
  const end = () => {
    live = false; cancelAnimationFrame(frame)
    removeEventListener('resize', fit); removeEventListener('pointermove', move); removeEventListener('pointerdown', press)
    document.removeEventListener('visibilitychange', rest); canvas.removeEventListener('webglcontextlost', lost)
  }
  addEventListener('resize', fit); addEventListener('pointermove', move, { passive: true }); addEventListener('pointerdown', press, { passive: true })
  document.addEventListener('visibilitychange', rest); canvas.addEventListener('webglcontextlost', lost)
  fit(); rest(); canvas.dataset.on = 'true'
  return end
}
