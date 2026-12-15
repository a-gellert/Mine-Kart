// Visual assets that are independent of the big track/prop generator (tools/gen_assets.js):
//   assets/models/sky_dome.gltf   camera-centred sky sphere (drawn by the "sky" render pass)
//   main/sky.go                   game object holding the dome model
//   assets/fx/*                   pixel-art particle sprites, fx.atlas and *.particlefx effects
//   entities/fx/*.go              pooled one-shot effect objects + per-kart looping emitters
// Usage: node tools/gen_visuals.js
const fs = require("fs");
const path = require("path");
const zlib = require("zlib");

const ROOT = path.resolve(__dirname, "..");
function writeFile(rel, content) {
  const full = path.join(ROOT, rel);
  fs.mkdirSync(path.dirname(full), { recursive: true });
  fs.writeFileSync(full, content);
}

// ---------------------------------------------------------------------------------------------
// glTF (positions + normals + uvs + indices, embedded buffer)
// ---------------------------------------------------------------------------------------------
function gltf(name, positions, normals, uvs, indices) {
  const vCount = positions.length / 3;
  const pos = Buffer.alloc(positions.length * 4);
  const nor = Buffer.alloc(normals.length * 4);
  const uv = Buffer.alloc(uvs.length * 4);
  const idx = Buffer.alloc(indices.length * 4);
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  positions.forEach((v, i) => {
    pos.writeFloatLE(v, i * 4);
    min[i % 3] = Math.min(min[i % 3], v);
    max[i % 3] = Math.max(max[i % 3], v);
  });
  normals.forEach((v, i) => nor.writeFloatLE(v, i * 4));
  uvs.forEach((v, i) => uv.writeFloatLE(v, i * 4));
  indices.forEach((v, i) => idx.writeUInt32LE(v, i * 4));
  const bin = Buffer.concat([pos, nor, uv, idx]);
  return JSON.stringify({
    asset: { version: "2.0", generator: "BlockKartVisualGen" },
    scene: 0,
    scenes: [{ nodes: [0] }],
    nodes: [{ mesh: 0, name }],
    meshes: [{ name, primitives: [{ attributes: { POSITION: 0, NORMAL: 1, TEXCOORD_0: 2 }, indices: 3 }] }],
    buffers: [{ uri: "data:application/octet-stream;base64," + bin.toString("base64"), byteLength: bin.length }],
    bufferViews: [
      { buffer: 0, byteOffset: 0, byteLength: pos.length, target: 34962 },
      { buffer: 0, byteOffset: pos.length, byteLength: nor.length, target: 34962 },
      { buffer: 0, byteOffset: pos.length + nor.length, byteLength: uv.length, target: 34962 },
      { buffer: 0, byteOffset: pos.length + nor.length + uv.length, byteLength: idx.length, target: 34963 },
    ],
    accessors: [
      { bufferView: 0, componentType: 5126, count: vCount, type: "VEC3", min, max },
      { bufferView: 1, componentType: 5126, count: vCount, type: "VEC3" },
      { bufferView: 2, componentType: 5126, count: vCount, type: "VEC2" },
      { bufferView: 3, componentType: 5125, count: indices.length, type: "SCALAR" },
    ],
  });
}

function generateSkyDome() {
  const R = 280, SEG = 32, RINGS = 16;
  const P = [], N = [], U = [], I = [];
  for (let r = 0; r <= RINGS; r++) {
    const phi = (r / RINGS) * Math.PI; // 0 = top
    for (let s = 0; s <= SEG; s++) {
      const th = (s / SEG) * Math.PI * 2;
      const x = Math.sin(phi) * Math.cos(th), y = Math.cos(phi), z = Math.sin(phi) * Math.sin(th);
      P.push(x * R, y * R, z * R);
      N.push(-x, -y, -z);
      U.push(s / SEG, r / RINGS);
    }
  }
  for (let r = 0; r < RINGS; r++) {
    for (let s = 0; s < SEG; s++) {
      const a = r * (SEG + 1) + s, b = a + SEG + 1;
      I.push(a, a + 1, b, a + 1, b + 1, b); // inward facing (culling is off for the sky pass anyway)
    }
  }
  writeFile("assets/models/sky_dome.gltf", gltf("sky_dome", P, N, U, I));
  writeFile("main/sky.go", `embedded_components {
  id: "model"
  type: "model"
  data: "mesh: \\"/assets/models/sky_dome.gltf\\"\\n"
  "name: \\"sky_dome\\"\\n"
  "materials {\\n"
  "  name: \\"default\\"\\n"
  "  material: \\"/assets/materials/sky.material\\"\\n"
  "}\\n"
  ""
}
`);
}

