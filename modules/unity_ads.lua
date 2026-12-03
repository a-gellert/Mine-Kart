-- Unity Ads adapter for native Android/iOS builds.
-- Uses AGulev/defold-extension-unity-ads (DefVideoAds) 4.21.1.
-- Web builds keep using Poki SDK / Playgama Bridge; this module reports "unavailable" there.
--
-- Configuration lives in game.project under [unityads]:
--   enabled, android_game_id, ios_game_id, interstitial_placement, rewarded_placement,
--   banner_placement, test_mode, request_idfa_on_start, banner_width, banner_height,
--   banner_position, tracking_usage_description.
--
-- When a game id is empty and test_mode is enabled, Unity's public test project ids are used.

local M = {}

local analytics = require("modules.analytics")

local SECTION = "unityads."
local TEST_GAME_IDS = {
    ["Android"] = "1401815",
    ["iPhone OS"] = "1425385",
}

local LOAD_TIMEOUT = 10          -- seconds to wait for a placement load
local BANNER_LOAD_TIMEOUT = 15   -- seconds to wait for a banner load
local SHOW_START_TIMEOUT = 12    -- seconds to wait for EVENT_START after show()
local SHOW_TIMEOUT = 180         -- hard stop if a started ad never reports completion
local RELOAD_DELAY = 1           -- re-fill a placement after an ad closes
local RETRY_DELAY = 60           -- retry a failed preload

local availability = nil
local init_started = false
local init_finished = false
local init_result = false
local init_waiters = {}
local sdk_ready = false
local callback_set = false
local game_id = nil
local test_mode = false

local placements = {}
local ready = {}
local loading = {}
local retry_timers = {}

local active = nil
local active_stage = nil
local active_timer = nil

local idfa_callback = nil

local banner = {
    placement = nil,
    width = 320,
    height = 50,
    loaded = false,
    loading = false,
    visible = false,
    wanted = false,
    position = "top_center",
    timer = nil,
}

local VALID_BANNER_POSITIONS = {
    top_left = true,
    top_center = true,
    top_right = true,
    bottom_left = true,
    bottom_center = true,
    bottom_right = true,
    center = true,
}

local function api()
    return rawget(_G, "unityads")
end

local function cfg_string(key, default)
    local value = sys.get_config_string(SECTION .. key, default)
    if value == nil or value == "" then
        return default
    end
    return value
end

local function cfg_int(key, default)
    return sys.get_config_int(SECTION .. key, default)
end

local function log(message)
    print("[unity_ads] " .. tostring(message))
end

local function ad_type_for(kind)
    return kind == "rewarded" and "RewardedVideo" or "Interstitial"
end

local function no_ad_reason(code)
    local u = api()
    if not u then
        return "Unknown"
    end
    if code == u.ERROR_NO_FILL or code == u.ERROR_NOT_READY then
        return "NoFill"
    elseif code == u.ERROR_NO_CONNECTION then
        return "Offline"
    elseif code == u.ERROR_TIMEOUT then
        return "UnableToPrecache"
    elseif code == u.ERROR_INVALID_ARGUMENT then
        return "InvalidRequest"
    elseif code == u.ERROR_INTERNAL then
        return "InternalError"
    end
    return "Unknown"
end

local function cancel_timer(handle)
    if handle then
        timer.cancel(handle)
    end
    return nil
end

local function notify_init(ok)
    init_finished = true
    init_result = ok and true or false

    local waiters = init_waiters
    init_waiters = {}
    for i = 1, #waiters do
        local success, err = pcall(waiters[i], init_result)
        if not success then
            log("init callback error: " .. tostring(err))
        end
    end
end

local function request_load(placement)
    if not placement or placement == "" or not sdk_ready then
        return
    end
    if ready[placement] or loading[placement] then
        return
    end
    local u = api()
    if not u then
        return
    end
    loading[placement] = true
    u.load(placement)
end

local function schedule_retry(placement)
    if not placement or retry_timers[placement] then
        return
    end
    retry_timers[placement] = timer.delay(RETRY_DELAY, false, function()
        retry_timers[placement] = nil
        if sdk_ready and not active then
            request_load(placement)
        end
    end)
end

local function preload()
    request_load(placements.interstitial)
    request_load(placements.rewarded)
end

local function show_banner_visual()
    if banner.loaded and banner.wanted then
        local u = api()
        if u then
            u.show_banner()
            banner.visible = true
        end
    end
end

