#version 140

in highp vec2 var_uv;
in highp vec2 var_side;
in highp vec2 var_light;
in mediump vec4 var_color;
in mediump vec4 var_fog;

out vec4 out_fragColor;

uniform mediump sampler2D tex_a;
uniform mediump sampler2D tex_b;
uniform mediump sampler2D light_map;

void main()
{
    vec3 a = texture(tex_a, var_uv).rgb;
    vec3 b = texture(tex_b, var_side).rgb;
    float w = smoothstep(0.36, 0.64, var_color.a + (b.g - a.g) * 0.22);
    vec3 c = mix(a, b, w) * var_color.rgb * texture(light_map, var_light).rgb * 1.878;
    out_fragColor = vec4(mix(c, var_fog.rgb, var_fog.a), 1.0);
}
