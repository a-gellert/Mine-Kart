-- The languages: same keys, same %d and %s, every key used in the code exists.   luajit tools/kart/check_lang.lua
package.path = "./?.lua;" .. package.path
local ru = dofile("src/data/lang/ru.lua")
local bad = 0
local function err(s) bad = bad + 1 print(s) end
local function marks(s) local t = {} for m in s:gmatch("%%[ds]") do t[#t + 1] = m end return table.concat(t) end
for _, c in ipairs({ "en", "tr", "es", "pt", "de" }) do
	local d = dofile("src/data/lang/" .. c .. ".lua")
	for k, v in pairs(ru) do
		if not d[k] then err(c .. ": no " .. k) elseif marks(v) ~= marks(d[k]) then err(c .. ": marks of " .. k) end
	end
	for k in pairs(d) do if not ru[k] then err(c .. ": extra " .. k) end end
end
local used = {}
for _, f in ipairs({ "app/main.script", "app/ui.gui_script", "src/ui/hud.lua", "src/ui/menus.lua", "src/ui/popups.lua", "src/ui/kit.lua", "src/game/show.lua" }) do
	local s = io.open(f):read("*a")
	for k in s:gmatch('tr%("([%w_]+)"[%),]') do used[k] = f end
	for k in s:gmatch('i18n%.t%("([%w_]+)"[%),]') do used[k] = f end
end
for k, f in pairs(used) do if not ru[k] then err(f .. ": unknown key " .. k) end end
for _, m in ipairs(require("src.data.missions_db").list or {}) do if not ru["q_" .. m.id] then err("mission " .. m.id) end end
-- every letter is in the font: a missing one is drawn as "~"
local font = io.open("art/fonts/main.font"):read("*a"):match('characters: "(.-[^\\])"\n'):gsub("\\(%d%d%d)", function(q) return string.char(tonumber(q, 8)) end)
local has = {}
for q in font:gmatch("[%z\1-\127\194-\244][\128-\191]*") do has[q] = true end
for _, c in ipairs({ "ru", "en", "tr", "es", "pt", "de" }) do
	for k, v in pairs(dofile("src/data/lang/" .. c .. ".lua")) do
		for q in v:gmatch("[%z\1-\127\194-\244][\128-\191]*") do if not has[q] and q ~= "\n" then err(c .. ": no letter " .. q .. " in the font, " .. k) end end
	end
end
-- every icon named in the code has a picture: without one the whole sheet is drawn
local function pic(k)
	for _, dir in ipairs({ "art/ui/icons/", "art/ui/ui/" }) do local h = io.open(dir .. k .. ".png") if h then h:close() return true end end
end
for _, f in ipairs({ "app/main.script", "app/ui.gui_script", "src/ui/hud.lua", "src/ui/menus.lua", "src/ui/popups.lua", "src/ui/kit.lua", "src/game/show.lua", "src/data/missions_db.lua", "src/data/shop_db.lua", "src/data/blocks_db.lua" }) do
	local h = io.open(f)
	for k in (h and h:read("*a") or ""):gmatch('"([isbdk]_[%w_]*%w)"') do if not pic(k) and not ru[k] then err(f .. ": no picture " .. k) end end
end
local n = 0 for _ in pairs(ru) do n = n + 1 end
print(n .. " keys, " .. bad .. " errors")
os.exit(bad == 0 and 0 or 1)
