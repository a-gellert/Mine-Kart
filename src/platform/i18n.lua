-- Тексты: src/data/lang/<код>.lua. Чего нет в языке — берётся из английского.
local M = { lang = "en" }
M.LANGS = { "ru", "en", "tr", "es", "pt", "de" }
-- Подключать только так: сборщик видит require со строкой, а pcall(require, ...) пропускает.
local packs = {
	ru = require("src.data.lang.ru"), en = require("src.data.lang.en"),
	tr = require("src.data.lang.tr"), es = require("src.data.lang.es"), pt = require("src.data.lang.pt"), de = require("src.data.lang.de"),
}
M.packs = packs

function M.set(code) M.lang = packs[code] and code or "en" end
function M.has(key) return (packs[M.lang][key] or packs.en[key]) ~= nil end

--- t("ключ", 5, "имя") — %s и %d в тексте заменяются по порядку.
function M.t(key, ...)
	local s = packs[M.lang][key] or packs.en[key] or key
	if select("#", ...) > 0 then
		local ok, r = pcall(string.format, s, ...)
		return ok and r or s
	end
	return s
end

--- Число с пробелами между тысячами.
function M.num(n)
	n = math.floor(n + 0.5)
	local s = tostring(math.abs(n))
	s = s:reverse():gsub("(%d%d%d)", "%1 "):reverse():gsub("^ ", "")
	return (n < 0 and "-" or "") .. s
end

--- Русские окончания: 1 бой, 2 боя, 5 боёв. В тексте — "бой|боя|боёв".
function M.plural(key, n)
	local s = M.t(key)
	local forms = {}
	for f in (s .. "|"):gmatch("(.-)|") do forms[#forms + 1] = f end
	if #forms == 1 then return forms[1] end
	if M.lang == "ru" then
		local a, b = n % 10, n % 100
		return (a == 1 and b ~= 11) and forms[1] or (a >= 2 and a <= 4 and (b < 12 or b > 14)) and forms[2] or forms[3] or forms[2]
	end
	return n == 1 and forms[1] or forms[2]
end

return M