local function hide_banner_visual()
    if banner.visible then
        local u = api()
        if u then
            u.hide_banner()
        end
        banner.visible = false
    end
end

local function cancel_banner_timer()
    banner.timer = cancel_timer(banner.timer)
end

local function finish_active(ok, reason)
    if not active then
        return
    end

    local ad = active
    active = nil
    active_stage = nil
    active_timer = cancel_timer(active_timer)

    if ad.placement then
        ready[ad.placement] = nil
        loading[ad.placement] = nil
    end

    -- Only report a failed show if the ad never actually started.
    if not ok and not ad.started then
        analytics.ad_event("FailedShow", ad_type_for(ad.kind), ad.placement, reason or "Unknown")
    end

    -- Fullscreen ads hide the banner; restore it when the ad is over.
    if banner.wanted then
        show_banner_visual()
    end

    -- Refill the placement for the next request.
    if sdk_ready and ad.placement then
        timer.delay(RELOAD_DELAY, false, function()
            if sdk_ready and not active then
                request_load(ad.placement)
            end
        end)
    end

    if ad.callback then
        local success, err = pcall(ad.callback, ok == true)
        if not success then
            log("ad callback error: " .. tostring(err))
        end
    end
end

local function start_show()
    if not active then
        return
    end
    local u = api()
    if not u then
        finish_active(false, "Unknown")
        return
    end

    active.waiting_load = false
    active_stage = "show_wait"
    ready[active.placement] = nil
    hide_banner_visual()

    active_timer = cancel_timer(active_timer)
    u.show(active.placement)

    active_timer = timer.delay(SHOW_START_TIMEOUT, false, function()
        if active and active_stage == "show_wait" then
            log("show did not start in time: " .. tostring(active.placement))
            finish_active(false, "UnableToPrecache")
        end
    end)
end

local function begin_show(kind, callback)
    if not M.is_available() or not sdk_ready then
        if callback then callback(false) end
        return false
    end
    if active then
        if callback then callback(false) end
        return false
    end

    local placement = placements[kind]
    if not placement or placement == "" then
        log("placement is not configured for " .. tostring(kind))
        if callback then callback(false) end
        return false
    end

    active = {
        kind = kind,
        placement = placement,
        callback = callback,
        waiting_load = false,
        started = false,
    }

    if ready[placement] then
        start_show()
    else
        active.waiting_load = true
        active_stage = "load"
        request_load(placement)
        active_timer = timer.delay(LOAD_TIMEOUT, false, function()
            if active and active_stage == "load" then
                log("load timed out: " .. tostring(placement))
                finish_active(false, "UnableToPrecache")
            end
        end)
    end

    return true
end

local function set_idfa_status(status)
    local callback = idfa_callback
    idfa_callback = nil
    if callback then
        local success, err = pcall(callback, status)
        if not success then
            log("IDFA callback error: " .. tostring(err))
        end
    end
end

