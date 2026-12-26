// Haze: the colour in rgb, the amount in a. Warmer on the side of the sun.
vec4 haze(vec3 world, vec3 eye)
{
    vec3 d = world - eye;
    float l = length(d);
    float k = clamp((l - fog_params.x) / (fog_params.y - fog_params.x), 0.0, 1.0);
    k = pow(k, fog_params.w) * fog_params.z;
    float s = max(dot(d / max(l, 0.001), sun_dir.xyz), 0.0);
    return vec4(mix(fog_color.rgb, fog_sun.rgb, s * s * s), k);
}

vec3 eye_of(mat4 view)
{
    return -(view[3].xyz * mat3(view));
}
