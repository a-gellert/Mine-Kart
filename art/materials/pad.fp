#version 140

// Boost pad: arrows running forward.
in highp vec2 var_uv;
in mediump vec4 var_fog;
out vec4 out_fragColor;

uniform fs_uniforms
{
    highp vec4 time;
};

void main()
{
    highp vec2 q = (floor(var_uv * vec2(24.0, 20.0)) + 0.5) / vec2(24.0, 20.0);  // square pixels
    float x = abs(q.x - 0.5) * 2.0;
    float v = q.y * 1.6 + x * 0.55 - floor(time.x * 24.0) / 24.0 * 2.6;
    float k = fract(v);
    float arrow = step(0.05, k) * step(k, 0.50);
    float edge = step(0.88, x);
    vec3 base = mix(vec3(0.05, 0.16, 0.42), vec3(0.03, 0.36, 0.80), q.y * 0.6);
    vec3 col = mix(base, mix(vec3(0.10, 0.95, 1.0), vec3(0.95, 1.0, 1.0), smoothstep(0.55, 0.0, x)), arrow);
    col = mix(col, vec3(1.0, 0.86, 0.20), edge);
    out_fragColor = vec4(mix(col, var_fog.rgb, var_fog.a * 0.8), 1.0);
}
