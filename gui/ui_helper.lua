local audio = require("modules.audio")
local web_overlay = require("modules.web_overlay")

local M = {}

-- ---------------------------------------------------------------------------------------------
-- Adaptive layout (T4.3). The 1920x1080 virtual canvas is scaled to FIT and centred, so on wider
-- (21:9, phones in landscape) or taller (4:3) screens there are extra virtual units on the sides /
-- top & bottom. Edge-pinned nodes move into that space, minus the device safe-area insets.
-- ---------------------------------------------------------------------------------------------
M.VW, M.VH = 1920, 1080

function M.compute_layout()
    if M.disabled then return { ex = 0, ey = 0, l = 0, r = 0, t = 0, b = 0 } end
    local w, h = window.get_size()
    local cw, ch = math.max(1, w or M.VW), math.max(1, h or M.VH)
    local l, r, t, b = 0, 0, 0, 0
    local ins = web_overlay.get_safe_insets()
    if ins and ins.w and ins.w > 0 and ins.h > 0 then
        cw, ch = ins.w, ins.h -- CSS pixels, same space as the insets
        l, r, t, b = ins.l or 0, ins.r or 0, ins.t or 0, ins.b or 0
    elseif window.get_safe_area then
        -- Native Android/iOS: keep the edge pads away from notches and gesture areas.
        local ok, area = pcall(window.get_safe_area)
        if ok and area and area.width and area.width > 0 then
            local nl, nr = area.inset_left or 0, area.inset_right or 0
            local nt, nb = area.inset_top or 0, area.inset_bottom or 0
            if nl + nr + nt + nb > 0 then
                l, r, t, b = nl, nr, nt, nb
            end
        end
    end
    local s = math.min(cw / M.VW, ch / M.VH)
    return {
        ex = math.max(0, (cw / s - M.VW) * 0.5), -- extra virtual units left/right
        ey = math.max(0, (ch / s - M.VH) * 0.5), -- extra virtual units top/bottom
        l = l / s, r = r / s, t = t / s, b = b / s,
    }
end

