#version 140

in mediump vec2 var_uv;
in mediump vec4 var_tint;

out vec4 out_fragColor;

void main()
{
    vec2 q = abs(var_uv);
    float d = length(max(q - vec2(0.42, 0.52), 0.0) / vec2(0.58, 0.48));
    out_fragColor = vec4(var_tint.rgb, var_tint.a * smoothstep(1.0, 0.0, d));
}
