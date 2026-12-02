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

for (let i = 0; i < 9; i++) {
  const wheels = [
    ["wheel_fl", -1.05, 0.40,  1.35],
    ["wheel_fr",  1.05, 0.40,  1.35],
    ["wheel_rl", -1.05, 0.40, -1.35],
    ["wheel_rr",  1.05, 0.40, -1.35],
  ].map(([id, x, y, z]) => `components {
  id: "${id}"
  component: "/assets/models/wheel.model"
  position { x: ${x} y: ${y} z: ${z} }
}`).join("\n");

  w(`entities/kart/kart_${i}.go`, `embedded_components {
  id: "mesh"
  type: "mesh"
  data: "material: \\"/assets/materials/voxel_palette.material\\"\\n"
  "vertices: \\"/assets/buffers/kart_${i}.buffer\\"\\n"
  "textures: \\"/assets/textures/palette_256.png\\"\\n"
  "primitive_type: PRIMITIVE_TRIANGLES\\n"
  "position_stream: \\"position\\"\\n"
  "normal_stream: \\"normal\\"\\n"
  ""
}
${wheels}
components {
  id: "shadow"
  component: "/assets/models/shadow_blob.model"
}
components {
  id: "drill"
  component: "/assets/models/drill_cone.model"
  position { x: 0.0 y: 0.75 z: 2.3 }
}
`);
}
console.log("Generated kart, track, and decor .go files.");