// Full-screen quad for the dynamic-resolution upscale (render/voxel.render_script "blit" pass):
// positions are already in clip space, the shader derives the UVs from them.
function generateBlitQuad() {
  writeFile("assets/models/blit_quad.gltf", gltf("blit_quad",
    [-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], [0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1],
    [0, 0, 1, 0, 1, 1, 0, 1], [0, 1, 2, 0, 2, 3]));
  writeFile("main/blit.go", `embedded_components {
  id: "model"
  type: "model"
  data: "mesh: \\"/assets/models/blit_quad.gltf\\"\\n"
  "name: \\"blit_quad\\"\\n"
  "materials {\\n"
  "  name: \\"default\\"\\n"
  "  material: \\"/assets/materials/blit.material\\"\\n"
  "}\\n"
  ""
}
`);
}

// ---------------------------------------------------------------------------------------------
// PNG encoder (RGBA) for the pixel-art particle sprites
// ---------------------------------------------------------------------------------------------
const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
  return t;
})();
function crc32(buf) {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type, "ascii"), data]);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td));
  return Buffer.concat([len, td, crc]);
}
function png(w, h, rgba) {
  const raw = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) {
    raw[y * (w * 4 + 1)] = 0;
    rgba.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4);
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4);
  ihdr[8] = 8; ihdr[9] = 6; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ihdr),
    chunk("IDAT", zlib.deflateSync(raw, { level: 9 })), chunk("IEND", Buffer.alloc(0))]);
}
// Sprite painter: f(x, y) -> [lum 0..1, alpha 0..1] on pixel centres (white sprites, tinted by FX)
function sprite(name, w, h, f) {
  const buf = Buffer.alloc(w * h * 4);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const [l, a] = f(x + 0.5, y + 0.5, w, h);
      const i = (y * w + x) * 4;
      const v = Math.round(Math.max(0, Math.min(1, l)) * 255);
      buf[i] = v; buf[i + 1] = v; buf[i + 2] = v;
      buf[i + 3] = Math.round(Math.max(0, Math.min(1, a)) * 255);
    }
  }
  writeFile(`assets/fx/img/${name}.png`, png(w, h, buf));
  return name;
}

const SPRITES = [];
function generateSprites() {
  // Minecraft-style smoke puff: blocky disc, bright top-left, darker lower-right, ragged rim
  SPRITES.push(sprite("puff", 16, 16, (x, y) => {
    const dx = x - 8, dy = y - 8, r = Math.hypot(dx, dy);
    const rag = ((Math.floor(x) * 7 + Math.floor(y) * 13) % 5) * 0.25;
    if (r > 6.6 + rag * 0.6) return [1, 0];
    const shade = 1 - 0.22 * Math.max(0, (dx + dy) / 9);
    return [shade, r > 5.2 ? 0.75 : 1];
  }));
  SPRITES.push(sprite("spark", 8, 8, (x, y) => {
    const dx = Math.abs(x - 4), dy = Math.abs(y - 4);
    if (dx < 1.1 && dy < 1.1) return [1, 1];
    if (dx + dy < 2.6) return [1, 0.55];
    return [1, 0];
  }));
  SPRITES.push(sprite("square", 8, 8, (x, y) => {
    const edge = x < 1 || y < 1 || x > 7 || y > 7;
    return [edge ? 0.8 : 1, 1];
  }));
  SPRITES.push(sprite("star", 16, 16, (x, y) => {
    const dx = Math.abs(x - 8), dy = Math.abs(y - 8);
    if (dx < 1.1 && dy < 7) return [1, dy < 2 ? 1 : 1 - dy / 9];
    if (dy < 1.1 && dx < 7) return [1, dx < 2 ? 1 : 1 - dx / 9];
    if (Math.abs(dx - dy) < 0.8 && dx < 3) return [1, 0.7];
    return [1, 0];
  }));
  SPRITES.push(sprite("plus", 16, 16, (x, y) => {
    const dx = Math.abs(x - 8), dy = Math.abs(y - 8);
    const inside = (dx < 2.2 && dy < 6.5) || (dy < 2.2 && dx < 6.5);
    const rim = (dx < 3.2 && dy < 7.5) || (dy < 3.2 && dx < 7.5);
    if (inside) return [1, 1];
    if (rim) return [0.55, 1];
    return [1, 0];
  }));
  SPRITES.push(sprite("flake", 8, 8, (x, y) => {
    const dx = Math.abs(x - 4), dy = Math.abs(y - 4);
    if ((dx < 0.6 && dy < 2.6) || (dy < 0.6 && dx < 2.6)) return [1, 1];
    if (dx < 1.6 && dy < 1.6) return [1, 0.5];
    return [1, 0];
  }));
  SPRITES.push(sprite("ring", 32, 32, (x, y) => {
    const r = Math.hypot(x - 16, y - 16);
    return [1, r > 12.5 && r < 15.2 ? 1 : (r > 11 && r < 12.5 ? 0.35 : 0)];
  }));
  writeFile("assets/fx/fx.atlas", SPRITES.map((s) => `images {\n  image: "/assets/fx/img/${s}.png"\n}\n`).join("")
    + "margin: 0\nextrude_borders: 2\ninner_padding: 0\n");
}

