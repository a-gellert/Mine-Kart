#version 140

// Cubes: matt, with a grain of 1/16 m and a little of a painted sky. The surface code comes in var_color.a: 0 glow, 1-3 paint, 4 glass, 5 metal, 6 skin and rubber, 7 matt.
in mediump vec3 var_normal;
in highp vec3 var_view;
in mediump vec4 var_color;
in mediump vec4 var_tint;
in mediump vec4 var_fog;
in highp vec3 var_cell;

out vec4 out_fragColor;

uniform fs_uniforms
{
    mediump vec4 sun_dir;
    mediump vec4 sun_color;
    mediump vec4 sky_top;
    mediump vec4 sky_mid;
    mediump vec4 fog_color;
    mediump vec4 amb_sky;
    mediump vec4 amb_ground;
};

float hash3(highp vec3 p)
{
    highp vec3 q = fract(p * vec3(0.1031, 0.1137, 0.0977) + 0.37);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z * 7.0);
}

void main()
{
    float code = floor(var_color.a + 0.5);
    vec3 base = var_color.rgb * (1.0 + (hash3(floor(var_cell)) - 0.5) * 0.13);
    vec3 col;
    if (code < 0.5) {
        col = base * 1.12;
    } else {
        vec3 n = normalize(var_normal);
        vec3 v = normalize(var_view);
        if (dot(n, v) < 0.0) n = -n;
        float nl = dot(n, sun_dir.xyz);
        float lit = smoothstep(-0.25, 0.85, nl);
        vec3 amb = mix(amb_ground.rgb, amb_sky.rgb, n.y * 0.5 + 0.5);
        vec3 light = var_tint.rgb;
        float nv = max(dot(n, v), 0.0);
        // amb_sky.w: a lamp by the camera, so that karts shine in dark places too
        vec3 diff = base * (amb * 0.80 * (0.55 + 0.45 * light) + sun_color.rgb * lit * 0.78 * light + amb_sky.w * (0.35 + 0.65 * nv));
        float fr = 1.0 - nv;
        float f5 = fr * fr * fr;
        vec3 r = reflect(-v, n);
        // the painted sky: ground, a bright horizon, blue above
        vec3 env = mix(amb_ground.rgb * 0.55, mix(fog_color.rgb * 1.08, mix(sky_mid.rgb, sky_top.rgb, smoothstep(0.35, 0.95, r.y)), smoothstep(0.02, 0.45, r.y)), smoothstep(-0.10, 0.06, r.y));
        float sp = max(dot(r, sun_dir.xyz), 0.0);
        if (code < 3.5) {
            col = diff + env * 0.10 * f5;
        } else if (code < 4.5) {
            col = mix(diff, env, 0.45 + 0.45 * f5) + sun_color.rgb * pow(sp, 120.0) * 1.5;
        } else if (code < 5.5) {
            col = base * (env * 0.95 + amb * 0.18) + base * sun_color.rgb * light * (pow(sp, 60.0) * 1.5 + lit * 0.18);
        } else if (code < 6.5) {
            col = diff + env * 0.12 * f5;
        } else {
            col = diff;
        }
    }
    if (code > 0.5) {
        float edge = 1.0 - max(dot(normalize(var_normal), normalize(var_view)), 0.0);
        col += mix(amb_sky.rgb, fog_color.rgb, 0.3) * (edge * edge * edge * amb_sky.w * 0.9);
    }
    col = mix(col, vec3(1.0), var_tint.a);
    out_fragColor = vec4(mix(min(col, vec3(1.0)), var_fog.rgb, var_fog.a), 1.0);
}
