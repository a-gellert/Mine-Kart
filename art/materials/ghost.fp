#version 140

// The ghost of the time trial: a light rim, almost nothing in the middle.
in mediump vec3 var_normal;
in highp vec3 var_view;
in mediump vec4 var_color;
in mediump vec4 var_tint;
in mediump vec4 var_fog;

out vec4 out_fragColor;

uniform fs_uniforms
{
    mediump vec4 sun_dir;
    mediump vec4 sun_color;
    mediump vec4 sky_top;
    mediump vec4 sky_mid;
    mediump vec4 fog_color;
    mediump vec4 amb_sky;
    mediump vec4 amb_ground;
};

void main()
{
    float f = 1.0 - abs(dot(normalize(var_normal), normalize(var_view)));
    vec3 c = mix(vec3(0.35, 0.85, 1.0), var_color.rgb, 0.35);
    float a = 0.16 + 0.75 * f * f;
    out_fragColor = vec4(c * a, a * 0.55);
}
