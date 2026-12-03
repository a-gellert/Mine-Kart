// Procedural asset generator for Block Kart: Crash & Craft 3D
// Generates:
// 1. assets/fonts/main.font
// 2. assets/textures/palette_256.png (sunny voxel palette, no pure #000000)
// 3. assets/buffers/kart_0..9.buffer (template vertex buffers for dynamic voxel mesh)
// 4. assets/models/*.gltf (props, wheels, projectiles, 4 3D biome tracks, derby tile)
// 5. data/tracks_generated.lua (exact checkpoints, item boxes, destructibles, bridges, decor)
// 6. assets/ui/*.png + assets/atlases/ui.atlas
// 7. assets/sfx/*.wav (compact 16kHz mono SFX + looping arcade beat)

const fs = require("fs");
const path = require("path");
const zlib = require("zlib");

const ROOT = path.resolve(__dirname, "..");

// Deterministic PRNG
{
  let seed = 20261202;
  Math.random = () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
}

function writeFile(relPath, content) {
  const full = path.join(ROOT, relPath);
  fs.mkdirSync(path.dirname(full), { recursive: true });
  fs.writeFileSync(full, content);
}

// ============================================================================
// Minimal PNG Encoder (RGBA)
// ============================================================================
const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
    t[n] = c >>> 0;
  }
  return t;
})();

function crc32(buf) {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

function pngChunk(type, data) {
  const len = Buffer.alloc(4);
  len.writeUInt32BE(data.length, 0);
  const typeBuf = Buffer.from(type, "ascii");
  const crcBuf = Buffer.alloc(4);
  crcBuf.writeUInt32BE(crc32(Buffer.concat([typeBuf, data])), 0);
  return Buffer.concat([len, typeBuf, data, crcBuf]);
}

function writePng(relPath, width, height, rgba) {
  const raw = Buffer.alloc((width * 4 + 1) * height);
  for (let y = 0; y < height; y++) {
    const rowStart = y * (width * 4 + 1);
    raw[rowStart] = 0;
    rgba.copy(raw, rowStart + 1, y * width * 4, (y + 1) * width * 4);
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(width, 0);
  ihdr.writeUInt32BE(height, 4);
  ihdr[8] = 8;
  ihdr[9] = 6;
  const idat = zlib.deflateSync(raw, { level: 9 });
  const sig = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);
  writeFile(relPath, Buffer.concat([sig, pngChunk("IHDR", ihdr), pngChunk("IDAT", idat), pngChunk("IEND", Buffer.alloc(0))]));
}

function hexToRgba(hex, a = 255) {
  const h = hex.replace("#", "");
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16), a];
}

// ============================================================================
// 1. Font (main.font)
// ============================================================================
function generateFont() {
  const ascii = [];
  for (let c = 32; c <= 126; c++) ascii.push(String.fromCharCode(c));
  const extra =
    "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ" +
    "абвгдеёжзийклмнопрстуфхцчшщъыьэюя" +
    "ÁÀÂÃÉÊÍÓÔÕÚÇáàâãéêíóôõúç" +
    "ÇĞİÖŞÜçğıöşü" +
    "°×%+-•→—/#";
  const seen = new Set(ascii);
  let chars = ascii.join("");
  for (const ch of extra) {
    if (!seen.has(ch)) { seen.add(ch); chars += ch; }
  }
  let escaped = "";
  for (const ch of chars) {
    const code = ch.charCodeAt(0);
    if (ch === "\\" || ch === '"') escaped += "\\" + ch;
    else if (code >= 32 && code <= 126) escaped += ch;
    else {
      const buf = Buffer.from(ch, "utf8");
      for (const b of buf) escaped += "\\" + b.toString(8).padStart(3, "0");
    }
  }
  const content = `font: "/assets/fonts/Nunito-Black.ttf"
material: "/builtins/fonts/font-df.material"
size: 42
outline_alpha: 1.0
outline_width: 3.0
shadow_blur: 0
output_format: TYPE_DISTANCE_FIELD
render_mode: MODE_MULTI_LAYER
characters: "${escaped}"
`;
  writeFile("assets/fonts/main.font", content);
}

// ============================================================================
// 2. Palette 256x256 (16x16 cells, sunny voxel palette, graphite #181A20 min)
// ============================================================================
function generatePalette() {
  const W = 256, H = 256;
  const buf = Buffer.alloc(W * H * 4);
  for (let i = 0; i < W * H; i++) {
    buf[i * 4] = 24; buf[i * 4 + 1] = 26; buf[i * 4 + 2] = 32; buf[i * 4 + 3] = 255;
  }

  function fillCell(col, row, hex, accentHex) {
    const [r, g, b, a] = hexToRgba(hex, 255);
    const [ar, ag, ab] = accentHex ? hexToRgba(accentHex, 255) : [r, g, b];
    const x0 = col * 16, y0 = row * 16;
    for (let y = y0; y < y0 + 16; y++) {
      for (let x = x0; x < x0 + 16; x++) {
        const edge = (x === x0 || y === y0 || x === x0 + 15 || y === y0 + 15);
        const idx = (y * W + x) * 4;
        buf[idx] = edge ? ar : r;
        buf[idx + 1] = edge ? ag : g;
        buf[idx + 2] = edge ? ab : b;
        buf[idx + 3] = a;
      }
    }
  }

  // Row 0: Core chassis, wheels, driver helmets
  const row0 = [
    ["#181A20", "#262933"], // 0: Tire Graphite
    ["#CFD8DC", "#90A4AE"], // 1: Rim Silver
    ["#546E7A", "#37474F"], // 2: Chassis Steel
    ["#D97724", "#A85616"], // 3: Seat Leather
    ["#2D8CFF", "#1C66C7"], // 4: Player Suit Blue
    ["#F4F7FA", "#D0DAE5"], // 5: Helmet White
    ["#26C6DA", "#1997A8"], // 6: Visor Aqua
    ["#F5A623", "#C77D12"], // 7: Engine Gold
    ["#2B303C", "#181A20"], // 8: Exhaust Dark
    ["#E53935", "#B71C1C"], // 9: Steering / Trim Red
    ["#E53935", "#B71C1C"], // 10: Bot Crimson
    ["#43A047", "#2E7D32"], // 11: Bot Emerald
    ["#8E24AA", "#6A1B9A"], // 12: Bot Purple
    ["#FAC033", "#D99B16"], // 13: Bot Gold
    ["#FB8C00", "#EF6C00"], // 14: Bot Orange
    ["#00BFA5", "#00897B"], // 15: Bot Teal
  ];
  row0.forEach(([c, e], i) => fillCell(i, 0, c, e));

  // Row 1: 7 Voxel Block Materials (primary + accent)
  const row1 = [
    ["#B87A42", "#8C582B"], // 0: Wood Oak
    ["#966031", "#70451E"], // 1: Wood Trim
    ["#8B95A1", "#68727E"], // 2: Stone Cobble
    ["#6A7480", "#4F5761"], // 3: Stone Dark
    ["#2E2044", "#181A20"], // 4: Obsidian
    ["#4D3570", "#2E2044"], // 5: Obsidian Shine
    ["#5CE63E", "#38B824"], // 6: Slime
    ["#38B824", "#288F19"], // 7: Slime Inner
    ["#E53935", "#B71C1C"], // 8: TNT Red
    ["#F2F4F7", "#CFD8DC"], // 9: TNT Band
    ["#52E0FF", "#28B8DE"], // 10: Blue Ice
    ["#A3F3FF", "#52E0FF"], // 11: Ice Bright
    ["#D92638", "#9E1624"], // 12: Redstone
    ["#8A1724", "#5C0E17"], // 13: Redstone Dark
  ];
  row1.forEach(([c, e], i) => fillCell(i, 1, c, e));

  // Row 2: Track & Biome Surfaces
  const row2 = [
    ["#404859", "#343B4A"], // 0: Road Asphalt
    ["#EFF4FA", "#CFD8DC"], // 1: Road Stripe White
    ["#E53935", "#C62828"], // 2: Curb Red
    ["#FAC033", "#E0A219"], // 3: Curb Yellow
    ["#F2C96B", "#DEB04E"], // 4: Sand Gold
    ["#E0AE4B", "#C79536"], // 5: Sand Warm
    ["#82EBFF", "#57D2ED"], // 6: Ice Track
    ["#F2F8FC", "#D8E7F0"], // 7: Snow
    ["#A86E38", "#7D4E23"], // 8: Wood Bridge
    ["#7D4E23", "#5C3716"], // 9: Wood Bridge Dark
    ["#C96B42", "#A1502D"], // 10: Canyon Rock
    ["#944829", "#70341C"], // 11: Canyon Dark
    ["#2D313D", "#1E212B"], // 12: Basalt
    ["#48C748", "#34A334"], // 13: Tropical Grass
    ["#8A5A36", "#664024"], // 14: Palm Trunk
    ["#2A7B4F", "#1D5938"], // 15: Pine Green
  ];
  row2.forEach(([c, e], i) => fillCell(i, 2, c, e));

  // Row 3: Water, Walls, Destructibles, Derby Arena
  const row3 = [
    ["#1FB8D8", "#1799B5"], // 0: Water Turquoise
    ["#1688B0", "#116B8C"], // 1: Deep Water
    ["#768291", "#576270"], // 2: Wall Stone
    ["#9C6635", "#6B431E"], // 3: Cracked Wood Wall
    ["#6E7885", "#4B535E"], // 4: Cracked Stone Wall
    ["#35C2D6", "#239AAD"], // 5: Derby Tile A
    ["#F5A623", "#C98212"], // 6: Derby Tile B
    ["#232630", "#181A20"], // 7: Crater Dark
    ["#181A20", "#181A20"], // 8: Shadow Blob
    ["#E6D2A2", "#C4AF7E"], // 9: Totem Sand
    ["#485466", "#313A47"], // 10: Mine Rail / Metal
    ["#D94136", "#A62B22"], // 11: Barrel Red
  ];
  row3.forEach(([c, e], i) => fillCell(i, 3, c, e));

  // Row 4: Reference Tropical Atoll, Dunes, Palms, Totem, Cliffs, Waves
  const row4 = [
    ["#F5D88E", "#E6C26E"], // 0: Light Sunlit Sand
    ["#E6BE67", "#CFA148"], // 1: Mid Warm Sand
    ["#CC9A42", "#B07F2C"], // 2: Deep Sand / Track Groove
    ["#5CE048", "#3FB830"], // 3: Palm Leaf Sunlit
    ["#39AD32", "#268222"], // 4: Palm Leaf Mid
    ["#257824", "#185418"], // 5: Palm Leaf Shadow
    ["#9E6034", "#784420"], // 6: Palm Trunk Light / Cedar Fence
    ["#70401E", "#522D12"], // 7: Palm Trunk Dark / Fence Dark
    ["#8C5024", "#663716"], // 8: Tiki Carved Wood
    ["#542C14", "#381B0B"], // 9: Tiki Dark Wood / Mouth
    ["#FAF3DF", "#DFD3B8"], // 10: Tiki Teeth / Foam Cream
    ["#D9382E", "#A6211B"], // 11: Tiki Red Accent
    ["#9C8675", "#7A6759"], // 12: Cliff Sandstone-Grey
    ["#756256", "#57483E"], // 13: Cliff Shadow Rock
    ["#C7A57E", "#A38360"], // 14: Viaduct Warm Stone
    ["#F0FAFF", "#C4EDFA"], // 15: Ocean Wave Crest White
  ];
  row4.forEach(([c, e], i) => fillCell(i, 4, c, e));

  // Row 5: Extra Biome & Prop Detail Colors
  const row5 = [
    ["#27B5D9", "#1B8EB0"], // 0: Lagoon Turquoise
    ["#1576A3", "#0E567A"], // 1: Deep Ocean Blue
    ["#B8F5FF", "#7CE3FA"], // 2: Item Box Ice Frame
    ["#4A3526", "#302116"], // 3: Dark Bark / Post Shadow
    ["#D9824C", "#B06032"], // 4: Canyon Terracotta Light
    ["#A34E2E", "#7A361E"], // 5: Canyon Terracotta Dark
    ["#DCEFF7", "#B8D6E6"], // 6: Glacial Highlight
    ["#4EA8DE", "#3280B3"], // 7: Glacial Deep Ice
    ["#3E4252", "#282B38"], // 8: Caldera Charcoal Basalt
    ["#69352E", "#4A221D"], // 9: Caldera Scorched Rock
    ["#63C74D", "#459934"], // 10: Tropical Bush Green
    ["#FFD25A", "#E0A82E"], // 11: Gold Trim / Coconut
  ];
  row5.forEach(([c, e], i) => fillCell(i, 5, c, e));

  // Rows 14 & 15: Emissives (GL v < 0.13)
  const row14 = [
    "#00F0FF", // 0: Boost Cyan
    "#76FF03", // 1: Boost Lime
    "#FF6D00", // 2: Lava Bright
    "#FFD600", // 3: Lava Core
    "#FF2A3C", // 4: Redstone Glow
    "#4DFF3B", // 5: Creeper Green
    "#38BDF8", // 6: Drift Blue
    "#FF8F00", // 7: Drift Orange
    "#C040FF", // 8: Drift Purple
    "#FFD54F", // 9: Item Box Gold
    "#FF3D57", // 10: Meteor Red
    "#FFFFFF", // 11: White Flash
    "#4AE880", // 12: Repair Green
    "#B352FF", // 13: Ender Violet
    "#FFE44D", // 14: Sun / Tiki Eye Gold Glow
    "#9CF4FF", // 15: Item Box Cyan-Ice Glow
  ];
  row14.forEach((c, i) => {
    fillCell(i, 14, c, c);
    fillCell(i, 15, c, c);
  });

  writePng("assets/textures/palette_256.png", W, H, buf);
}

