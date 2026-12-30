#version 140

in highp vec2 var_uv;
in mediump vec4 var_color;
in mediump vec4 var_fog;

out vec4 out_fragColor;

uniform mediump sampler2D side_a; // the upper block, grass
uniform mediump sampler2D side_b; // the upper block, the second ground
uniform mediump sampler2D below;  // everything under it
#include "/art/materials/pixel.glsl"

void main()
{
    vec3 top = mix(pixels(side_a, var_uv, vec2(32.0, 16.0)), pixels(side_b, var_uv, vec2(32.0, 16.0)), step(0.5, var_color.a));
    vec3 c = mix(pixels(below, var_uv, vec2(32.0, 16.0)), top, step(0.0, var_uv.y)) * var_color.rgb * 1.878;
    out_fragColor = vec4(mix(c, var_fog.rgb, var_fog.a), 1.0);
}