// ---------------------------------------------------------------------------------------------
// .particlefx writer (Defold protobuf text). Every emitter lists all keys explicitly: a missing
// colour key would default to 0 (black particles).
// ---------------------------------------------------------------------------------------------
const f = (v) => (Number.isInteger(v) ? v.toFixed(1) : String(+v.toFixed(5)));
function curvePoints(arr, ind) {
  const pts = Array.isArray(arr) ? arr : [[0, arr]];
  return pts.map((p, i) => {
    const prev = pts[Math.max(0, i - 1)], next = pts[Math.min(pts.length - 1, i + 1)];
    let dx = next[0] - prev[0], dy = next[1] - prev[1];
    if (pts.length === 1 || (dx === 0 && dy === 0)) { dx = 1; dy = 0; }
    const l = Math.hypot(dx, dy);
    return `${ind}points {\n${ind}  x: ${f(p[0])}\n${ind}  y: ${f(p[1])}\n${ind}  t_x: ${f(dx / l)}\n${ind}  t_y: ${f(dy / l)}\n${ind}}\n`;
  }).join("");
}
function prop(key, value, spread) {
  return `  properties {\n    key: ${key}\n${curvePoints(value, "    ")}    spread: ${f(spread || 0)}\n  }\n`;
}
function pprop(key, value) {
  return `  particle_properties {\n    key: ${key}\n${curvePoints(value, "    ")}  }\n`;
}
function vec3(v) { return `{\n    x: ${f(v[0])}\n    y: ${f(v[1])}\n    z: ${f(v[2])}\n  }`; }
function quat(q) { return `{\n    x: ${f(q[0])}\n    y: ${f(q[1])}\n    z: ${f(q[2])}\n    w: ${f(q[3])}\n  }`; }

const Q_ID = [0, 0, 0, 1];
const Q_DOWN = [1, 0, 0, 0];                // 180 deg about X: emitter +Y points down
const Q_SIDE = [0, 0, -0.70710678, 0.70710678]; // -90 deg about Z: modifier +Y points along +X

function modifier(m) {
  return `  modifiers {\n    type: MODIFIER_TYPE_${m.type}\n    use_direction: 0\n    position ${vec3([0, 0, 0]).replace(/\n/g, "\n  ")}\n    rotation ${quat(m.rot || Q_ID).replace(/\n/g, "\n  ")}\n    properties {\n      key: MODIFIER_KEY_MAGNITUDE\n${curvePoints(m.mag, "      ")}      spread: ${f(m.spread || 0)}\n    }\n  }\n`;
}