-- Register a node to be pinned: ax -1 left / 1 right / 0 centre, ay 1 top / -1 bottom / 0 centre
function M.pin(list, node, ax, ay)
    list[#list + 1] = { node = node, base = gui.get_position(node), ax = ax, ay = ay }
end

-- Full-screen backdrop that must grow with the extra space
function M.stretch(list, node)
    list[#list + 1] = { node = node, base_size = gui.get_size(node), stretch = true }
end

function M.apply_layout(list, L)
    for i = 1, #list do
        local e = list[i]
        if e.stretch then
            gui.set_size(e.node, vmath.vector3(e.base_size.x + 2 * L.ex, e.base_size.y + 2 * L.ey, 0))
        else
            local x, y = e.base.x, e.base.y
            if e.ax < 0 then x = x - L.ex + L.l elseif e.ax > 0 then x = x + L.ex - L.r end
            if e.ay > 0 then y = y + L.ey - L.t elseif e.ay < 0 then y = y - L.ey + L.b end
            gui.set_position(e.node, vmath.vector3(x, y, e.base.z))
        end
    end
end

M.TEX = "ui"
M.FONT = "main"

M.C_BG      = vmath.vector4(0.05, 0.08, 0.14, 0.88)
M.C_BG2     = vmath.vector4(0.03, 0.05, 0.09, 0.94)
M.C_CARD    = vmath.vector4(0.11, 0.16, 0.24, 0.92)
M.C_ELEV    = vmath.vector4(0.17, 0.24, 0.35, 0.96)
M.C_AQUA    = vmath.vector4(0.15, 0.78, 0.85, 1.0)
M.C_CORAL   = vmath.vector4(0.96, 0.36, 0.48, 1.0)
M.C_AMBER   = vmath.vector4(0.96, 0.65, 0.14, 1.0)
M.C_GREEN   = vmath.vector4(0.28, 0.90, 0.55, 1.0)
M.C_GOLD    = vmath.vector4(0.98, 0.75, 0.20, 1.0)
M.C_WHITE   = vmath.vector4(1.0, 1.0, 1.0, 1.0)
M.C_DIM     = vmath.vector4(0.60, 0.68, 0.80, 1.0)
M.C_DARK    = vmath.vector4(0.30, 0.36, 0.46, 1.0)
M.C_SHIELD  = vmath.vector4(0.45, 0.80, 1.0, 1.0)
M.C_ENERGY  = vmath.vector4(0.98, 0.80, 0.30, 1.0)
M.C_PURPLE  = vmath.vector4(0.72, 0.45, 1.0, 1.0)

M.NAMED = {
    gold = M.C_GOLD, aqua = M.C_AQUA, coral = M.C_CORAL, green = M.C_GREEN,
    amber = M.C_AMBER, white = M.C_WHITE, purple = M.C_PURPLE,
}

function M.box(parent, x, y, w, h, color, sprite)
    local n = gui.new_box_node(vmath.vector3(x, y, 0), vmath.vector3(w, h, 0))
    gui.set_texture(n, M.TEX)
    gui.play_flipbook(n, sprite or "white")
    gui.set_color(n, color or M.C_WHITE)
    if sprite == "panel_rounded" then
        gui.set_slice9(n, vmath.vector4(14, 14, 14, 14))
    end
    if parent then gui.set_parent(n, parent, false) end
    return n
end

function M.text(parent, x, y, str, scale, color, pivot)
    local n = gui.new_text_node(vmath.vector3(x, y, 0), str or "")
    gui.set_font(n, M.FONT)
    gui.set_color(n, color or M.C_WHITE)
    local s = scale or 0.65
    gui.set_scale(n, vmath.vector3(s, s, 1))
    gui.set_pivot(n, pivot or gui.PIVOT_CENTER)
    gui.set_outline(n, vmath.vector4(0.03, 0.05, 0.09, 0.9))
    if parent then gui.set_parent(n, parent, false) end
    return n
end

-- Multi-line text that wraps inside `width` (virtual px at scale 1).
function M.para(parent, x, y, str, scale, color, width, pivot)
    local n = M.text(parent, x, y, str, scale, color, pivot or gui.PIVOT_NW)
    gui.set_line_break(n, true)
    gui.set_size(n, vmath.vector3(width / (scale or 0.65), 400, 0))
    return n
end

function M.button(druid_inst, parent, x, y, w, h, label_str, bg_color, sprite, on_click, text_scale)
    local node = M.box(parent, x, y, w, h, bg_color or M.C_ELEV, sprite or "panel_rounded")
    local lbl = M.text(node, 0, 0, label_str, text_scale or 0.58, M.C_WHITE, gui.PIVOT_CENTER)
    local btn = druid_inst:new_button(node, function()
        audio.play("ui_click", 0.5)
        if on_click then on_click() end
    end)
    return btn, node, lbl
end

-- Horizontal bar: returns holder, fill (fill scales on X from the left edge).
-- Background and fill are siblings under a transparent holder: a fill parented to
-- its background rendered underneath it (dim bars), siblings draw in order.
function M.bar(parent, x, y, w, h, color, bg_color)
    local holder = M.box(parent, x, y, 1, 1, vmath.vector4(0, 0, 0, 0))
    M.box(holder, 0, 0, w, h, bg_color or M.C_CARD)
    local fill = M.box(holder, -w * 0.5, 0, w, h, color or M.C_AQUA)
    gui.set_pivot(fill, gui.PIVOT_W)
    return holder, fill
end

local tmp_scale = vmath.vector3(1, 1, 1)
function M.set_bar(fill, pct)
    tmp_scale.x = math.max(0.001, math.min(1, pct or 0))
    tmp_scale.y = 1
    gui.set_scale(fill, tmp_scale)
end

local tmp_col = vmath.vector4()
function M.set_alpha_color(node, c, a)
    tmp_col.x, tmp_col.y, tmp_col.z, tmp_col.w = c.x, c.y, c.z, a
    gui.set_color(node, tmp_col)
end

-- Stylish portrait-orientation gate. Returns nodes; the owner toggles root.
function M.orientation_overlay(parent)
    local root = M.box(parent, 960, 540, 1920, 1080, vmath.vector4(0.010, 0.018, 0.040, 0.97))
    -- Subtle horizon glow bands so the gate still feels like the game.
    M.box(root, 0, 300, 1200, 3, vmath.vector4(0.15, 0.78, 0.85, 0.35))
    M.box(root, 0, -300, 1200, 3, vmath.vector4(0.15, 0.78, 0.85, 0.22))
    local icon = M.box(root, 0, 115, 150, 150, M.C_AQUA, "icon_rotate")
    local title = M.text(root, 0, -45, "", 0.72, M.C_WHITE)
    local hint = M.text(root, 0, -115, "", 0.40, M.C_DIM)
    gui.set_enabled(root, false)
    return { root = root, icon = icon, title = title, hint = hint }
end

function M.set_orientation_text(o, title, hint)
    gui.set_text(o.title, title or "")
    gui.set_text(o.hint, hint or "")
end

return M
