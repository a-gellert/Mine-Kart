// Model-only game objects for FX / pickups (one embedded "mesh" model component each).
// Usage: node tools/gen_fx_entities.js
const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");
const ENTITIES = [
  // file, model, material
  ["entities/pooled/blast.go", "fx_blast", "voxel_emissive"],
  ["entities/pooled/ghost.go", "fx_ghost_voxel", "voxel_emissive"],
  ["entities/track_props/loot_crate.go", "loot_crate", "voxel_palette"],
  ["entities/track_props/ore_vein.go", "ore_vein", "voxel_palette"],
];

for (const [file, model, material] of ENTITIES) {
  const src = `embedded_components {
  id: "mesh"
  type: "model"
  data: "mesh: \\"/assets/models/${model}.gltf\\"\\n"
  "name: \\"${model}\\"\\n"
  "materials {\\n"
  "  name: \\"default\\"\\n"
  "  material: \\"/assets/materials/${material}.material\\"\\n"
  "  textures {\\n"
  "    sampler: \\"tex0\\"\\n"
  "    texture: \\"/assets/textures/palette_256.png\\"\\n"
  "  }\\n"
  "}\\n"
  ""
}
`;
  fs.mkdirSync(path.dirname(path.join(ROOT, file)), { recursive: true });
  fs.writeFileSync(path.join(ROOT, file), src, "utf8");
}
console.log(`Generated ${ENTITIES.length} FX/pickup entities.`);
