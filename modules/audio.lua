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
    alarm = 0.75,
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

-- ---------------------------------------------------------------------------------------------
-- Continuous engine + drift loops (T2.4). Pitch follows speed (0.75 .. 1.65), gains are smoothed
-- so there is no zipper noise; both loops sit in the master group, so mute / ads / focus loss
-- silence them through the master gain like every other sound.
-- ---------------------------------------------------------------------------------------------
local ENGINE_URL = "/audio#engine_loop"
local DRIFT_URL = "/audio#drift_loop"
local loops_on = false
local loops_paused = false
local eng_pitch, eng_gain, drift_gain = 0.75, 0.0, 0.0
local eng_target_pitch, eng_target_gain, drift_target_gain = 0.75, 0.0, 0.0

function M.engine_start()
    if loops_on then return end
    loops_on = true
    loops_paused = false
    eng_pitch, eng_gain, drift_gain = 0.75, 0.0, 0.0
    go.set(ENGINE_URL, "gain", 0)
    go.set(DRIFT_URL, "gain", 0)
    sound.play(ENGINE_URL)
    sound.play(DRIFT_URL)
end

function M.engine_stop()
    if not loops_on then return end
    loops_on = false
    sound.stop(ENGINE_URL)
    sound.stop(DRIFT_URL)
end

-- Race paused / finished: fade the loops out quickly but keep them alive for a resume
function M.engine_pause(paused)
    loops_paused = paused and true or false
end

-- speed01: |speed| / v_max (can exceed 1 with turbo); drifting: drift loop on
function M.engine_set(speed01, drifting, boosting)
    local s = math.max(0, math.min(1.25, speed01 or 0))
    eng_target_pitch = math.min(1.65, 0.75 + 0.72 * s + (boosting and 0.08 or 0))
    eng_target_gain = 0.20 + 0.22 * math.min(1, s)
    drift_target_gain = drifting and 0.30 or 0.0
end

local function update_loops(dt)
    if not loops_on then return end
    local silent = loops_paused or muted or ad_paused or focus_paused
    local tg = silent and 0 or eng_target_gain
    local td = silent and 0 or drift_target_gain
    eng_pitch = eng_pitch + (eng_target_pitch - eng_pitch) * math.min(1, dt * 6.0)
    eng_gain = eng_gain + (tg - eng_gain) * math.min(1, dt * (tg < eng_gain and 14.0 or 5.0))
    drift_gain = drift_gain + (td - drift_gain) * math.min(1, dt * (td < drift_gain and 16.0 or 9.0))
    go.set(ENGINE_URL, "speed", eng_pitch)
    go.set(ENGINE_URL, "gain", eng_gain)
    go.set(DRIFT_URL, "speed", 0.9 + 0.25 * (eng_pitch - 0.75))
    go.set(DRIFT_URL, "gain", drift_gain)
end

-- QA: current mixer values (published in the harness snapshot)
function M.get_loop_state()
    return loops_on, eng_pitch, eng_gain, drift_gain
end

function M.update(dt)
    update_loops(dt)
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