// ============================================================================
// 3. Template .buffer files for dynamic voxel mesh (kart_0..9)
// ============================================================================
function generateBuffers() {
  const tpl = JSON.stringify([
    { name: "position", type: "float32", count: 3, data: [0, 0, 0, 0.01, 0, 0, 0, 0.01, 0] },
    { name: "normal", type: "float32", count: 3, data: [0, 1, 0, 0, 1, 0, 0, 1, 0] },
    { name: "texcoord0", type: "float32", count: 2, data: [0.5, 0.5, 0.5, 0.5, 0.5, 0.5] },
  ]);
  for (let i = 0; i < 10; i++) {
    writeFile(`assets/buffers/kart_${i}.buffer`, tpl);
  }
}

// ============================================================================
// 4. glTF 2.0 Mesh Builder (Self-Contained Embedded Buffer)
// ============================================================================
function cellUV(col, row) {
  return [(col + 0.5) / 16, (row + 0.5) / 16];
}

class MeshBuilder {
  constructor() {
    this.positions = [];
    this.normals = [];
    this.uvs = [];
    this.indices = [];
  }

  addTri(a, b, c, col, row) {
    const ux = c[0] - a[0], uy = c[1] - a[1], uz = c[2] - a[2];
    const vx = b[0] - a[0], vy = b[1] - a[1], vz = b[2] - a[2];
    let nx = vy * uz - vz * uy;
    let ny = vz * ux - vx * uz;
    let nz = vx * uy - vy * ux;
    const len = Math.hypot(nx, ny, nz) || 1;
    nx /= len; ny /= len; nz /= len;
    const [u, v] = cellUV(col, row);
    const base = this.positions.length / 3;
    for (const p of [a, b, c]) {
      this.positions.push(p[0], p[1], p[2]);
      this.normals.push(nx, ny, nz);
      this.uvs.push(u, v);
    }
    this.indices.push(base, base + 1, base + 2);
  }

  addQuad(a, b, c, d, col, row) {
    this.addTri(a, b, c, col, row);
    this.addTri(a, c, d, col, row);
  }

  // Quad guaranteed to face `want` (front face = (b-a)x(c-a), back faces are culled):
  // flips the winding when the given corner order points the other way.
  addQuadN(a, b, c, d, col, row, want) {
    const n = [
      (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]),
      (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]),
      (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]),
    ];
    if (n[0] * want[0] + n[1] * want[1] + n[2] * want[2] < 0) this.addQuad(a, d, c, b, col, row);
    else this.addQuad(a, b, c, d, col, row);
  }

  addBox(cx, cy, cz, sx, sy, sz, col, row, topCol = col, topRow = row) {
    const hx = sx * 0.5, hy = sy * 0.5, hz = sz * 0.5;
    const p = [
      [cx - hx, cy - hy, cz + hz], // 0
      [cx + hx, cy - hy, cz + hz], // 1
      [cx + hx, cy + hy, cz + hz], // 2
      [cx - hx, cy + hy, cz + hz], // 3
      [cx - hx, cy - hy, cz - hz], // 4
      [cx + hx, cy - hy, cz - hz], // 5
      [cx + hx, cy + hy, cz - hz], // 6
      [cx - hx, cy + hy, cz - hz], // 7
    ];
    this.addQuad(p[0], p[1], p[2], p[3], col, row); // +Z
    this.addQuad(p[5], p[4], p[7], p[6], col, row); // -Z
    this.addQuad(p[1], p[5], p[6], p[2], col, row); // +X
    this.addQuad(p[4], p[0], p[3], p[7], col, row); // -X
    this.addQuad(p[3], p[2], p[6], p[7], topCol, topRow); // +Y
    this.addQuad(p[4], p[5], p[1], p[0], col, row); // -Y
  }

  addDisc(cx, cy, cz, radius, sides, col, row, flip = false) {
    const pts = [];
    for (let i = 0; i < sides; i++) {
      const a = (i / sides) * Math.PI * 2;
      pts.push([cx + Math.cos(a) * radius, cy, cz + Math.sin(a) * radius]);
    }
    const center = [cx, cy, cz];
    for (let i = 0; i < sides; i++) {
      const next = (i + 1) % sides;
      if (flip) this.addTri(center, pts[i], pts[next], col, row);
      else this.addTri(center, pts[next], pts[i], col, row);
    }
  }

  toGltf(name) {
    if (this.positions.length === 0) {
      // Tiny fallback tri outside view so static mesh never fails empty buffer validation
      this.addTri([0, -100, 0], [0.01, -100, 0], [0, -100, 0.01], 0, 2);
    }
    const vCount = this.positions.length / 3;
    const iCount = this.indices.length;
    const posBuf = Buffer.alloc(this.positions.length * 4);
    const normBuf = Buffer.alloc(this.normals.length * 4);
    const uvBuf = Buffer.alloc(this.uvs.length * 4);
    const idxBuf = Buffer.alloc(iCount * 4);

    let minX = Infinity, minY = Infinity, minZ = Infinity;
    let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
    for (let i = 0; i < vCount; i++) {
      const x = this.positions[i * 3], y = this.positions[i * 3 + 1], z = this.positions[i * 3 + 2];
      if (x < minX) minX = x; if (y < minY) minY = y; if (z < minZ) minZ = z;
      if (x > maxX) maxX = x; if (y > maxY) maxY = y; if (z > maxZ) maxZ = z;
      posBuf.writeFloatLE(x, i * 12);
      posBuf.writeFloatLE(y, i * 12 + 4);
      posBuf.writeFloatLE(z, i * 12 + 8);
      normBuf.writeFloatLE(this.normals[i * 3], i * 12);
      normBuf.writeFloatLE(this.normals[i * 3 + 1], i * 12 + 4);
      normBuf.writeFloatLE(this.normals[i * 3 + 2], i * 12 + 8);
      uvBuf.writeFloatLE(this.uvs[i * 2], i * 8);
      uvBuf.writeFloatLE(this.uvs[i * 2 + 1], i * 8 + 4);
    }
    for (let i = 0; i < iCount; i++) idxBuf.writeUInt32LE(this.indices[i], i * 4);

    const bin = Buffer.concat([posBuf, normBuf, uvBuf, idxBuf]);
    const b64 = bin.toString("base64");
    const posLen = posBuf.length, normLen = normBuf.length, uvLen = uvBuf.length, idxLen = idxBuf.length;

    const gltf = {
      asset: { version: "2.0", generator: "BlockKartAssetGen" },
      scene: 0,
      scenes: [{ nodes: [0] }],
      nodes: [{ mesh: 0, name }],
      meshes: [{
        name,
        primitives: [{
          attributes: { POSITION: 0, NORMAL: 1, TEXCOORD_0: 2 },
          indices: 3,
        }],
      }],
      buffers: [{ uri: "data:application/octet-stream;base64," + b64, byteLength: bin.length }],
      bufferViews: [
        { buffer: 0, byteOffset: 0, byteLength: posLen, target: 34962 },
        { buffer: 0, byteOffset: posLen, byteLength: normLen, target: 34962 },
        { buffer: 0, byteOffset: posLen + normLen, byteLength: uvLen, target: 34962 },
        { buffer: 0, byteOffset: posLen + normLen + uvLen, byteLength: idxLen, target: 34963 },
      ],
      accessors: [
        { bufferView: 0, componentType: 5126, count: vCount, type: "VEC3", min: [minX, minY, minZ], max: [maxX, maxY, maxZ] },
        { bufferView: 1, componentType: 5126, count: vCount, type: "VEC3" },
        { bufferView: 2, componentType: 5126, count: vCount, type: "VEC2" },
        { bufferView: 3, componentType: 5125, count: iCount, type: "SCALAR" },
      ],
    };
    return JSON.stringify(gltf);
  }
}

function writeModel(name, builder) {
  writeFile(`assets/models/${name}.gltf`, builder.toGltf(name));
}

// ============================================================================
// 5. Common Props & Kart Parts (.gltf)
// ============================================================================
const BRIDGE_LEN = 30.0;     // keep in sync with entities/track_props/bridge_*.go collision half-extent z
const RAVINE_DEPTH = 4.5;    // drivable dip under every bridge (detour once the span collapses)

