-- Purchases: catalogue, buying, giving back what was paid for but not received. Things are given and saved first, only then a purchase is used up.
local portal = require("src.platform.portal")
local db = require("src.data.shop_db")
local M = { catalog = {} }
local busy = false

function M.supported() return portal.is("payments", "is_supported") end
function M.busy() return busy end

--- Text of the price from the portal; nil: the thing is not for sale here.
function M.price(id)
	local q = M.catalog[id]
	return q and q.price
end

function M.load(done)
	done = portal.once(done)
	M.catalog = {}
	if not M.supported() then done(false) return end
	local ok = portal.call("payments", "get_catalog", function(_, list)
		for _, q in ipairs(type(list) == "table" and list or {}) do
			local price = type(q.price) == "string" and q.price:find("%d") and q.price or q.priceValue and (tostring(q.priceValue) .. " " .. tostring(q.priceCurrencyCode or "")) or nil
			if q.id and price and db.iap_by[q.id] then M.catalog[q.id] = { price = price } end
		end
		done(true)
	end, function() done(false) end)
	if not ok then done(false) end
end

--- give(product): puts the things into the profile and saves it.
local function deliver(id, give)
	local p = db.iap_by[id]
	local fresh = give(p)
	if not p.once then portal.call("payments", "consume_purchase", id, function() end, function() end) end
	return fresh
end

--- done("ok" | "cancel" | "none")
function M.buy(id, give, done)
	if busy or not M.catalog[id] then done("none") return end
	busy = true
	done = portal.once(done)
	local ended = false
	local ok = portal.call("payments", "purchase", id, {}, function()
		if ended then return end
		ended, busy = true, false
		deliver(id, give)
		done("ok")
	end, function() ended, busy = true, false done("cancel") end)
	if not ok then busy = false done("none") end
end

--- At every start: paid but not received.
function M.restore(give, done)
	done = portal.once(done or function() end)
	if not M.supported() then done({}) return end
	local ok = portal.call("payments", "get_purchases", function(_, list)
		local got = {}
		for _, q in ipairs(type(list) == "table" and list or {}) do
			local id = q.id or q.productID or q.productId
			if id and db.iap_by[id] and deliver(id, give) then got[#got + 1] = id end
		end
		done(got)
	end, function() done({}) end)
	if not ok then done({}) end
end

return M
