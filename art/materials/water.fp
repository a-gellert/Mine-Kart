#version 140

// Sea: depth colours, foam by the shore, light net on the bottom, sparks of the sun.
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
    highp vec2 uv = mix((floor(var_pos.xz * 4.0) + 0.5) / 4.0, var_pos.xz, smoothstep(60.0, 160.0, length(var_eye - var_pos)));
    highp float t = floor(time.x * 12.0) / 12.0;
    vec4 a = texture(waves, uv * 0.045 + vec2(t * 0.011, t * 0.017));
    vec4 b = texture(waves, uv * 0.11 - vec2(t * 0.022, t * 0.009));
    vec2 s = (a.rg + b.rg - 1.0);
    highp vec2 m = (uv - light_box.xy) * light_box.z;
    float inside = step(0.0, min(min(m.x, m.y), min(1.0 - m.x, 1.0 - m.y)));
    float bottom = mix(-9.0, (texture(depth_map, vec2(m.x, 1.0 - m.y) + s * 0.0016).r - 0.75) * 12.0, inside);
    float depth = -bottom;

    vec3 view = var_eye - var_pos;
    float dist = length(view);
    view /= dist;
    float calm = clamp(1.0 - dist / 320.0, 0.12, 1.0);
    vec3 n = normalize(vec3(s.x * 0.55 * calm, 1.0, s.y * 0.55 * calm));

    vec3 col = mix(water_shallow.rgb, water_deep.rgb, smoothstep(0.2, 6.5, depth));
    float net = texture(waves, uv * 0.13 + s * 0.05 + vec2(t * 0.02, -t * 0.013)).a;
    col += net * net * vec3(0.32, 0.38, 0.30) * smoothstep(5.0, 0.4, depth) * calm;
    float f = 1.0 - max(dot(n, view), 0.0);
    f = f * f * f;
    vec3 sky = mix(fog_color.rgb, sky_top.rgb, 0.45 + 0.4 * n.x);
    col = mix(col, sky, f * 0.62);
    vec3 h = normalize(view + sun_dir.xyz);
    float g = max(dot(normalize(vec3(s.x * 1.4, 1.0, s.y * 1.4)), h), 0.0);
    col += sun_color.rgb * pow(g, 180.0) * 1.3;
    // foam: a line that breathes with the surf and a second one behind it
    float surf = depth + (b.b - 0.5) * 0.9 + sin(t * 0.9 + (uv.x + uv.y) * 0.05) * 0.16;
    float foam = smoothstep(0.42, 0.18, surf) + smoothstep(0.10, 0.0, abs(surf - 0.95 - 0.25 * sin(t * 0.7))) * 0.55 * a.b;
    foam += smoothstep(0.74, 0.86, a.b * 0.55 + b.b * 0.55) * 0.35 * calm;
    col = mix(col, vec3(0.97, 1.0, 1.0), clamp(foam, 0.0, 0.92));
    float alpha = mix(0.0, 1.0, smoothstep(-0.10, 0.30, surf)) * mix(0.80, 1.0, smoothstep(0.5, 3.0, depth));
    alpha = max(alpha, clamp(foam, 0.0, 0.9) * step(-0.08, surf));
    vec4 fog = haze(var_pos, var_eye);
    out_fragColor = vec4(mix(col, fog.rgb, fog.a), alpha);
}
