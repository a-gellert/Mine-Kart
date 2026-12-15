-- 3 AI bot archetypes (Speedster, Rammer, Sniper) + Boss controller.
-- Pace / catch-up is a top-speed multiplier set by the race manager (kart.pace); this module
-- only steers, drifts and decides when to use the held gadget.
local weapons_db = require("data.weapons_db")

local M = {}

local LOOK_SHIFT = 14.0   -- m: how far the aim point may slide toward the checkpoint after next
local PISTON_R = weapons_db.WEAPONS.piston.radius or 9.0

local out_input = { steer = 0, throttle = 1, drift = false, drift_pressed = false, fire = false, fire_back = false }

local function wrap_angle(a)
    while a > math.pi do a = a - math.pi * 2 end
    while a < -math.pi do a = a + math.pi * 2 end
    return a
end

-- Obstacle probes (T3.2): guard walls + destructible / Instant Wall props
local GRP_WALLS = { hash("wall"), hash("destructible") }
local GRP_DESTR = hash("destructible")
local r_from, r_to = vmath.vector3(), vmath.vector3()

local function probe(kart, ang, len)
    local a = kart.yaw + ang
    r_from.x, r_from.y, r_from.z = kart.pos.x, kart.pos.y + 0.8, kart.pos.z
    r_to.x, r_to.y, r_to.z = r_from.x + math.sin(a) * len, r_from.y, r_from.z + math.cos(a) * len
    return physics.raycast(r_from, r_to, GRP_WALLS)
end

-- Returns steer override (-1 / 1 / nil), a throttle cap and an optional forced throttle
local function avoid_obstacles(kart, ctx, steer, dt)
    kart.avoid_t = (kart.avoid_t or 0) - dt
    kart.reverse_t = (kart.reverse_t or 0) - dt
    -- Three-point turn in progress: back off with opposite lock (steering inverts in reverse),
    -- which swings the nose toward the free side
    if kart.reverse_t > 0 and kart.avoid_dir then
        return -kart.avoid_dir, 1.0, -1.0
    end
    local cap = 1.0
    local len = math.max(6.0, math.min(20.0, math.abs(kart.speed) * 0.55 + 4.0))
    local hit = probe(kart, 0, len)
    if hit then
        local blocked
        if hit.group == GRP_DESTR then
            -- ram it only if this kart breaks it right now (speed / obsidian ram / turbo / drill)
            blocked = not (ctx.can_smash and ctx.can_smash(kart, hit.id))
        else
            local fx, fz = math.sin(kart.yaw), math.cos(kart.yaw)
            blocked = (hit.normal.x * fx + hit.normal.z * fz) < -0.5 -- head-on, not grazing
        end
        if blocked then
            local l = probe(kart, 0.6, len * 0.9)
            local r = probe(kart, -0.6, len * 0.9)
            local lf = l and l.fraction or 1
            local rf = r and r.fraction or 1
            -- +angle probes the left side; turning left = steer -1 in our convention
            if lf > rf + 0.05 then kart.avoid_dir = -1
            elseif rf > lf + 0.05 then kart.avoid_dir = 1
            else kart.avoid_dir = (steer >= 0) and 1 or -1 end
            kart.avoid_t = 0.45
            if hit.fraction < 0.4 then cap = 0.55 end
            -- nose almost on the obstacle and too slow to turn away: reverse out
            if hit.fraction * len < 3.2 and math.abs(kart.speed) < 8.0 then
                kart.reverse_t = 0.6
                return -kart.avoid_dir, 1.0, -1.0
            end
        end
    end
    -- Collapsed bridge ahead: ease off so the kart takes the ravine detour instead of flying
    if ctx.broken_bridges then
        local fx, fz = math.sin(kart.yaw), math.cos(kart.yaw)
        for i = 1, #ctx.broken_bridges do
            local b = ctx.broken_bridges[i]
            local dx, dz = b.x - kart.pos.x, b.z - kart.pos.z
            local along = dx * fx + dz * fz
            local across = math.abs(dx * fz - dz * fx)
            if along > 4 and along < 32 and across < 9 then cap = math.min(cap, 0.7) end
        end
    end
    if kart.avoid_t > 0 and kart.avoid_dir then return kart.avoid_dir, cap end
    return nil, cap
end

-- Voxel Derby: a point is safe if it is over a live, non-collapsing tile (with margin)
local TILE_HALF = 4.5
local function derby_safe_at(tiles, x, z, margin)
    if not tiles then return true end
    local lim = TILE_HALF - (margin or 0)
    for i = 1, #tiles do
        local t = tiles[i]
        if t.active and not t.warn and math.abs(x - t.x) <= lim and math.abs(z - t.z) <= lim then
            return true
        end
    end
    return false