function generatePropModels() {
  // Chunky voxel kart wheel (0.42m radius, 0.34m wide)
  {
    const m = new MeshBuilder();
    m.addBox(0, 0, 0, 0.36, 0.80, 0.80, 0, 0);
    m.addBox(0, 0, 0, 0.40, 0.48, 0.48, 1, 0);
    m.addBox(0, 0, 0, 0.43, 0.22, 0.22, 0, 0);
    writeModel("wheel", m);
  }
  // Blob shadow disc
  {
    const m = new MeshBuilder();
    m.addDisc(0, 0.04, 0, 1.5, 12, 8, 3, false);
    writeModel("shadow_blob", m);
  }
  // Item box cube (multi-voxel question cube)
  {
    const m = new MeshBuilder();
    m.addBox(0, 0, 0, 1.35, 1.35, 1.35, 9, 14);
    m.addBox(0, 0, 0, 1.45, 0.32, 1.45, 11, 14);
    m.addBox(0, 0, 0, 0.32, 1.45, 1.45, 11, 14);
    writeModel("item_box", m);
  }
  // Destructible wood wall (4.2m wide x 2.6m tall x 1.0m thick)
  {
    const m = new MeshBuilder();
    for (let gx = -2; gx <= 2; gx++) {
      for (let gy = 0; gy < 3; gy++) {
        const col = ((gx + gy) % 2 === 0) ? 0 : 3;
        const row = ((gx + gy) % 2 === 0) ? 1 : 3;
        m.addBox(gx * 0.9, 0.45 + gy * 0.85, 0, 0.86, 0.82, 0.95, col, row);
      }
    }
    writeModel("destructible_wood", m);
  }
  // Destructible stone wall
  {
    const m = new MeshBuilder();
    for (let gx = -2; gx <= 2; gx++) {
      for (let gy = 0; gy < 3; gy++) {
        const col = ((gx + gy) % 2 === 0) ? 2 : 4;
        const row = ((gx + gy) % 2 === 0) ? 1 : 3;
        m.addBox(gx * 0.9, 0.45 + gy * 0.85, 0, 0.86, 0.82, 0.98, col, row);
      }
    }
    writeModel("destructible_stone", m);
  }
  // Collapsible wooden bridge span (10m wide x BRIDGE_LEN long): spans the whole ravine gap
  // (22..29 m on the generated tracks) with ~1 m overlap onto the road at each end.
  {
    const m = new MeshBuilder();
    m.addBox(0, -0.35, 0, 10.0, 0.70, BRIDGE_LEN, 8, 2, 0, 1);
    m.addBox(-4.8, 0.35, 0, 0.45, 0.7, BRIDGE_LEN, 9, 2);
    m.addBox(4.8, 0.35, 0, 0.45, 0.7, BRIDGE_LEN, 9, 2);
    for (let z = -BRIDGE_LEN / 2 + 2; z < BRIDGE_LEN / 2; z += 4) {
      m.addBox(-4.8, -1.6, z, 0.5, 2.4, 0.5, 9, 2); // support posts
      m.addBox(4.8, -1.6, z, 0.5, 2.4, 0.5, 9, 2);
    }
    writeModel("bridge_wood", m);
  }
  // Collapsible ice bridge span
  {
    const m = new MeshBuilder();
    m.addBox(0, -0.35, 0, 10.0, 0.70, BRIDGE_LEN, 10, 1, 6, 2);
    m.addBox(-4.8, 0.30, 0, 0.45, 0.6, BRIDGE_LEN, 11, 1);
    m.addBox(4.8, 0.30, 0, 0.45, 0.6, BRIDGE_LEN, 11, 1);
    for (let z = -BRIDGE_LEN / 2 + 2; z < BRIDGE_LEN / 2; z += 4) {
      m.addBox(-4.8, -1.6, z, 0.5, 2.4, 0.5, 11, 1);
      m.addBox(4.8, -1.6, z, 0.5, 2.4, 0.5, 11, 1);
    }
    writeModel("bridge_ice", m);
  }
  // Voxel Derby Arena Tile (8.8m x 1.2m x 8.8m)
  {
    const m = new MeshBuilder();
    m.addBox(0, -0.6, 0, 8.75, 1.2, 8.75, 2, 3, 5, 3);
    m.addBox(0, -0.02, 0, 7.6, 0.08, 7.6, 6, 3);
    writeModel("arena_tile", m);
  }
  // Crater & Lava Decals
  {
    const m = new MeshBuilder();
    m.addDisc(0, 0.06, 0, 2.2, 10, 7, 3, false);
    m.addDisc(0, 0.09, 0, 1.3, 8, 8, 3, false);
    writeModel("decal_crater", m);
  }
  {
    const m = new MeshBuilder();
    m.addDisc(0, 0.06, 0, 2.5, 10, 2, 14, false);
    m.addDisc(0, 0.09, 0, 1.5, 8, 3, 14, false);
    writeModel("decal_lava", m);
  }
  // Voxel shard (0.34m cube)
  {
    const m = new MeshBuilder();
    m.addBox(0, 0, 0, 0.36, 0.36, 0.36, 11, 14);
    writeModel("voxel_shard", m);
  }
  // Creeper torpedo
  {
    const m = new MeshBuilder();
    m.addBox(0, 0, 0, 0.65, 0.65, 1.5, 5, 14);
    m.addBox(0, 0.1, 0.55, 0.48, 0.48, 0.5, 11, 14);
    m.addBox(0, 0, -0.7, 0.4, 0.4, 0.5, 2, 14);
    writeModel("projectile_torpedo", m);
  }
  // Obsidian meteor
  {
    const m = new MeshBuilder();
    m.addBox(0, 0, 0, 1.8, 1.8, 1.8, 4, 1);
    m.addBox(0, 0.2, 0, 1.3, 2.1, 1.3, 10, 14);
    writeModel("projectile_meteor", m);
  }
  // Slime piston pulse wave
  {
    const m = new MeshBuilder();
    m.addBox(0, 0, 0, 3.2, 0.85, 0.9, 6, 1);
    m.addBox(0, 0, 0.3, 2.6, 0.55, 0.4, 7, 1);
    writeModel("piston_wave", m);
  }
  // Pickaxe-Drill cone
  {
    const m = new MeshBuilder();
    m.addBox(0, 0, 0, 1.6, 1.6, 1.6, 0, 14);
    m.addBox(0, 0, 1.1, 1.0, 1.0, 1.1, 9, 14);
    m.addBox(0, 0, 1.9, 0.5, 0.5, 0.8, 11, 14);
    writeModel("drill_cone", m);
  }
  // Start/Finish Arch
  {
    const m = new MeshBuilder();
    m.addBox(-7.2, 3.5, 0, 1.2, 7.0, 1.2, 2, 3);
    m.addBox(7.2, 3.5, 0, 1.2, 7.0, 1.2, 2, 3);
    for (let i = -6; i <= 6; i++) {
      const white = (i % 2 === 0);
      m.addBox(i * 1.1, 6.8, 0, 1.1, 1.2, 1.2, white ? 1 : 0, white ? 2 : 0);
    }
    writeModel("finish_arch", m);
  }
  // Biome decorations
  {
    const m = new MeshBuilder();
    m.addBox(0, 2.0, 0, 0.85, 4.2, 0.85, 14, 2);
    m.addBox(0, 4.3, 0, 3.4, 0.65, 1.1, 13, 2);
    m.addBox(0, 4.3, 0, 1.1, 0.65, 3.4, 13, 2);
    writeModel("decor_palm", m);
  }
  {
    const m = new MeshBuilder();
    m.addBox(0, 1.8, 0, 1.2, 3.6, 1.2, 9, 3);
    m.addBox(0, 3.1, 0.6, 0.9, 0.35, 0.25, 2, 14);
    writeModel("decor_totem", m);
  }
  {
    const m = new MeshBuilder();
    m.addBox(0, 1.5, 0, 2.6, 3.0, 2.4, 10, 2);
    m.addBox(0.5, 2.8, -0.3, 1.6, 1.8, 1.6, 11, 2);
    writeModel("decor_rock", m);
  }
  {
    const m = new MeshBuilder();
    m.addBox(0, 1.0, 0, 0.7, 2.0, 0.7, 14, 2);
    m.addBox(0, 2.5, 0, 2.6, 1.6, 2.6, 15, 2);
    m.addBox(0, 3.9, 0, 1.8, 1.4, 1.8, 15, 2);
    m.addBox(0, 4.9, 0, 0.9, 1.0, 0.9, 7, 2);
    writeModel("decor_pine", m);
  }
  {
    const m = new MeshBuilder();
    m.addBox(0, 3.0, 0, 2.2, 6.0, 2.2, 4, 1);
    m.addBox(0, 3.5, 0, 2.35, 0.6, 2.35, 2, 14);
    writeModel("decor_pillar", m);
  }

  // ---- Drive FX (emissive white cell 11,14 -> coloured at runtime through the "tint" constant)
  // Drift spark / turbo ember
  {
    const m = new MeshBuilder();
    m.addBox(0, 0, 0, 0.18, 0.18, 0.18, 11, 14);
    writeModel("fx_spark", m);
  }
  // Twin exhaust flame (child of the kart at the exhaust tips; flames point backwards -Z)
  {
    const m = new MeshBuilder();
    for (const sx of [-0.34, 0.34]) {
      m.addBox(sx, 0, -0.12, 0.30, 0.30, 0.24, 11, 14);
      m.addBox(sx, 0.02, -0.38, 0.22, 0.22, 0.28, 11, 14);
      m.addBox(sx, 0.04, -0.64, 0.12, 0.12, 0.26, 11, 14);
    }
    writeModel("fx_exhaust_flame", m);
  }
  // Tier-3 fire shield: glowing voxel cage around the kart + flame tongues on the corners
  {
    const m = new MeshBuilder();
    const hx = 1.62, y0 = 0.15, y1 = 2.55, hz = 2.45, t = 0.12;
    for (const sx of [-hx, hx]) for (const sz of [-hz, hz]) {
      m.addBox(sx, (y0 + y1) / 2, sz, t, y1 - y0, t, 11, 14);      // vertical edges
      m.addBox(sx, y1 + 0.25, sz, 0.26, 0.5, 0.26, 11, 14);         // corner flame tongue
    }
    for (const y of [y0, y1]) {
      for (const sz of [-hz, hz]) m.addBox(0, y, sz, hx * 2, t, t, 11, 14);
      for (const sx of [-hx, hx]) m.addBox(sx, y, 0, t, t, hz * 2, 11, 14);
    }
    writeModel("fx_fire_shield", m);
  }
  // Shortcut marker: chunky down-pointing voxel arrow floating over breakable walls
  {
    const m = new MeshBuilder();
    m.addBox(0, 1.55, 0, 0.55, 1.1, 0.55, 11, 14); // shaft
    m.addBox(0, 0.86, 0, 1.75, 0.32, 0.55, 11, 14); // head rows, widest at the top
    m.addBox(0, 0.54, 0, 1.15, 0.32, 0.55, 11, 14);
    m.addBox(0, 0.22, 0, 0.55, 0.32, 0.55, 11, 14);
    writeModel("fx_arrow", m);
  }
  // Meteor impact warning: dotted red ring (blast radius 7 m) over a dark translucent disc
  {
    const m = new MeshBuilder();
    m.addDisc(0, 0.02, 0, 7.0, 24, 13, 1, false);
    const n = 30;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2;
      m.addBox(Math.cos(a) * 7.0, 0.12, Math.sin(a) * 7.0, 0.62, 0.2, 0.62, 10, 14);
    }
    m.addBox(0, 0.12, 0, 0.9, 0.2, 0.9, 10, 14); // bullseye
    writeModel("fx_warn_ring", m);
  }
  // Explosion: chunky voxel ball (unit radius, scaled at runtime to the blast radius)
  {
    const m = new MeshBuilder();
    m.addBox(0, 0, 0, 1.5, 1.5, 1.5, 11, 14);
    m.addBox(0, 0, 0, 2.0, 0.9, 0.9, 11, 14);
    m.addBox(0, 0, 0, 0.9, 2.0, 0.9, 11, 14);
    m.addBox(0, 0, 0, 0.9, 0.9, 2.0, 11, 14);
    for (const sx of [-1, 1]) for (const sy of [-1, 1]) for (const sz of [-1, 1]) {
      m.addBox(sx * 0.62, sy * 0.62, sz * 0.62, 0.55, 0.55, 0.55, 11, 14);
    }
    writeModel("fx_blast", m);
  }
  // ---- T5.1 biome scenery -------------------------------------------------------------
  // Canyon mesa: stacked, stepped rock blocks
  {
    const m = new MeshBuilder();
    m.addBox(0, 2.5, 0, 9.0, 5.0, 7.5, 10, 2, 11, 2);
    m.addBox(0.8, 6.5, -0.5, 6.5, 3.0, 5.5, 11, 2, 10, 2);
    m.addBox(-0.6, 9.2, 0.4, 3.8, 2.4, 3.4, 10, 2, 11, 2);
    m.addBox(3.6, 1.2, 3.2, 2.4, 2.4, 2.0, 11, 2);
    writeModel("rock_mesa", m);
  }
  // Mine tunnel: three timber portal frames + plank roof + lantern, spans the road (20 m wide)
  {
    const m = new MeshBuilder();
    for (const z of [-4, 0, 4]) {
      m.addBox(-10.4, 3.2, z, 1.0, 6.4, 1.0, 8, 2);
      m.addBox(10.4, 3.2, z, 1.0, 6.4, 1.0, 8, 2);
      m.addBox(0, 6.7, z, 22.0, 1.0, 1.0, 9, 2);
    }
    m.addBox(0, 7.35, 0, 22.0, 0.3, 9.2, 9, 2);
    m.addBox(0, 6.0, 0, 0.6, 0.6, 0.6, 9, 14); // lantern glow
    writeModel("mine_tunnel", m);
  }
  // Ice spire: crystal stack
  {
    const m = new MeshBuilder();
    m.addBox(0, 2.0, 0, 3.0, 4.0, 3.0, 10, 1, 7, 2);
    m.addBox(0.3, 5.5, 0.2, 2.0, 3.0, 2.0, 11, 1, 7, 2);
    m.addBox(-0.2, 8.0, 0, 1.1, 2.0, 1.1, 11, 1);
    m.addBox(1.8, 1.4, -1.2, 1.2, 2.8, 1.2, 11, 1);
    writeModel("ice_spire", m);
  }
  // Lava fall: basalt cliff with a glowing lava column and a pool
  {
    const m = new MeshBuilder();
    m.addBox(0, 6.0, -1.2, 6.0, 12.0, 2.6, 12, 2);
    m.addBox(0, 5.6, 0.3, 1.8, 11.2, 0.8, 2, 14, 3, 14);
    m.addBox(0, 0.15, 1.6, 4.6, 0.3, 3.0, 2, 14, 3, 14);
    writeModel("lava_fall", m);
  }
  // Ramp arch: glowing gate over the kicker ramp before every jump gap
  {
    const m = new MeshBuilder();
    // posts beyond the guard walls (halfW + shoulder < 10 m), no colliders needed
    m.addBox(-10.4, 3.6, 0, 1.0, 7.2, 1.0, 2, 3);
    m.addBox(10.4, 3.6, 0, 1.0, 7.2, 1.0, 2, 3);
    m.addBox(0, 7.4, 0, 21.8, 0.9, 1.0, 2, 3);
    for (let i = -3; i <= 3; i++) m.addBox(i * 2.0, 7.4, 0.55, 1.0, 0.5, 0.12, i % 2 === 0 ? 0 : 1, 14);
    writeModel("ramp_arch", m);
  }
  // Explosive roadside TNT barrel
  {
    const m = new MeshBuilder();
    m.addBox(0, 0.6, 0, 1.0, 1.2, 1.0, 8, 1, 9, 1);
    m.addBox(0, 0.6, 0, 1.06, 0.22, 1.06, 9, 1);
    m.addBox(0, 1.28, 0, 0.18, 0.18, 0.18, 2, 14); // fuse
    writeModel("tnt_barrel", m);
  }

  // Garage ghost voxel (placement preview): a slightly oversized glowing cube
  {
    const m = new MeshBuilder();
    m.addBox(0, 0, 0, 0.37, 0.37, 0.37, 11, 14);
    writeModel("fx_ghost_voxel", m);
  }
  // Roadside loot crate (wood, gold "?" bands) and ore vein (stone with glowing ore studs)
  {
    const m = new MeshBuilder();
    m.addBox(0, 0.55, 0, 1.1, 1.1, 1.1, 0, 1, 1, 1);
    m.addBox(0, 0.55, 0, 1.16, 0.18, 1.16, 9, 14);
    m.addBox(0, 0.55, 0, 0.18, 1.16, 1.16, 9, 14);
    writeModel("loot_crate", m);
  }
  {
    const m = new MeshBuilder();
    m.addBox(0, 0.62, 0, 1.3, 1.24, 1.3, 2, 1, 3, 1);
    m.addBox(0.4, 0.95, 0.66, 0.3, 0.3, 0.12, 13, 14);   // ender violet
    m.addBox(-0.35, 0.45, 0.66, 0.3, 0.3, 0.12, 4, 14);  // redstone glow
    m.addBox(0.66, 0.4, -0.3, 0.12, 0.3, 0.3, 6, 14);    // ice blue
    m.addBox(-0.66, 0.9, 0.2, 0.12, 0.3, 0.3, 13, 14);
    m.addBox(0.1, 1.25, -0.2, 0.3, 0.12, 0.3, 4, 14);
    writeModel("ore_vein", m);
  }
}