function emitter(e, idx) {
  const col = e.color || [1, 1, 1];
  const pcol = e.pcolor || {};
  let s = `emitters {\n  id: "${e.id || "e" + idx}"\n  mode: ${e.loop ? "PLAY_MODE_LOOP" : "PLAY_MODE_ONCE"}\n  duration: ${f(e.duration || 1)}\n`;
  s += `  space: EMISSION_SPACE_WORLD\n  position ${vec3(e.pos || [0, 0, 0])}\n  rotation ${quat(e.rot || Q_ID)}\n`;
  s += `  tile_source: "/assets/fx/fx.atlas"\n  animation: "${e.sprite}"\n  material: "/assets/fx/particle.material"\n`;
  s += `  blend_mode: BLEND_MODE_${e.blend || "ALPHA"}\n  particle_orientation: PARTICLE_ORIENTATION_DEFAULT\n  inherit_velocity: 0.0\n`;
  s += `  max_particle_count: ${e.max}\n  type: EMITTER_TYPE_${e.type}\n  start_delay: ${f(e.delay || 0)}\n`;
  const box = e.box || [e.sizeX || 0.5, e.sizeY || 0.5, e.sizeZ || 0.5];
  s += prop("EMITTER_KEY_SPAWN_RATE", e.rate);
  s += prop("EMITTER_KEY_SIZE_X", box[0]);
  s += prop("EMITTER_KEY_SIZE_Y", box[1]);
  s += prop("EMITTER_KEY_SIZE_Z", box[2]);
  s += prop("EMITTER_KEY_PARTICLE_LIFE_TIME", e.life[0], e.life[1]);
  s += prop("EMITTER_KEY_PARTICLE_SPEED", e.speed[0], e.speed[1]);
  s += prop("EMITTER_KEY_PARTICLE_SIZE", e.size[0], e.size[1]);
  s += prop("EMITTER_KEY_PARTICLE_RED", col[0], e.colorSpread || 0);
  s += prop("EMITTER_KEY_PARTICLE_GREEN", col[1], e.colorSpread || 0);
  s += prop("EMITTER_KEY_PARTICLE_BLUE", col[2], e.colorSpread || 0);
  s += prop("EMITTER_KEY_PARTICLE_ALPHA", e.alpha === undefined ? 1 : e.alpha);
  s += prop("EMITTER_KEY_PARTICLE_ROTATION", (e.rotation || [0, 0])[0], (e.rotation || [0, 0])[1]);
  s += prop("EMITTER_KEY_PARTICLE_STRETCH_FACTOR_X", 0);
  s += prop("EMITTER_KEY_PARTICLE_STRETCH_FACTOR_Y", 0);
  s += prop("EMITTER_KEY_PARTICLE_ANGULAR_VELOCITY", (e.spin || [0, 0])[0], (e.spin || [0, 0])[1]);
  s += pprop("PARTICLE_KEY_SCALE", e.scale || 1);
  s += pprop("PARTICLE_KEY_RED", pcol.r || 1);
  s += pprop("PARTICLE_KEY_GREEN", pcol.g || 1);
  s += pprop("PARTICLE_KEY_BLUE", pcol.b || 1);
  s += pprop("PARTICLE_KEY_ALPHA", e.fade || [[0, 1], [1, 0]]);
  s += pprop("PARTICLE_KEY_ROTATION", 0);
  s += pprop("PARTICLE_KEY_STRETCH_FACTOR_X", 0);
  s += pprop("PARTICLE_KEY_STRETCH_FACTOR_Y", 0);
  s += pprop("PARTICLE_KEY_ANGULAR_VELOCITY", 1);
  for (const m of e.mods || []) s += modifier(m);
  s += `  size_mode: SIZE_MODE_MANUAL\n  start_offset: ${f(e.offset || 0)}\n  pivot {\n    x: 0.0\n    y: 0.0\n    z: 0.0\n  }\n}\n`;
  return s;
}

const GRAV = (g) => ({ type: "ACCELERATION", mag: g });
const DRAG = (d) => ({ type: "DRAG", mag: d });
const FADE_IN_OUT = (peak, at = 0.15) => [[0, 0], [at, peak], [1, 0]];
const BURST = (n, dur = 0.04) => ({ duration: dur, rate: Math.round(n / dur) });