end

-- Closest safe tile center, biased toward the arena middle
local function derby_refuge(tiles, x, z)
    local best, bd = nil, math.huge
    for i = 1, #tiles do
        local t = tiles[i]
        if t.active and not t.warn then
            local dx, dz = t.x - x, t.z - z
            local d = dx * dx + dz * dz + (t.x * t.x + t.z * t.z) * 0.35
            if d < bd then bd = d; best = t end
        end
    end
    if best then return best.x, best.z end
    return 0, 0
end

-- Nearest live rivals around a kart: ahead (any distance in front), behind (+ lateral offset)
local function scan_rivals(kart, all)
    local fx, fz = math.sin(kart.yaw), math.cos(kart.yaw)
    local ahead, behind, behind_lat, near = math.huge, math.huge, math.huge, math.huge
    for i = 1, #all do
        local o = all[i]
        if o ~= kart and not o.eliminated and o.respawn_timer <= 0 then
            local dx, dz = o.pos.x - kart.pos.x, o.pos.z - kart.pos.z
            local d = math.sqrt(dx * dx + dz * dz)
            local along = dx * fx + dz * fz
            if d < near then near = d end
            if along > 0 then
                if d < ahead then ahead = d end
            elseif d < behind then
                behind, behind_lat = d, math.abs(dx * fz - dz * fx)
            end
        end
    end
    return ahead, behind, behind_lat, near
end

local GADGET_TIMEOUT = 9.0

local function decide_fire(kart, all, dt, ctx)
    kart.ai_hold = (kart.ai_hold or 0) + dt
    if kart.ai_hold < (kart.ai_react or 0.6) then return false, false end
    local w = kart.weapon
    local timeout = kart.ai_hold > GADGET_TIMEOUT
    if ctx.is_derby then return true, false end
    local ahead, behind, behind_lat, near = scan_rivals(kart, all)
    if w == "wall" or w == "lava" then
        -- traps go behind: drop them when someone is right on our tail
        return timeout or (behind < 26 and behind_lat < 4.5), false
    elseif w == "piston" then
        return timeout or near < PISTON_R * 0.85, false
    elseif w == "torpedo" then
        if ahead < 70 then return true, false end
        if behind < 20 then return false, true end
        return timeout, false
    elseif w == "meteor" then
        -- hits the leader: pointless while leading ourselves (it would pick the runner-up)
        return (kart.rank or 1) > 1 or timeout, false
    end
    return true, false -- ender / drill: use right away
end

