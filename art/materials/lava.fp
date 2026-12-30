#version 140

// Lava on the water plane: dark crust that drifts, bright cracks, hot by the shore. No foam.
in highp vec3 var_pos;
in highp vec3 var_eye;

out vec4 out_fragColor;

uniform mediump sampler2D waves;      // rg: slope, b: height, a: net of cracks
uniform mediump sampler2D depth_map;  // height of the bottom

uniform fs_uniforms
{
    highp vec4 time;
    mediump vec4 sun_dir;
    mediump vec4 fog_color;
    mediump vec4 fog_sun;
    highp vec4 fog_params;
    highp vec4 light_box;
    mediump vec4 water_deep;     // crust
    mediump vec4 water_shallow;  // molten
    mediump vec4 sky_top;
    mediump vec4 sun_color;
};
#include "/art/materials/fog.glsl"

void main()
{
    // everything is counted for the middle of a square of 1/4 m, far away the squares melt
    highp vec2 uv = mix((floor(var_pos.xz * 4.0) + 0.5) / 4.0, var_pos.xz, smoothstep(90.0, 220.0, length(var_eye - var_pos)));
    highp float t = floor(time.x * 8.0) / 8.0;
    vec4 a = texture(waves, uv * 0.021 + vec2(t * 0.004, t * 0.006));
    vec4 b = texture(waves, uv * 0.058 - vec2(t * 0.009, t * 0.004));
    vec2 warp = (a.rg + b.rg - 1.0) * 0.09;
    float net = texture(waves, uv * 0.017 + warp + vec2(t * 0.002, 0.0)).a;
    float fine = texture(waves, uv * 0.049 - warp * 0.7).a;
    highp vec2 m = (uv - light_box.xy) * light_box.z;
    float inside = step(0.0, min(min(m.x, m.y), min(1.0 - m.x, 1.0 - m.y)));
    float depth = mix(9.0, -(texture(depth_map, vec2(m.x, 1.0 - m.y)).r - 0.75) * 12.0, inside);

    float flow = smoothstep(0.50, 0.80, a.b);
    float crack = smoothstep(0.30, 0.82, net + fine * 0.28 * (0.3 + flow));
    float pulse = 0.88 + 0.12 * sin(t * 1.6 + a.b * 9.0 + b.b * 5.0);
    vec3 col = mix(water_deep.rgb, water_shallow.rgb, clamp(flow * 0.85 + (b.b - 0.55) * 0.9, 0.0, 1.0));
    col = mix(col, vec3(1.0, 0.38, 0.03) * pulse, crack);
    col = mix(col, vec3(1.0, 0.82, 0.30), smoothstep(0.66, 1.0, net * (0.6 + flow)));
    float shore = smoothstep(2.6, 0.0, depth + (b.b - 0.5) * 1.6);
    col = mix(col, vec3(1.0, 0.58, 0.10) * pulse, shore);
    vec4 fog = haze(var_pos, var_eye);
    out_fragColor = vec4(mix(col, fog.rgb, fog.a * 0.55), 1.0);
}
