#version 140

// Voxel palette shading, fragment part (lighting comes from voxel_palette.vp): block "pixel"
// texture on the world, voxel bevels on karts, animated water / lava / boost pads, distance fog
// into the sky horizon.
// Straight-line code with ONE hash on purpose: software renderers (and some mobile GPUs) run
// every branch for every pixel, so the material effects are blended by the per-face flags
// instead of branched, and the hash input is picked per material (texel / glint / lava crust).

in highp vec4 var_position;
in highp vec4 var_q;
in mediump vec3 var_e;
in mediump vec4 var_mat;
in mediump vec4 var_light;
in mediump vec3 var_add;
in mediump vec2 var_texcoord0;

out vec4 out_fragColor;

uniform mediump sampler2D tex0;

uniform fs_uniforms
{
    mediump vec4 tint;
    mediump vec4 fog_color;    // rgb = sky horizon
    mediump vec4 fog_params;   // start, end, max amount, -
    highp vec4 fx_params;      // x = time (s)
};

highp float hash12(highp vec2 p)
{
    highp vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

// Triangle wave in [-1, 1] with period 1 (cheap stand-in for sin)
highp float tri(highp float x)
{
    return abs(fract(x) - 0.5) * 4.0 - 1.0;
}

void main()
{
    vec4 base = texture(tex0, var_texcoord0);
    float kart = var_position.w;
    float water = var_mat.x;
    float lava = var_mat.y;
    float emis = var_mat.w;
    highp float t = fx_params.x;
    highp vec2 w = var_q.zw;   // world xz

    // One hash per pixel: block texel / voxel (solids), sun glint cell (water), crust cell (lava)
    highp vec2 hp = floor(var_q.xy) + floor(var_q.z) * (7.13 * kart);
    hp = mix(hp, floor(w * 1.5) + floor(t * 3.0) * 1.7, water);
    hp = mix(hp, floor(w * 1.2 + vec2(t * 0.35, t * 0.12)), lava);
    float hn = hash12(hp);

    // Kart voxels: darkened bevel on every voxel edge (var_e = 1 on the face-normal axis)
    highp vec3 f = fract(var_q.xyz);
    vec3 e = max(min(f, 1.0 - f), var_e);
    float edge = (1.0 - smoothstep(0.035, 0.11, min(e.x, min(e.y, e.z)))) * kart;

    float amp = mix(mix(0.08, 0.07, var_light.w), 0.07, kart) * (1.0 - emis) * (1.0 - water);
    float shade = (1.0 + (hn - 0.5) * amp) * (1.0 - edge * 0.24 * (1.0 - emis));
    vec3 lit = base.rgb * shade * min(tint.rgb, vec3(1.0)) * var_light.rgb;

    // Water: rolling swell, travelling bands, twinkling sun glints, fresnel to the horizon colour
    highp vec3 vp = var_position.xyz;
    float dist = length(vp);
    float swell = tri(w.x * 0.051 + t * 0.24) * tri(w.y * 0.043 - t * 0.175);
    float band = step(0.93, fract((w.x * 0.6 + w.y * 0.35) * 0.25 + swell * 0.18 + t * 0.12));
    float fr = 1.0 - max(dot(var_e, -vp) / max(dist, 0.001), 0.0);
    lit *= 1.0 + swell * (water * 0.07 + lava * 0.2) - lava * 0.06;
    lit = mix(lit, fog_color.rgb, fr * fr * fr * 0.55 * water);

    // Lava: crust cells drifting over the glow; boost pads: travelling pulse
    lit = mix(lit, vec3(0.32, 0.08, 0.04), step(0.8, hn) * 0.65 * lava);
    lit *= 1.0 + 0.35 * var_mat.z * max(0.0, tri(t * 1.43 - (w.x + w.y) * 0.0875));

    // Sheen + kart rim (water: sun glints and bands instead)
    lit += var_add * mix(1.0, band * 0.10 + step(0.975, hn) * 0.55, water);

    // Soft highlight roll-off (bright ice / snow / sand no longer clip flat)
    lit -= max(lit - vec3(0.82), vec3(0.0)) * (0.5 * (1.0 - emis));

    // Hit flash when tint.rgb > 1.0
    lit += max(tint.rgb - vec3(1.0), vec3(0.0)) * 0.95;

    // Distance fog into the sky horizon
    float fog_t = clamp((dist - fog_params.x) / max(1.0, fog_params.y - fog_params.x), 0.0, 1.0);
    fog_t = fog_t * fog_t * (3.0 - 2.0 * fog_t) * fog_params.z;
    lit = mix(lit, fog_color.rgb, fog_t * (1.0 - emis * 0.6));

    out_fragColor = vec4(lit, base.a * tint.w);
}
