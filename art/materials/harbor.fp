#version 140

// Night harbour: dark water with long coloured reflections of the city, no foam.
in highp vec3 var_pos;
in highp vec3 var_eye;

out vec4 out_fragColor;

uniform mediump sampler2D waves;      // rg: slope, b: height, a: net of light
uniform mediump sampler2D depth_map;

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
    highp vec2 uv = mix((floor(var_pos.xz * 4.0) + 0.5) / 4.0, var_pos.xz, smoothstep(80.0, 200.0, length(var_eye - var_pos)));
    highp float t = floor(time.x * 10.0) / 10.0;
    vec4 a = texture(waves, uv * 0.040 + vec2(t * 0.012, t * 0.016));
    vec4 b = texture(waves, uv * 0.10 - vec2(t * 0.020, t * 0.008));
    vec2 s = a.rg + b.rg - 1.0;

    vec3 view = var_eye - vec3(uv.x, var_pos.y, uv.y);
    float dist = length(view);
    view /= dist;
    vec3 col = mix(water_shallow.rgb, water_deep.rgb, clamp(a.b * 1.4 - 0.2, 0.0, 1.0));
    float f = 1.0 - max(view.y, 0.0);
    col = mix(col, mix(fog_color.rgb, sky_top.rgb, 0.4), f * f * f * 0.5);

    // streaks towards the viewer: columns by the direction from the eye, broken by the ripples
    float az = atan(uv.x - var_eye.x, uv.y - var_eye.z) * 16.0 + s.x * 1.1;
    float c = floor(az);
    float h = fract(sin(c * 12.9898) * 43758.5453);
    float w = smoothstep(0.55, 0.0, abs(fract(az) - 0.5));
    float broken = smoothstep(0.30, 0.66, texture(waves, vec2(h, dist * 0.022 - t * 0.05) + s * 0.04).b);
    vec3 tint = h < 0.33 ? vec3(1.0, 0.18, 0.62) : h < 0.66 ? vec3(0.10, 0.85, 1.0) : vec3(1.0, 0.80, 0.22);
    col += tint * w * broken * step(0.10, fract(h * 7.0)) * 1.5 * clamp(dist / 40.0, 0.35, 1.0);

    vec3 n = normalize(vec3(s.x * 1.3, 1.0, s.y * 1.3));
    float g = max(dot(n, normalize(view + sun_dir.xyz)), 0.0);
    col += sun_color.rgb * pow(g, 90.0) * 1.1;
    float net = texture(waves, uv * 0.06 + s * 0.04 + vec2(t * 0.01, -t * 0.008)).a;
    col += vec3(0.16, 0.30, 0.75) * net * net * 0.55;
    vec4 fog = haze(var_pos, var_eye);
    out_fragColor = vec4(mix(col, fog.rgb, fog.a), 1.0);
}