// ============================================================================
// 6. 3D Spline Track Generator + Lua Track Geometry Export
// ============================================================================
function catmullRom(p0, p1, p2, p3, t) {
  const t2 = t * t, t3 = t2 * t;
  return [
    0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
    0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
    0.5 * ((2 * p1[2]) + (-p0[2] + p2[2]) * t + (2 * p0[2] - 5 * p1[2] + 4 * p2[2] - p3[2]) * t2 + (-p0[2] + 3 * p1[2] - 3 * p2[2] + p3[2]) * t3),
  ];
}

function norm3(v) {
  const l = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / l, v[1] / l, v[2] / l];
}

function cross3(a, b) {
  return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
}

const TRACK_SPECS = [
  {
    id: "atoll",
    width: 13.0,
    minY: -9.0,
    clearColor: [0.96, 0.72, 0.45],
    fogParams: [85, 250, 0.85],
    roadUV: [0, 4],
    shoulderUV: [1, 4], // warm beach sand
    shoulderGroup: "sand",
    curbUV: [6, 4],
    floorUV: [0, 5], // turquoise lagoon water plane at y = -4.2
    floorY: -4.2,
    decorModel: "decor_palm",
    bridgeModel: "bridge_wood",
    shortcutModel: "destructible_wood",
    points: [
      [0, 0, -25], [0, 0, 0], [0, 0, 35], [4, 0.2, 72], [28, 1.0, 102],
      [68, 3.0, 108], [105, 5.5, 86], [122, 4.0, 44], [116, 1.0, -4],
      [96, 0.5, -48], [64, 2.2, -82], [24, 3.5, -92], [-14, 1.5, -76], [-18, 0.2, -46]
    ],
    // Segment indices (0..N-1 out of 120):
    bridgeRange: [30, 34],    // wooden pier over lagoon
    jumpGap: [62, 64],        // ramp jump gap
    shortcutAt: 16,           // inner shortcut wall early on lap!
    boosts: [10, 46, 88],
    lavaStrips: [],
    iceZones: [],
  },
  {
    id: "canyon",
    width: 12.5,
    minY: -12.0,
    clearColor: [0.92, 0.62, 0.40],
    fogParams: [75, 250, 0.92],
    roadUV: [10, 2],
    shoulderUV: [11, 2],
    shoulderGroup: "sand",
    curbUV: [3, 2],
    floorUV: [11, 2],
    floorY: -8.0,
    decorModel: "decor_rock",
    bridgeModel: "bridge_wood",
    shortcutModel: "destructible_stone",
    points: [
      [0, 0, -25], [0, 0, 0], [0, 0.5, 36], [18, 3.0, 76], [56, 7.5, 98],
      [100, 11.0, 86], [124, 9.0, 46], [112, 5.0, 0], [82, 2.5, -36],
      [92, 5.5, -78], [58, 7.0, -104], [14, 4.0, -96], [-18, 1.5, -66], [-14, 0.2, -42]
    ],
    bridgeRange: [44, 48],
    jumpGap: [80, 82],
    shortcutAt: 18,
    boosts: [14, 60, 96],
    lavaStrips: [],
    iceZones: [],
  },
  {
    id: "peaks",
    width: 13.0,
    minY: -12.0,
    clearColor: [0.58, 0.82, 0.98],
    fogParams: [70, 240, 0.95],
    roadUV: [7, 2],
    shoulderUV: [6, 2],
    shoulderGroup: "ice",
    curbUV: [10, 1],
    floorUV: [7, 2],
    floorY: -9.0,
    decorModel: "decor_pine",
    bridgeModel: "bridge_ice",
    shortcutModel: "destructible_stone",
    points: [
      [0, 0, -25], [0, 0, 0], [0, 0.4, 38], [22, 2.5, 78], [66, 6.0, 102],
      [112, 8.5, 84], [128, 6.5, 38], [114, 3.0, -12], [86, 1.0, -56],
      [48, 3.5, -92], [6, 6.0, -102], [-28, 3.5, -80], [-24, 1.0, -48], [-12, 0.1, -36]
    ],
    bridgeRange: [50, 54],
    jumpGap: [74, 76],
    shortcutAt: 17,
    boosts: [12, 42, 92],
    lavaStrips: [],
    iceZones: [[22, 40], [60, 72], [84, 104]],
  },
  {
    id: "caldera",
    width: 12.2,
    minY: -10.0,
    clearColor: [0.30, 0.16, 0.18],
    fogParams: [65, 230, 0.95],
    roadUV: [12, 2],
    shoulderUV: [2, 14], // glowing lava strip shoulders!
    shoulderGroup: "lava",
    curbUV: [2, 14],
    floorUV: [2, 14],
    floorY: -5.5,
    decorModel: "decor_pillar",
    bridgeModel: "bridge_wood",
    shortcutModel: "destructible_stone",
    points: [
      [0, 0, -25], [0, 0, 0], [0, 0.2, 36], [20, 2.0, 74], [62, 5.0, 96],
      [104, 6.5, 78], [120, 4.0, 32], [102, 1.5, -14], [74, 3.0, -58],
      [40, 5.0, -88], [0, 3.5, -96], [-26, 1.5, -72], [-22, 0.4, -44], [-10, 0.0, -34]
    ],
    bridgeRange: [36, 40],
    jumpGap: [68, 70],
    shortcutAt: 16,
    boosts: [11, 34, 66, 94],
    lavaStrips: [[44, 52], [80, 88]],
    iceZones: [],
  },
];

function inRanges(idx, ranges) {
  for (const [a, b] of ranges) if (idx >= a && idx <= b) return true;
  return false;
}

