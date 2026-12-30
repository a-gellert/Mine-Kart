#version 140

// River of melted chocolate: thick slow folds, a glossy shine, a cream rim by the shore. No surf.
in highp vec3 var_pos;
in highp vec3 var_eye;

out vec4 out_fragColor;

uniform mediump sampler2D waves;      // rg: slope, b: height, a: light net
uniform mediump sampler2D depth_map;  // height of the bottom

uniform fs_uniforms
{
    highp vec4 time;
    mediump vec4 sun_dir;
    mediump vec4 fog_color;
    mediump vec4 fog_sun;
    highp vec4 fog_params;
    highp vec4 light_box;
    mediump vec4 water_deep;
    mediump vec4 water_shallow;
    mediump vec4 sky_top;
    mediump vec4 sun_color;
};
#include "/art/materials/fog.glsl"

void main()
{
    // everything is counted for the middle of a square of 1/4 m, far away the squares melt
    highp vec2 uv = mix((floor(var_pos.xz * 4.0) + 0.5) / 4.0, var_pos.xz, smoothstep(70.0, 180.0, length(var_eye - var_pos)));
    highp float t = floor(time.x * 8.0) / 8.0;
    vec4 a = texture(waves, uv * 0.022 + vec2(t * 0.004, t * 0.011));
    vec4 b = texture(waves, uv * 0.05 + (a.rg - 0.5) * 0.35 - vec2(t * 0.006, -t * 0.004));
    vec2 s = (a.rg + b.rg - 1.0);
    highp vec2 m = (uv - light_box.xy) * light_box.z;
    float inside = step(0.0, min(min(m.x, m.y), min(1.0 - m.x, 1.0 - m.y)));
    float depth = -mix(-9.0, (texture(depth_map, vec2(m.x, 1.0 - m.y)).r - 0.75) * 12.0, inside);

    vec3 view = var_eye - vec3(uv.x, var_pos.y, uv.y);
    float dist = length(view);
    view /= dist;
    float calm = clamp(1.0 - dist / 360.0, 0.2, 1.0);
    vec3 n = normalize(vec3(s.x * 0.34 * calm, 1.0, s.y * 0.34 * calm));

    vec3 col = mix(water_shallow.rgb, water_deep.rgb, smoothstep(0.2, 4.0, depth));
    // swirls of lighter chocolate
    float swirl = floor(smoothstep(0.46, 0.76, b.b + (a.b - 0.5) * 0.5) * 3.0 + 0.5) / 3.0;
    col = mix(col, water_shallow.rgb * 1.2, swirl * 0.6);
    float f = 1.0 - max(dot(n, view), 0.0);
    col = mix(col, fog_color.rgb, f * f * f * 0.18);
    vec3 h = normalize(view + sun_dir.xyz);
    float g = max(dot(n, h), 0.0);
    col += sun_color.rgb * (pow(g, 30.0) * 0.20 + pow(g, 260.0) * 0.9);
    float rim = step(depth + (b.b - 0.5) * 0.5, 0.30);
    col = mix(col, vec3(0.86, 0.60, 0.36), rim * 0.8);
    vec4 fog = haze(var_pos, var_eye);
    out_fragColor = vec4(mix(col, fog.rgb, fog.a), smoothstep(-0.12, 0.05, depth));
}
