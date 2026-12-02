-- Race orchestrator: 3 modes (Cup 8 karts, Voxel Derby 6 karts, Boss Duel 1v1), checkpoints, track evolution, looting.
local config = require("data.config")
local tracks_db = require("data.tracks_db")
local presets = require("data.karts_presets")
local blocks_db = require("data.blocks_db")
local voxel_mesh = require("modules.voxel_mesh")
local kart_raycast = require("modules.kart_raycast")
local kart_combat = require("modules.kart_combat")
local weapon_system = require("modules.weapon_system")
local ai_controller = require("modules.ai_controller")
local pool_manager = require("modules.pool_manager")
local camera_rig = require("modules.camera_rig")
local input_adapter = require("modules.input_adapter")
local progress = require("modules.progress")
local audio = require("modules.audio")
local poki = require("modules.poki")
local harness = require("modules.harness")

local M = {}

local karts = {}
local player_kart = nil
local boss_kart = nil
local track_objects = {}
local item_boxes = {}
local destructibles = {}
local bridges = {}
local derby_tiles = {}
local active_event = nil

local state = {
    active = false,
    paused = false,
    finished = false,
    countdown = 3.0,
    countdown_step = 3,
    race_time = 0,
    looted_blocks = {},
    coins_earned = 0,
    banner_key = nil,
    banner_timer = 0,
    gameplay_started = false,
}

local events_scratch = {}
local GRID_ROW_GAP = 7.0

local BOT_CONFIGS = {
    { role = "speedster", preset = "speedster", helmet = 10, wheel = "slicks",  tier = 1, offset = -2.8 },
    { role = "rammer",    preset = "tank",      helmet = 11, wheel = "offroad", tier = 1, offset =  2.8 },
    { role = "sniper",    preset = "sniper",    helmet = 12, wheel = "slicks",  tier = 2, offset = -1.2 },
    { role = "speedster", preset = "drifter",   helmet = 13, wheel = "spiked",  tier = 2, offset =  1.2 },
    { role = "rammer",    preset = "tank",      helmet = 14, wheel = "offroad", tier = 2, offset = -3.4 },
    { role = "sniper",    preset = "sniper",    helmet = 15, wheel = "slicks",  tier = 1, offset =  3.4 },
    { role = "speedster", preset = "speedster", helmet = 10, wheel = "slicks",  tier = 1, offset =  0.0 },
}

local function cleanup_track()
    for i = 1, #track_objects do
        if track_objects[i] then go.delete(track_objects[i]) end
    end
    track_objects = {}
    item_boxes = {}
    destructibles = {}
    bridges = {}
    derby_tiles = {}
    weapon_system.reset()
    pool_manager.clear_race_pools()
    pool_manager.hide_all_karts()
end

