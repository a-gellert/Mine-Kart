-- Park-Miller: the same numbers in LuaJIT and in the browser, unlike math.random.
local R = {}
R.__index = R

function R.new(seed)
	local s = math.floor(tonumber(seed) or 1) % 2147483647
	return setmetatable({ s = s > 0 and s or 1 }, R)
end

function R:next()
	self.s = (self.s * 16807) % 2147483647
	return (self.s - 1) / 2147483646
end

function R:range(a, b) return a + (b - a) * self:next() end
function R:int(a, b) return a + math.floor(self:next() * (b - a + 1) * 0.9999999) end
function R:pick(t) return t[self:int(1, #t)] end
function R:chance(p) return self:next() < p end

function R:shuffle(t)
	for i = #t, 2, -1 do
		local j = self:int(1, i)
		t[i], t[j] = t[j], t[i]
	end
	return t
end

return R
