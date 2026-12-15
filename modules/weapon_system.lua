-- Item Box Roulette + all 7 voxel gadgets (Wall, Lava, Piston, Torpedo, Ender, Drill, Meteor).
local weapons_db = require("data.weapons_db")
local pool_manager = require("modules.pool_manager")
local kart_combat = require("modules.kart_combat")
local voxel_mesh = require("modules.voxel_mesh")
local camera_rig = require("modules.camera_rig")
local audio = require("modules.audio")
local harness = require("modules.harness")
local fx = require("modules.fx")

local M = {}

local temp_walls = {} -- dynamic stone walls spawned by "Instant Wall" gadget
local meteor_warnings = {} -- { target, timer, x, y, z, owner, power }

function M.reset()
    for i = 1, #temp_walls do
        local w = temp_walls[i]
        if w.id then go.delete(w.id) end
    end
    temp_walls = {}
    meteor_warnings = {}
end

function M.get_meteor_warnings()
    return meteor_warnings
end

-- Nearest homing torpedo locked on `kart`: returns distance (m) and bearing relative to the
-- kart heading (rad, 0 = ahead, +pi/2 = left), or nil. A meteor marked on the kart -> "meteor".
function M.get_incoming(kart)
    if not kart then return nil end
    local best_d, best_b = nil, 0
    local projs = pool_manager.get_projectiles()
    for i = 1, #projs do
        local p = projs[i]
        if p.active and p.kind == "torpedo" and p.target == kart then
            local dx, dz = p.pos.x - kart.pos.x, p.pos.z - kart.pos.z
            local d = math.sqrt(dx * dx + dz * dz)
            if not best_d or d < best_d then
                best_d = d
                local b = math.atan2(dx, dz) - kart.yaw
                while b > math.pi do b = b - math.pi * 2 end
                while b < -math.pi do b = b + math.pi * 2 end
                best_b = b
            end
        end
    end
    if best_d then return "torpedo", best_d, best_b end
    for i = 1, #meteor_warnings do
        if meteor_warnings[i].target == kart then return "meteor", 0, 0 end
    end
    return nil
end

function M.start_roulette(kart, guaranteed_id)
    if kart.weapon or kart.roulette_timer > 0 then return end
    kart.roulette_timer = kart.stats.roulette_delay or 1.2
    kart.roulette_forced = guaranteed_id
    kart.roulette_item = "torpedo"
    if kart.is_player then audio.play("roulette", 0.5) end
end

local function find_nearest_target(owner, karts, max_range, ahead_only)
    local best, best_d2 = nil, max_range * max_range
    local fx, fz = math.sin(owner.yaw), math.cos(owner.yaw)
    for i = 1, #karts do
        local k = karts[i]
        if k ~= owner and not k.eliminated and k.respawn_timer <= 0 then
            local dx = k.pos.x - owner.pos.x
            local dz = k.pos.z - owner.pos.z
            local d2 = dx * dx + dz * dz
            if d2 < best_d2 then
                local dot = dx * fx + dz * fz
                if (not ahead_only) or dot > 0 then
                    best_d2 = d2
                    best = k
                end
            end
        end
    end
    return best
end

local function find_leader(owner, karts)
    local best = nil
    for i = 1, #karts do
        local k = karts[i]
        if k ~= owner and not k.eliminated and k.rank == 1 then
            return k
        end
        if k ~= owner and not k.eliminated and (not best or k.progress > best.progress) then
            best = k
        end
    end
    return best
end