-- The extension invokes callbacks as callback(self, message_id, message).
-- If the callback was registered without a script context, it receives only two arguments.
local function on_event(a, b, c)
    local u = api()
    if not u then
        return
    end

    local message_id, message
    if c ~= nil then
        message_id, message = b, c
    else
        message_id, message = a, b
    end
    if type(message) ~= "table" then
        return
    end

    local event = message.event
    local placement = message.placement_id

    if message_id == u.MSG_INIT then
        if event == u.EVENT_COMPLETED then
            sdk_ready = true
            local ok, version = pcall(u.get_version)
            log("initialized" .. (ok and (" (SDK " .. tostring(version) .. ")") or ""))
            preload()
            notify_init(true)
        elseif event == u.EVENT_SDK_ERROR then
            sdk_ready = false
            log("init failed: code=" .. tostring(message.code) .. " " .. tostring(message.error))
            notify_init(false)
        elseif event == u.EVENT_JSON_ERROR then
            log("init JSON error: " .. tostring(message.error))
            notify_init(false)
        end

    elseif message_id == u.MSG_LOAD then
        if placement then
            loading[placement] = nil
        end

        if event == u.EVENT_LOADED then
            if placement then
                ready[placement] = true
            end
            if active and active.waiting_load and active.placement == placement then
                start_show()
            end
        elseif event == u.EVENT_SDK_ERROR then
            if placement then
                ready[placement] = nil
            end
            log("load failed: placement=" .. tostring(placement) ..
                " code=" .. tostring(message.code) .. " " .. tostring(message.error))
            if active and active.waiting_load and active.placement == placement then
                finish_active(false, no_ad_reason(message.code))
            else
                schedule_retry(placement)
            end
        elseif event == u.EVENT_JSON_ERROR then
            log("load JSON error: " .. tostring(message.error))
            if active and active.waiting_load and active.placement == placement then
                finish_active(false, "Unknown")
            end
        end

    elseif message_id == u.MSG_SHOW then
        if not active or active.placement ~= placement then
            return
        end

        if event == u.EVENT_START then
            active.started = true
            active_stage = "showing"
            analytics.ad_event("Show", ad_type_for(active.kind), active.placement)
            active_timer = cancel_timer(active_timer)
            active_timer = timer.delay(SHOW_TIMEOUT, false, function()
                if active then
                    log("ad did not report completion: " .. tostring(active.placement))
                    finish_active(false, "InternalError")
                end
            end)
        elseif event == u.EVENT_COMPLETED then
            if active.kind == "rewarded" then
                analytics.ad_event("RewardReceived", "RewardedVideo", active.placement)
            end
            finish_active(true)
        elseif event == u.EVENT_SKIPPED then
            -- A skipped rewarded ad grants nothing; a skipped interstitial is still "over".
            finish_active(active.kind ~= "rewarded")
        elseif event == u.EVENT_CLICKED then
            log("ad clicked: " .. tostring(placement))
            analytics.ad_event("Clicked", ad_type_for(active.kind), placement)
        elseif event == u.EVENT_SDK_ERROR then
            log("show failed: placement=" .. tostring(placement) ..
                " code=" .. tostring(message.code) .. " " .. tostring(message.error))
            finish_active(false, no_ad_reason(message.code))
        elseif event == u.EVENT_JSON_ERROR then
            log("show JSON error: " .. tostring(message.error))
            finish_active(false, "Unknown")
        end

    elseif message_id == u.MSG_BANNER then
        if event == u.EVENT_LOADED then
            cancel_banner_timer()
            banner.loading = false
            banner.loaded = true
            log("banner loaded: " .. tostring(placement))
            if banner.wanted then
                show_banner_visual()
            end
        elseif event == u.EVENT_DID_SHOW then
            banner.loaded = true
            banner.visible = true
        elseif event == u.EVENT_CLICKED then
            log("banner clicked: " .. tostring(placement))
        elseif event == u.EVENT_LEFT_APPLICATION then
            log("banner opened an external application")
        elseif event == u.EVENT_SDK_ERROR then
            cancel_banner_timer()
            banner.loading = false
            banner.loaded = false
            banner.visible = false
            banner.wanted = false
            log("banner failed: code=" .. tostring(message.code) .. " " .. tostring(message.error))
        elseif event == u.EVENT_JSON_ERROR then
            cancel_banner_timer()
            banner.loading = false
            log("banner JSON error: " .. tostring(message.error))
        end

    elseif message_id == u.MSG_IDFA then
        if event == u.EVENT_STATUS_AUTORIZED then
            set_idfa_status("authorized")
        elseif event == u.EVENT_STATUS_DENIED then
            set_idfa_status("denied")
        elseif event == u.EVENT_STATUS_NOT_DETERMINED then
            set_idfa_status("not_determined")
        elseif event == u.EVENT_STATUS_RESTRICTED then
            set_idfa_status("restricted")
        elseif event == u.EVENT_NOT_SUPPORTED then
            set_idfa_status("not_supported")
        elseif event == u.EVENT_JSON_ERROR then
            log("IDFA JSON error: " .. tostring(message.error))
            set_idfa_status("error")
        end
    end
end

function M.is_available()
    if availability ~= nil then
        return availability
    end
    availability = false

    local u = api()
    if not u or cfg_int("enabled", 1) == 0 then
        return false
    end

    local ok, supported = pcall(u.is_supported)
    availability = ok and supported == true
    return availability
end

function M.is_initialized()
    if sdk_ready then
        return true
    end
    local u = api()
    if not u then
        return false
    end
    local ok, value = pcall(u.is_initialized)
    return ok and value == true
end

function M.get_version()
    local u = api()
    if not u then
        return nil
    end
    local ok, version = pcall(u.get_version)
    if ok then
        return version
    end
    return nil
end