// name -> emitters. Bursts play once (pooled objects), loops run on kart / weather objects.
const FX = {
  // --- per-kart loops ----------------------------------------------------------------------
  drift_smoke: [{ loop: true, type: "CONE", box: [1.0, 1.0, 0], rate: 26, max: 40,
    life: [0.75, 0.2], speed: [1.6, 0.6], size: [0.6, 0.18], sprite: "puff", color: [0.93, 0.93, 0.95],
    scale: [[0, 0.7], [1, 2.4]], fade: FADE_IN_OUT(0.55), rotation: [0, 180], spin: [0, 60], mods: [GRAV(1.4), DRAG(1.2)] }],
  // Colours are baked per file: particlefx.set_constant leaks across batched components
  ...Object.fromEntries([[1, [0.35, 0.8, 1]], [2, [1, 0.62, 0.15]], [3, [0.85, 0.4, 1]]].map(([t, c]) => [`spark_t${t}`,
    [{ loop: true, type: "CONE", box: [1.4, 1.0, 0], rate: 40 + t * 8, max: 34, blend: "ADD",
      life: [0.3, 0.1], speed: [5.5 + t * 0.5, 2.0], size: [0.16 + t * 0.02, 0.05], sprite: "spark", color: c,
      scale: [[0, 1], [1, 0.35]], mods: [GRAV(-18)] }]])),
  ...Object.fromEntries([["sand", [0.96, 0.84, 0.62], 0.5], ["ice", [0.92, 0.98, 1], 0.55], ["lava", [0.36, 0.3, 0.3], 0.6]].map(([s, c, a]) => [`dust_${s}`,
    [{ loop: true, type: "CONE", box: [1.6, 1.0, 0], rate: 18, max: 30,
      life: [0.9, 0.25], speed: [1.3, 0.5], size: [0.65, 0.2], sprite: "puff", color: c,
      scale: [[0, 0.8], [1, 2.3]], fade: FADE_IN_OUT(a, 0.12), rotation: [0, 180], spin: [0, 40], mods: [GRAV(0.5), DRAG(1.0)] }]])),
  boost_trail: [{ loop: true, type: "SPHERE", box: [0.35, 0.35, 0.35], rate: 60, max: 26, blend: "ADD",
    life: [0.22, 0.06], speed: [1.0, 0.5], size: [0.5, 0.12], sprite: "puff", color: [1, 0.85, 0.45],
    pcolor: { g: [[0, 1], [1, 0.35]], b: [[0, 1], [1, 0.1]] }, scale: [[0, 1], [1, 0.25]] }],

  // --- one-shot bursts -----------------------------------------------------------------------
  land: [{ ...BURST(12), type: "SPHERE", box: [1.8, 0.3, 1.8], max: 16,
    life: [0.55, 0.15], speed: [3.2, 1.0], size: [0.6, 0.15], sprite: "puff", color: [0.92, 0.88, 0.8],
    scale: [[0, 0.8], [1, 2.0]], fade: FADE_IN_OUT(0.6, 0.1), rotation: [0, 180], mods: [DRAG(4)] }],
  impact: [
    { ...BURST(16, 0.03), type: "SPHERE", box: [0.3, 0.3, 0.3], max: 20, blend: "ADD",
      life: [0.35, 0.1], speed: [9, 3], size: [0.18, 0.05], sprite: "spark", color: [1, 0.92, 0.6], mods: [GRAV(-16)] },
    { ...BURST(5, 0.03), type: "SPHERE", box: [0.6, 0.6, 0.6], max: 8,
      life: [0.5, 0.12], speed: [2.0, 0.8], size: [0.75, 0.2], sprite: "puff", color: [0.85, 0.85, 0.88],
      scale: [[0, 0.8], [1, 1.8]], fade: FADE_IN_OUT(0.55, 0.1), mods: [DRAG(3)] },
  ],
  explosion: [
    { ...BURST(12, 0.05), type: "SPHERE", box: [1.0, 1.0, 1.0], max: 16, blend: "ADD",
      life: [0.5, 0.12], speed: [5, 2], size: [1.4, 0.4], sprite: "puff", color: [1, 0.9, 0.45],
      pcolor: { g: [[0, 1], [1, 0.3]], b: [[0, 1], [1, 0.05]] }, scale: [[0, 0.7], [1, 2.4]], rotation: [0, 180], mods: [DRAG(3)] },
    { ...BURST(10, 0.1), delay: 0.08, type: "SPHERE", box: [1.4, 1.0, 1.4], max: 14,
      life: [1.3, 0.3], speed: [3, 1], size: [1.7, 0.4], sprite: "puff", color: [0.26, 0.24, 0.24],
      scale: [[0, 0.8], [1, 2.6]], fade: FADE_IN_OUT(0.75, 0.12), rotation: [0, 180], spin: [0, 40], mods: [GRAV(2.5), DRAG(2)] },
    { ...BURST(18), type: "SPHERE", box: [0.8, 0.8, 0.8], max: 22, blend: "ADD",
      life: [0.9, 0.3], speed: [12, 4], size: [0.24, 0.06], sprite: "square", color: [1, 0.7, 0.25],
      rotation: [0, 180], spin: [0, 400], mods: [GRAV(-20)] },
    { ...BURST(1, 0.02), type: "SPHERE", box: [0.1, 0.1, 0.1], max: 2, blend: "ADD",
      life: [0.32, 0], speed: [0, 0], size: [2.2, 0], sprite: "ring", color: [1, 0.85, 0.6],
      scale: [[0, 1], [1, 5]], fade: [[0, 0.85], [1, 0]] },
  ],
  pickup: [
    { ...BURST(15, 0.03), type: "SPHERE", box: [0.8, 0.8, 0.8], max: 18, blend: "ADD",
      life: [0.5, 0.15], speed: [5, 2], size: [0.4, 0.1], sprite: "star", color: [0.6, 0.95, 1],
      colorSpread: 0.15, scale: [[0, 1], [1, 0.3]], spin: [180, 120], mods: [DRAG(3)] },
    { ...BURST(1, 0.02), type: "SPHERE", box: [0.1, 0.1, 0.1], max: 2, blend: "ADD",
      life: [0.35, 0], speed: [0, 0], size: [1.6, 0], sprite: "ring", color: [1, 0.9, 0.45],
      scale: [[0, 1], [1, 3.5]], fade: [[0, 0.9], [1, 0]] },
  ],
  confetti: [[1, 0.25, 0.3], [1, 0.85, 0.2], [0.25, 0.85, 1], [0.4, 1, 0.4], [0.8, 0.45, 1]].map((c) => ({
    ...BURST(12, 0.08), type: "CONE", box: [3, 2, 0], max: 16,
    life: [2.4, 0.5], speed: [11, 3], size: [0.3, 0.08], sprite: "square", color: c,
    fade: [[0, 1], [0.75, 1], [1, 0]], rotation: [0, 180], spin: [360, 200], mods: [GRAV(-9), DRAG(1.2)] })),
  respawn: [
    { duration: 0.4, rate: 70, type: "BOX", box: [1.8, 0.2, 1.8], max: 34, blend: "ADD",
      life: [0.8, 0.2], speed: [3.5, 1.5], size: [0.24, 0.06], sprite: "square", color: [0.5, 0.95, 1],
      scale: [[0, 1], [1, 0.3]] },
    { ...BURST(9, 0.03), type: "SPHERE", box: [1.2, 0.4, 1.2], max: 12,
      life: [0.6, 0.15], speed: [2, 0.8], size: [0.8, 0.2], sprite: "puff", color: [0.95, 0.98, 1],
      scale: [[0, 1], [1, 2.2]], fade: FADE_IN_OUT(0.6, 0.1), mods: [DRAG(3)] },
  ],
  scrape: [{ ...BURST(12, 0.05), type: "CONE", box: [1.2, 0.6, 0], max: 16, blend: "ADD",
    life: [0.28, 0.08], speed: [7, 2.5], size: [0.14, 0.04], sprite: "spark", color: [1, 0.78, 0.35], mods: [GRAV(-18)] }],
  debris: [{ ...BURST(15, 0.06), type: "SPHERE", box: [3, 1.2, 3], max: 18,
    life: [1.0, 0.3], speed: [3, 1.5], size: [1.3, 0.4], sprite: "puff", color: [0.82, 0.74, 0.62],
    scale: [[0, 0.8], [1, 2.5]], fade: FADE_IN_OUT(0.7, 0.1), rotation: [0, 180], mods: [GRAV(0.8), DRAG(2)] }],
  boostpad: [{ ...BURST(15, 0.05), type: "CONE", box: [2.2, 1, 0], max: 18, blend: "ADD",
    life: [0.45, 0.1], speed: [7, 2], size: [0.22, 0.05], sprite: "square", color: [0.3, 1, 1],
    scale: [[0, 1], [1, 0.3]], spin: [0, 300], mods: [DRAG(2)] }],
  repair: [{ duration: 0.3, rate: 40, type: "BOX", box: [2.2, 0.4, 2.2], max: 16, blend: "ADD",
    life: [0.9, 0.2], speed: [2.2, 0.6], size: [0.45, 0.1], sprite: "plus", color: [0.35, 1, 0.5],
    fade: [[0, 1], [0.7, 0.9], [1, 0]] }],
  trail_smoke: [
    { ...BURST(3, 0.02), type: "SPHERE", box: [0.25, 0.25, 0.25], max: 4,
      life: [0.6, 0.15], speed: [0.6, 0.3], size: [0.55, 0.12], sprite: "puff", color: [0.86, 0.88, 0.86],
      scale: [[0, 0.8], [1, 2.0]], fade: [[0, 0.6], [1, 0]], rotation: [0, 180], mods: [GRAV(0.6)] },
    { ...BURST(1, 0.02), type: "SPHERE", box: [0.2, 0.2, 0.2], max: 2, blend: "ADD",
      life: [0.3, 0.1], speed: [1.5, 0.5], size: [0.2, 0.05], sprite: "spark", color: [0.45, 1, 0.3] },
  ],
  trail_fire: [
    { ...BURST(4, 0.02), type: "SPHERE", box: [0.5, 0.5, 0.5], max: 6, blend: "ADD",
      life: [0.35, 0.1], speed: [1.0, 0.5], size: [1.1, 0.3], sprite: "puff", color: [1, 0.75, 0.3],
      pcolor: { g: [[0, 1], [1, 0.3]], b: [[0, 1], [1, 0.1]] }, scale: [[0, 1], [1, 0.35]] },
    { ...BURST(2, 0.02), type: "SPHERE", box: [0.5, 0.5, 0.5], max: 3,
      life: [0.8, 0.2], speed: [0.8, 0.4], size: [0.9, 0.2], sprite: "puff", color: [0.3, 0.26, 0.26],
      scale: [[0, 1], [1, 2.2]], fade: [[0, 0.55], [1, 0]], mods: [GRAV(1.0)] },
  ],

  // --- weather loops (object follows the camera) -------------------------------------------
  snow: [{ loop: true, offset: 6, type: "BOX", pos: [0, 16, 0], rot: Q_DOWN, box: [70, 1, 70], rate: 70, max: 560,
    life: [7, 1], speed: [3.2, 1.0], size: [0.17, 0.05], sprite: "flake", color: [1, 1, 1],
    fade: [[0, 0], [0.08, 1], [0.85, 1], [1, 0]], rotation: [0, 180], spin: [0, 90],
    mods: [{ type: "ACCELERATION", rot: Q_SIDE, mag: 0, spread: 0.7 }] }],
  embers: [
    { loop: true, offset: 4, type: "BOX", pos: [0, -4, 0], box: [60, 1, 60], rate: 32, max: 170, blend: "ADD",
      life: [4.5, 1.0], speed: [1.6, 0.7], size: [0.15, 0.05], sprite: "square", color: [1, 0.5, 0.15],
      fade: [[0, 0], [0.15, 1], [0.6, 0.7], [1, 0]], rotation: [0, 180], spin: [0, 120],
      mods: [{ type: "ACCELERATION", rot: Q_SIDE, mag: 0, spread: 0.6 }] },
    { loop: true, offset: 6, type: "BOX", pos: [0, 14, 0], rot: Q_DOWN, box: [60, 1, 60], rate: 22, max: 170,
      life: [7, 1], speed: [1.5, 0.5], size: [0.12, 0.04], sprite: "square", color: [0.26, 0.22, 0.22],
      fade: [[0, 0], [0.1, 0.8], [0.85, 0.8], [1, 0]], spin: [0, 90] },
  ],
  motes: [{ loop: true, offset: 4, type: "BOX", pos: [0, 1, 0], box: [50, 8, 50], rate: 14, max: 90, blend: "ADD",
    life: [5, 1.5], speed: [0.4, 0.3], size: [0.11, 0.04], sprite: "spark", color: [1, 0.97, 0.75],
    fade: FADE_IN_OUT(0.8, 0.3) }],
  sand: [{ loop: true, offset: 4, type: "BOX", pos: [0, -1, 0], box: [60, 6, 60], rate: 40, max: 180,
    life: [4, 1], speed: [0.3, 0.2], size: [0.13, 0.04], sprite: "square", color: [0.88, 0.68, 0.46],
    fade: FADE_IN_OUT(0.7, 0.2), rotation: [0, 180], spin: [0, 120],
    mods: [{ type: "ACCELERATION", rot: Q_SIDE, mag: 2.5, spread: 1.0 }, DRAG(0.4)] }],
};

