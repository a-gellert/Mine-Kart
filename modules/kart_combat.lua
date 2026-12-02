-- Kart-to-kart collisions, ramming, Slime knockback, TNT detonation, Obsidian breach, and shard pooling.
local voxel_mesh = require("modules.voxel_mesh")
local pool_manager = require("modules.pool_manager")
local audio = require("modules.audio")

local M = {}

local KART_RADIUS = 1.65

local function spawn_shards_for_kart(kart, lx, ly, lz, cell, count)
    local rot = vmath.quat_rotation_y(kart.yaw)
    local world_off = vmath.rotate(rot, vmath.vector3(lx, ly, lz))
    local wx = kart.pos.x + world_off.x
    local wy = kart.pos.y + world_off.y
    local wz = kart.pos.z + world_off.z
    local n = count or 2
    for _ = 1, n do
        pool_manager.spawn_shard(wx, wy, wz, cell and cell.col or 0, cell and cell.row or 1, false)
    end
end

-- Resolve pairwise kart-to-kart impacts
function M.resolve_kart_collisions(karts, on_impact_fx)
    local count = #karts
    local min_dist = KART_RADIUS * 2.0
    local min_d2 = min_dist * min_dist

    for i = 1, count - 1 do
        local a = karts[i]
        if not a.eliminated and a.respawn_timer <= 0 then
            for j = i + 1, count do
                local b = karts[j]
                if not b.eliminated and b.respawn_timer <= 0 then
                    local dx = b.pos.x - a.pos.x
                    local dy = b.pos.y - a.pos.y
                    local dz = b.pos.z - a.pos.z
                    local d2 = dx * dx + dz * dz
                    if d2 < min_d2 and math.abs(dy) < 2.2 then
                        local dist = math.sqrt(math.max(0.0001, d2))
                        local nx, nz = dx / dist, dz / dist
                        local overlap = (min_dist - dist) * 0.5
                        a.pos.x = a.pos.x - nx * overlap
                        a.pos.z = a.pos.z - nz * overlap
                        b.pos.x = b.pos.x + nx * overlap
                        b.pos.z = b.pos.z + nz * overlap

                        -- Relative velocity along normal
                        local rvx = b.vel.x - a.vel.x
                        local rvz = b.vel.z - a.vel.z
                        local vn = rvx * nx + rvz * nz
                        if vn < 0 then
                            local ma, mb = a.stats.mass, b.stats.mass
                            local total_m = ma + mb
                            -- Slime side bumpers double knockback!
                            local kb_a = b.stats.has_slime_bumpers and 2.0 or 1.0
                            local kb_b = a.stats.has_slime_bumpers and 2.0 or 1.0
                            local j_imp = -1.35 * vn
                            a.vel.x = a.vel.x - nx * j_imp * (mb / total_m) * kb_a
                            a.vel.z = a.vel.z - nz * j_imp * (mb / total_m) * kb_a
                            b.vel.x = b.vel.x + nx * j_imp * (ma / total_m) * kb_b
                            b.vel.z = b.vel.z + nz * j_imp * (ma / total_m) * kb_b

                            -- Ramming damage when relative speed is significant
                            local impact_spd = -vn
                            if impact_spd > 8.0 and a.invuln_timer <= 0 and b.invuln_timer <= 0 then
                                local a_fwd_x, a_fwd_z = math.sin(a.yaw), math.cos(a.yaw)
                                local b_fwd_x, b_fwd_z = math.sin(b.yaw), math.cos(b.yaw)
                                local a_ram = (a_fwd_x * nx + a_fwd_z * nz) > 0.45
                                local b_ram = (b_fwd_x * (-nx) + b_fwd_z * (-nz)) > 0.45

                                if a_ram or a.drill_timer > 0 then
                                    local dmg = (a.drill_timer > 0 and 85) or (a.stats.has_obsidian_ram and 45 or 24)
                                    M.damage_kart(b, dmg, vmath.vector3(0, 0.7, 1.2), 1.4, a)
                                    if b.ai_role == "boss" then b.boss_hits = b.boss_hits + 1 end
                                end
                                if b_ram or b.drill_timer > 0 then
                                    local dmg = (b.drill_timer > 0 and 85) or (b.stats.has_obsidian_ram and 45 or 24)
                                    M.damage_kart(a, dmg, vmath.vector3(0, 0.7, 1.2), 1.4, b)
                                    if a.ai_role == "boss" then a.boss_hits = a.boss_hits + 1 end
                                end

                                if on_impact_fx and (a.is_player or b.is_player) then
                                    on_impact_fx(impact_spd)
                                end
                                audio.play("voxel_hit", 0.55)
                            end
                        end
                    end
                end
            end
        end
    end
end

-- Apply explosion / ram damage to a kart's voxel armor
function M.damage_kart(target, dmg, local_hit, radius, attacker)
    if target.invuln_timer > 0 or target.eliminated then return 0 end
    target.hit_flash = 0.14

    local broken, tnt = voxel_mesh.apply_damage_at(target, local_hit or vmath.vector3(0, 0.7, 0.8), radius or 1.4, dmg, function(cx, cy, cz, cell)
        spawn_shards_for_kart(target, cx, cy, cz, cell, 2)
    end)

    -- Boss takes structured armor hits even when shell is thick
    if target.ai_role == "boss" and dmg >= 35 then
        target.invuln_timer = 0.85
    end

    -- TNT bumper retaliation AoE!
    if tnt then
        audio.play("explosion", 0.75)
        if attacker and attacker ~= target and attacker.invuln_timer <= 0 then
            local dx = attacker.pos.x - target.pos.x
            local dz = attacker.pos.z - target.pos.z
            local dist = math.sqrt(math.max(0.1, dx * dx + dz * dz))
            if dist < 6.5 then
                attacker.vel.x = attacker.vel.x + (dx / dist) * 18.0
                attacker.vel.z = attacker.vel.z + (dz / dist) * 18.0
                attacker.vel.y = math.max(attacker.vel.y, 7.0)
                voxel_mesh.apply_damage_at(attacker, vmath.vector3(0, 0.7, 1.0), 1.6, 48, function(cx, cy, cz, cell)
                    spawn_shards_for_kart(attacker, cx, cy, cz, cell, 2)
                end)
            end
        end
    end
    return broken
end

-- Can kart smash through a destructible wall (`wood` vs `stone`)?
function M.can_smash_destructible(kart, kind)
    if kart.drill_timer > 0 or kart.fire_shield_timer > 0 then
        return true
    end
    if kind == "destructible_wood" then
        return kart.boost_timer > 0 or kart.speed > kart.stats.v_max * 0.88 or kart.stats.has_obsidian_ram
    elseif kind == "destructible_stone" then
        return kart.stats.has_obsidian_ram or (kart.boost_timer > 0 and kart.boost_mult >= 1.30)
    end
    return false
end

return M
