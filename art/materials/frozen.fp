#version 140

// A frozen lake: still ice with white cracks, the evening sky in it and a few sparkles.
in highp vec3 var_pos;
in highp vec3 var_eye;

out vec4 out_fragColor;

uniform mediump sampler2D waves;      // rg: slope, b: height, a: net of thin lines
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
    highp vec2 m = (uv - light_box.xy) * light_box.z;
    float inside = step(0.0, min(min(m.x, m.y), min(1.0 - m.x, 1.0 - m.y)));
    float depth = -mix(-9.0, (texture(depth_map, vec2(m.x, 1.0 - m.y)).r - 0.75) * 12.0, inside);
    vec4 a = texture(waves, uv * 0.017);
    vec4 b = texture(waves, uv * 0.061 + 0.37);

    vec3 view = var_eye - vec3(uv.x, var_pos.y, uv.y);
    float dist = length(view);
    view /= dist;
    float calm = clamp(1.0 - dist / 260.0, 0.0, 1.0);

    vec3 col = mix(water_shallow.rgb, water_deep.rgb, smoothstep(0.3, 3.2, depth + (a.b - 0.5) * 2.0));
    // the sky in the ice, with a band of northern light
    float f = 1.0 - max(view.y, 0.0);
    float band = smoothstep(0.62, 0.86, texture(waves, vec2(uv.x * 0.004 + uv.y * 0.002, uv.y * 0.0015)).b);
    vec3 sky = mix(fog_color.rgb, vec3(0.20, 0.95, 0.70), band * 0.6);
    col = mix(col, sky, f * f * 0.6);
    col += vec3(0.80, 0.92, 1.0) * (a.a * 0.55 + b.a * b.a * 0.30) * calm;
    vec3 h = normalize(view + sun_dir.xyz);
    vec3 n = normalize(vec3((b.r - 0.5) * 0.2, 1.0, (b.g - 0.5) * 0.2));
    col += sun_color.rgb * pow(max(dot(n, h), 0.0), 120.0) * 0.8;
    // snow blown along the shore
    float rim = step(depth + (b.b - 0.5) * 0.9, 0.32);
    col = mix(col, vec3(0.80, 0.84, 1.0), rim);
    vec4 fog = haze(var_pos, var_eye);
    out_fragColor = vec4(mix(col, fog.rgb, fog.a), smoothstep(-0.10, 0.05, depth));
}
