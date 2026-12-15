const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");
function w(rel, s) {
  const full = path.join(ROOT, rel);
  fs.mkdirSync(path.dirname(full), { recursive: true });
  fs.writeFileSync(full, s, "utf8");
}

for (const dec of ["decor_palm", "decor_rock", "decor_pine", "decor_pillar"]) {
  w(`entities/track_props/${dec}.go`, `embedded_components {
  id: "mesh"
  type: "model"
  data: "mesh: \\"/assets/models/${dec}.gltf\\"\\n"
  "name: \\"${dec}\\"\\n"
  "materials {\\n"
  "  name: \\"default\\"\\n"
  "  material: \\"/assets/materials/voxel_palette.material\\"\\n"
  "  textures {\\n"
  "    sampler: \\"tex0\\"\\n"
  "    texture: \\"/assets/textures/palette_256.png\\"\\n"
  "  }\\n"
  "}\\n"
  ""
}
`);
}

for (const trk of ["atoll", "canyon", "peaks", "caldera"]) {
  const parts = [];
  for (const grp of ["road", "sand", "ice", "boost", "lava", "wall", "visual"]) {
    if (grp !== "wall") {
      parts.push(`embedded_components {
  id: "m_${grp}"
  type: "model"
  data: "mesh: \\"/assets/models/track_${trk}_${grp}.gltf\\"\\n"
  "name: \\"${grp}\\"\\n"
  "materials {\\n"
  "  name: \\"default\\"\\n"
  "  material: \\"/assets/materials/voxel_palette.material\\"\\n"
  "  textures {\\n"
  "    sampler: \\"tex0\\"\\n"
  "    texture: \\"/assets/textures/palette_256.png\\"\\n"
  "  }\\n"
  "}\\n"
  ""
}`);
    }
    if (grp !== "visual") {
      parts.push(`embedded_components {
  id: "c_${grp}"
  type: "collisionobject"
  data: "type: COLLISION_OBJECT_TYPE_STATIC\\n"
  "mass: 0.0\\n"
  "friction: 0.1\\n"
  "restitution: 0.5\\n"
  "group: \\"${grp}\\"\\n"
  "mask: \\"default\\"\\n"
  "embedded_collision_shape {\\n"
  "  shapes {\\n"
  "    shape_type: TYPE_MESH\\n"
  "    position { x: 0.0 y: 0.0 z: 0.0 }\\n"
  "    rotation { x: 0.0 y: 0.0 z: 0.0 w: 1.0 }\\n"
  "    index: 0\\n"
  "    count: 0\\n"
  "    mesh_scene: \\"/assets/models/track_${trk}_${grp}.gltf\\"\\n"
  "    mesh_name: \\"track_${trk}_${grp}\\"\\n"
  "    mesh_index: 0\\n"
  "  }\\n"
  "}\\n"
  ""
}`);
    }
  }
  w(`entities/track_props/track_${trk}.go`, parts.join("\n") + "\n");
}

// Kart = collection: root GO (voxel mesh) + child GOs for every part that moves on its own.
// Wheels, shadow and drill MUST be separate game objects: go.set_position/go.set_rotation
// ignore the "#component" part of a URL and would move the whole kart instead.
// Parts are shared prototypes (embedded instances with identical data make Bob write the
// same _generated_*.go concurrently and fail with a file lock).
const KART_PARTS = {
  wheel: "/assets/models/wheel.model",
  shadow: "/assets/models/shadow_blob.model",
  drill: "/assets/models/drill_cone.model",
  flame: "/assets/models/fx_exhaust_flame.model",
  shield: "/assets/models/fx_fire_shield.model",
};
for (const [name, comp] of Object.entries(KART_PARTS)) {
  w(`entities/kart/parts/${name}.go`, `components {
  id: "model"
  component: "${comp}"
}
`);
}

// Wheel hubs line up with the core axles in data/karts_presets.lua:
// voxel cell z -> local z = (z - 7) * 0.34; rear axle z3 = -1.36, front axle z9 = +0.68.
const KART_CHILDREN = [
  // id, part prototype, x, y, z
  ["wheel_fl", "wheel", -1.05, 0.40,  0.68],
  ["wheel_fr", "wheel",  1.05, 0.40,  0.68],
  ["wheel_rl", "wheel", -1.05, 0.40, -1.36],
  ["wheel_rr", "wheel",  1.05, 0.40, -1.36],
  ["shadow",   "shadow", 0.0, 0.0, 0.0],
  ["drill",    "drill",  0.0, 0.75, 2.3],
  // Exhaust tips: core cells (4|6, 3, 1) -> x ±0.34 (inside the model), y 1.10, back face z -2.21
  ["flame",    "flame",  0.0, 1.10, -2.21],
  ["shield",   "shield", 0.0, 0.0, 0.0],
  // Particle emitters (prototypes written by tools/gen_visuals.js): drift smoke / sparks /
  // surface dust behind the rear wheels, boost trail at the exhaust
  ["fx_rl",    "fx_wheel", -1.05, 0.18, -1.6],
  ["fx_rr",    "fx_wheel",  1.05, 0.18, -1.6],
  ["fx_tail",  "fx_tail",  0.0, 1.10, -2.35],
];

function vec(x, y, z) {
  return `  position { x: ${x.toFixed(3)} y: ${y.toFixed(3)} z: ${z.toFixed(3)} }
  rotation { x: 0.0 y: 0.0 z: 0.0 w: 1.0 }`;
}

for (let i = 0; i < 9; i++) {
  w(`entities/kart/kart_${i}.go`, `embedded_components {
  id: "mesh"
  type: "mesh"
  data: "material: \\"/assets/materials/voxel_kart.material\\"\\n"
  "vertices: \\"/assets/buffers/kart_${i}.buffer\\"\\n"
  "textures: \\"/assets/textures/palette_256.png\\"\\n"
  "primitive_type: PRIMITIVE_TRIANGLES\\n"
  "position_stream: \\"position\\"\\n"
  "normal_stream: \\"normal\\"\\n"
  ""
}
`);

  const children = KART_CHILDREN.map(([id]) => `  children: "${id}"`).join("\n");
  const embedded = KART_CHILDREN.map(([id, part, x, y, z]) => `instances {
  id: "${id}"
  prototype: "/entities/kart/parts/${part}.go"
${vec(x, y, z)}
}`).join("\n");

  w(`entities/kart/kart_${i}.collection`, `name: "kart_${i}"
instances {
  id: "root"
  prototype: "/entities/kart/kart_${i}.go"
${children}
${vec(0, 0, 0)}
}
${embedded}
scale_along_z: 0
`);
}
console.log("Generated kart, track, and decor .go/.collection files.");