function buildAllTracks() {
  const N = 120;
  const generatedLua = [];
  generatedLua.push("-- Auto-generated by tools/gen_assets.js. Do not edit by hand.");
  generatedLua.push("local M = {}");
  generatedLua.push("M.TRACKS = {");

  for (const spec of TRACK_SPECS) {
    const pts = spec.points;
    const M = pts.length;
    const samples = [];
    for (let i = 0; i < N; i++) {
      const u = (i / N) * M;
      const seg = Math.floor(u);
      const t = u - seg;
      const p0 = pts[(seg - 1 + M) % M];
      const p1 = pts[seg % M];
      const p2 = pts[(seg + 1) % M];
      const p3 = pts[(seg + 2) % M];
      samples.push(catmullRom(p0, p1, p2, p3, t));
    }

    const frames = [];
    for (let i = 0; i < N; i++) {
      const p = samples[i];
      const pNext = samples[(i + 1) % N];
      const fwd = norm3([pNext[0] - p[0], pNext[1] - p[1], pNext[2] - p[2]]);
      const right = norm3(cross3(fwd, [0, 1, 0])); // +X right when fwd is +Z? Check: fwd=(0,0,1) x up=(0,1,0) = (-1,0,0), so use up x fwd = (1,0,0)
      const rightPos = norm3(cross3([0, 1, 0], fwd)); // (1,0,0) when fwd=(0,0,1)! Wait: (0,1,0) x (0,0,1) = (1,0,0). Let's use rightPos!
      const up = norm3(cross3(fwd, rightPos)); // (0,0,1) x (1,0,0) = (0,1,0)!
      frames.push({ p, fwd, right: rightPos, up });
    }

    const roadMesh = new MeshBuilder();
    const sandMesh = new MeshBuilder();
    const iceMesh = new MeshBuilder();
    const boostMesh = new MeshBuilder();
    const lavaMesh = new MeshBuilder();
    const wallMesh = new MeshBuilder();
    const visualMesh = new MeshBuilder();

    const halfW = spec.width * 0.5;
    const shW = 3.2;

    // Every track quad goes through addQuadN with an explicit facing: the corner orders below
    // produced downward normals for flat surfaces, which back-face culling hid (invisible road).
    const UP = [0, 1, 0];

    // Ocean / floor plane for visual backdrop
    visualMesh.addQuadN(
      [-260, spec.floorY, -260],
      [260, spec.floorY, -260],
      [260, spec.floorY, 260],
      [-260, spec.floorY, 260],
      spec.floorUV[0], spec.floorUV[1], UP
    );

    for (let i = 0; i < N; i++) {
      const f0 = frames[i];
      const f1 = frames[(i + 1) % N];
      const isBridge = i >= spec.bridgeRange[0] && i <= spec.bridgeRange[1];
      const isJump = i >= spec.jumpGap[0] && i <= spec.jumpGap[1];
      const isRampBeforeJump = (i === spec.jumpGap[0] - 1 || i === spec.jumpGap[0] - 2);
      const isBoost = spec.boosts.includes(i);
      const isIce = inRanges(i, spec.iceZones);
      const isLava = inRanges(i, spec.lavaStrips);

      if (isBridge || isJump) {
        // Ravine under the bridge: a drivable dip that leaves and re-joins the road level at the
        // gap edges, so a collapsed span becomes a slower detour instead of a respawn loop.
        if (isBridge) {
          const b0 = spec.bridgeRange[0], nSeg = spec.bridgeRange[1] + 1 - b0;
          const yA = frames[b0].p[1], yB = frames[(spec.bridgeRange[1] + 1) % N].p[1];
          // (1 - cos 2πt)/2: zero slope where the dip meets the road, so no launch on the way out
          const dipY = (t) => yA + (yB - yA) * t - RAVINE_DEPTH * 0.5 * (1 - Math.cos(2 * Math.PI * t));
          const y0 = dipY((i - b0) / nSeg), y1 = dipY((i + 1 - b0) / nSeg);
          const q0L = [f0.p[0] - f0.right[0] * halfW, y0, f0.p[2] - f0.right[2] * halfW];
          const q0R = [f0.p[0] + f0.right[0] * halfW, y0, f0.p[2] + f0.right[2] * halfW];
          const q1L = [f1.p[0] - f1.right[0] * halfW, y1, f1.p[2] - f1.right[2] * halfW];
          const q1R = [f1.p[0] + f1.right[0] * halfW, y1, f1.p[2] + f1.right[2] * halfW];
          sandMesh.addQuadN(q0L, q0R, q1R, q1L, spec.shoulderUV[0], spec.shoulderUV[1], UP);
          // Ravine banks so the dip reads as terrain, not a floating strip
          const bank = 2.2;
          const outL = [-f0.right[0], 0, -f0.right[2]], outR = [f0.right[0], 0, f0.right[2]];
          visualMesh.addQuadN([q0L[0], y0 - bank, q0L[2]], q0L, q1L, [q1L[0], y1 - bank, q1L[2]], spec.curbUV[0], spec.curbUV[1], outL);
          visualMesh.addQuadN(q0R, [q0R[0], y0 - bank, q0R[2]], [q1R[0], y1 - bank, q1R[2]], q1R, spec.curbUV[0], spec.curbUV[1], outR);
        }
        continue;
      }

      // Kicker ramp before the jump gap: steep last segment so karts launch with vertical speed
      // (kart_raycast keeps the terrain's vertical rate when leaving the ground).
      const lift0 = (i === spec.jumpGap[0] - 1) ? 1.0 : 0;
      const lift1 = (i === spec.jumpGap[0] - 1) ? 2.6 : (i === spec.jumpGap[0] - 2 ? 1.0 : 0);

      const p0L = [f0.p[0] - f0.right[0] * halfW, f0.p[1] + lift0, f0.p[2] - f0.right[2] * halfW];
      const p0R = [f0.p[0] + f0.right[0] * halfW, f0.p[1] + lift0, f0.p[2] + f0.right[2] * halfW];
      const p1L = [f1.p[0] - f1.right[0] * halfW, f1.p[1] + lift1, f1.p[2] - f1.right[2] * halfW];
      const p1R = [f1.p[0] + f1.right[0] * halfW, f1.p[1] + lift1, f1.p[2] + f1.right[2] * halfW];

      // Choose target collision group mesh for the road strip
      let target = roadMesh;
      let uv = spec.roadUV;
      if (isBoost || isRampBeforeJump) {
        target = boostMesh;
        uv = isRampBeforeJump ? [1, 14] : [0, 14];
      } else if (isIce) {
        target = iceMesh;
        uv = [6, 2];
      } else if (isLava) {
        target = lavaMesh;
        uv = [2, 14];
      }

      // Solid slab thickness below road so raycast never slips between segments
      target.addQuadN(p0L, p0R, p1R, p1L, uv[0], uv[1], UP);
      // Side skirts on slab (outward facing)
      const outL = [-f0.right[0], 0, -f0.right[2]], outR = [f0.right[0], 0, f0.right[2]];
      const p0Lb = [p0L[0], p0L[1] - 1.2, p0L[2]];
      const p0Rb = [p0R[0], p0R[1] - 1.2, p0R[2]];
      const p1Lb = [p1L[0], p1L[1] - 1.2, p1L[2]];
      const p1Rb = [p1R[0], p1R[1] - 1.2, p1R[2]];
      visualMesh.addQuadN(p0Lb, p0L, p1L, p1Lb, spec.curbUV[0], spec.curbUV[1], outL);
      visualMesh.addQuadN(p0R, p0Rb, p1Rb, p1R, spec.curbUV[0], spec.curbUV[1], outR);

      // Center racing line dash
      if (i % 2 === 0 && target === roadMesh) {
        const d0L = [f0.p[0] - f0.right[0] * 0.25, f0.p[1] + lift0 + 0.03, f0.p[2] - f0.right[2] * 0.25];
        const d0R = [f0.p[0] + f0.right[0] * 0.25, f0.p[1] + lift0 + 0.03, f0.p[2] + f0.right[2] * 0.25];
        const d1L = [f1.p[0] - f1.right[0] * 0.25, f1.p[1] + lift1 + 0.03, f1.p[2] - f1.right[2] * 0.25];
        const d1R = [f1.p[0] + f1.right[0] * 0.25, f1.p[1] + lift1 + 0.03, f1.p[2] + f1.right[2] * 0.25];
        visualMesh.addQuadN(d0L, d0R, d1R, d1L, 1, 2, UP);
      }

      // Shoulders (sand / ice / lava)
      const s0L = [f0.p[0] - f0.right[0] * (halfW + shW), f0.p[1] + lift0 - 0.08, f0.p[2] - f0.right[2] * (halfW + shW)];
      const s0R = [f0.p[0] + f0.right[0] * (halfW + shW), f0.p[1] + lift0 - 0.08, f0.p[2] + f0.right[2] * (halfW + shW)];
      const s1L = [f1.p[0] - f1.right[0] * (halfW + shW), f1.p[1] + lift1 - 0.08, f1.p[2] - f1.right[2] * (halfW + shW)];
      const s1R = [f1.p[0] + f1.right[0] * (halfW + shW), f1.p[1] + lift1 - 0.08, f1.p[2] + f1.right[2] * (halfW + shW)];

      const shMesh = spec.shoulderGroup === "ice" ? iceMesh : (spec.shoulderGroup === "lava" ? lavaMesh : sandMesh);
      shMesh.addQuadN(s0L, p0L, p1L, s1L, spec.shoulderUV[0], spec.shoulderUV[1], UP);
      shMesh.addQuadN(p0R, s0R, s1R, p1R, spec.shoulderUV[0], spec.shoulderUV[1], UP);

      // Outer guard walls (leave open cliff gaps around bridge & risky turn 90..102 for knock-offs)
      const keepWall = !(i >= spec.bridgeRange[0] - 2 && i <= spec.bridgeRange[1] + 2) && !(i >= 90 && i <= 98);
      if (keepWall) {
        const wH = 1.4;
        const w0L_b = [s0L[0], s0L[1] - 0.5, s0L[2]];
        const w0L_t = [s0L[0], s0L[1] + wH, s0L[2]];
        const w1L_b = [s1L[0], s1L[1] - 0.5, s1L[2]];
        const w1L_t = [s1L[0], s1L[1] + wH, s1L[2]];
        wallMesh.addQuad(w0L_b, w1L_b, w1L_t, w0L_t, 2, 3);
        wallMesh.addQuad(w1L_b, w0L_b, w0L_t, w1L_t, 2, 3);

        const w0R_b = [s0R[0], s0R[1] - 0.5, s0R[2]];
        const w0R_t = [s0R[0], s0R[1] + wH, s0R[2]];
        const w1R_b = [s1R[0], s1R[1] - 0.5, s1R[2]];
        const w1R_t = [s1R[0], s1R[1] + wH, s1R[2]];
        wallMesh.addQuad(w1R_b, w0R_b, w0R_t, w1R_t, 2, 3);
        wallMesh.addQuad(w0R_b, w1R_b, w1R_t, w0R_t, 2, 3);
      }
    }

    writeModel(`track_${spec.id}_road`, roadMesh);
    writeModel(`track_${spec.id}_sand`, sandMesh);
    writeModel(`track_${spec.id}_ice`, iceMesh);
    writeModel(`track_${spec.id}_boost`, boostMesh);
    writeModel(`track_${spec.id}_lava`, lavaMesh);
    writeModel(`track_${spec.id}_wall`, wallMesh);
    if (!process.argv.includes("--keep-blender")) writeModel(`track_${spec.id}_visual`, visualMesh);

    // Export Lua checkpoints (16 evenly spaced gates starting at index 4 so index 1..16 loops cleanly)
    // Checkpoints double as respawn points: never place one over the jump gap (respawning in
    // mid-air above the gap was an endless fall loop) - move it to the landing side.
    const cpIndices = [];
    for (let k = 0; k < 16; k++) {
      let ci = Math.floor((k * N) / 16) % N;
      if (ci >= spec.jumpGap[0] - 2 && ci <= spec.jumpGap[1]) ci = (spec.jumpGap[1] + 2) % N;
      cpIndices.push(ci);
    }

    // Start grid: 8 slots (2 wide, 7 m rows) following the spline backwards from the start line
    // so the back rows stay on the road where the track curves behind the start.
    const gridSlots = [];
    for (let n = 0; n < 8; n++) {
      const row = Math.floor(n / 2), side = (n % 2 === 0) ? -1 : 1;
      let need = row * 7.0, idx = 1, cur = [frames[1].p[0], frames[1].p[1], frames[1].p[2]];
      while (need > 0) {
        const prev = frames[(idx - 1 + N) % N].p;
        const d = Math.hypot(prev[0] - cur[0], prev[2] - cur[2]);
        if (d >= need) { const t = need / d; cur = [cur[0] + (prev[0] - cur[0]) * t, cur[1] + (prev[1] - cur[1]) * t, cur[2] + (prev[2] - cur[2]) * t]; need = 0; }
        else { need -= d; cur = [prev[0], prev[1], prev[2]]; idx = (idx - 1 + N) % N; }
      }
      const fr = frames[idx];
      gridSlots.push({
        x: cur[0] + fr.right[0] * side * 3.0, y: cur[1] + 0.6, z: cur[2] + fr.right[2] * side * 3.0,
        yaw: Math.atan2(fr.fwd[0], fr.fwd[2]),
      });
    }

    const bMidIdx = Math.floor((spec.bridgeRange[0] + spec.bridgeRange[1]) * 0.5);
    const bStart = frames[spec.bridgeRange[0]];
    const bEnd = frames[(spec.bridgeRange[1] + 1) % N];
    const bPos = [(bStart.p[0] + bEnd.p[0]) * 0.5, (bStart.p[1] + bEnd.p[1]) * 0.5, (bStart.p[2] + bEnd.p[2]) * 0.5];
    const bFwd = norm3([bEnd.p[0] - bStart.p[0], bEnd.p[1] - bStart.p[1], bEnd.p[2] - bStart.p[2]]);
    const bYaw = Math.atan2(bFwd[0], bFwd[2]);
    // Deck pitch so both ends meet the road (positive = nose down in Defold's rotation_x)
    const bPitch = -Math.asin(Math.max(-0.5, Math.min(0.5, bFwd[1])));

    const scFrame = frames[spec.shortcutAt];
    const scYaw = Math.atan2(scFrame.fwd[0], scFrame.fwd[2]);

    // Item boxes: first one right on the start straight (index 5 ~ z=18..22m!), then 4 more clusters
    const itemFrames = [5, 28, 56, 84, 106];

    generatedLua.push(`  ${spec.id} = {`);
    generatedLua.push(`    id = "${spec.id}",`);
    generatedLua.push(`    width = ${spec.width},`);
    generatedLua.push(`    min_y = ${spec.minY},`);
    generatedLua.push(`    clear_color = { ${spec.clearColor.join(", ")} },`);
    generatedLua.push(`    fog_params = { ${spec.fogParams.join(", ")} },`);
    generatedLua.push(`    bridge_model = "${spec.bridgeModel}",`);
    generatedLua.push(`    shortcut_model = "${spec.shortcutModel}",`);
    generatedLua.push(`    decor_model = "${spec.decorModel}",`);
    generatedLua.push(`    start_pos = { ${frames[1].p[0].toFixed(2)}, ${(frames[1].p[1] + 0.6).toFixed(2)}, ${frames[1].p[2].toFixed(2)} },`);
    generatedLua.push(`    start_yaw = ${Math.atan2(frames[1].fwd[0], frames[1].fwd[2]).toFixed(4)},`);
    generatedLua.push(`    grid = {`);
    for (const g of gridSlots) {
      generatedLua.push(`      { x = ${g.x.toFixed(2)}, y = ${g.y.toFixed(2)}, z = ${g.z.toFixed(2)}, yaw = ${g.yaw.toFixed(4)} },`);
    }
    generatedLua.push(`    },`);
    generatedLua.push(`    checkpoints = {`);
    for (const ci of cpIndices) {
      const fr = frames[ci];
      generatedLua.push(`      { x = ${fr.p[0].toFixed(2)}, y = ${fr.p[1].toFixed(2)}, z = ${fr.p[2].toFixed(2)}, fx = ${fr.fwd[0].toFixed(4)}, fy = ${fr.fwd[1].toFixed(4)}, fz = ${fr.fwd[2].toFixed(4)}, r = ${(spec.width * 0.85).toFixed(2)} },`);
    }
    generatedLua.push(`    },`);
    generatedLua.push(`    item_boxes = {`);
    for (let k = 0; k < itemFrames.length; k++) {
      const fr = frames[itemFrames[k]];
      if (k === 0) {
        // First roulette cube dead-center ahead of player!
        generatedLua.push(`      { x = ${fr.p[0].toFixed(2)}, y = ${(fr.p[1] + 1.1).toFixed(2)}, z = ${fr.p[2].toFixed(2)} },`);
      } else {
        for (const off of [-3.2, 0, 3.2]) {
          generatedLua.push(`      { x = ${(fr.p[0] + fr.right[0] * off).toFixed(2)}, y = ${(fr.p[1] + 1.1).toFixed(2)}, z = ${(fr.p[2] + fr.right[2] * off).toFixed(2)} },`);
        }
      }
    }
    generatedLua.push(`    },`);
    generatedLua.push(`    destructibles = {`);
    // Inner shortcut wall on straight/curve + secondary destructible barrier
    generatedLua.push(`      { x = ${(scFrame.p[0] - scFrame.right[0] * 3.0).toFixed(2)}, y = ${scFrame.p[1].toFixed(2)}, z = ${(scFrame.p[2] - scFrame.right[2] * 3.0).toFixed(2)}, yaw = ${scYaw.toFixed(4)}, kind = "${spec.shortcutModel}" },`);
    const fr2 = frames[72];
    const yaw2 = Math.atan2(fr2.fwd[0], fr2.fwd[2]);
    generatedLua.push(`      { x = ${(fr2.p[0] + fr2.right[0] * 2.5).toFixed(2)}, y = ${fr2.p[1].toFixed(2)}, z = ${(fr2.p[2] + fr2.right[2] * 2.5).toFixed(2)}, yaw = ${yaw2.toFixed(4)}, kind = "${spec.shortcutModel}" },`);
    generatedLua.push(`    },`);
    // Roadside loot: crates / ore veins 5 m off the racing line on alternating sides, away
    // from ramps, gaps and the bridge; plus explosive TNT barrels on the road edge (T5.1).
    const nearSpecial = (li) => (li >= spec.bridgeRange[0] - 2 && li <= spec.bridgeRange[1] + 2) ||
      (li >= spec.jumpGap[0] - 3 && li <= spec.jumpGap[1] + 1);
    generatedLua.push(`    loot = {`);
    const lootFrames = [12, 24, 40, 58, 86, 100, 112];
    lootFrames.forEach((li, n) => {
      if (nearSpecial(li)) return;
      const fr = frames[li], side = (n % 2 === 0) ? 1 : -1;
      const kind = (n % 3 === 2) ? "ore_vein" : "loot_crate";
      generatedLua.push(`      { x = ${(fr.p[0] + fr.right[0] * side * 5.0).toFixed(2)}, y = ${fr.p[1].toFixed(2)}, z = ${(fr.p[2] + fr.right[2] * side * 5.0).toFixed(2)}, kind = "${kind}" },`);
    });
    [33, 70, 94, 117].forEach((li, n) => {
      if (nearSpecial(li)) return;
      const fr = frames[li], side = (n % 2 === 0) ? -1 : 1;
      generatedLua.push(`      { x = ${(fr.p[0] + fr.right[0] * side * (halfW - 1.4)).toFixed(2)}, y = ${fr.p[1].toFixed(2)}, z = ${(fr.p[2] + fr.right[2] * side * (halfW - 1.4)).toFixed(2)}, kind = "tnt_barrel" },`);
    });
    generatedLua.push(`    },`);

    // Biome scenery (visual only, no colliders). Off-road pieces must keep clear of EVERY part
    // of the spline (tracks loop close to themselves), spanning pieces sit on straight frames.
    const clearOfTrack = (x, z, minD) => samples.every((s) => Math.hypot(s[0] - x, s[2] - z) > minD);
    const scenery = [];
    const fyaw = (fr) => Math.atan2(fr.fwd[0], fr.fwd[2]);
    // glowing gate over the kicker ramp
    { const fr = frames[(spec.jumpGap[0] - 2 + N) % N]; scenery.push({ x: fr.p[0], y: fr.p[1], z: fr.p[2], yaw: fyaw(fr), s: 1, model: "ramp_arch" }); }
    const BIOME = {
      atoll:   { model: "decor_totem", dists: [halfW + shW + 3.0], every: 9, s: [1.0, 1.4] },
      canyon:  { model: "rock_mesa",   dists: [26, 34], every: 11, s: [0.8, 1.3] },
      peaks:   { model: "ice_spire",   dists: [18, 27], every: 10, s: [0.9, 1.5] },
      caldera: { model: "lava_fall",   dists: [20, 28], every: 13, s: [0.9, 1.2] },
    }[spec.id];
    if (BIOME) {
      for (let i = 3, n = 0; i < N; i += BIOME.every, n++) {
        if (nearSpecial(i)) continue;
        const fr = frames[i], side = (spec.id === "atoll") ? 1 : ((n % 2 === 0) ? 1 : -1);
        const d = BIOME.dists[n % BIOME.dists.length];
        const x = fr.p[0] + fr.right[0] * side * d, z = fr.p[2] + fr.right[2] * side * d;
        if (!clearOfTrack(x, z, halfW + shW + 2.5)) continue;
        const s = BIOME.s[0] + ((n * 37) % 10) / 10 * (BIOME.s[1] - BIOME.s[0]);
        // lava falls / mesas face the road
        const yaw = Math.atan2(-fr.right[0] * side, -fr.right[2] * side);
        scenery.push({ x, y: fr.p[1] - 0.5, z, yaw, s, model: BIOME.model });
      }
    }
    if (spec.id === "canyon") {
      for (const ti of [20, 100]) {
        if (nearSpecial(ti)) continue;
        const fr = frames[ti];
        scenery.push({ x: fr.p[0], y: fr.p[1], z: fr.p[2], yaw: fyaw(fr), s: 1, model: "mine_tunnel" });
      }
    }
    generatedLua.push(`    scenery = {`);
    for (const sc of scenery) {
      generatedLua.push(`      { x = ${sc.x.toFixed(2)}, y = ${sc.y.toFixed(2)}, z = ${sc.z.toFixed(2)}, yaw = ${sc.yaw.toFixed(4)}, s = ${sc.s.toFixed(2)}, model = "${sc.model}" },`);
    }
    generatedLua.push(`    },`);
    generatedLua.push(`    bridges = {`);
    generatedLua.push(`      { x = ${bPos[0].toFixed(2)}, y = ${bPos[1].toFixed(2)}, z = ${bPos[2].toFixed(2)}, yaw = ${bYaw.toFixed(4)}, pitch = ${bPitch.toFixed(4)}, kind = "${spec.bridgeModel}", hp = 60 },`);
    generatedLua.push(`    },`);
    generatedLua.push(`    decor = {`);
    for (let d = 0; d < N; d += 7) {
      const fr = frames[d];
      const side = (d % 14 === 0) ? 1 : -1;
      const dist = halfW + shW + 4.5;
      generatedLua.push(`      { x = ${(fr.p[0] + fr.right[0] * side * dist).toFixed(2)}, y = ${(fr.p[1] - 0.5).toFixed(2)}, z = ${(fr.p[2] + fr.right[2] * side * dist).toFixed(2)}, s = ${(0.85 + (d % 5) * 0.1).toFixed(2)} },`);
    }
    generatedLua.push(`    },`);
    generatedLua.push(`  },`);
  }
  generatedLua.push("}");
  generatedLua.push("return M");
  writeFile("data/tracks_generated.lua", generatedLua.join("\n") + "\n");
}