// Pooled one-shot effects: object count per effect (round-robin)
const BURST_POOLS = { land: 6, impact: 6, explosion: 4, pickup: 4, confetti: 3, respawn: 3, scrape: 4,
  debris: 4, boostpad: 3, repair: 2, trail_smoke: 12, trail_fire: 10 };

function generateParticles() {
  for (const [name, emitters] of Object.entries(FX)) {
    writeFile(`assets/fx/${name}.particlefx`, emitters.map((e, i) => emitter(e, i)).join(""));
  }
  const comp = (id, fx) => `components {\n  id: "${id}"\n  component: "/assets/fx/${fx}.particlefx"\n}\n`;
  // per-kart parts (children of the kart collection root; see tools/gen_entities.js)
  writeFile("entities/kart/parts/fx_wheel.go", comp("smoke", "drift_smoke") + comp("spark1", "spark_t1") + comp("spark2", "spark_t2") + comp("spark3", "spark_t3")
    + comp("dust_sand", "dust_sand") + comp("dust_ice", "dust_ice") + comp("dust_lava", "dust_lava"));
  writeFile("entities/kart/parts/fx_tail.go", comp("boost", "boost_trail"));
  // weather (one object, moved with the camera by modules/fx.lua)
  writeFile("main/weather.go", comp("snow", "snow") + comp("embers", "embers") + comp("motes", "motes") + comp("sand", "sand"));
  // pooled bursts + their factories
  let factories = "";
  for (const name of Object.keys(BURST_POOLS)) {
    writeFile(`entities/fx/fx_${name}.go`, comp("fx", name));
    factories += `embedded_components {\n  id: "fx_${name}"\n  type: "factory"\n  data: "prototype: \\"/entities/fx/fx_${name}.go\\"\\n"\n}\n`;
  }
  // keep main/factories.go in sync (append / replace the generated block)
  const facPath = path.join(ROOT, "main/factories.go");
  let fac = fs.readFileSync(facPath, "utf8");
  const eol = fac.includes("\r\n") ? "\r\n" : "\n";
  fac = fac.replace(/\r\n/g, "\n").replace(/embedded_components \{\n  id: "fx_[a-z_]+"\n  type: "factory"\n  data: "prototype: \\"\/entities\/fx\/[a-z_]+\.go\\"\\n"\n\}\n/g, "");
  fac = fac.replace(/\n*$/, "\n") + factories;
  fs.writeFileSync(facPath, fac.replace(/\n/g, eol));
  writeFile("modules/fx_pools.lua", "-- Auto-generated by tools/gen_visuals.js: pooled one-shot effect objects per effect name.\nreturn {\n"
    + Object.entries(BURST_POOLS).map(([k, v]) => `    ${k} = ${v},\n`).join("") + "}\n");
}

