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
- **Desktop & Mobile (Web/Android):** Keyboard (`WASD`/Arrows, `Shift`/`Space`, `E`/`F`/LMB), gamepad, and a multi-touch HUD with auto-throttle and swipe-down reverse fire; EN / RU / PT / TR localization.

## Asset & Build Pipeline
```bash
node tools/gen_assets.js        # models, tracks (tracks_generated.lua), palette, UI, SFX
node tools/gen_entities.js      # kart collections, track / decor game objects
node tools/gen_fx_entities.js   # FX & pickup game objects
node tools/check_i18n.js        # EN / RU / PT / TR key parity
node tools/build_web.js         # debug HTML5 bundle -> dist/html5 (Defold Bob)
node tools/build_release.js --target poki     # release -> poki.zip (< 8 MB check)
node tools/build_release.js --target bridge   # release -> web_bridge_release.zip
```
`build_release.js` switches `game.project` to the portal template/SDK for the build and always restores it (`tools/build_poki.py` / `build_bridge.py` do the same when Python is available).

Native Android/iOS builds link Unity Ads through DefVideoAds 4.21.1. See [`docs/UNITY_ADS.md`](docs/UNITY_ADS.md) for Game ID and placement setup, test mode, and the runtime API.

GameAnalytics 5.0.0 is used for progression, resource and ad analytics. See [`docs/ANALYTICS.md`](docs/ANALYTICS.md) for the configured platform keys, the events sent automatically, and the safety wrapper API.

## Headless smoke tests (Chrome + CDP)
The game publishes QA beacons to `window.__bk` (`modules/harness.lua`), so tests wait for game events instead of sleeping; they also work on release bundles.
```bash
node tools/smoke_test.js                    # quick: start -> drive/fire -> pause -> garage ghost/place -> preset -> mobile
node tools/smoke_test.js --suite full       # autopilot through every track & mode -> results -> garage
node tools/smoke_test.js --suite props      # broken walls / collapsed bridge: colliders off, ravine detour
node tools/smoke_test.js --suite fx         # drift tiers, turbo flame, fire shield
node tools/smoke_test.js --suite markers    # shortcut arrows, meteor warning ring
node tools/smoke_test.js --suite audio      # WAV clipping / loop seams, engine pitch, pause mute
node tools/smoke_test.js --suite gadgets    # incoming torpedo banner, blast flash, roadside loot
node tools/smoke_test.js --suite boss       # boss phases, ram dash, trophy -> RAM preset
node tools/smoke_test.js --suite onboarding # first 60 s: instant race -> garage pulses -> race 2
node tools/smoke_test.js --suite layout     # 16:9 / 21:9 / 4:3 / phone + safe area
node tools/smoke_test.js --bundle "dist/html5_poki/Block Kart 3D" --block-sdk 1   # release, SDK blocked
```
Screenshots and `report_<suite>.json` go to `build/smoke`. QA URL flags: `bk_test`, `bk_event`, `bk_autopilot`, `bk_speed`, `bk_laps`, `bk_lane`, `bk_break`, `bk_give`, `bk_incoming`, `bk_boss_hits`, `bk_nopin`, `bk_solo`, `bk_nohazards`.

See `docs/GAME_DESIGN.md` for full architecture, voxel specs, and balance formulas; `docs/MVP_PLAN.md` for the task log.

Store listing & ASO: `docs/aso/ASO_GOOGLE_PLAY.md` (40 locales, title/short/full + mid/low keywords) and `docs/aso/google_play_keywords.csv`.
