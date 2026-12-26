#version 140

in mediump vec4 var_color;
out vec4 out_fragColor;

void main()
{
    out_fragColor = vec4(var_color.rgb * var_color.a, var_color.a * 0.25);
}
