# Block Kart: Crash & Craft 3D

Arcade 3D voxel kart racer with vehicular combat, destructible tracks, and live $9 \times 7 \times 13$ voxel kart crafting, built with Defold 3D (Lua) for Poki, CrazyGames, and Yandex Games.

## Key Features
- **Zero-Friction Start:** Launches directly onto the starting grid of Race 1 (*Tropical Atoll*) with an Item Box and rival kart right ahead.
- **Voxel Craft ($9 \times 7 \times 13$, 9 voxels per Minecraft block face):** Indestructible central core + up to 36 functional blocks (`Wood`, `Stone`, `Obsidian`, `Slime`, `TNT`, `Blue Ice`, `Redstone`) with Mirror-X and 3 auto-build presets (`Speedster`, `Tank`, `Drifter`).
- **Live Voxel Destruction & Comeback:** Armor voxels shatter into pooled 3D shards on impact, reducing total mass $M_{\text{total}}$ and boosting acceleration & handling dynamically.
- **Raycast 3D Terrain Physics:** Static `.gltf` track meshes + `physics.raycast()` across `road`, `sand`, `ice`, `boost`, `lava`, `wall`, and `destructible` collision groups, plus 3-tier Drift Turbo and ramp tricks.
- **3 Game Modes & 4 Biomes:**
  - *Crash Cup* (3 laps, 8 karts) across *Tropical Atoll*, *Canyon Mine*, *Ice Peaks*, and *Lava Caldera*.
  - *Voxel Derby* (6 karts, 25 independent collapsible floor tiles).
  - *Boss Duel* (1v1 vs *Obsidian Bulldozer* every 4th race).
- **7 Position-Weighted Gadgets:** Instant Wall, Lava Bucket, Piston Pulse, Creeper Torpedo, Ender Throw, Pickaxe-Drill, and Obsidian Meteor.
- **Desktop & Mobile Web:** Keyboard (`WASD`/Arrows, `Shift`/`Space`, `E`/`F`/LMB) and Touch HUD with auto-throttle and swipe-down reverse fire; EN / RU / PT / TR localization.

## Asset & Build Pipeline
```bash
node tools/gen_assets.js
node tools/gen_entities.js
```
See `docs/GAME_DESIGN.md` for full architecture, voxel specs, and balance formulas.
