#version 140

in mediump vec3 var_normal;
in highp vec3 var_view;
in mediump vec4 var_color;
in highp vec4 var_pos;
in mediump vec4 var_tint;

out vec4 out_fragColor;

uniform fs_uniforms
{
    mediump vec4 sun_dir;
    mediump vec4 sun_color;
    mediump vec4 sky_mid;
    highp vec4 time;
};

void main()
{
    vec3 n = normalize(var_normal);
    vec3 v = normalize(var_view);
    if (dot(n, v) < 0.0) n = -n;
    float fr = 1.0 - max(dot(n, v), 0.0);
    float t = dot(floor(var_pos.xyz * 8.0) / 8.0, vec3(1.7, 2.3, 1.1)) + fr * 1.6 + time.x * 0.5 + var_pos.w;
    vec3 film = 0.60 + 0.40 * cos(6.2832 * (t * 0.5 + vec3(0.0, 0.33, 0.67)));
    vec3 c = mix(var_color.rgb * var_tint.rgb, film, 0.42 * (1.0 - var_color.a));
    float sp = max(dot(reflect(-v, n), sun_dir.xyz), 0.0);
    float a = clamp(mix(0.12 + 0.88 * fr * fr, 1.0, var_color.a), 0.0, 1.0);
    vec3 col = c * a + sky_mid.rgb * fr * 0.18 + sun_color.rgb * (pow(sp, 70.0) * 1.2 + pow(sp, 9.0) * 0.12);
    out_fragColor = vec4(col, a * 0.85) * var_tint.a;
}