// ============================================================================
// 7. UI Icons & Atlas
// ============================================================================
function makeCanvas(w, h) {
  return { w, h, data: Buffer.alloc(w * h * 4) };
}

function setPx(c, x, y, r, g, b, a) {
  if (x < 0 || y < 0 || x >= c.w || y >= c.h) return;
  const idx = (y * c.w + x) * 4;
  const srcA = a / 255;
  const dstA = c.data[idx + 3] / 255;
  const outA = srcA + dstA * (1 - srcA);
  if (outA <= 0) return;
  c.data[idx] = Math.round((r * srcA + c.data[idx] * dstA * (1 - srcA)) / outA);
  c.data[idx + 1] = Math.round((g * srcA + c.data[idx + 1] * dstA * (1 - srcA)) / outA);
  c.data[idx + 2] = Math.round((b * srcA + c.data[idx + 2] * dstA * (1 - srcA)) / outA);
  c.data[idx + 3] = Math.round(outA * 255);
}

function fillRect(c, x0, y0, w, h, hex, a = 255) {
  const [r, g, b] = hexToRgba(hex, a);
  for (let y = Math.floor(y0); y < Math.ceil(y0 + h); y++) {
    for (let x = Math.floor(x0); x < Math.ceil(x0 + w); x++) setPx(c, x, y, r, g, b, a);
  }
}

function fillCircle(c, cx, cy, rad, hex, a = 255) {
  const [r, g, b] = hexToRgba(hex, a);
  for (let y = 0; y < c.h; y++) {
    for (let x = 0; x < c.w; x++) {
      const d = Math.hypot(x + 0.5 - cx, y + 0.5 - cy);
      if (d <= rad) {
        const edge = Math.min(1, rad - d + 0.5);
        setPx(c, x, y, r, g, b, Math.round(a * edge));
      }
    }
  }
}

