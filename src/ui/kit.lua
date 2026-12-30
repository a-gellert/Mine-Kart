-- Parts of the interface: everything is built by code in the units of src/ui/view.lua (the screen is 1080 high).
-- A group is a layer (race, menu, window). Pictures first, texts over them: fewer switches of textures.
local V = require("src.ui.view")
local SL = require("src.ui.slices")
local bridge = require("src.platform.test_bridge")

local M = { groups = {}, order = {} }
local FONT = 48
local ICONS = { i_ = "icons", d_ = "icons", k_ = "icons", b_ = "icons" }
local function hex(s, a) return vmath.vector4(tonumber(s:sub(1, 2), 16) / 255, tonumber(s:sub(3, 4), 16) / 255, tonumber(s:sub(5, 6), 16) / 255, a or 1) end
M.hex = hex
M.C = {
	text = hex("ffffff"), dim = hex("b8d4ff"), gold = hex("ffd93a"), red = hex("ff5a6a"), green = hex("9cf04a"), blue = hex("7fd8ff"), pink = hex("ff8fd0"), orange = hex("ffa03a"),
	navy = hex("10265c"), dark = hex("0a1a44"), white = hex("ffffff"), black = hex("000000"), shade = hex("081438", 0.66),
}
local C = M.C
local PIV = { c = gui.PIVOT_CENTER, w = gui.PIVOT_W, e = gui.PIVOT_E, n = gui.PIVOT_N, s = gui.PIVOT_S, nw = gui.PIVOT_NW, ne = gui.PIVOT_NE, sw = gui.PIVOT_SW, se = gui.PIVOT_SE }
local v3 = vmath.vector3

function M.init()
	M.root = gui.new_box_node(v3(), v3())
	gui.set_pivot(M.root, gui.PIVOT_SW)
	gui.set_visible(M.root, false)
	M.layout()
end
function M.layout() gui.set_scale(M.root, v3(V.s, V.s, 1)) end

local function holder(parent, x, y)
	local n = gui.new_box_node(v3(x or 0, y or 0, 0), v3())
	gui.set_visible(n, false)
	gui.set_parent(n, parent, false)
	return n
end

