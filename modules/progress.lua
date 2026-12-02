-- Save/load player progression (sys.save/sys.load + cloud sync via Playgama Bridge).
local presets = require("data.karts_presets")
local blocks_db = require("data.blocks_db")
local platform = require("modules.platform")

local M = {}

local SAVE_APP = "block_kart_3d"
local SAVE_FILE = "save_v1"

local data = nil

local function default_save()
    return {
        version = 1,
        coins = 100,
        race_count = 0,
        cups_won = 0,
        bosses_defeated = 0,
        engine_tier = 1,
        wheel_id = "slicks",
        owned_wheels = { slicks = true },
        test_drive_engine = false,
        blueprint = presets.clone_layout(presets.PRESETS.starter),
        inventory = {
            wood = 16,
            stone = 8,
            obsidian = 4,
            slime = 0,
            tnt = 0,
            ice = 0,
            redstone = 0,
        },
        unlocked_mats = {
            wood = true,
            stone = true,
            obsidian = true,
            slime = false,
            tnt = false,
            ice = false,
            redstone = false,
        },
        settings = {
            muted = false,
            lang = nil,
            mirror_x = true,
        },
        trophies = {},
    }
end

local function sanitize(d)
    local def = default_save()
    if type(d) ~= "table" then return def end
    for k, v in pairs(def) do
        if d[k] == nil then d[k] = v end
    end
    if type(d.blueprint) ~= "table" then d.blueprint = def.blueprint end
    if type(d.inventory) ~= "table" then d.inventory = def.inventory end
    if type(d.unlocked_mats) ~= "table" then d.unlocked_mats = def.unlocked_mats end
    if type(d.owned_wheels) ~= "table" then d.owned_wheels = def.owned_wheels end
    if type(d.settings) ~= "table" then d.settings = def.settings end
    if type(d.trophies) ~= "table" then d.trophies = {} end
    -- Saved blocks on cells that became part of the (extended) core chassis go back to inventory
    for k, mat_id in pairs(d.blueprint) do
        if presets.CORE_MAP[k] or not blocks_db.get(mat_id) then
            d.blueprint[k] = nil
            if blocks_db.get(mat_id) then d.inventory[mat_id] = (d.inventory[mat_id] or 0) + 1 end
        end
    end
    return d
end

function M.load()
    local path = sys.get_save_file(SAVE_APP, SAVE_FILE)
    local loaded = sys.load(path)
    data = sanitize(loaded)
    return data
end

function M.save()
    if not data then return end
    local path = sys.get_save_file(SAVE_APP, SAVE_FILE)
    sys.save(path, data)
    platform.save_cloud(SAVE_FILE, data)
end

function M.sync_cloud(on_updated)
    platform.load_cloud(SAVE_FILE, function(cloud)
        if type(cloud) == "table" and (cloud.race_count or 0) > (data.race_count or 0) then
            data = sanitize(cloud)
            local path = sys.get_save_file(SAVE_APP, SAVE_FILE)
            sys.save(path, data)
            if on_updated then on_updated() end
        end
    end)
end

function M.get()
    if not data then M.load() end
    return data
end

function M.add_coins(n)
    local d = M.get()
    d.coins = math.max(0, d.coins + math.floor(n))
    M.save()
end

function M.add_block(mat_id, amount)
    local d = M.get()
    if not blocks_db.get(mat_id) then return end
    d.unlocked_mats[mat_id] = true
    d.inventory[mat_id] = (d.inventory[mat_id] or 0) + (amount or 1)
end

-- Progression milestones matching GDD §9 (15-min session pace)
function M.unlock_race_milestones(race_num)
    local d = M.get()
    if race_num >= 1 and not d.unlocked_mats.slime then
        d.unlocked_mats.slime = true
        d.inventory.slime = (d.inventory.slime or 0) + 6
    end
    if race_num >= 2 and not d.unlocked_mats.tnt then
        d.unlocked_mats.tnt = true
        d.inventory.tnt = (d.inventory.tnt or 0) + 4
    end
    if race_num >= 4 and not d.unlocked_mats.ice then
        d.unlocked_mats.ice = true
        d.inventory.ice = (d.inventory.ice or 0) + 6
    end
    if race_num >= 5 and not d.unlocked_mats.redstone then
        d.unlocked_mats.redstone = true
        d.inventory.redstone = (d.inventory.redstone or 0) + 4
    end
end

-- First Boss Duel win: Obsidian Ram blueprint + enough obsidian to build it. Returns true once.
function M.grant_boss_trophy()
    local d = M.get()
    if d.trophies.obsidian_ram then return false end
    d.trophies.obsidian_ram = true
    d.unlocked_mats.obsidian = true
    d.inventory.obsidian = (d.inventory.obsidian or 0) + 8
    return true
end

function M.grant_rare_chest()
    local d = M.get()
    d.unlocked_mats.obsidian = true
    d.unlocked_mats.tnt = true
    d.unlocked_mats.redstone = true
    d.inventory.obsidian = (d.inventory.obsidian or 0) + 2
    d.inventory.tnt = (d.inventory.tnt or 0) + 2
    d.inventory.redstone = (d.inventory.redstone or 0) + 2
    M.save()
end

return M