function M.compute_input(kart, all_karts, player_kart, ctx)
    out_input.steer = 0
    out_input.throttle = 1
    out_input.drift = false
    out_input.drift_pressed = false
    out_input.fire = false
    out_input.fire_back = false

    if kart.eliminated or kart.respawn_timer > 0 then
        out_input.throttle = 0
        return out_input
    end

    -- Target waypoint
    local tx, tz = 0, 0
    local derby_throttle = nil
    if ctx.is_derby then
        -- Voxel Derby: never drive off the live floor. Look ahead by ~0.55 s of travel; if that
        -- point is not over a safe tile, brake and turn toward the nearest refuge tile.
        -- Otherwise hunt the nearest rival that stands on safe ground (aim slightly inward).
        local tiles = ctx.derby_tiles
        local fx, fz = math.sin(kart.yaw), math.cos(kart.yaw)
        local look = math.abs(kart.speed) * 0.55 + 2.0
        local ax, az = kart.pos.x + fx * look, kart.pos.z + fz * look
        if not derby_safe_at(tiles, ax, az, 0.6) then
            tx, tz = derby_refuge(tiles, kart.pos.x, kart.pos.z)
            derby_throttle = (kart.speed > 10.0) and -1.0 or 0.55
        else
            local best, bd2 = nil, 9999
            for i = 1, #all_karts do
                local o = all_karts[i]
                if o ~= kart and not o.eliminated and derby_safe_at(tiles, o.pos.x, o.pos.z, 1.0) then
                    local dx, dz = o.pos.x - kart.pos.x, o.pos.z - kart.pos.z
                    local d2 = dx * dx + dz * dz
                    if d2 < bd2 then bd2 = d2; best = o end
                end
            end
            if best then
                tx, tz = best.pos.x * 0.8, best.pos.z * 0.8
                derby_throttle = (bd2 < 60) and 1.0 or 0.8
            else
                tx, tz = derby_refuge(tiles, kart.pos.x, kart.pos.z)
                derby_throttle = 0.6
            end
        end
    else
        local cps = ctx.checkpoints
        local n_cp = #cps
        local nxt = (kart.cp_idx % n_cp) + 1
        local cp = cps[nxt]
        -- Right perpendicular vector to checkpoint forward
        local rx, rz = -cp.fz, cp.fx
        local lat = kart.ai_offset or 0
        -- Racing line: approaching a checkpoint, the aim point slides toward the one after it
        -- (at most LOOK_SHIFT m, so the kart still passes inside the checkpoint radius)
        local px, pz = cp.x + rx * lat, cp.z + rz * lat
        local cp2 = cps[(nxt % n_cp) + 1]
        local qx, qz = cp2.x - cp2.fz * lat, cp2.z + cp2.fx * lat
        local dx0, dz0 = px - kart.pos.x, pz - kart.pos.z
        local d0 = math.sqrt(dx0 * dx0 + dz0 * dz0)
        local la = 8.0 + math.max(0, kart.speed) * 0.5
        if d0 < la and not kart.is_player then -- (QA autopilot keeps its exact lane)
            local w = math.min(0.6, (1 - d0 / la) * 0.9)
            local sx, sz = qx - px, qz - pz
            local sl = math.sqrt(sx * sx + sz * sz)
            if sl > 0.01 then
                local shift = math.min(sl, LOOK_SHIFT) * w
                px, pz = px + sx / sl * shift, pz + sz / sl * shift
            end
        end
        -- corner sharpness at the next checkpoint (0 straight .. 2 hairpin)
        kart.ai_corner = 1 - (cp.fx * cp2.fx + cp.fz * cp2.fz)

        -- Archetype steering tweaks
        if kart.ai_role == "rammer" and player_kart and not player_kart.eliminated then
            local dx = player_kart.pos.x - kart.pos.x
            local dz = player_kart.pos.z - kart.pos.z
            if (dx * dx + dz * dz) < 180 then
                tx, tz = player_kart.pos.x, player_kart.pos.z
            else
                tx, tz = px, pz
            end
        elseif kart.ai_role == "boss" and kart.dash_t and player_kart and not player_kart.eliminated then
            -- Boss ram dash: charge straight at the player
            tx, tz = player_kart.pos.x, player_kart.pos.z
        elseif kart.ai_role == "sniper" and ctx.item_boxes then
            local best_box, bd2 = nil, 280
            for i = 1, #ctx.item_boxes do
                local b = ctx.item_boxes[i]
                if b.active then
                    local dx, dz = b.x - kart.pos.x, b.z - kart.pos.z
                    local dot = dx * math.sin(kart.yaw) + dz * math.cos(kart.yaw)
                    local d2 = dx * dx + dz * dz
                    if dot > 0 and d2 < bd2 then bd2 = d2; best_box = b end
                end
            end
            if best_box and not kart.weapon then
                tx, tz = best_box.x, best_box.z
            else
                tx, tz = px, pz
            end
        else
            tx, tz = px, pz
        end
    end

    local desired_yaw = math.atan2(tx - kart.pos.x, tz - kart.pos.z)
    local err = wrap_angle(desired_yaw - kart.yaw)

    -- Inverted sign matches kart_raycast steer (+1 = right = -yaw)
    local steer = math.max(-1, math.min(1, -err * 1.85))
    local avoid_steer, throttle_cap, throttle_force = avoid_obstacles(kart, ctx, steer, ctx.dt or 0.016)
    if avoid_steer then steer = avoid_steer end
    out_input.steer = steer

    -- Drifting: speedsters slide every tight turn, snipers only real corners (turbo on exit)
    if not ctx.is_derby and kart.speed > 18.0 and math.abs(err) > 0.45 then
        if kart.ai_role == "speedster"
            or (kart.ai_role == "sniper" and (kart.ai_corner or 0) > 0.45) then
            out_input.drift = true
        end
    end

    local throttle = 1.0
    if kart.ai_role == "boss" then
        throttle = kart.windup_t and 0.45 or 1.0
    end
    if derby_throttle then throttle = derby_throttle end
    out_input.throttle = throttle_force or math.min(1.0, throttle, throttle_cap)

    -- Held gadget: short reaction time, then wait for a useful moment (or give up and fire)
    if kart.weapon then
        if kart.ai_wpn ~= kart.weapon then
            kart.ai_wpn = kart.weapon
            kart.ai_hold = 0
            kart.ai_react = 0.5 + math.random() * 0.9
        end
        local fire, back = decide_fire(kart, all_karts, ctx.dt or 0.016, ctx)
        out_input.fire = fire
        out_input.fire_back = back
        if fire or back then kart.ai_wpn = nil end
    else
        kart.ai_wpn = nil
    end

    return out_input
end

return M
