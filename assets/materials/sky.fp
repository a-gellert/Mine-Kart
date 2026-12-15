#version 140

// Biome sky: zenith -> horizon gradient (per vertex, sky.vp), ground below the horizon,
// square voxel sun with glow, drifting blocky clouds. Covers half the screen: keep it short.
in highp vec3 var_dir;
in mediump vec3 var_col;
in highp vec3 var_sun;

out vec4 out_fragColor;

uniform fs_uniforms
{
    mediump vec4 sky_ground;   // below the horizon (far sea / void)
    mediump vec4 sun_color;    // rgb, w = disc brightness
    mediump vec4 cloud_color;  // rgb, w = coverage 0..1
    highp vec4 fx_params;      // x = time (s)
};

highp float hash12(highp vec2 p)
{
    highp vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

void main()
{
    highp vec3 d = var_dir / length(var_dir);
    float h = d.y;
    vec3 col = mix(var_col, sky_ground.rgb, smoothstep(0.0, -0.09, h));

    // Square sun (voxel style) + soft halo: sd^10 * 0.32 + sd^90 * 0.45 by repeated squaring
    float sd = max(var_sun.x, 0.0);
    float s2 = sd * sd;
    float s8 = s2 * s2; s8 *= s8;
    float s10 = s8 * s2;
    float s80 = s10 * s10; s80 *= s80; s80 *= s80;
    col += sun_color.rgb * (s10 * 0.32 + s80 * s10 * 0.45);
    float disc = step(0.0, var_sun.x) * (1.0 - step(0.055, max(abs(var_sun.y), abs(var_sun.z))));
    col = mix(col, sun_color.rgb * sun_color.w, disc);

    // Blocky clouds on a virtual plane above the camera: clusters of 3x3 cells with ragged
    // borders, small near the horizon, drifting with time
    highp vec2 uv = d.xz / (max(h, 0.0) + 0.12) * 1.15 + vec2(fx_params.x * 0.02, fx_params.x * 0.007);
    highp vec2 cell = floor(uv * 2.4);
    float cov = hash12(floor(cell / 3.0) + 5.0) * 0.7 + hash12(cell) * 0.3;
    float cloud = step(1.0 - cloud_color.w, cov) * smoothstep(0.03, 0.32, h);
    col = mix(col, cloud_color.rgb * (0.9 + 0.1 * clamp(h, 0.0, 1.0)), cloud * 0.9);

    out_fragColor = vec4(col, 1.0);
}
