// Square pixels with smooth edges at any angle. Nearest filtering cannot be used: with anisotropy the driver blurs it.
vec3 pixels(mediump sampler2D t, highp vec2 uv, vec2 size)
{
    highp vec2 p = uv * size;
    highp vec2 q = floor(p + 0.5);
    q += clamp((p - q) / max(fwidth(p), vec2(1e-5)), -0.5, 0.5);
    return textureGrad(t, q / size, dFdx(uv), dFdy(uv)).rgb;
}

// How far the middle of the texel is, in pixels of the screen: anything that runs over the surface can be taken there,
// so shadows and borders get the same square pixels as the texture.
highp vec2 to_texel(highp vec2 uv, float size)
{
    highp vec2 d = (floor(uv * size) + 0.5) / size - uv;
    highp vec2 x = dFdx(uv), y = dFdy(uv);
    highp float k = x.x * y.y - x.y * y.x;
    return abs(k) > 1e-14 ? clamp(vec2(d.x * y.y - d.y * y.x, x.x * d.y - x.y * d.x) / k, -400.0, 400.0) : vec2(0.0);
}

float hash2(highp vec2 p)
{
    highp vec2 q = fract(p * vec2(0.1031, 0.1030));
    q += dot(q, q.yx + 33.33);
    return fract((q.x + q.y) * q.x * 17.0);
}
