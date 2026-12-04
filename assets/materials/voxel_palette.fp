#version 140

in highp vec4 var_position;
in mediump vec3 var_normal;
in mediump vec2 var_texcoord0;
in mediump vec4 var_light;

out vec4 out_fragColor;

uniform mediump sampler2D tex0;

uniform fs_uniforms
{
    mediump vec4 tint;
    mediump vec4 fog_color;
    mediump vec4 fog_params;
};

void main()
{
    vec4 base = texture(tex0, var_texcoord0);

    vec3 n = normalize(var_normal);
    vec3 l = normalize(var_light.xyz);
    vec3 view_dir = normalize(-var_position.xyz);

    // Warm sunset directional sunlight
    float ndl = max(dot(n, l), 0.0);
    vec3 key_sun = vec3(1.18, 1.00, 0.78) * ndl * 0.82;

    // Cool sky/shadow bounce from the opposite side
    vec3 fill_dir = normalize(vec3(-l.x, 0.35, -l.z));
    float ndf = max(dot(n, fill_dir), 0.0);
    vec3 fill_light = vec3(0.24, 0.30, 0.46) * ndf * 0.55;

    // Hemisphere ambient (warm horizon sky, sandy ground bounce)
    float hemi = clamp(n.y * 0.5 + 0.5, 0.0, 1.0);
    vec3 ambient = mix(vec3(0.40, 0.34, 0.42), vec3(0.58, 0.56, 0.62), hemi);

    // Crisp subtle specular sheen
    vec3 h = normalize(l + view_dir);
    float ndh = max(dot(n, h), 0.0);
    float spec = pow(ndh, 32.0) * 0.14 * ndl;

    // Emissive rows (rows 14-15 -> GL v < 0.13) for lava, redstone, boost pads
    float is_emissive = 1.0 - step(0.13, var_texcoord0.y);

    vec3 lighting = ambient + key_sun + fill_light + vec3(spec);
    lighting = mix(lighting, vec3(1.38, 1.32, 1.24), is_emissive);

    // Hit flash when tint.rgb > 1.0
    vec3 flash = max(tint.rgb - vec3(1.0), vec3(0.0)) * 0.95;
    vec3 lit = base.rgb * min(tint.rgb, vec3(1.0)) * lighting + flash;

    // Horizon atmospheric fog
    float dist = length(var_position.xyz);
    float fog_start = fog_params.x;
    float fog_end = max(fog_start + 1.0, fog_params.y);
    float fog_t = clamp((dist - fog_start) / (fog_end - fog_start), 0.0, 1.0);
    fog_t = fog_t * fog_t * fog_params.z;
    lit = mix(lit, fog_color.rgb, fog_t * (1.0 - is_emissive * 0.65));

    out_fragColor = vec4(lit, base.a * tint.w);
}
