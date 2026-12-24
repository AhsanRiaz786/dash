#version 440
layout(location = 0) in vec2 uv;
layout(location = 1) in vec3 normal;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float press;
    float curl;
    float wide;
    float tall;
    vec2 finger;
};
layout(binding = 1) uniform sampler2D page;

void main() {
    vec4 ink = texture(page, uv);
    vec3 n = normalize(normal);
    vec3 light = normalize(vec3(-0.45, -0.70, 0.75));
    float lit = dot(n, light) / light.z;
    float shine = pow(max(dot(reflect(-light, n), vec3(0.0, 0.0, 1.0)), 0.0), 26.0);
    vec3 colour = ink.rgb * mix(0.72, 1.0, clamp(lit, 0.0, 1.25)) + vec3(shine * 0.34) * ink.a;
    fragColor = vec4(min(colour, vec3(1.0) * ink.a), ink.a) * qt_Opacity;
}
