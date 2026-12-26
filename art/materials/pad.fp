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
    float x = abs(var_uv.x - 0.5) * 2.0;
    float v = var_uv.y * 1.6 + x * 0.55 - time.x * 2.6;
    float k = fract(v);
    float arrow = smoothstep(0.02, 0.10, k) * smoothstep(0.56, 0.44, k);
    float edge = smoothstep(0.86, 0.93, x);
    vec3 base = mix(vec3(0.05, 0.16, 0.42), vec3(0.03, 0.36, 0.80), var_uv.y * 0.6);
    vec3 col = mix(base, mix(vec3(0.10, 0.95, 1.0), vec3(0.95, 1.0, 1.0), smoothstep(0.55, 0.0, x)), arrow);
    col = mix(col, vec3(1.0, 0.86, 0.20), edge);
    out_fragColor = vec4(mix(col, var_fog.rgb, var_fog.a * 0.8), 1.0);
}
