// Подставная площадка для проверок в браузере (tools/web_smoke.js вставляет файл в страницу).
// Журнал window.__log: всё, что игра сообщила площадке. С ключом --platform=1 ещё и отвечает за неё:
// реклама показывается и закрывается, таблица рекордов принимает результат.
function __spy() {
  var real = window.bridge, log = window.__log, full = window.__fake;
  if (!real) return;
  var bind = function (o, k) { var v = o[k]; return typeof v === 'function' ? v.bind(o) : v; };
  var over = function (o, fake) {
    return new Proxy({}, { get: function (_, k) { return k in fake ? (typeof fake[k] === 'function' && fake[k].get ? fake[k].get() : fake[k]) : bind(o, k); } });
  };
  var wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
  var handlers = {}, emit = function (name, s) { (handlers[name] || []).forEach(function (f) { f(s); }); };
  window.__emit = emit;
  var parts = {
    platform: over(real.platform, {
      sendMessage: function (x) { log.push(x); return Promise.resolve(); },
      on: function (name, f) { (handlers[name] = handlers[name] || []).push(f); }
    })
  };
  if (full) {
    var user = { in: false }, scores = {};
    var show = function (kind, ev, states) {
      log.push('ad:' + kind);
      states.reduce(function (p, s) { return p.then(function () { return wait(s === 'opened' ? 60 : 400); }).then(function () { log.push(kind + ':' + s); emit(ev, s); }); }, Promise.resolve());
    };
    parts.advertisement = over(real.advertisement, {
      isInterstitialSupported: true, isRewardedSupported: true,
      on: function (name, f) { (handlers[name] = handlers[name] || []).push(f); },
      showInterstitial: function () { show('interstitial', 'interstitial_state_changed', ['opened', 'closed']); },
      showRewarded: function (p) { log.push('placement:' + p); show('rewarded', 'rewarded_state_changed', window.__adFail ? ['opened', 'closed'] : ['opened', 'rewarded', 'closed']); }
    });
    var owned = window.__owned || [], price = { starter: 149, noads: 99, coins_s: 49, coins_m: 149, coins_l: 349 };
    parts.payments = over(real.payments, {
      isSupported: true,
      getCatalog: function () { return Promise.resolve(Object.keys(price).map(function (id) { return { id: id, price: price[id] + ' YAN', priceValue: price[id], priceCurrencyCode: 'YAN' }; })); },
      purchase: function (id) { log.push('buy:' + id); return wait(200).then(function () { if (window.__payFail) throw new Error('cancel'); owned.push(id); return { id: id }; }); },
      getPurchases: function () { return Promise.resolve(owned.map(function (id) { return { id: id }; })); },
      consumePurchase: function (id) { log.push('consume:' + id); owned = owned.filter(function (x) { return x !== id; }); return Promise.resolve({}); }
    });
    parts.leaderboards = over(real.leaderboards, {
      type: 'in_game',
      setScore: function (id, v) { scores[id] = v; log.push('score:' + id + ':' + v); return Promise.resolve(); },
      getEntries: function (id) {
        if (window.__boardFail) return Promise.reject(new Error('no net'));
        var names = ['Марина К.', 'dragon_77', 'Олег', 'Ayşe', 'João', 'очень-длинное-имя-игрока-2009', 'Света', 'Mr. Pink', '', 'Тимур', 'kot'];
        var rows = names.map(function (n, i) { return { id: 'p' + i, name: n, score: 40 - i * 3, rank: i + 1 }; });
        if (scores[id] && user.in) rows.push({ id: 'me', name: 'Я', score: scores[id], rank: 57 });
        return Promise.resolve(rows);
      }
    });
    parts.player = over(real.player, {
      isAuthorizationSupported: true, id: 'me', authorize: function () { user.in = true; log.push('authorize'); return Promise.resolve(); },
      isAuthorized: Object.assign(function () {}, { get: function () { return user.in; } })
    });
  }
  window.bridge = new Proxy(real, {
    set: function (t, k, v) { t[k] = v; return true; },
    get: function (t, k) { return parts[k] || bind(t, k); }
  });
}