--- Opens a group anew, the parts go into it from now on.
function M.open(name)
	M.close(name)
	local node = holder(M.root)
	local g = { name = name, node = node, b = holder(node), t = holder(node), buttons = {}, scrolls = {}, x = 0, y = 0 }
	M.groups[name] = g
	M.order[#M.order + 1] = g
	M.cur = g
	return g
end

function M.close(name)
	local g = M.groups[name]
	if not g then return end
	gui.delete_node(g.node)
	M.groups[name] = nil
	for i, o in ipairs(M.order) do if o == g then table.remove(M.order, i) break end end
	if M.hot and M.hot.group == g then M.hot = nil end
	if M.drag and M.drag.group == g then M.drag = nil end
	if M.cur == g then M.cur = nil end
end

function M.use(name) M.cur = M.groups[name] return M.cur end

-- ================================================================ PICTURES
-- Views of the tracks are JPEG in custom resources: a texture of the archive would be ten times heavier.
local photos = {}
local function photo(id)
	if photos[id] == nil then
		local data = sys.load_resource("/art/thumbs/" .. id:sub(3) .. ".jpg")
		local img = data and image.load(data)
		photos[id] = img and gui.new_texture(id, img.width, img.height, img.type, img.buffer) and true or false
	end
	return photos[id]
end

--- A picture: x, y is the pivot, the middle by default.
function M.box(x, y, w, h, img, color, o)
	o = o or {}
	local g = M.cur
	local n = gui.new_box_node(v3(x, y, 0), v3(w, h, 0))
	gui.set_size_mode(n, gui.SIZE_MODE_MANUAL)
	if img and img:sub(1, 2) == "t_" and photo(img) then gui.set_texture(n, img)
	else
		gui.set_texture(n, o.tex or img and ICONS[img:sub(1, 2)] or "ui")
		pcall(gui.play_flipbook, n, img or "white")
	end
	gui.set_size(n, v3(w, h, 0))
	local s = o.slice or SL[img]
	if s then
		s = math.min(s, w * 0.5, h * 0.5)
		gui.set_slice9(n, vmath.vector4(s, s, s, s))
	end
	if color then gui.set_color(n, color) end
	if o.pivot then gui.set_pivot(n, PIV[o.pivot]) end
	if o.a then gui.set_alpha(n, o.a) end
	if o.rot then gui.set_euler(n, v3(0, 0, o.rot)) end
	if o.scale then gui.set_scale(n, v3(o.scale, o.scale, 1)) end
	if o.add then gui.set_blend_mode(n, gui.BLEND_ADD) end
	gui.set_parent(n, o.top and g.t or g.b, false)
	return n
end

function M.icon(x, y, size, name, color, o) return M.box(x, y, name:sub(1, 2) == "k_" and size * 1.385 or size, size, name, color or C.text, o) end

-- ================================================================== TEXT
local function width(font, s, wrap)
	local r = gui.get_font_resource(font)
	local m = resource.get_text_metrics(r, s, wrap and { width = wrap, line_break = true } or {})
	return m.width, m.height
end
M.font = "main"
M.min_text = 0 -- nothing smaller on a phone: set by app/ui.gui_script

--- size: height of the letters; w: not wider than this (gets smaller, with wrap: goes to the next line).
function M.text(x, y, s, size, color, o)
	o = o or {}
	local g = M.cur
	s = tostring(s)
	size = math.max(size, M.min_text)
	local k = size / FONT
	local n = gui.new_text_node(v3(x, y, 0), s)
	gui.set_font(n, M.font)
	gui.set_pivot(n, PIV[o.pivot or "c"])
	gui.set_color(n, color or C.text)
	gui.set_outline(n, o.outline or vmath.vector4(0.063, 0.149, 0.361, o.flat and 0 or 1))
	if o.wrap then
		gui.set_line_break(n, true)
		gui.set_leading(n, o.lead or 1.0)
		local h = o.h
		for _ = 1, 7 do
			local _, th = width(M.font, s, o.w / k)
			if not h or th * k <= h then break end
			k = k * 0.92
		end
		gui.set_size(n, v3(o.w / k, 0, 0))
	elseif o.w then
		local tw = width(M.font, s)
		if tw * k > o.w then k = o.w / tw end
	end
	gui.set_scale(n, v3(k, k, 1))
	if o.a then gui.set_alpha(n, o.a) end
	gui.set_parent(n, o.under and g.b or g.t, false)
	return n, k
end

--- The text has changed: smaller when it does not fit.
function M.retext(n, s, size, w)
	size = math.max(size, M.min_text)
	gui.set_text(n, s)
	local k = size / FONT
	if w then
		local tw = width(M.font, s)
		if tw * k > w then k = w / tw end
	end
	gui.set_scale(n, v3(k, k, 1))
end
function M.text_w(s, size) return (width(M.font, tostring(s))) * size / FONT end
function M.text_h(s, size, w) local k = size / FONT local _, h = width(M.font, tostring(s), w / k) return h * k end

-- ================================================================= BUTTONS
--- o: { id, x, y, w, h, kind, text, sub, icon, size, on = function, off = grey, badge }
function M.button(o)
	local g = M.cur
	local img = "btn_" .. (o.off and "off" or o.kind or "blue")
	if o.kind == "none" then img = nil end
	local b = { group = g, id = o.id, x = o.x, y = o.y, w = o.w, h = o.h, fn = o.on, off = o.off, scroll = g.scroll, nodes = {}, quiet = o.quiet, hold = o.hold }
	if o.img then img = o.img end
	if img then b.bg = M.box(o.x, o.y, o.w, o.h, img, o.color) b.nodes[1] = b.bg end
	local dy = (o.img or not img) and 0 or math.min(8, o.h * 0.065)
	local size = o.size or math.min(46, o.h * 0.42)
	local col = o.tcolor or (o.off and hex("e4ebf8")) or C.text
	local iw = o.icon and (o.isize or o.h * 0.56) or 0
	if o.text and o.stack then -- the picture above the word
		b.nodes[#b.nodes + 1] = M.icon(o.x, o.y + dy + o.h * 0.17, iw, o.icon, o.icolor or col)
		b.nodes[#b.nodes + 1] = M.text(o.x, o.y + dy - o.h * 0.25, o.text, size, col, { w = o.w - 26 })
	elseif o.text then
		local tw = math.min(M.text_w(o.text, size), o.w - 36 - (iw > 0 and iw + 10 or 0))
		local full = tw + (iw > 0 and iw + 12 or 0)
		local x0 = o.x - full / 2
		if o.left then x0 = o.x - o.w / 2 + 26 end
		if iw > 0 then b.nodes[#b.nodes + 1] = M.icon(x0 + iw / 2, o.y + dy, iw, o.icon, o.icolor or col) x0 = x0 + iw + 12 end
		b.nodes[#b.nodes + 1] = M.text(x0, o.y + dy + (o.sub and size * 0.34 or 0) + 1, o.text, size, col, { pivot = "w", w = o.w - 30 - (iw > 0 and iw + 12 or 0) })
		if o.sub then b.nodes[#b.nodes + 1] = M.text(x0, o.y + dy - size * 0.56, o.sub, size * 0.64, o.subcolor or hex("fff6c8"), { pivot = "w", w = o.w - 30 - (iw > 0 and iw + 12 or 0) }) end
	elseif iw > 0 then b.nodes[#b.nodes + 1] = M.icon(o.x, o.y + dy, iw, o.icon, o.icolor or col) end
	if o.badge then M.badge(o.x + o.w / 2 - 8, o.y + o.h / 2 - 8, o.badge) end
	g.buttons[#g.buttons + 1] = b
	if o.id then
		b.name = o.id
	end
	return b
end

function M.badge(x, y, s)
	M.box(x, y, 50, 50, "round", C.navy, { top = true })
	M.box(x, y, 42, 42, "round", hex("ff3a52"), { top = true })
	if s ~= true then M.text(x, y + 1, s, 28, C.white, { flat = true }) else M.text(x - 1, y + 1, "!", 32, C.white, { flat = true }) end
end

--- Scrolling: build(group) draws the content, y goes down from zero (negative).
function M.scroll(id, x, y, w, h, content_h, build)
	local g = M.cur
	local clip = gui.new_box_node(v3(x, y, 0), v3(w, h, 0))
	gui.set_pivot(clip, gui.PIVOT_NW)
	gui.set_clipping_mode(clip, gui.CLIPPING_MODE_STENCIL)
	gui.set_clipping_visible(clip, false)
	gui.set_parent(clip, g.b, false)
	M.keep = M.keep or {}
	local s = { id = id, x = x, y = y, w = w, h = h, max = math.max(0, content_h - h), group = g, node = holder(clip) }
	s.pos = math.max(0, math.min(s.max, M.keep[id] or 0))
	gui.set_position(s.node, v3(0, s.pos, 0))
	local b, t = g.b, g.t
	g.b, g.t, g.scroll = holder(s.node), holder(s.node), s
	build(s)
	g.b, g.t, g.scroll = b, t, nil
	g.scrolls[#g.scrolls + 1] = s
	if s.max > 0 then
		s.bar_h = math.max(60, h * h / content_h)
		M.box(x + w + 10, y - h / 2, 8, h, "white", hex("000000", 0.35))
		s.bar = M.box(x + w + 10, y - s.bar_h / 2, 8, s.bar_h, "white", hex("ffffff", 0.75))
		s.place = function() gui.set_position(s.bar, v3(x + w + 10, y - s.bar_h / 2 - (h - s.bar_h) * s.pos / s.max, 0)) end
		s.place()
	end
	return s
end

--- Sideways: the same, but x of the content grows to the right.
function M.hscroll(id, x, y, w, h, content_w, build)
	local g = M.cur
	local clip = gui.new_box_node(v3(x, y, 0), v3(w, h, 0))
	gui.set_pivot(clip, gui.PIVOT_NW)
	gui.set_clipping_mode(clip, gui.CLIPPING_MODE_STENCIL)
	gui.set_clipping_visible(clip, false)
	gui.set_parent(clip, g.b, false)
	M.keep = M.keep or {}
	local s = { id = id, x = x, y = y, w = w, h = h, max = math.max(0, content_w - w), group = g, node = holder(clip), side = true }
	s.pos = math.max(0, math.min(s.max, M.keep[id] or 0))
	gui.set_position(s.node, v3(-s.pos, 0, 0))
	local b, t = g.b, g.t
	g.b, g.t, g.scroll = holder(s.node), holder(s.node), s
	build(s)
	g.b, g.t, g.scroll = b, t, nil
	g.scrolls[#g.scrolls + 1] = s
	return s
end

local function set_scroll(s, p)
	s.pos = math.max(0, math.min(s.max, p))
	M.keep[s.id] = s.pos
	gui.set_position(s.node, s.side and v3(-s.pos, 0, 0) or v3(0, s.pos, 0))
	if s.place then s.place() end
end

-- =================================================================== INPUT
local function hit(b, x, y)
	if b.scroll then
		local s = b.scroll
		if x < s.x or x > s.x + s.w or y > s.y or y < s.y - s.h then return false end
		if s.side then x, y = x - s.x + s.pos, y - s.y else x, y = x - s.x, y - s.y - s.pos end
	end
	local pad = b.scroll and 0 or 8
	return math.abs(x - b.x) <= b.w / 2 + pad and math.abs(y - b.y) <= b.h / 2 + pad
end

local function find(x, y)
	for i = #M.order, 1, -1 do
		local g = M.order[i]
		if not g.passive then
			for j = #g.buttons, 1, -1 do if hit(g.buttons[j], x, y) then return g.buttons[j] end end
			if g.modal then return nil, g end
		end
	end
end

--- Is there something of the interface under the mouse.
function M.over(x, y)
	if find(x, y) then return true end
	for _, g in ipairs(M.order) do
		if g.modal and not g.passive then return true end
		for _, s in ipairs(g.scrolls) do if x >= s.x and x <= s.x + s.w and y <= s.y and y >= s.y - s.h then return true end end
		for _, a in ipairs(g.walls or {}) do if math.abs(x - a[1]) < a[3] / 2 and math.abs(y - a[2]) < a[4] / 2 then return true end end
	end
	return false
end

local function look(b, down)
	local k = down and 0.955 or 1
	for i, n in ipairs(b.nodes) do
		gui.cancel_animations(n, "scale")
		b.base = b.base or {}
		b.base[i] = b.base[i] or gui.get_scale(n)
		gui.animate(n, "scale", b.base[i] * k, gui.EASING_OUTQUAD, down and 0.05 or 0.12)
	end
end

local function scroll_at(x, y)
	for i = #M.order, 1, -1 do
		local g = M.order[i]
		for _, s in ipairs(g.scrolls) do if s.max > 0 and x >= s.x and x <= s.x + s.w and y <= s.y and y >= s.y - s.h then return s end end
		if g.modal then return nil end
	end
end

--- true when the interface took the press. phase: down, move, up.
function M.pointer(phase, x, y)
	if phase == "down" then
		local b, blocked = find(x, y)
		M.start = { x = x, y = y, moved = false }
		M.hot = b
		M.drag = scroll_at(x, y)
		M.drag_pos = M.drag and M.drag.pos
		if b and not b.off then look(b, true) end
		return b ~= nil or blocked ~= nil or M.drag ~= nil or M.over(x, y)
	elseif phase == "move" then
		if not M.start then return false end
		if math.abs(y - M.start.y) + math.abs(x - M.start.x) > 22 then M.start.moved = true end
		if M.drag then
			if M.start.moved then
				if M.hot and not M.hot.off then look(M.hot, false) end
				M.hot = nil
				set_scroll(M.drag, M.drag_pos + (M.drag.side and M.start.x - x or y - M.start.y))
			end
			return true
		end
		return M.hot ~= nil
	else
		local b = M.hot
		local s = M.start
		M.hot, M.start, M.drag = nil, nil, nil
		if b then
			if not b.off then look(b, false) end
			if hit(b, x, y) or not (s and s.moved) then
				if b.off then if M.deny then M.deny(b) end
				else
					if M.click and not b.quiet then M.click(b) end
					if b.fn then b.fn() end
				end
			end
			return true
		end
		return false
	end
end

function M.wheel(x, y, d)
	local s = scroll_at(x, y)
	if s then set_scroll(s, s.pos + d * 90) return true end
end

--- For the checks: where the buttons are, in pixels of the page.
function M.report()
	if not bridge.enabled() then return end
	bridge.clear_buttons()
	for _, g in ipairs(M.order) do
		if g.modal then bridge.clear_buttons() end
		for _, b in ipairs(g.buttons) do
			if b.name then
				local x, y = b.x, b.y
				local seen = true
				if b.scroll then
					local q = b.scroll
					if q.side then x, y = x + q.x - q.pos, y + q.y seen = x >= q.x and x <= q.x + q.w
					else x, y = x + q.x, y + q.y + q.pos seen = y <= q.y and y >= q.y - q.h end
				end
				if seen then bridge.set_button(b.name, x * V.s, V.win_h - y * V.s) end
			end
		end
	end
end

-- =============================================================== MOTION
function M.pop(n, from, time, delay)
	local s = gui.get_scale(n)
	gui.set_scale(n, s * (from or 0.6))
	gui.animate(n, "scale", s, gui.EASING_OUTBACK, time or 0.28, delay or 0)
end
function M.fade_in(n, time, delay)
	local a = gui.get_alpha(n)
	gui.set_alpha(n, 0)
	gui.animate(n, "color.w", a, gui.EASING_OUTQUAD, time or 0.2, delay or 0)
end
function M.slide(n, dx, dy, time, delay)
	local p = gui.get_position(n)
	gui.set_position(n, p + v3(dx, dy, 0))
	gui.animate(n, "position", p, gui.EASING_OUTCUBIC, time or 0.25, delay or 0)
end

--- A bar: returns { set(share) }.
function M.bar(x, y, w, h, color, o)
	o = o or {}
	local bg = M.box(x, y, w + 8, h + 8, "bar_bg", nil, { pivot = "w", top = o.top })
	local late = o.late and M.box(x + 4, y, w, h, "bar", hex("ffe9b8", 0.85), { pivot = "w", top = o.top })
	local n = M.box(x + 4, y, w, h, "bar", color, { pivot = "w", top = o.top })
	local b = { node = n, bg = bg, late = late, k = 1, lk = 1, w = w, h = h }
	function b.set(k, dt)
		k = math.max(0, math.min(1, k))
		if k ~= b.k then
			b.k = k
			gui.set_size(n, v3(math.max(0.01, w * k), h, 0))
			gui.set_visible(n, k > 0.004)
		end
		if late then
			if b.lk < k then b.lk = k elseif b.lk > k then b.lk = math.max(k, b.lk - (dt or 0.016) * 0.55) end
			if b.lk ~= b.lset then b.lset = b.lk gui.set_size(late, v3(math.max(0.01, w * b.lk), h, 0)) end
		end
	end
	function b.show(on)
		gui.set_enabled(bg, on) gui.set_enabled(n, on)
		if late then gui.set_enabled(late, on) end
	end
	function b.move(px, py)
		gui.set_position(bg, v3(px, py, 0)) gui.set_position(n, v3(px + 4, py, 0))
		if late then gui.set_position(late, v3(px + 4, py, 0)) end
	end
	return b
end

return M