local function advance_along_checkpoints(kart, checkpoints, dist_ahead)
    if not checkpoints or #checkpoints == 0 then
        local fx, fz = math.sin(kart.yaw), math.cos(kart.yaw)
        kart.pos.x = kart.pos.x + fx * dist_ahead
        kart.pos.z = kart.pos.z + fz * dist_ahead
        return
    end
    local rem = dist_ahead
    local idx = kart.cp_idx
    local cur_x, cur_y, cur_z = kart.pos.x, kart.pos.y, kart.pos.z
    local steps = 0
    while rem > 0 and steps < #checkpoints do
        steps = steps + 1
        local nxt_idx = (idx % #checkpoints) + 1
        local cp = checkpoints[nxt_idx]
        local dx, dy, dz = cp.x - cur_x, cp.y - cur_y, cp.z - cur_z
        local d = math.sqrt(dx * dx + dy * dy + dz * dz)
        if d <= 0.1 then
            idx = nxt_idx
        elseif rem <= d then
            local t = rem / d
            kart.pos.x = cur_x + dx * t
            kart.pos.y = cur_y + dy * t + 0.8
            kart.pos.z = cur_z + dz * t
            kart.yaw = math.atan2(dx, dz)
            kart.cp_idx = idx
            return
        else
            rem = rem - d
            cur_x, cur_y, cur_z = cp.x, cp.y, cp.z
            idx = nxt_idx
        end
    end
end

function M.fire(kart, fire_back, karts, ctx)
    local w_id = kart.weapon
    if not w_id then return false end
    kart.weapon = nil
    local power = kart.stats.gadget_power_mult or 1.0
    local fx, fz = math.sin(kart.yaw), math.cos(kart.yaw)

    if w_id == "wall" then
        -- Spawn instant destructible stone wall behind kart
        local wx = kart.pos.x - fx * 3.8
        local wy = kart.pos.y
        local wz = kart.pos.z - fz * 3.8
        local id = factory.create("/factories#destructible_stone", vmath.vector3(wx, wy, wz), vmath.quat_rotation_y(kart.yaw))
        temp_walls[#temp_walls + 1] = { id = id, ttl = 12.0 * power, pos = vmath.vector3(wx, wy, wz), kind = "destructible_stone" }
        if ctx.on_temp_wall then ctx.on_temp_wall(id, temp_walls[#temp_walls]) end
        if kart.is_player then audio.play("crate_break", 0.6) end

    elseif w_id == "lava" then
        -- Pour burning lava strip behind kart
        for s = 1, 3 do
            local lx = kart.pos.x - fx * (2.5 + s * 2.4)
            local lz = kart.pos.z - fz * (2.5 + s * 2.4)
            pool_manager.spawn_decal("lava", vmath.vector3(lx, kart.pos.y, lz), 10.0 * power, 2.5, kart)
        end
        if kart.is_player then audio.play("lava", 0.65) end

    elseif w_id == "piston" then
        -- Lateral slime piston impulse pushing nearby karts into walls / off bridges
        local rad = weapons_db.WEAPONS.piston.radius * power
        local imp = weapons_db.WEAPONS.piston.impulse * power
        pool_manager.spawn_projectile("piston", vmath.vector3(kart.pos.x - fz * 2.0, kart.pos.y + 0.6, kart.pos.z + fx * 2.0), kart.yaw + math.pi * 0.5, kart, nil, power)
        pool_manager.spawn_projectile("piston", vmath.vector3(kart.pos.x + fz * 2.0, kart.pos.y + 0.6, kart.pos.z - fx * 2.0), kart.yaw - math.pi * 0.5, kart, nil, power)
        for i = 1, #karts do
            local other = karts[i]
            if other ~= kart and not other.eliminated and other.invuln_timer <= 0 then
                local dx = other.pos.x - kart.pos.x
                local dz = other.pos.z - kart.pos.z
                local dist = math.sqrt(dx * dx + dz * dz)
                if dist < rad and dist > 0.05 then
                    other.vel.x = other.vel.x + (dx / dist) * imp
                    other.vel.z = other.vel.z + (dz / dist) * imp
                    other.vel.y = math.max(other.vel.y, 4.5)
                    kart_combat.damage_kart(other, 20 * power, vmath.vector3(0, 0.7, 0), 1.2, kart)
                end
            end
        end
        if kart.is_player then audio.play("piston", 0.75) end

    elseif w_id == "torpedo" then
        -- Homing Creeper Torpedo
        local dir_sign = fire_back and -1 or 1
        local launch_yaw = fire_back and (kart.yaw + math.pi) or kart.yaw
        local target = (not fire_back) and find_nearest_target(kart, karts, 95 * power, true) or nil
        local spawn_pos = vmath.vector3(kart.pos.x + fx * 2.4 * dir_sign, kart.pos.y + 0.85, kart.pos.z + fz * 2.4 * dir_sign)
        pool_manager.spawn_projectile("torpedo", spawn_pos, launch_yaw, kart, target, power)
        if kart.is_player then audio.play("boost", 0.6) end

    elseif w_id == "ender" then
        -- Teleport 28m forward along track!
        advance_along_checkpoints(kart, ctx.checkpoints, weapons_db.WEAPONS.ender.distance * power)
        kart.invuln_timer = math.max(kart.invuln_timer, 0.7)
        kart.boost_timer = math.max(kart.boost_timer, 0.6)
        kart.boost_mult = math.max(kart.boost_mult, 1.22)
        if kart.is_player then
            audio.play("teleport", 0.8)
            camera_rig.trigger_shake(0.35, 0.14)
        end

    elseif w_id == "drill" then
        -- 5s Pickaxe-Drill autopilot comeback mode!
        kart.drill_timer = weapons_db.WEAPONS.drill.duration * power
        kart.invuln_timer = math.max(kart.invuln_timer, kart.drill_timer)
        -- drill cone visibility follows drill_timer in race_manager.sync_kart_visual
        if kart.is_player then audio.play("drill", 0.8) end

    elseif w_id == "meteor" then
        -- Obsidian Meteor warning drop on 1st place
        local leader = find_leader(kart, karts)
        if leader then
            meteor_warnings[#meteor_warnings + 1] = {
                target = leader,
                timer = weapons_db.WEAPONS.meteor.warn_time,
                x = leader.pos.x, y = leader.pos.y, z = leader.pos.z,
                owner = kart,
                power = power,
            }
            if kart.is_player or leader.is_player then audio.play("meteor", 0.7) end
        end
    end
    return true
end

local BLAST_RGB = {
    torpedo = { 1.0, 1.7, 0.6 },  -- creeper green-white
    meteor  = { 1.9, 0.7, 0.45 }, -- obsidian fire
}

local function explode_at(x, y, z, rad, dmg, owner, karts, ctx, weapon)
    audio.play("explosion", 0.8)
    harness.beacon("explosion", { weapon = weapon or "", by_player = (owner and owner.is_player) or false })
    local c = BLAST_RGB[weapon] or { 1.6, 0.9, 0.35 }
    pool_manager.spawn_blast(x, y, z, rad * 0.75, c[1], c[2], c[3], 0.34)
    fx.burst("explosion", x, y + 0.8, z)
    if ctx.on_flash then ctx.on_flash(x, y, z, rad) end
    pool_manager.spawn_decal("crater", vmath.vector3(x, y, z), 14.0, 2.6, owner)
    for _ = 1, 8 do
        pool_manager.spawn_shard(x, y + 0.5, z, 2, 14, false)
    end
    if ctx.on_explosion then ctx.on_explosion(x, y, z, rad) end
    for i = 1, #karts do
        local k = karts[i]
        if not k.eliminated and k.respawn_timer <= 0 then
            local dx = k.pos.x - x
            local dz = k.pos.z - z
            local dist = math.sqrt(dx * dx + dz * dz)
            if dist < rad then
                kart_combat.damage_kart(k, dmg, vmath.vector3(0, 0.7, 0.4), 1.6, owner)
                k.vel.y = math.max(k.vel.y, 9.5)
                k.speed = k.speed * 0.55
                if k.ai_role == "boss" then k.boss_hits = k.boss_hits + 1 end
                if k.is_player or (owner and owner.is_player) then
                    camera_rig.trigger_shake(0.55, 0.18)
                    camera_rig.trigger_hit_stop(0.03)
                end
            end
        end
    end
end

-- Environmental blast (TNT barrels): same damage / FX / track evolution as gadget explosions
function M.explode(x, y, z, rad, dmg, owner, karts, ctx, kind)
    explode_at(x, y, z, rad, dmg, owner, karts, ctx, kind)
end

function M.update(dt, karts, ctx)
    -- 1. Roulette timers
    for i = 1, #karts do
        local k = karts[i]
        if k.roulette_timer > 0 then
            k.roulette_timer = k.roulette_timer - dt
            if k.roulette_timer <= 0 then
                k.roulette_timer = 0
                k.weapon = k.roulette_forced or weapons_db.roll_for_rank(k.rank, #karts)
                k.roulette_forced = nil
                k.roulette_item = nil
                if k.is_player then audio.play("pickup", 0.7) end
            end
        end
    end

    -- 2. Temp walls TTL
    for i = #temp_walls, 1, -1 do
        local w = temp_walls[i]
        w.ttl = w.ttl - dt
        if w.ttl <= 0 or w.broken then
            if w.id then
                go.delete(w.id)
                -- let the race forget the wall, or a later blast would message a deleted object
                if ctx.on_temp_wall_removed then ctx.on_temp_wall_removed(w.id) end
            end
            table.remove(temp_walls, i)
        end
    end

    -- 3. Meteor warnings -> spawn meteor projectile above target
    for i = #meteor_warnings, 1, -1 do
        local m = meteor_warnings[i]
        m.timer = m.timer - dt
        if m.target and not m.target.eliminated then
            m.x, m.y, m.z = m.target.pos.x, m.target.pos.y, m.target.pos.z
        end
        if m.timer <= 0 then
            local p = pool_manager.spawn_projectile("meteor", vmath.vector3(m.x, m.y + 22.0, m.z), 0, m.owner, m.target, m.power)
            p.vel.x, p.vel.y, p.vel.z = 0, -48.0, 0
            p.impact_y = m.y
            table.remove(meteor_warnings, i)
        end
    end

    -- 4. Projectiles update
    local projs = pool_manager.get_projectiles()
    for i = 1, #projs do
        local p = projs[i]
        if p.active then
            p.ttl = p.ttl - dt
            if p.ttl <= 0 then
                p.active = false
                msg.post(p.id, "disable")
            elseif p.kind == "torpedo" then
                if p.target and not p.target.eliminated then
                    local dx = p.target.pos.x - p.pos.x
                    local dz = p.target.pos.z - p.pos.z
                    local desired_yaw = math.atan2(dx, dz)
                    local diff = desired_yaw - p.yaw
                    while diff > math.pi do diff = diff - math.pi * 2 end
                    while diff < -math.pi do diff = diff + math.pi * 2 end
                    p.yaw = p.yaw + math.max(-3.5 * dt, math.min(3.5 * dt, diff))
                end
                local spd = 62.0
                p.pos.x = p.pos.x + math.sin(p.yaw) * spd * dt
                p.pos.z = p.pos.z + math.cos(p.yaw) * spd * dt
                go.set_position(p.pos, p.id)
                go.set_rotation(vmath.quat_rotation_y(p.yaw), p.id)
                p.trail_t = (p.trail_t or 0) - dt
                if p.trail_t <= 0 then
                    p.trail_t = 0.045
                    fx.burst("trail_smoke", p.pos.x, p.pos.y + 0.2, p.pos.z)
                end

                -- Check collision against karts
                local hit = false
                for j = 1, #karts do
                    local k = karts[j]
                    if k ~= p.owner and not k.eliminated and k.respawn_timer <= 0 and (not p.target_only or k == p.target) then
                        local dx = k.pos.x - p.pos.x
                        local dz = k.pos.z - p.pos.z
                        if (dx * dx + dz * dz) < 5.5 and math.abs(k.pos.y - p.pos.y) < 3.0 then
                            explode_at(p.pos.x, k.pos.y, p.pos.z, 5.2, 65 * p.power, p.owner, karts, ctx, "torpedo")
                            hit = true
                            break
                        end
                    end
                end
                if hit then
                    p.active = false
                    msg.post(p.id, "disable")
                end

            elseif p.kind == "meteor" then
                p.pos.y = p.pos.y + p.vel.y * dt
                go.set_position(p.pos, p.id)
                go.set_rotation(vmath.quat_rotation_y(p.ttl * 5.0), p.id)
                p.trail_t = (p.trail_t or 0) - dt
                if p.trail_t <= 0 then
                    p.trail_t = 0.04
                    fx.burst("trail_fire", p.pos.x, p.pos.y + 0.6, p.pos.z)
                end
                if p.pos.y <= (p.impact_y or 0) + 0.4 then
                    explode_at(p.pos.x, p.impact_y or 0, p.pos.z, 7.2, 90 * p.power, p.owner, karts, ctx, "meteor")
                    p.active = false
                    msg.post(p.id, "disable")
                end
            elseif p.kind == "piston" then
                p.pos.x = p.pos.x + math.sin(p.yaw) * 18.0 * dt
                p.pos.z = p.pos.z + math.cos(p.yaw) * 18.0 * dt
                go.set_position(p.pos, p.id)
                go.set_rotation(vmath.quat_rotation_y(p.yaw), p.id)
            end
        end
    end

    -- 5. Active Decals (craters & lava puddles)
    local decals = pool_manager.get_decals()
    for i = 1, #decals do
        local d = decals[i]
        if d.active then
            d.ttl = d.ttl - dt
            if d.ttl <= 0 then
                d.active = false
                msg.post(d.id, "disable")
            else
                local r2 = d.radius * d.radius
                for j = 1, #karts do
                    local k = karts[j]
                    if not k.eliminated and k.grounded and k.invuln_timer <= 0 then
                        local dx = k.pos.x - d.pos.x
                        local dz = k.pos.z - d.pos.z
                        if (dx * dx + dz * dz) < r2 and math.abs(k.pos.y - d.pos.y) < 1.5 then
                            if d.kind == "crater" and k.vel.y <= 0.1 then
                                k.vel.y = 6.5
                                k.speed = k.speed * 0.72
                            elseif d.kind == "lava" and k ~= d.owner then
                                k.speed = k.speed * (1.0 - math.min(0.5, dt * 1.4))
                                k.lava_burn_timer = k.lava_burn_timer + dt
                                if k.lava_burn_timer >= 0.5 then
                                    k.lava_burn_timer = 0
                                    voxel_mesh.burn_one_wood(k)
                                end
                            end
                        end
                    end
                end
            end
        end
    end
end

return M
