#version 140

// Scenery made of cubes. The grain of 1/8 m is drawn here: squares of the grid of the world, a bit lighter or darker.
in mediump vec4 var_color;
in highp vec4 var_pos;
in mediump vec4 var_fog;

out vec4 out_fragColor;

float hash3(highp vec3 p)
{
    highp vec3 q = fract(p * vec3(0.1031, 0.1137, 0.0977));
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z * 7.0);
}

void main()
{
    highp vec3 n = cross(dFdx(var_pos.xyz), dFdy(var_pos.xyz));
    highp vec3 p = var_pos.xyz - n / max(length(n), 1e-9) * 0.03;
    float near = smoothstep(75.0, 25.0, var_pos.w);
    float g = (hash3(floor(p * 8.0)) - 0.5) * 0.17 * near + (hash3(floor(p)) - 0.5) * 0.07;
    vec3 c = var_color.rgb * (1.0 + g * (0.35 + 0.65 * var_color.a));
    out_fragColor = vec4(mix(c, var_fog.rgb, var_fog.a), 1.0);
}
