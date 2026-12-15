#version 140

in mediump vec2 var_uv;

out vec4 out_fragColor;

uniform mediump sampler2D tex0;

void main()
{
    out_fragColor = vec4(texture(tex0, var_uv).rgb, 1.0);
}
