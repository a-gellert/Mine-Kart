-- Audio mixer & WebAudio unlock helper for Block Kart 3D.
local M = {}

local web = html5 ~= nil
local muted = false
local ad_paused = false
local focus_paused = false
local ambient_wanted = false
local ambient_started = false
local interaction_seen = not web
local last_play_time = {}

local MIX = {
    explosion = 0.85,
    crate_break = 0.80,
    voxel_hit = 0.68,
    boost = 0.72,
    pickup = 0.75,
    coin = 0.70,
    countdown = 0.85,
    go = 0.95,
    lap = 0.90,
    victory = 0.95,
    defeat = 0.85,
    ui_click = 0.55,
}

local COOLDOWNS = {
    voxel_hit = 0.08,
    crate_break = 0.12,
    explosion = 0.12,
    pickup = 0.10,
    coin = 0.06,
    boost = 0.25,
    roulette = 0.07,
    land = 0.15,
    lava = 0.35,
    victory = 0.50,
    defeat = 0.50,
}

local master_gain = 1.0
local target_gain = 1.0

local function desired_gain()
    if muted or ad_paused or focus_paused then return 0.0 end
    return 1.0
end

local function play_ambient()
    if ambient_started or not ambient_wanted or ad_paused or focus_paused then return end
    if not interaction_seen then return end
    ambient_started = true
    sound.play("/audio#ambient", { gain = 0.22 })
end

local function sync_ambient_pause()
    if ambient_started and sound.pause then
        sound.pause("/audio#ambient", ad_paused or focus_paused)
    elseif ambient_wanted and not ad_paused and not focus_paused then
        play_ambient()
    end
end

function M.start_ambient()
    ambient_wanted = true
    play_ambient()
end

function M.on_user_interaction()
    if interaction_seen then return end
    interaction_seen = true
    play_ambient()
end

function M.set_muted(is_muted)
    muted = is_muted and true or false
    target_gain = desired_gain()
end

function M.is_muted()
    return muted
end

function M.set_ad_paused(paused)
    ad_paused = paused and true or false
    target_gain = desired_gain()
    sync_ambient_pause()
end

function M.set_focus_paused(paused)
    focus_paused = paused and true or false
    target_gain = desired_gain()
    sync_ambient_pause()
end

function M.play(name, gain)
    if muted or ad_paused or focus_paused then return end
    if not interaction_seen then M.on_user_interaction() end
    local now = socket.gettime()
    local cd = COOLDOWNS[name]
    if cd then
        local prev = last_play_time[name] or 0
        if (now - prev) < cd then return end
    end
    last_play_time[name] = now
    local trim = MIX[name] or 1.0
    sound.play("/audio#" .. name, { gain = (gain or 0.7) * trim })
end

function M.update(dt)
    if math.abs(master_gain - target_gain) > 0.002 then
        local rate = (target_gain < master_gain) and 12.0 or 5.0
        local t = math.min(1.0, dt * rate)
        master_gain = master_gain + (target_gain - master_gain) * t
        sound.set_group_gain(hash("master"), master_gain)
    elseif master_gain ~= target_gain then
        master_gain = target_gain
        sound.set_group_gain(hash("master"), master_gain)
    end
end

return M
