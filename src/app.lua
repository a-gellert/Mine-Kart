-- What is on the screen now. The interface reads it and asks for things with send(), app/main.script does them.
local M = {
	screen = "boot",  -- boot, menu, race, result, podium
	page = "home",    -- home, cups, quick, garage, shop, tasks
	popup = nil,      -- pause, settings, gift, board, unlock, lang
	busy = false,     -- a place is loading: the curtain is down
	touch = false,
	cmds = {}, feed = {},
	ctls = {},        -- what the players press, ctl is the first of them
	duo = false,      -- two players on one screen: whose key is whose is decided in app/ui.gui_script
}
for n = 1, 2 do M.ctls[n] = { left = false, right = false, axis = 0, gas = false, brake = false, drift = false, item = false, back = false } end
M.ctl = M.ctls[1]
function M.send(name, arg) M.cmds[#M.cmds + 1] = { name, arg } end
function M.take()
	local q = M.cmds
	M.cmds = {}
	return q
end
--- Something for the race screen: { id = ..., ... }; n: for which of two players, nil = for both
function M.tell(id, a, b, n) M.feed[#M.feed + 1] = { id = id, a = a, b = b, n = n } end
function M.note(text, icon) M.toast = { text = text, icon = icon } end
function M.redraw() M.dirty = true end
return M
