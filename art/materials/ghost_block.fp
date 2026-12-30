#version 140

// Blocks of the ghost kart: bright edges of the cubes, almost nothing in the middle.
in highp vec2 var_uv;
in highp vec3 var_pos;
in highp vec3 var_view;
in mediump vec4 var_color;
in mediump vec4 var_fog;

out vec4 out_fragColor;

void main()
{
    highp vec2 q = abs(fract(var_uv * 8.0) - 0.5) * 4.0; // 0 in the middle of a block, 1 on its edge
    float e = step(0.86, max(q.x, q.y));
    vec3 c = mix(vec3(0.35, 0.85, 1.0), var_color.rgb, 0.35);
    float a = 0.12 + 0.55 * e;
    out_fragColor = vec4(c * a, a * 0.55);
}