local function spawn_track_prop(factory_name, pos, yaw, scale)
    local id = factory.create("/factories#" .. factory_name, pos, yaw and vmath.quat_rotation_y(yaw) or vmath.quat(), nil, scale)
    track_objects[#track_objects + 1] = id
    return id
end

local function spawn_kart(slot_idx, opts)
    local slot = pool_manager.get_kart_slot(slot_idx)
    slot.active = true
    pool_manager.set_kart_enabled(slot, true)
    go.set_scale(vmath.vector3(1, 1, 1), slot.id)

    local grid = voxel_mesh.create_runtime_grid(opts.blueprint, opts.helmet_col)
    voxel_mesh.rebuild_mesh(slot.mesh_url, grid, false)

    local k = kart_raycast.new_kart_state({
        id = slot_idx,
        slot = slot_idx,
        is_player = opts.is_player,
        ai_role = opts.ai_role,
        ai_offset = opts.ai_offset,
        go_id = slot.id,
        mesh_url = slot.mesh_url,
        shadow_url = slot.shadow_url,
        wheel_urls = slot.wheel_urls,
        drill_url = slot.drill_url,
        x = opts.x, y = opts.y, z = opts.z,
        yaw = opts.yaw,
        grid = grid,
        blueprint = opts.blueprint,
        engine_tier = opts.engine_tier,
        wheel_id = opts.wheel_id,
    })
    go.set_position(k.pos, slot.id)
    go.set_rotation(vmath.quat_rotation_y(k.yaw), slot.id)
    go.set(slot.mesh_url, "tint", vmath.vector4(1, 1, 1, 1))
    return k
end

local function sync_kart_visual(k, dt)
    if k.eliminated then
        if not k.hidden then
            k.hidden = true
            pool_manager.set_kart_enabled(pool_manager.get_kart_slot(k.slot), false)
        end
        return
    end
    go.set_position(k.pos, k.go_id)
    local vis_yaw = k.visual_yaw or k.yaw
    local rot = vmath.quat_rotation_y(vis_yaw) * vmath.quat_rotation_x(k.pitch) * vmath.quat_rotation_z(k.trick_rot)
    go.set_rotation(rot, k.go_id)

    -- Squash & Stretch on landing
    if k.squash_timer > 0 then
        local t = k.squash_timer / 0.09
        go.set_scale(vmath.vector3(1 + 0.15 * t, 1 - 0.18 * t, 1 + 0.15 * t), k.go_id)
    else
        go.set_scale(vmath.vector3(1, 1, 1), k.go_id)
    end

    -- Hit flash
    if k.hit_flash > 0 then
        go.set(k.mesh_url, "tint", vmath.vector4(2.4, 2.4, 2.4, 1.0))
    else
        go.set(k.mesh_url, "tint", vmath.vector4(1, 1, 1, 1))
    end

    -- Contact shadow pinned to ground ray hit
    if k.shadow_url then
        local shadow_dy = (k.ground_y - k.pos.y) + 0.05
        go.set_position(vmath.vector3(0, shadow_dy, 0), k.shadow_url)
    end

    -- Spin & steer 4 wheels
    if k.wheel_urls then
        local spin_q = vmath.quat_rotation_x(k.wheel_spin)
        local front_q = vmath.quat_rotation_y(-k.steer_visual) * spin_q
        go.set_rotation(front_q, k.wheel_urls.fl)
        go.set_rotation(front_q, k.wheel_urls.fr)
        go.set_rotation(spin_q, k.wheel_urls.rl)
        go.set_rotation(spin_q, k.wheel_urls.rr)
    end
end

function M.start(event_override)
    cleanup_track()
    local p = progress.get()
    local race_num = p.race_count + 1
    active_event = event_override or tracks_db.get_event_for_race(race_num)
    karts = {}
    player_kart = nil
    boss_kart = nil

    state.active = true
    state.paused = false
    state.finished = false
    state.countdown = (race_num == 1) and 2.2 or 3.0
    state.countdown_step = 3
    state.race_time = 0
    state.looted_blocks = {}
    state.coins_earned = 0
    state.banner_key = nil
    state.banner_timer = 0
    state.gameplay_started = false

    local is_derby = (active_event.mode == "derby")
    if is_derby then
        local derby = tracks_db.DERBY
        msg.post("@render:", "clear_color", { color = vmath.vector4(derby.clear_color[1], derby.clear_color[2], derby.clear_color[3], 1) })
        for i = 1, #derby.tiles do
            local td = derby.tiles[i]
            local id = spawn_track_prop("arena_tile", vmath.vector3(td.x, td.y, td.z))
            derby_tiles[i] = { id = id, x = td.x, y = td.y, z = td.z, active = true }
        end
        for i = 1, #derby.item_boxes do
            local b = derby.item_boxes[i]
            local id = spawn_track_prop("item_box", vmath.vector3(b.x, b.y, b.z))
            item_boxes[i] = { id = id, x = b.x, y = b.y, z = b.z, active = true, timer = 0, rot = i }
        end
        -- Spawn 6 derby karts
        local sp0 = derby.spawns[1]
        local eng_tier = p.test_drive_engine and 4 or p.engine_tier
        player_kart = spawn_kart(1, {
            is_player = true, x = sp0.x, y = sp0.y, z = sp0.z, yaw = sp0.yaw,
            blueprint = p.blueprint, engine_tier = eng_tier, wheel_id = p.wheel_id,
        })
        karts[1] = player_kart
        for i = 2, 6 do
            local sp = derby.spawns[i]
            local bc = BOT_CONFIGS[i - 1]
            karts[i] = spawn_kart(i, {
                is_player = false, ai_role = bc.role, ai_offset = bc.offset,
                x = sp.x, y = sp.y, z = sp.z, yaw = sp.yaw,
                blueprint = presets.PRESETS[bc.preset], helmet_col = bc.helmet,
                engine_tier = bc.tier, wheel_id = bc.wheel,
            })
        end
    else
        local biome = tracks_db.BIOMES[active_event.track] or tracks_db.BIOMES.atoll
        local geom = biome.geom
        msg.post("@render:", "clear_color", { color = vmath.vector4(geom.clear_color[1], geom.clear_color[2], geom.clear_color[3], 1) })

        -- Spawn static biome track geometry
        spawn_track_prop("track_" .. geom.id, vmath.vector3(0, 0, 0))
        spawn_track_prop("finish_arch", vmath.vector3(geom.start_pos[1], geom.start_pos[2] - 0.6, geom.start_pos[3]), geom.start_yaw)

        for i = 1, #geom.item_boxes do
            local b = geom.item_boxes[i]
            local id = spawn_track_prop("item_box", vmath.vector3(b.x, b.y, b.z))
            item_boxes[i] = { id = id, x = b.x, y = b.y, z = b.z, active = true, timer = 0, rot = i, first_intro = (i == 1 and active_event.is_intro) }
        end
        for i = 1, #geom.destructibles do
            local d = geom.destructibles[i]
            local id = spawn_track_prop(d.kind, vmath.vector3(d.x, d.y, d.z), d.yaw)
            destructibles[id] = { id = id, x = d.x, y = d.y, z = d.z, kind = d.kind, broken = false }
        end
        for i = 1, #geom.bridges do
            local br = geom.bridges[i]
            local id = spawn_track_prop(br.kind, vmath.vector3(br.x, br.y, br.z), br.yaw)
            bridges[i] = { id = id, x = br.x, y = br.y, z = br.z, hp = br.hp, broken = false }
        end
        for i = 1, #geom.decor do
            local dc = geom.decor[i]
            spawn_track_prop(geom.decor_model, vmath.vector3(dc.x, dc.y, dc.z), i * 0.9, dc.s)
        end

        local sy = geom.start_yaw
        local fx, fz = math.sin(sy), math.cos(sy)
        local rx, rz = -fz, fx
        local eng_tier = p.test_drive_engine and 4 or p.engine_tier

        -- Grid row placements: player starts right on row 1 in intro (GDD §1) so first roulette & bot are straight ahead
        local sx, sy0, sz = geom.start_pos[1], geom.start_pos[2], geom.start_pos[3]
        if active_event.mode == "boss" then
            player_kart = spawn_kart(1, {
                is_player = true, x = sx, y = sy0, z = sz, yaw = sy,
                blueprint = p.blueprint, engine_tier = eng_tier, wheel_id = p.wheel_id,
            })
            boss_kart = spawn_kart(2, {
                is_player = false, ai_role = "boss", ai_offset = 0,
                x = sx + fx * 10.0, y = sy0, z = sz + fz * 10.0, yaw = sy,
                blueprint = presets.PRESETS.boss_bulldozer, helmet_col = 10,
                engine_tier = 3, wheel_id = "spiked",
            })
            karts = { player_kart, boss_kart }
        else
            -- Staggered 2-wide grid: slot 0 = pole. Rows are 7 m apart and 3 m off-center so the
            -- row right behind the player stays out of the chase camera's view.
            local function grid_pos(slot_n)
                local row = math.floor(slot_n / 2)
                local lat = ((slot_n % 2 == 0) and -1 or 1) * 3.0
                local fwd = -row * GRID_ROW_GAP
                return sx + fx * fwd + rx * lat, sz + fz * fwd + rz * lat
            end
            -- Intro: player on pole (centered) with one slow bot straight ahead for the first hit.
            -- Regular cup: player starts mid-pack (slot 4) so there is someone to overtake.
            local player_slot = active_event.is_intro and -1 or 4
            local px, pz
            if player_slot < 0 then px, pz = sx, sz else px, pz = grid_pos(player_slot) end
            player_kart = spawn_kart(1, {
                is_player = true, x = px, y = sy0, z = pz, yaw = sy,
                blueprint = p.blueprint, engine_tier = eng_tier, wheel_id = p.wheel_id,
            })
            karts[1] = player_kart
            local next_slot = active_event.is_intro and 2 or 0
            for i = 2, 8 do
                local bc = BOT_CONFIGS[i - 1]
                local bx, bz
                if active_event.is_intro and i == 2 then
                    bx, bz = sx + fx * 13.0, sz + fz * 13.0
                else
                    if next_slot == player_slot then next_slot = next_slot + 1 end
                    bx, bz = grid_pos(next_slot)
                    next_slot = next_slot + 1
                end
                karts[i] = spawn_kart(i, {
                    is_player = false, ai_role = bc.role, ai_offset = bc.offset,
                    x = bx, y = sy0, z = bz, yaw = sy,
                    blueprint = presets.PRESETS[bc.preset], helmet_col = bc.helmet,
                    engine_tier = bc.tier, wheel_id = bc.wheel,
                })
            end
        end
    end

    p.test_drive_engine = false
    camera_rig.reset_race_camera(player_kart)
    input_adapter.reset()
    harness.beacon("race_start", {
        mode = active_event.mode, track = active_event.track or "", laps = active_event.laps or 1,
        intro = active_event.is_intro and true or false, karts = #karts, race = race_num,
        x = player_kart.pos.x, y = player_kart.pos.y, z = player_kart.pos.z,
    })
end

-- Compact live state for the QA harness (window.__bk.state)
function M.snapshot()
    local p = player_kart
    if not p then return { screen = "race" } end
    local armor = 0
    for _, c in pairs(p.grid) do if not c.is_core then armor = armor + 1 end end
    return {
        screen = "race",
        mode = active_event and active_event.mode or "",
        track = active_event and active_event.track or "",
        countdown = state.countdown, paused = state.paused, finished = state.finished,
        time = state.race_time, speed = p.speed, lap = p.lap, cp = p.cp_idx, rank = p.rank,
        x = p.pos.x, y = p.pos.y, z = p.pos.z, weapon = p.weapon or "",
        respawning = p.respawn_timer > 0, eliminated = p.eliminated,
        armor = armor,
    }
end

function M.set_paused(b)
    state.paused = b and true or false
    harness.beacon("pause", { paused = state.paused })
    if state.paused then poki.gameplay_stop()
    elseif state.active and not state.finished then poki.gameplay_start() end
end

function M.stop()
    state.active = false
    cleanup_track()
end

function M.get_state()
    return state
end

function M.get_player()
    return player_kart
end

function M.get_boss()
    return boss_kart
end

function M.get_active_event()
    return active_event
end

local function finish_race()
    if state.finished then return end
    state.finished = true
    poki.gameplay_stop()
    local p = progress.get()
    p.race_count = p.race_count + 1

    local rank = player_kart and player_kart.rank or 1
    local coins = 20
    if active_event.mode == "derby" then
        coins = config.DERBY_COINS[rank] or 20
        if rank == 1 then p.cups_won = p.cups_won + 1 end
    elseif active_event.mode == "boss" then
        local won = boss_kart and (boss_kart.boss_hits >= 3 or rank == 1)
        coins = won and config.BOSS_COINS or 50
        if won then
            p.bosses_defeated = p.bosses_defeated + 1
            progress.add_block("obsidian", 6)
        end
    else
        coins = config.FINISH_COINS[rank] or 10
        if rank <= 3 then p.cups_won = p.cups_won + 1 end
    end

    state.coins_earned = coins
    p.coins = p.coins + coins
    for mat_id, cnt in pairs(state.looted_blocks) do
        progress.add_block(mat_id, cnt)
    end
    progress.unlock_race_milestones(p.race_count)
    progress.save()

    if rank <= 3 then audio.play("victory", 0.85) else audio.play("defeat", 0.7) end
    harness.beacon("finish", {
        mode = active_event.mode, track = active_event.track or "", rank = rank, coins = coins,
        time = state.race_time, lap = player_kart and player_kart.lap or 0,
        eliminated = player_kart and player_kart.eliminated or false,
    })
    msg.post("/hud#hud_race", "race_finished", { rank = rank, coins = coins })
end

local function break_destructible(entry, kart)
    if not entry or entry.broken then return end
    entry.broken = true
    if entry.temp_ref then entry.temp_ref.broken = true
    else msg.post(entry.id, "disable") end
    audio.play("crate_break", 0.85)
    local mat = (entry.kind == "destructible_wood") and "wood" or "stone"
    for i = 1, 14 do
        local is_loot = (i <= 3)
        pool_manager.spawn_shard(entry.x + (math.random() - 0.5) * 3.0, entry.y + 1.0, entry.z + (math.random() - 0.5) * 3.0, 0, 1, is_loot, mat)
    end
    if kart and kart.is_player then
        camera_rig.trigger_shake(0.45, 0.16)
        camera_rig.trigger_hit_stop(0.03)
        state.banner_key = "shortcut_open"
        state.banner_timer = 1.6
    end
end

local function update_checkpoints_and_ranks(geom, total_laps)
    local cps = geom.checkpoints
    local n_cp = #cps
    for i = 1, #karts do
        local k = karts[i]
        if not k.eliminated then
            local nxt = (k.cp_idx % n_cp) + 1
            local cp = cps[nxt]
            local dx, dz = cp.x - k.pos.x, cp.z - k.pos.z
            local dist = math.sqrt(dx * dx + dz * dz)
            if dist <= cp.r then
                k.cp_idx = nxt
                k.last_cp_pos.x, k.last_cp_pos.y, k.last_cp_pos.z = cp.x, cp.y, cp.z
                k.last_cp_yaw = math.atan2(cp.fx, cp.fz)
                if nxt == 1 then
                    k.lap = k.lap + 1
                    if k.is_player then
                        harness.beacon("lap", { lap = k.lap, total = total_laps, time = state.race_time, rank = k.rank })
                    end
                    -- Pit arch repairs lost voxel armor!
                    local restored = voxel_mesh.restore_from_blueprint(k)
                    if k.is_player and restored > 0 then audio.play("repair", 0.65) end
                    if k.lap > total_laps then
                        k.finished = true
                        if k.is_player then finish_race() end
                    elseif k.is_player then
                        audio.play("lap", 0.8)
                    end
                end
            end
            k.progress = k.lap * 10000 + k.cp_idx * 100 - dist
        end
    end

    -- Sort ranks 1..#karts
    local order = {}
    for i = 1, #karts do order[i] = karts[i] end
    table.sort(order, function(a, b)
        if a.eliminated ~= b.eliminated then return not a.eliminated end
        return a.progress > b.progress
    end)
    for r = 1, #order do order[r].rank = r end
end

function M.update(dt)
    if not state.active or state.paused or state.finished then return end
    if camera_rig.step_hit_stop(dt) then return end

    if state.banner_timer > 0 then
        state.banner_timer = math.max(0, state.banner_timer - dt)
        if state.banner_timer == 0 then state.banner_key = nil end
    end

    -- Countdown 3-2-1-GO
    if state.countdown > 0 then
        state.countdown = state.countdown - dt
        local step = math.ceil(state.countdown)
        if step < state.countdown_step and step >= 1 then
            state.countdown_step = step
            audio.play("countdown", 0.75)
        end
        if state.countdown <= 0 then
            state.countdown = 0
            audio.play("go", 0.9)
            state.banner_key = "go"
            state.banner_timer = 1.0
            harness.beacon("go", { mode = active_event.mode })
        end
        for i = 1, #karts do sync_kart_visual(karts[i], dt) end
        camera_rig.update_race(player_kart, dt)
        return
    end

    state.race_time = state.race_time + dt

    local is_derby = (active_event.mode == "derby")
    local geom = is_derby and tracks_db.DERBY or (tracks_db.BIOMES[active_event.track] or tracks_db.BIOMES.atoll).geom
    local ctx = {
        dt = dt,
        is_derby = is_derby,
        is_intro = active_event.is_intro,
        checkpoints = geom.checkpoints,
        item_boxes = item_boxes,
        on_temp_wall = function(id, tw)
            destructibles[id] = { id = id, x = tw.pos.x, y = tw.pos.y, z = tw.pos.z, kind = tw.kind, broken = false, temp_ref = tw }
        end,
        on_explosion = function(ex, ey, ez, rad)
            -- Break bridges, destructibles, or derby tiles near explosion!
            for _, br in ipairs(bridges) do
                if not br.broken and math.abs(br.x - ex) < rad + 5 and math.abs(br.z - ez) < rad + 6 then
                    br.hp = br.hp - 60
                    if br.hp <= 0 then br.broken = true; msg.post(br.id, "disable") end
                end
            end
            for _, d in pairs(destructibles) do
                if not d.broken and math.abs(d.x - ex) < rad + 2.5 and math.abs(d.z - ez) < rad + 2.5 then
                    break_destructible(d, nil)
                end
            end
            if is_derby then
                for _, t in ipairs(derby_tiles) do
                    if t.active and math.abs(t.x - ex) < rad + 3.5 and math.abs(t.z - ez) < rad + 3.5 then
                        t.active = false
                        msg.post(t.id, "disable")
                    end
                end
            end
        end,
    }

    -- Step all karts
    local player_in = input_adapter.sample()
    if not state.gameplay_started and (player_in.steer ~= 0 or player_in.throttle ~= 0 or player_in.drift or player_in.fire) then
        state.gameplay_started = true
        poki.gameplay_start()
    end

    for i = 1, #karts do
        local k = karts[i]
        local kin = k.is_player and player_in or ai_controller.compute_input(k, karts, player_kart, ctx)

        -- Pickaxe-Drill autopilot steering for player too!
        if k.drill_timer > 0 and k.is_player and not is_derby then
            local auto_in = ai_controller.compute_input(k, karts, player_kart, ctx)
            kin = auto_in
        end

        if kin.fire or kin.fire_back then
            weapon_system.fire(k, kin.fire_back, karts, ctx)
        end

        kart_raycast.step(k, kin, dt, events_scratch)

        -- Handle destructible wall collision
        if events_scratch.destructible_hit_id then
            local entry = destructibles[events_scratch.destructible_hit_id]
            if entry then
                if kart_combat.can_smash_destructible(k, entry.kind) then
                    break_destructible(entry, k)
                else
                    -- Bounce back gently if too slow / no obsidian or turbo
                    k.speed = -math.max(6.0, math.abs(k.speed) * 0.4)
                    k.vel.x = -k.vel.x * 0.4
                    k.vel.z = -k.vel.z * 0.4
                end
            end
        end

        if k.is_player then
            if events_scratch.landed then audio.play("land", 0.55) end
            if events_scratch.trick_boost or events_scratch.boost_pad then audio.play("boost", 0.7) end
        end

        if events_scratch.lava_burn then
            voxel_mesh.burn_one_wood(k, function(cx, cy, cz, cell)
                pool_manager.spawn_shard(k.pos.x + cx, k.pos.y + cy, k.pos.z + cz, cell.col, cell.row, false)
            end)
            if k.is_player then audio.play("lava", 0.5) end
        end

        -- Abyss / below min_y check
        if k.pos.y < geom.min_y and k.respawn_timer <= 0 then
            if is_derby then
                k.eliminated = true
                if k.is_player then finish_race() end
            else
                k.respawn_timer = config.RESPAWN_DELAY
                if k.is_player then
                    state.banner_key = "respawn"
                    state.banner_timer = 0.8
                    harness.beacon("respawn", { reason = "fall", cp = k.cp_idx, x = k.pos.x, z = k.pos.z })
                end
            end
        end

        sync_kart_visual(k, dt)
    end

    -- Kart-to-kart impacts
    kart_combat.resolve_kart_collisions(karts, function(spd)
        camera_rig.trigger_shake(math.min(0.5, spd * 0.025), 0.14)
    end)

    -- Item boxes pickup & respawn
    for i = 1, #item_boxes do
        local b = item_boxes[i]
        if b.active then
            b.rot = b.rot + dt * 2.4
            go.set_rotation(vmath.quat_rotation_y(b.rot) * vmath.quat_rotation_x(0.45), b.id)
            for j = 1, #karts do
                local k = karts[j]
                if not k.eliminated and k.respawn_timer <= 0 then
                    local dx, dy, dz = k.pos.x - b.x, (k.pos.y + 0.8) - b.y, k.pos.z - b.z
                    if (dx * dx + dy * dy + dz * dz) < 4.8 then
                        b.active = false
                        b.timer = 4.0
                        msg.post(b.id, "disable")
                        weapon_system.start_roulette(k, b.first_intro and "torpedo" or nil)
                        break
                    end
                end
            end
        else
            b.timer = b.timer - dt
            if b.timer <= 0 then
                b.active = true
                msg.post(b.id, "enable")
            end
        end
    end

    -- Weapons & shards update
    weapon_system.update(dt, karts, ctx)
    pool_manager.update_shards(dt, player_kart, function(mat_id)
        state.looted_blocks[mat_id] = (state.looted_blocks[mat_id] or 0) + 1
        audio.play("coin", 0.55)
    end)

    -- Mode-specific win conditions
    if is_derby then
        local alive = 0
        for i = 1, #karts do if not karts[i].eliminated then alive = alive + 1 end end
        local idx = 1
        for i = 1, #karts do
            if not karts[i].eliminated then karts[i].rank = 1
            else karts[i].rank = alive + idx; idx = idx + 1 end
        end
        if alive <= 1 then finish_race() end
    else
        update_checkpoints_and_ranks(geom, active_event.laps or 3)
        if active_event.mode == "boss" and boss_kart and boss_kart.boss_hits >= 3 then
            player_kart.rank = 1
            finish_race()
        end
    end

    camera_rig.update_race(player_kart, dt)
end

return M
