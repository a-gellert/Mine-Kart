#version 140

in highp vec2 var_uv;
in mediump vec4 var_color;
in mediump vec4 var_tint;
in mediump vec4 var_anim;

out vec4 out_fragColor;

uniform fs_uniforms
{
    highp vec4 time;
};

void main()
{
    highp vec2 q = (floor(var_uv * vec2(16.0, 9.0)) + 0.5) / vec2(16.0, 9.0); // square pixels
    float y = q.y;
    float s = floor(time.x * 20.0) / 20.0 * var_anim.x + var_anim.y;
    float a = q.x * 6.2832;
    float n = sin(a * 3.0 + y * 7.0 - s * 6.0) * 0.5 + sin(a * 5.0 - y * 11.0 - s * 9.0) * 0.3 + sin(a * 2.0 + y * 17.0 - s * 13.0) * 0.35;
    float k = clamp((1.0 - y) * 1.5 + n * (0.12 + 0.55 * y) - 0.22, 0.0, 1.0);
    k = mix(k, smoothstep(0.25, 0.60, k), var_anim.z) * var_color.a;
    k = floor(k * 5.0 + 0.5) / 5.0;
    vec3 c = mix(var_tint.rgb, vec3(1.0), clamp(k * 1.5 - 0.75, 0.0, 1.0) * var_anim.w);
    float al = k * var_tint.a;
    out_fragColor = vec4(c * al, al * 0.35); // mostly added to the picture
}
