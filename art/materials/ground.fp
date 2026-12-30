#version 140

// Tops of the blocks and the road: 32 texels of a texture are 4 metres, the shadow falls in the same texels.
in highp vec2 var_uv;
in highp vec2 var_light;
in mediump vec4 var_color;
in mediump vec4 var_fog;

out vec4 out_fragColor;

uniform mediump sampler2D tex_a;
uniform mediump sampler2D tex_b;
uniform mediump sampler2D light_map;
#include "/art/materials/pixel.glsl"

void main()
{
    highp vec2 s = to_texel(var_uv, 32.0);
    vec4 tone = var_color + dFdx(var_color) * s.x + dFdy(var_color) * s.y;
    highp vec2 at = var_light + dFdx(var_light) * s.x + dFdy(var_light) * s.y;
    vec3 a = pixels(tex_a, var_uv, vec2(32.0));
    vec3 b = pixels(tex_b, var_uv, vec2(32.0));
    float w = step(0.5, clamp(tone.a, 0.0, 1.0) + (hash2(floor(var_uv * 32.0)) - 0.5) * 0.62 * step(0.02, tone.a) * step(tone.a, 0.98));
    vec3 c = mix(a, b, w) * tone.rgb * texture(light_map, at).rgb * 1.878;
    out_fragColor = vec4(mix(c, var_fog.rgb, var_fog.a), 1.0);
}
