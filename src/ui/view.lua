-- The size of the screen in units of the interface: 1080 high, the width follows (at least 1440).
local M = { w = 1920, h = 1080, s = 1, win_w = 0, win_h = 0, rev = 0 }
M.MIN_W, M.MIN_H = 1440, 1080

function M.fit(win_w, win_h)
	if win_w <= 0 or win_h <= 0 then return 1920, 1080, 1 end
	local s = math.min(win_h / M.MIN_H, win_w / M.MIN_W)
	return win_w / s, win_h / s, s
end

function M.update(win_w, win_h)
	if win_w == M.win_w and win_h == M.win_h then return false end
	M.win_w, M.win_h = win_w, win_h
	M.w, M.h, M.s = M.fit(win_w, win_h)
	M.rev = M.rev + 1
	return true
end

function M.portrait() return M.win_h > M.win_w * 1.05 end

--- Input (the engine stretches it to the size in game.project) -> units.
function M.point(ax, ay) return ax / 1920 * M.w, ay / 1080 * M.h end

return M