function fillRounded(c, rad, hex, a = 255) {
  const [r, g, b] = hexToRgba(hex, a);
  for (let y = 0; y < c.h; y++) {
    for (let x = 0; x < c.w; x++) {
      const dx = Math.max(0, Math.max(rad - x, x - (c.w - 1 - rad)));
      const dy = Math.max(0, Math.max(rad - y, y - (c.h - 1 - rad)));
      const d = Math.hypot(dx, dy);
      if (d <= rad + 0.5) {
        const aa = Math.max(0, Math.min(1, rad + 0.5 - d));
        setPx(c, x, y, r, g, b, Math.round(a * aa));
      }
    }
  }
}

function distToSegment(px, py, x0, y0, x1, y1) {
  const dx = x1 - x0, dy = y1 - y0;
  const len2 = dx * dx + dy * dy;
  let t = len2 > 0 ? ((px - x0) * dx + (py - y0) * dy) / len2 : 0;
  t = Math.max(0, Math.min(1, t));
  return Math.hypot(px - (x0 + dx * t), py - (y0 + dy * t));
}

// Rounded polyline (white icon strokes), anti-aliased by distance to the segments.
function strokePolyline(c, pts, radius, hex, a = 255) {
  const [r, g, b] = hexToRgba(hex, a);
  for (let y = 0; y < c.h; y++) {
    for (let x = 0; x < c.w; x++) {
      let d = Infinity;
      for (let i = 0; i < pts.length - 1; i++) {
        d = Math.min(d, distToSegment(x + 0.5, y + 0.5, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]));
      }
      if (d <= radius + 0.5) {
        const aa = Math.max(0, Math.min(1, radius + 0.5 - d));
        setPx(c, x, y, r, g, b, Math.round(a * aa));
      }
    }
  }
}

function quadCurve(x0, y0, cx, cy, x1, y1, n = 20) {
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n, u = 1 - t;
    pts.push([u * u * x0 + 2 * u * t * cx + t * t * x1,
              u * u * y0 + 2 * u * t * cy + t * t * y1]);
  }
  return pts;
}

function fillTriangle(c, p0, p1, p2, hex, a = 255) {
  const [r, g, b] = hexToRgba(hex, a);
  const minX = Math.max(0, Math.floor(Math.min(p0[0], p1[0], p2[0])));
  const maxX = Math.min(c.w - 1, Math.ceil(Math.max(p0[0], p1[0], p2[0])));
  const minY = Math.max(0, Math.floor(Math.min(p0[1], p1[1], p2[1])));
  const maxY = Math.min(c.h - 1, Math.ceil(Math.max(p0[1], p1[1], p2[1])));
  const sign = (ax, ay, bx, by, cx, cy) => (ax - cx) * (by - cy) - (bx - cx) * (ay - cy);
  for (let y = minY; y <= maxY; y++) {
    for (let x = minX; x <= maxX; x++) {
      const d1 = sign(x + 0.5, y + 0.5, p0[0], p0[1], p1[0], p1[1]);
      const d2 = sign(x + 0.5, y + 0.5, p1[0], p1[1], p2[0], p2[1]);
      const d3 = sign(x + 0.5, y + 0.5, p2[0], p2[1], p0[0], p0[1]);
      if (!((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0))) setPx(c, x, y, r, g, b, a);
    }
  }
}

function generateUI() {
  const names = [];
  const saveUI = (name, c) => {
    writePng(`assets/ui/${name}.png`, c.w, c.h, c.data);
    names.push(name);
  };

  { const c = makeCanvas(16, 16); fillRect(c, 0, 0, 16, 16, "#FFFFFF"); saveUI("white", c); }
  { const c = makeCanvas(64, 64); fillRounded(c, 14, "#FFFFFF"); saveUI("panel_rounded", c); }
  { const c = makeCanvas(96, 96); fillCircle(c, 48, 48, 45, "#FFFFFF"); saveUI("btn_circle", c); }
  {
    const c = makeCanvas(96, 96);
    fillCircle(c, 48, 48, 45, "#FFFFFF", 50);
    for (let y = 0; y < 96; y++) for (let x = 0; x < 96; x++) {
      const d = Math.hypot(x - 48, y - 48);
      if (d > 40 && d < 45) setPx(c, x, y, 255, 255, 255, 220);
    }
    saveUI("btn_ring", c);
  }

  // Material voxel block icons (64x64)
  const mats = [
    ["mat_wood", "#B87A42", "#8C582B", "#D99B5E"],
    ["mat_stone", "#8B95A1", "#5E6873", "#B0BAC4"],
    ["mat_obsidian", "#2E2044", "#181A20", "#6B4BA3"],
    ["mat_slime", "#5CE63E", "#2F9E1E", "#A6FF8C"],
    ["mat_tnt", "#E53935", "#F2F4F7", "#FF8A80"],
    ["mat_ice", "#52E0FF", "#28B8DE", "#C4F8FF"],
    ["mat_redstone", "#D92638", "#7A1420", "#FF6B78"],
  ];
  for (const [name, base, dark, hi] of mats) {
    const c = makeCanvas(64, 64);
    fillRect(c, 8, 8, 48, 48, dark);
    fillRect(c, 12, 12, 40, 40, base);
    fillRect(c, 12, 12, 40, 10, hi);
    if (name === "mat_tnt") fillRect(c, 12, 26, 40, 12, "#F2F4F7");
    if (name === "mat_redstone") fillCircle(c, 32, 32, 8, "#FF4050");
    saveUI(name, c);
  }

  // 7 Gadget icons (64x64)
  { const c = makeCanvas(64, 64); fillRect(c, 10, 18, 44, 30, "#8B95A1"); fillRect(c, 10, 18, 20, 14, "#B0BAC4"); fillRect(c, 34, 34, 20, 14, "#636D7A"); saveUI("wpn_wall", c); }
  { const c = makeCanvas(64, 64); fillRect(c, 14, 16, 36, 36, "#90A4AE"); fillCircle(c, 32, 28, 13, "#FF6D00"); fillCircle(c, 32, 26, 7, "#FFD600"); saveUI("wpn_lava", c); }
  { const c = makeCanvas(64, 64); fillRect(c, 8, 24, 22, 16, "#8C582B"); fillRect(c, 30, 27, 14, 10, "#CFD8DC"); fillRect(c, 42, 14, 12, 36, "#5CE63E"); saveUI("wpn_piston", c); }
  { const c = makeCanvas(64, 64); fillRect(c, 12, 18, 40, 28, "#4DFF3B"); fillRect(c, 18, 24, 8, 8, "#181A20"); fillRect(c, 38, 24, 8, 8, "#181A20"); fillRect(c, 26, 32, 12, 10, "#181A20"); saveUI("wpn_torpedo", c); }
  { const c = makeCanvas(64, 64); fillCircle(c, 32, 32, 22, "#381C54"); fillCircle(c, 32, 32, 15, "#B352FF"); fillCircle(c, 32, 32, 7, "#E8B8FF"); saveUI("wpn_ender", c); }
  { const c = makeCanvas(64, 64); fillRect(c, 28, 12, 8, 42, "#8C582B"); fillRect(c, 12, 12, 40, 10, "#26C6DA"); fillRect(c, 10, 16, 10, 14, "#00F0FF"); fillRect(c, 44, 16, 10, 14, "#00F0FF"); saveUI("wpn_drill", c); }
  { const c = makeCanvas(64, 64); fillCircle(c, 32, 34, 18, "#2E2044"); fillCircle(c, 32, 32, 10, "#FF3D57"); fillRect(c, 26, 8, 12, 14, "#FF6D00"); saveUI("wpn_meteor", c); }

  // HUD / Touch / Garage Icons
  {
    const c = makeCanvas(64, 64);
    for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) {
      const cy = Math.abs(y - 32);
      if (x >= 16 && x <= 46 && cy <= (x - 16) * 0.75) setPx(c, x, y, 255, 255, 255, 255);
    }
    saveUI("icon_left", c);
  }
  {
    const c = makeCanvas(64, 64);
    for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) {
      const cy = Math.abs(y - 32);
      if (x >= 18 && x <= 48 && cy <= (48 - x) * 0.75) setPx(c, x, y, 255, 255, 255, 255);
    }
    saveUI("icon_right", c);
  }
  {
    // Brake / reverse: bold down arrow into a ground line.
    const c = makeCanvas(64, 64);
    strokePolyline(c, [[32, 8], [32, 38]], 6, "#FFFFFF");
    strokePolyline(c, [[12, 34], [32, 54], [52, 34]], 6, "#FFFFFF");
    strokePolyline(c, [[10, 59], [54, 59]], 4, "#FFFFFF");
    saveUI("icon_brake", c);
  }
  {
    // Drift: a curved arrow leaving two skid trails.
    const c = makeCanvas(64, 64);
    const main = quadCurve(13, 52, 31, 50, 48, 18, 24);
    strokePolyline(c, main, 5, "#FFFFFF");
    strokePolyline(c, quadCurve(13, 61, 33, 58, 43, 30, 20), 4, "#FFFFFF", 150);
    const p = main[main.length - 1], q = main[main.length - 3];
    const ang = Math.atan2(p[1] - q[1], p[0] - q[0]);
    const dx = Math.cos(ang), dy = Math.sin(ang);
    const tip = [p[0] + dx * 12, p[1] + dy * 12];
    const base = [p[0] - dx * 3, p[1] - dy * 3];
    const nx = -dy * 10, ny = dx * 10;
    fillTriangle(c, tip, [base[0] + nx, base[1] + ny], [base[0] - nx, base[1] - ny], "#FFFFFF");
    saveUI("icon_drift", c);
  }
  {
    // Generic gadget sparkle, shown on the fire pad when no weapon is held.
    const c = makeCanvas(64, 64);
    strokePolyline(c, [[32, 6], [32, 58]], 5, "#FFFFFF");
    strokePolyline(c, [[6, 32], [58, 32]], 5, "#FFFFFF");
    strokePolyline(c, [[15, 15], [49, 49]], 3, "#FFFFFF", 140);
    strokePolyline(c, [[49, 15], [15, 49]], 3, "#FFFFFF", 140);
    saveUI("icon_item", c);
  }
  {
    const c = makeCanvas(64, 64);
    fillRect(c, 14, 18, 12, 28, "#FFFFFF");
    fillRect(c, 38, 18, 12, 28, "#FFFFFF");
    saveUI("icon_pause", c);
  }
  {
    const c = makeCanvas(64, 64);
    fillRect(c, 12, 24, 12, 16, "#FFFFFF");
    for (let y = 0; y < 64; y++) for (let x = 24; x <= 40; x++) {
      if (Math.abs(y - 32) <= 8 + (x - 24) * 0.9) setPx(c, x, y, 255, 255, 255, 255);
    }
    fillRect(c, 45, 22, 5, 20, "#FFFFFF");
    fillRect(c, 52, 16, 5, 32, "#FFFFFF");
    saveUI("icon_sound", c);
  }
  {
    const c = makeCanvas(64, 64);
    fillRect(c, 12, 24, 12, 16, "#FFFFFF");
    for (let y = 0; y < 64; y++) for (let x = 24; x <= 40; x++) {
      if (Math.abs(y - 32) <= 8 + (x - 24) * 0.9) setPx(c, x, y, 255, 255, 255, 255);
    }
    for (let i = 0; i < 24; i++) {
      fillRect(c, 40 + i - 2, 20 + i - 2, 4, 4, "#F45B7A");
      fillRect(c, 62 - i - 2, 20 + i - 2, 4, 4, "#F45B7A");
    }
    saveUI("icon_muted", c);
  }
  {
    const c = makeCanvas(64, 64);
    fillRect(c, 10, 10, 16, 5, "#FFFFFF"); fillRect(c, 10, 10, 5, 16, "#FFFFFF");
    fillRect(c, 38, 10, 16, 5, "#FFFFFF"); fillRect(c, 49, 10, 5, 16, "#FFFFFF");
    fillRect(c, 10, 49, 16, 5, "#FFFFFF"); fillRect(c, 10, 38, 5, 16, "#FFFFFF");
    fillRect(c, 38, 49, 16, 5, "#FFFFFF"); fillRect(c, 49, 38, 5, 16, "#FFFFFF");
    saveUI("icon_fullscreen", c);
  }
  {
    const c = makeCanvas(64, 64);
    fillRect(c, 22, 10, 20, 36, "#26C6DA");
    fillRect(c, 25, 15, 14, 24, "#181A20");
    saveUI("icon_rotate", c);
  }
  {
    const c = makeCanvas(64, 64);
    fillRect(c, 30, 10, 4, 44, "#26C6DA");
    fillRect(c, 12, 20, 14, 24, "#FFFFFF");
    fillRect(c, 38, 20, 14, 24, "#FFFFFF", 160);
    saveUI("icon_mirror", c);
  }
  {
    const c = makeCanvas(64, 64);
    fillCircle(c, 32, 32, 22, "#FAC033");
    fillCircle(c, 32, 32, 14, "#F5A623");
    fillRect(c, 29, 22, 6, 20, "#FFF3D6");
    saveUI("icon_coin", c);
  }
  {
    const c = makeCanvas(64, 64);
    fillRect(c, 18, 12, 28, 22, "#FAC033");
    fillRect(c, 27, 34, 10, 12, "#F5A623");
    fillRect(c, 18, 46, 28, 8, "#D99B16");
    saveUI("icon_trophy", c);
  }
  {
    const c = makeCanvas(64, 64);
    fillRounded(c, 10, "#4AE880");
    for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) {
      const cy = Math.abs(y - 32);
      if (x >= 24 && x <= 44 && cy <= (44 - x) * 0.7) setPx(c, x, y, 24, 26, 32, 255);
    }
    saveUI("icon_ad", c);
  }
  {
    const c = makeCanvas(128, 128);
    for (let y = 0; y < 128; y++) for (let x = 0; x < 128; x++) {
      const dx = x - 64, dy = y - 64;
      const d = Math.hypot(dx, dy);
      if (d > 42) {
        const ang = Math.atan2(dy, dx);
        if (Math.abs(Math.sin(ang * 12)) > 0.78) {
          const a = Math.round(Math.min(1, (d - 42) / 22) * 140);
          setPx(c, x, y, 255, 255, 255, a);
        }
      }
    }
    saveUI("speed_lines", c);
  }

  const atlas = names.map(n => `images {\n  image: "/assets/ui/${n}.png"\n}`).join("\n") +
    `\nmargin: 2\nextrude_borders: 2\ninner_padding: 0\n`;
  writeFile("assets/atlases/ui.atlas", atlas);
}

