#version 140

in mediump vec4 var_color;
in mediump vec4 var_fog;

out vec4 out_fragColor;

void main()
{
    out_fragColor = vec4(mix(var_color.rgb, var_fog.rgb, var_fog.a), 1.0);
}