// ---------------------------------------------------------------------------------------------
// Voxel materials (world palette + kart voxels share the shaders; detail.x switches kart bevels).
// Lighting constants live in the vertex program, per-pixel animation/fog ones in the fragment one.
// ---------------------------------------------------------------------------------------------
function generateMaterials() {
  const c = (kind, name, type, v) => `${kind}_constants {\n  name: "${name}"\n  type: CONSTANT_TYPE_${type}\n`
    + (v ? `  value {\n    x: ${v[0]}\n    y: ${v[1]}\n    z: ${v[2]}\n    w: ${v[3]}\n  }\n` : "") + "}\n";
  for (const [name, kart] of [["voxel_palette", 0], ["voxel_kart", 1]]) {
    let s = `name: "${name}"\ntags: "model"\nvertex_program: "/assets/materials/voxel_palette.vp"\n`
      + `fragment_program: "/assets/materials/voxel_palette.fp"\nvertex_space: VERTEX_SPACE_LOCAL\n`;
    s += c("vertex", "mtx_world", "WORLD") + c("vertex", "mtx_worldview", "WORLDVIEW") + c("vertex", "mtx_view", "VIEW")
      + c("vertex", "mtx_proj", "PROJECTION") + c("vertex", "mtx_normal", "NORMAL")
      + c("vertex", "sun_dir", "USER", [-0.35, 0.8, 0.48, 0]) + c("vertex", "sun_color", "USER", [1, 0.95, 0.85, 0.72])
      + c("vertex", "amb_sky", "USER", [0.62, 0.68, 0.78, 1]) + c("vertex", "amb_ground", "USER", [0.42, 0.38, 0.36, 1])
      + c("vertex", "detail", "USER", [kart, 0.34, 1, 0]);
    s += c("fragment", "tint", "USER", [1, 1, 1, 1]) + c("fragment", "fog_color", "USER", [0.75, 0.9, 1, 1])
      + c("fragment", "fog_params", "USER", [90, 300, 0.9, 0]) + c("fragment", "fx_params", "USER", [0, 0, 0, 0]);
    s += "samplers {\n  name: \"tex0\"\n  wrap_u: WRAP_MODE_CLAMP_TO_EDGE\n  wrap_v: WRAP_MODE_CLAMP_TO_EDGE\n"
      + "  filter_min: FILTER_MODE_MIN_NEAREST\n  filter_mag: FILTER_MODE_MAG_NEAREST\n  max_anisotropy: 1.0\n}\nmax_page_count: 0\n";
    writeFile(`assets/materials/${name}.material`, s);
  }
}

generateSkyDome();
generateBlitQuad();
generateSprites();
generateParticles();
generateMaterials();
console.log(`Generated sky dome, ${SPRITES.length} sprites, ${Object.keys(FX).length} particle effects.`);