// ============================================================================
// 8. Compact 16kHz Mono SFX (WAV)
// ============================================================================
function writeWav(name, samples, sr = 16000) {
  const n = samples.length;
  const buf = Buffer.alloc(44 + n * 2);
  buf.write("RIFF", 0);
  buf.writeUInt32LE(36 + n * 2, 4);
  buf.write("WAVEfmt ", 8);
  buf.writeUInt32LE(16, 16);
  buf.writeUInt16LE(1, 20);
  buf.writeUInt16LE(1, 22);
  buf.writeUInt32LE(sr, 24);
  buf.writeUInt32LE(sr * 2, 28);
  buf.writeUInt16LE(2, 32);
  buf.writeUInt16LE(16, 34);
  buf.write("data", 36);
  buf.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) {
    const v = Math.max(-1, Math.min(1, samples[i]));
    buf.writeInt16LE(Math.round(v * 32767), 44 + i * 2);
  }
  writeFile(`assets/sfx/${name}.wav`, buf);
}

function synth(dur, fn, sr = 16000) {
  const n = Math.floor(dur * sr);
  const out = new Float32Array(n);
  let phase = 0;
  for (let i = 0; i < n; i++) {
    const t = i / sr;
    const p = i / n;
    const { freq = 220, amp = 0.5, wave = "sin", noise = 0 } = fn(t, p);
    phase += (2 * Math.PI * freq) / sr;
    let s = 0;
    if (wave === "sin") s = Math.sin(phase);
    else if (wave === "sq") s = Math.sin(phase) >= 0 ? 1 : -1;
    else if (wave === "saw") s = ((phase / Math.PI) % 2) - 1;
    else if (wave === "tri") s = 2 * Math.abs(((phase / Math.PI) % 2) - 1) - 1;
    const nz = (Math.random() * 2 - 1) * noise;
    out[i] = (s * (1 - noise) + nz) * amp;
  }
  return out;
}

function generateSFX() {
  writeWav("ui_click", synth(0.06, (t, p) => ({ freq: 680 + p * 320, amp: 0.35 * (1 - p), wave: "tri" })));
  writeWav("pickup", synth(0.18, (t, p) => ({ freq: p < 0.5 ? 520 : 780, amp: 0.4 * (1 - p * 0.6), wave: "sq" })));
  writeWav("coin", synth(0.22, (t, p) => ({ freq: p < 0.4 ? 987 : 1318, amp: 0.38 * (1 - p * 0.7), wave: "sin" })));
  writeWav("boost", synth(0.35, (t, p) => ({ freq: 240 + p * 700, amp: 0.45 * (1 - p), wave: "saw", noise: 0.2 })));
  writeWav("jump", synth(0.16, (t, p) => ({ freq: 280 + p * 460, amp: 0.4 * (1 - p), wave: "tri" })));
  writeWav("land", synth(0.12, (t, p) => ({ freq: 140 - p * 80, amp: 0.5 * (1 - p), wave: "sin", noise: 0.4 })));
  writeWav("voxel_hit", synth(0.14, (t, p) => ({ freq: 320 - p * 180, amp: 0.5 * (1 - p), wave: "sq", noise: 0.55 })));
  writeWav("crate_break", synth(0.24, (t, p) => ({ freq: 240 - p * 140, amp: 0.55 * (1 - p), wave: "sq", noise: 0.65 })));
  writeWav("explosion", synth(0.45, (t, p) => ({ freq: 110 * (1 - p * 0.7), amp: 0.65 * Math.pow(1 - p, 1.4), wave: "saw", noise: 0.75 })));
  writeWav("roulette", synth(0.10, (t, p) => ({ freq: 640 + p * 220, amp: 0.3 * (1 - p), wave: "tri" })));
  writeWav("piston", synth(0.22, (t, p) => ({ freq: 190 + Math.sin(p * 18) * 90, amp: 0.45 * (1 - p), wave: "sq", noise: 0.25 })));
  writeWav("teleport", synth(0.26, (t, p) => ({ freq: 900 - p * 520 + Math.sin(p * 30) * 140, amp: 0.4 * (1 - p), wave: "sin" })));
  writeWav("drill", synth(0.30, (t, p) => ({ freq: 140 + p * 120, amp: 0.45 * (1 - p * 0.4), wave: "saw", noise: 0.35 })));
  writeWav("meteor", synth(0.40, (t, p) => ({ freq: 340 - p * 240, amp: 0.55 * (1 - p), wave: "saw", noise: 0.45 })));
  writeWav("lava", synth(0.25, (t, p) => ({ freq: 200, amp: 0.35 * (1 - p), wave: "sin", noise: 0.85 })));
  writeWav("repair", synth(0.26, (t, p) => ({ freq: 440 + p * 440, amp: 0.4 * (1 - p * 0.5), wave: "tri" })));
  writeWav("countdown", synth(0.16, (t, p) => ({ freq: 440, amp: 0.42 * (1 - p), wave: "tri" })));
  writeWav("go", synth(0.32, (t, p) => ({ freq: 880, amp: 0.5 * (1 - p * 0.6), wave: "sq" })));
  writeWav("lap", synth(0.30, (t, p) => ({ freq: p < 0.33 ? 523 : (p < 0.66 ? 659 : 784), amp: 0.42 * (1 - p * 0.4), wave: "tri" })));
  writeWav("victory", synth(0.55, (t, p) => ({ freq: p < 0.25 ? 523 : (p < 0.5 ? 659 : (p < 0.75 ? 784 : 1046)), amp: 0.45 * (1 - p * 0.3), wave: "tri" })));
  writeWav("defeat", synth(0.50, (t, p) => ({ freq: 340 - p * 190, amp: 0.42 * (1 - p * 0.5), wave: "saw" })));
  writeWav("drift", synth(0.30, (t, p) => ({ freq: 480 + p * 80, amp: 0.22, wave: "saw", noise: 0.75 })));
  writeWav("engine", synth(0.25, (t, p) => ({ freq: 96, amp: 0.22, wave: "saw", noise: 0.1 })));
  // Compact 2-second seamless upbeat arcade loop
  writeWav("ambient", synth(2.0, (t, p) => {
    const step = Math.floor(t * 8) % 16;
    const bassNotes = [130.8, 130.8, 164.8, 196.0, 146.8, 146.8, 174.6, 196.0, 130.8, 130.8, 164.8, 196.0, 220.0, 196.0, 164.8, 146.8];
    const beatEnv = 1 - ((t * 8) % 1) * 0.7;
    return { freq: bassNotes[step], amp: 0.18 * beatEnv, wave: "tri", noise: (step % 2 === 1) ? 0.08 : 0.02 };
  }));

  // ---- Seamless loops for continuous engine / drift audio (pitch-shifted at runtime).
  // Every periodic component completes an integer number of cycles in LOOP_S, and the
  // tail (incl. noise) is cross-faded into the head, so the loop point has no click.
  const SR = 16000, LOOP_S = 0.5, XF = 400; // 25 ms cross-fade
  function seamless(fn) {
    const n = Math.round(LOOP_S * SR);
    const raw = new Float32Array(n + XF);
    for (let i = 0; i < n + XF; i++) raw[i] = fn(i / SR);
    const out = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      if (i < XF) { const w = i / XF; out[i] = raw[i] * w + raw[n + i] * (1 - w); }
      else out[i] = raw[i];
    }
    return out;
  }
  const TAU = Math.PI * 2;
  const saw = (x) => 2 * (x - Math.floor(x + 0.5));
  // Engine: 60 Hz saw + octave-down square, 4-stroke firing pulse at 30 Hz, a little grit
  writeWav("engine_loop", seamless((t) => {
    const fire = 0.65 + 0.35 * Math.max(0, Math.sin(TAU * 30 * t));
    const body = 0.55 * saw(60 * t) + 0.30 * (Math.sin(TAU * 30 * t) >= 0 ? 1 : -1) + 0.15 * Math.sin(TAU * 120 * t);
    return (body * fire * 0.8 + (Math.random() * 2 - 1) * 0.06) * 0.42;
  }), SR);
  // Tyre squeal: 1 kHz tone with 6 Hz vibrato + hiss
  writeWav("drift_loop", seamless((t) => {
    const ph = 1000 * t + (40 / (TAU * 6)) * Math.sin(TAU * 6 * t); // cycles; ±40 Hz FM
    const tone = 0.45 * Math.sin(TAU * ph) + 0.2 * Math.sin(TAU * 2 * ph);
    return (tone + (Math.random() * 2 - 1) * 0.45) * 0.3;
  }), SR);
}

const skipVisual = process.argv.includes("--keep-blender");
const uiOnly = process.argv.includes("--ui-only");
if (uiOnly) {
  generateUI();
  console.log("Block Kart UI assets generated successfully.");
} else {
  generateFont();
  generatePalette();
  generateBuffers();
  if (!skipVisual) generatePropModels();
  buildAllTracks();
  generateUI();
  generateSFX();
  console.log("Block Kart assets generated successfully.");
}