function M.init(on_ready)
    if on_ready then
        if init_finished then
            local success, err = pcall(on_ready, init_result)
            if not success then
                log("init callback error: " .. tostring(err))
            end
            return
        end
        init_waiters[#init_waiters + 1] = on_ready
    end

    if init_started then
        return
    end
    init_started = true

    if not M.is_available() then
        notify_init(false)
        return
    end

    local u = api()
    local sys_name = sys.get_sys_info().system_name or ""
    test_mode = cfg_int("test_mode", 1) ~= 0

    local id_key = (sys_name == "Android") and "android_game_id" or "ios_game_id"
    game_id = cfg_string(id_key, "")
    if game_id == "" and test_mode then
        game_id = TEST_GAME_IDS[sys_name]
        if game_id then
            log("no game id configured, using Unity test project " .. game_id)
        end
    end
    if not game_id or game_id == "" then
        log("not initialized: set [unityads] " .. id_key .. " in game.project")
        notify_init(false)
        return
    end

    placements.interstitial = cfg_string("interstitial_placement", "video")
    placements.rewarded = cfg_string("rewarded_placement", "rewardedVideo")
    placements.banner = cfg_string("banner_placement", "")
    banner.placement = placements.banner
    banner.width = cfg_int("banner_width", 320)
    banner.height = cfg_int("banner_height", 50)
    banner.position = cfg_string("banner_position", "top_center")
    M.set_banner_position(banner.position)

    if not callback_set then
        u.set_callback(on_event)
        callback_set = true
    end
    pcall(u.set_debug_mode, test_mode)

    local already = false
    local ok, value = pcall(u.is_initialized)
    if ok and value then
        already = true
    end

    if already then
        sdk_ready = true
        log("already initialized (SDK " .. tostring(M.get_version()) .. ")")
        preload()
        notify_init(true)
        return
    end

    if sys_name ~= "Android" and cfg_int("request_idfa_on_start", 0) ~= 0 then
        pcall(u.request_idfa)
    end

    log("initializing Unity Ads " .. game_id .. (test_mode and " (test mode)" or ""))
    u.initialize(game_id, nil, test_mode)
end

function M.preload()
    preload()
end

function M.load_interstitial()
    request_load(placements.interstitial)
end

function M.load_rewarded()
    request_load(placements.rewarded)
end

function M.is_ready(kind)
    local placement = placements[kind]
    return placement ~= nil and placement ~= "" and ready[placement] == true
end

function M.show_interstitial(callback)
    return begin_show("interstitial", callback)
end

function M.show_rewarded(callback)
    return begin_show("rewarded", callback)
end

function M.is_banner_available()
    return banner.placement ~= nil and banner.placement ~= ""
end

function M.load_banner()
    if not M.is_available() or not sdk_ready or not M.is_banner_available() then
        return false
    end
    if banner.loaded then
        return true
    end
    if banner.loading then
        return false
    end

    local u = api()
    if not u then
        return false
    end

    banner.loading = true
    u.load_banner(banner.placement, banner.width, banner.height)
    cancel_banner_timer()
    banner.timer = timer.delay(BANNER_LOAD_TIMEOUT, false, function()
        banner.timer = nil
        if banner.loading then
            banner.loading = false
            log("banner load timed out: " .. tostring(banner.placement))
        end
    end)
    return true
end

function M.show_banner()
    if not M.is_banner_available() then
        return false
    end

    banner.wanted = true
    if banner.loaded then
        show_banner_visual()
        return true
    end
    return M.load_banner()
end

function M.hide_banner()
    banner.wanted = false
    hide_banner_visual()
    return true
end

function M.unload_banner()
    cancel_banner_timer()
    banner.wanted = false
    banner.loading = false
    banner.loaded = false
    banner.visible = false

    local u = api()
    if u then
        pcall(u.unload_banner)
    end
    return true
end

function M.set_banner_position(position)
    local name = string.lower(tostring(position or "top_center"))
    if not VALID_BANNER_POSITIONS[name] then
        log("unknown banner position: " .. tostring(position))
        return false
    end

    local u = api()
    local value = u and u["BANNER_POSITION_" .. string.upper(name)]
    if not value then
        return false
    end

    banner.position = name
    pcall(u.set_banner_position, value)
    return true
end

function M.request_idfa(callback)
    local u = api()
    if not u or not M.is_available() then
        if callback then callback("not_supported") end
        return false
    end

    idfa_callback = callback
    u.request_idfa()
    return true
end

function M.is_banner_loaded()
    return banner.loaded
end

function M.is_banner_visible()
    return banner.visible
end

function M.get_placement(kind)
    return placements[kind]
end

return M
