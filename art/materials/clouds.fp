#version 140

// A sea of clouds under the islands: two layers of white lumps that drift, warm on the side of the sun, lilac in the hollows.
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
    // everything is counted for the middle of a square of 1/2 m, far away the squares melt
    highp vec2 uv = mix((floor(var_pos.xz * 2.0) + 0.5) / 2.0, var_pos.xz, smoothstep(90.0, 220.0, length(var_eye - var_pos)));
    highp vec2 m = (uv - light_box.xy) * light_box.z;
    float inside = step(0.0, min(min(m.x, m.y), min(1.0 - m.x, 1.0 - m.y)));
    float depth = -mix(-9.0, (texture(depth_map, vec2(m.x, 1.0 - m.y)).r - 0.75) * 12.0, inside);
    highp float t = time.x;
    vec2 sun = normalize(sun_dir.xz);
    float a = texture(waves, uv * 0.0032 + vec2(t * 0.0016, t * 0.0007)).b;
    float b = texture(waves, uv * 0.0100 - vec2(t * 0.0021, -t * 0.0012)).b;
    float a2 = texture(waves, (uv + sun * 14.0) * 0.0032 + vec2(t * 0.0016, t * 0.0007)).b;
    float b2 = texture(waves, (uv + sun * 5.0) * 0.0100 - vec2(t * 0.0021, -t * 0.0012)).b;
    float h = a * 0.66 + b * 0.34;
    float lit = (h - (a2 * 0.66 + b2 * 0.34)) * 3.4;     // the slope to the sun
    // three steps of colour, like cubes of cloud
    float k = smoothstep(0.22, 0.62, h + lit * 0.30);
    k = mix(floor(k * 5.0 + 0.5) / 5.0, k, 0.35);
    vec3 col = mix(water_deep.rgb, water_shallow.rgb, k);
    col += sun_color.rgb * max(lit, 0.0) * 0.16;
    // mist where the rock goes into the clouds
    col = mix(col, vec3(1.0, 0.97, 1.0), smoothstep(5.0, 0.0, depth) * 0.6);
    vec4 fog = haze(var_pos, var_eye);
    out_fragColor = vec4(mix(col, fog.rgb, fog.a * 0.85), 1.0);
}
