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
  // T5.1 biome scenery + explosive barrel
  ["entities/track_props/tnt_barrel.go", "tnt_barrel", "voxel_palette"],
  ["entities/track_props/decor_totem.go", "decor_totem", "voxel_palette"],
  ["entities/track_props/rock_mesa.go", "rock_mesa", "voxel_palette"],
  ["entities/track_props/mine_tunnel.go", "mine_tunnel", "voxel_palette"],
  ["entities/track_props/ice_spire.go", "ice_spire", "voxel_palette"],
  ["entities/track_props/lava_fall.go", "lava_fall", "voxel_palette"],
  ["entities/track_props/ramp_arch.go", "ramp_arch", "voxel_palette"],
];
// Factory list for main/factories.go (printed for convenience)
if (process.argv.includes("--print-factories")) {
  for (const [file] of ENTITIES) {
    const id = path.basename(file, ".go");
    console.log(`embedded_components {\n  id: "${id}"\n  type: "factory"\n  data: "prototype: \\"/${file}\\"\\n"\n}`);
  }
}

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
