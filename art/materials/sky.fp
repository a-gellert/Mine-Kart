#version 140

in highp vec3 var_dir;
out vec4 out_fragColor;

uniform fs_uniforms
{
    mediump vec4 sun_dir;
    mediump vec4 fog_color;
    mediump vec4 fog_sun;
    mediump vec4 sky_top;
    mediump vec4 sky_mid;
    mediump vec4 sun_color;
    mediump vec4 sky_extra; // x: stars, y: northern lights, z: size of the sun, w: rays
    highp vec4 time;
};

float hash21(vec2 p)
{
    p = fract(p * vec2(123.34, 345.45));
    p += dot(p, p + 34.345);
    return fract(p.x * p.y);
}

void main()
{
    vec3 d = normalize(var_dir);
    float h = max(d.y, 0.0);
    float s = max(dot(d, sun_dir.xyz), 0.0);
    vec3 low = mix(fog_color.rgb, fog_sun.rgb, s * s * s);
    vec3 col = mix(low, sky_mid.rgb, smoothstep(0.0, 0.20, h));
    col = mix(col, sky_top.rgb, smoothstep(0.14, 0.75, h));
    // soft rays that turn slowly
    vec3 side = normalize(cross(sun_dir.xyz, vec3(0.0, 1.0, 0.0)));
    vec3 up = cross(side, sun_dir.xyz);
    // the sun is a square, the glow around it goes in square steps
    vec2 q0 = abs(vec2(dot(d, side), dot(d, up)));
    float sq = s > 0.0 ? max(q0.x, q0.y) : 9.0;
    float glow = floor(clamp(1.0 - sq / 0.62, 0.0, 1.0) * 9.0) / 9.0;
    col += sun_color.rgb * (pow(s, 6.0) * 0.10 + glow * glow * glow * 0.42);
    float a = atan(dot(d, up), dot(d, side));
    float ray = 0.5 + 0.5 * sin(a * 11.0 + time.x * 0.10) * sin(a * 7.0 - time.x * 0.07);
    col += sun_color.rgb * ray * pow(s, 14.0) * 0.22 * sky_extra.w;
    float z = sqrt(max(1.0 - sky_extra.z * sky_extra.z, 0.0)) * 1.12;
    // the moon has dark squares on it
    vec2 mq = floor(vec2(dot(d, side), dot(d, up)) / max(z, 0.001) * 4.0);
    float spot = step(0.70, hash21(mq + 11.0)) * 0.22 * step(0.01, sky_extra.x);
    col = mix(col, (sun_color.rgb * 1.15 + 0.12) * (1.0 - spot), sky_extra.z < 1.0 ? smoothstep(z, z - 0.0015, sq) : 0.0);
    if (sky_extra.x > 0.0) {
        vec2 q = d.xz / (h + 0.35) * 70.0;
        vec2 g = floor(q);
        float r = hash21(g);
        vec2 e = abs(fract(q) - 0.5);
        float dotp = step(max(e.x, e.y), 0.16 + 0.14 * fract(r * 57.0));
        col += vec3(step(0.965, r)) * dotp * sky_extra.x * smoothstep(0.03, 0.25, h) * (0.65 + 0.35 * sin(time.x * 2.0 + r * 90.0));
    }
    if (sky_extra.y < 0.0) { // searchlights of the night city
        float az = atan(d.x, d.z);
        for (int i = 0; i < 5; i++) {
            float k = float(i);
            float lean = sin(time.x * (0.23 + 0.05 * k) + k * 2.4) * 0.9;
            float da = mod(az - (k * 1.2566 + 0.4) - lean * h + 3.14159, 6.28318) - 3.14159;
            float beam = smoothstep(0.022 + h * 0.035, 0.0, abs(da) * sqrt(max(1.0 - d.y * d.y, 0.0)));
            vec3 tint = mod(k, 2.0) < 0.5 ? vec3(0.35, 0.75, 1.0) : vec3(1.0, 0.45, 0.85);
            col += tint * beam * smoothstep(0.0, 0.05, h) * smoothstep(0.75, 0.05, h) * 0.55 * -sky_extra.y;
        }
    }
    if (sky_extra.y > 0.0) {
        float w = d.x * 2.2 + sin(d.z * 3.0 + time.x * 0.08) * 0.7;
        float band = smoothstep(0.55, 0.0, abs(fract(w * 0.5 + 0.1 * sin(time.x * 0.11)) - 0.5) * 2.2 - 0.05);
        float v = smoothstep(0.10, 0.28, h) * smoothstep(0.85, 0.30, h);
        float comb = 0.65 + 0.35 * sin(w * 40.0 + time.x * 0.6);
        col += mix(vec3(0.10, 0.95, 0.60), vec3(0.65, 0.30, 0.95), smoothstep(0.2, 0.6, h)) * band * v * comb * sky_extra.y;
    }
    out_fragColor = vec4(col, 1.0);
}
