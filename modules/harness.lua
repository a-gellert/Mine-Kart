-- QA harness for headless smoke tests.
-- 1) Beacons: machine-readable state transitions, printed as "[BK] {json}" and mirrored into
--    window.__bk (events[], last, seq) so a CDP driver can wait for them (works in release too,
--    where print() is silent).
-- 2) URL flags (?bk_test=1&bk_event=canyon&bk_autopilot=1&bk_speed=6&bk_laps=1) to drive the game
--    without input in automated runs. Flags are inert unless present in the query string.
local M = {}

M.params = {}
M.test = false       -- ?bk_test=1: publish live state snapshot to window.__bk.state
M.autopilot = false  -- ?bk_autopilot=1: AI drives the player kart
M.speed = 1          -- ?bk_speed=N: simulation substeps per frame (1..8)
M.event = nil        -- ?bk_event=atoll|canyon|peaks|caldera|derby|boss: first race override
M.laps = nil         -- ?bk_laps=N: lap count override for test events
M.lane = nil         -- ?bk_lane=X: autopilot lateral offset (3 = shortcut-wall lane)
                     -- ?bk_break=1: pre-break all shortcut walls and bridges (race_manager)
                     -- ?bk_give=<weapon id>: player holds that gadget at GO (race_manager)

local has_js = (html5 ~= nil) and (html5.run ~= nil)
local state_timer = 0

local function js(code)
    if not has_js then return nil end
    local ok, res = pcall(html5.run, code)
    if ok then return res end
    return nil
end

local function encode(tbl)
    if json and json.encode then
        local ok, s = pcall(json.encode, tbl)
        if ok and s then return s end
    end
    -- Minimal fallback: flat table of numbers/strings/booleans
    local parts = {}
    for k, v in pairs(tbl) do
        local vs
        if type(v) == "number" then vs = string.format("%.3f", v)
        elseif type(v) == "boolean" then vs = v and "true" or "false"
        else vs = string.format("%q", tostring(v)) end
        parts[#parts + 1] = string.format("%q:%s", tostring(k), vs)
    end
    return "{" .. table.concat(parts, ",") .. "}"
end

local EVENTS = {
    atoll   = { mode = "cup", track = "atoll", laps = 3 },
    canyon  = { mode = "cup", track = "canyon", laps = 3 },
    peaks   = { mode = "cup", track = "peaks", laps = 3 },
    caldera = { mode = "cup", track = "caldera", laps = 3 },
    derby   = { mode = "derby", track = "derby", laps = 1 },
    boss    = { mode = "boss", track = "canyon", laps = 2, boss_id = "obsidian_bulldozer" },
    intro   = { mode = "cup", track = "atoll", laps = 2, is_intro = true },
}

function M.init()
    local q = js("window.location.search") or ""
    for k, v in string.gmatch(q, "[?&]([%w_]+)=?([^&]*)") do
        M.params[k] = v
    end
    M.test = M.params.bk_test == "1"
    M.autopilot = M.params.bk_autopilot == "1"
    M.speed = math.max(1, math.min(8, math.floor(tonumber(M.params.bk_speed or "1") or 1)))
    M.laps = tonumber(M.params.bk_laps or "")
    M.lane = tonumber(M.params.bk_lane or "") -- autopilot lateral lane offset (m)
    local ev = M.params.bk_event and EVENTS[M.params.bk_event]
    if ev then
        M.event = {}
        for k, v in pairs(ev) do M.event[k] = v end
        if M.laps and M.event.mode ~= "derby" then M.event.laps = M.laps end
    end
    js("window.__bk=window.__bk||{events:[],seq:0,state:null};")
    M.beacon("boot", { test = M.test, autopilot = M.autopilot, speed = M.speed, event = M.params.bk_event or "" })
end

-- Consume the forced event once (first race only); later races follow normal progression.
function M.take_event()
    local ev = M.event
    M.event = nil
    return ev
end

function M.beacon(kind, fields)
    local f = fields or {}
    if f.kind ~= nil then f.sub = f.kind end -- payload "kind" (e.g. prop type) moves to "sub"
    f.kind = kind
    local line = encode(f)
    print("[BK] " .. line)
    js("(function(e){var b=window.__bk;if(!b)return;b.seq++;b.last=e;b.events.push(e);if(b.events.length>400)b.events.shift();})(" .. line .. ")")
end

-- Live snapshot for test drivers (only with ?bk_test=1), throttled to ~5 Hz.
function M.publish_state(dt, snapshot_fn)
    if not M.test then return end
    state_timer = state_timer - dt
    if state_timer > 0 then return end
    state_timer = 0.2
    local snap = snapshot_fn()
    if snap then
        js("window.__bk&&(window.__bk.state=" .. encode(snap) .. ")")
    end
end

return M
