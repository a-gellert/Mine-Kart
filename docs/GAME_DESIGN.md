# Block Kart: Crash & Craft 3D — Technical & Design Architecture

## 1. Voxel Scale & Grid
- **Grid:** $9 \times 7 \times 13$ (`GRID_W = 9`, `GRID_H = 7`, `GRID_L = 13`)
- **Scale:** `VOXEL_SIZE = 0.34 m` ($\approx 1/3$ of a 1 m Minecraft block, i.e. 9 voxels per $3 \times 3$ block face; total kart volume $\approx 3.06 \times 2.38 \times 4.42\text{ m}$).
- **Mesh:** `modules/voxel_mesh.lua` builds `buffer.create` vertex buffers with hidden-face culling and updates GPU buffers via `resource.set_buffer` only on garage edits or battle armor breaks.

## 2. Physics & Track Architecture
- **Hybrid Raycast Physics (`modules/kart_raycast.lua`):** `physics.type = 3D`, static `.gltf` track meshes (`TYPE_MESH`) + `physics.raycast()`, zero `Dynamic` rigid bodies.
- **Collision Groups:** `road`, `sand`, `ice`, `boost`, `lava`, `wall`, `destructible`.
- **Track Evolution:** Destructible wooden/stone shortcut walls, collapsible bridges, and pooled crater/lava decals persist across laps.

## 3. Modules & Data
- `data/`: `config.lua`, `blocks_db.lua`, `weapons_db.lua`, `tracks_db.lua`, `tracks_generated.lua`, `karts_presets.lua`, `lang/{en,ru,pt,tr}.lua`.
- `modules/`: `voxel_mesh.lua`, `garage_raycast.lua`, `kart_raycast.lua`, `kart_combat.lua`, `weapon_system.lua`, `ai_controller.lua`, `race_manager.lua`, `pool_manager.lua`, `camera_rig.lua`, `input_adapter.lua`, `progress.lua`, `platform.lua`, `poki.lua`, `audio.lua`, `i18n.lua`, `web_overlay.lua`.
- `gui/`: `race_hud.gui(_script)`, `garage_ui.gui(_script)`, `results_popup.gui(_script)`, `ui_helper.lua`.
