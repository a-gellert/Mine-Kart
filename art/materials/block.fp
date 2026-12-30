#version 140

in highp vec2 var_uv;
in highp vec3 var_pos;
in highp vec3 var_view;
in mediump vec4 var_color;
in mediump vec4 var_fog;

out vec4 out_fragColor;

uniform mediump sampler2D tiles;
uniform fs_uniforms
{
    mediump vec4 sun_dir;
    mediump vec4 sun_color;
    mediump vec4 fog_color;
    mediump vec4 amb_sky;
    mediump vec4 amb_ground;
    mediump vec4 tint; // rgb: light of the place, a: white flash
};
#include "/art/materials/pixel.glsl"

void main()
{
    vec3 base = pixels(tiles, var_uv, vec2(256.0)) * var_color.rgb;
    // the faces are flat: the normal comes from the picture itself
    highp vec3 n = normalize(cross(dFdx(var_pos), dFdy(var_pos)));
    vec3 v = normalize(var_view);
    if (dot(n, v) < 0.0) n = -n;
    float lit = smoothstep(-0.20, 0.90, dot(n, sun_dir.xyz));
    vec3 amb = mix(amb_ground.rgb, amb_sky.rgb, n.y * 0.5 + 0.5);
    float nv = max(dot(n, v), 0.0);
    vec3 col = base * (amb * 0.86 * (0.55 + 0.45 * tint.rgb) + sun_color.rgb * lit * 0.84 * tint.rgb + amb_sky.w * (0.35 + 0.65 * nv));
    float f = 1.0 - nv;
    col += fog_color.rgb * f * f * f * 0.10;
    col = mix(base * 1.10, col, var_color.a);
    col = mix(min(col, vec3(1.0)), vec3(1.0), tint.a);
    out_fragColor = vec4(mix(col, var_fog.rgb, var_fog.a), 1.0);
}
