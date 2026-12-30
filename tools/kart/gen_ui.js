#!/usr/bin/env node
// Draws the interface: SVG in a headless browser -> art/ui/ui/*.png, ui.atlas, src/ui/slices.lua
//   node tools/kart/gen_ui.js [--only=part_of_name]
// Pictures of items, drivers and karts come from Blender: tools/kart/blender/build_icons.py -> icons.atlas
const fs = require('fs'), path = require('path'), http = require('http'), os = require('os');
const { spawn, spawnSync } = require('child_process');
const ROOT = path.resolve(__dirname, '..', '..');
const ONLY = (process.argv.find(a => a.startsWith('--only=')) || '').slice(7);
const SPRITES = [], SIGNS = [];
const add = (name, w, h, html, slice) => SPRITES.push({ dir: 'ui', name, w, h, html, slice });
const svg = (w, h, body, vb) => `<svg width="${w}" height="${h}" viewBox="${vb || `0 0 ${w} ${h}`}">${body}</svg>`;
const lg = (id, ...st) => `<linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">${st.map(([o, c, a]) => `<stop offset="${o}" stop-color="${c}"${a !== undefined ? ` stop-opacity="${a}"` : ''}/>`).join('')}</linearGradient>`;
// A box with corners like stairs. The steps are the same for every layer, so an edge has one thickness everywhere.
function rr(x, y, w, h, r, attr) {
  const n = r > 15 ? 2 : r > 5 ? 1 : 0, s = Math.min(6, Math.floor(Math.min(w, h) / 5));
  const c = []; // the upper left corner, from the left side to the top
  for (let i = 0; i <= n; i++) { c.push([i * s, (n - i) * s]); if (i < n) c.push([(i + 1) * s, (n - i) * s]); }
  const a = c, b = c.map(([u, v]) => [w - u, v]).reverse(), d = c.map(([u, v]) => [w - u, h - v]), e = c.map(([u, v]) => [u, h - v]).reverse();
  return `<path d="M${[...a, ...b, ...d, ...e].map(([u, v]) => `${x + u} ${y + v}`).join('L')}Z" shape-rendering="crispEdges" ${attr}/>`;
}
// A circle of squares.
function disc(cx, cy, r, attr, q = 6) {
  const n = Math.round(r / q), a = [], b = [];
  for (let i = -n; i < n; i++) {
    const m = Math.min(Math.abs(i), Math.abs(i + 1)) + .5, w = Math.max(1, Math.round(Math.sqrt(Math.max(0, n * n - m * m)))) * q;
    a.push(`${cx + w} ${cy + i * q}`, `${cx + w} ${cy + (i + 1) * q}`); b.unshift(`${cx - w} ${cy + (i + 1) * q}`, `${cx - w} ${cy + i * q}`);
  }
  return `<path fill-rule="evenodd" d="M${[...a, ...b].join('L')}Z" shape-rendering="crispEdges" ${attr}/>`;
}
const mix = (a, b, t) => '#' + [1, 3, 5].map(i => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - t) + parseInt(b.slice(i, i + 2), 16) * t).toString(16).padStart(2, '0')).join('');
// A gradient of flat bands.
const bands = (id, a, b, n = 5) => lg(id, ...Array.from({ length: n }, (_, i) => [[i / n, mix(a, b, i / (n - 1))], [(i + 1) / n, mix(a, b, i / (n - 1))]]).flat());

// ------------------------------------------------------------------ panels: glossy sweets on a navy edge
const NAVY = '#10265c';
function panel(w, h, r, top, bot, rim, edge = NAVY) {
  return svg(w, h, `<defs>${bands('g', top, bot, 6)}</defs>
${rr(0, 0, w, h, r, `fill="${edge}"`)}${rr(4, 4, w - 8, h - 8, r - 4, `fill="${rim}"`)}${rr(9, 9, w - 18, h - 18, r - 9, `fill="url(#g)"`)}${rr(21, 9, w - 42, 5, 0, 'fill="#fff" opacity=".22"')}`);
}
add('panel', 128, 128, panel(128, 128, 34, '#2f7fe6', '#1c4fb8', '#8fdcff'), 44);
add('panel_white', 128, 128, panel(128, 128, 34, '#ffffff', '#dff1ff', '#ffffff', '#1d3f86'), 44);
add('card', 112, 112, svg(112, 112, `<defs>${bands('g', '#1b4aa8', '#12327c')}</defs>${rr(0, 0, 112, 112, 26, `fill="${NAVY}"`)}${rr(3, 3, 106, 106, 24, 'fill="#4c93ea"')}${rr(6, 6, 100, 100, 21, 'fill="url(#g)"')}`), 34);
add('card_on', 112, 112, svg(112, 112, `<defs>${bands('g', '#ff9f2e', '#ee5f1c')}</defs>${rr(0, 0, 112, 112, 26, `fill="${NAVY}"`)}${rr(3, 3, 106, 106, 24, 'fill="#fff3a8"')}${rr(9, 9, 94, 94, 19, 'fill="url(#g)"')}`), 34);
add('plate', 96, 72, svg(96, 72, `${rr(0, 0, 96, 72, 36, 'fill="#0a1a44" opacity=".62"')}${rr(2.5, 2.5, 91, 67, 33.5, 'fill="none" stroke="#fff" stroke-opacity=".34" stroke-width="3"')}`), 35);
const slot = (a, b) => svg(160, 160, `<defs>${bands('g', a, b, 6)}</defs>${disc(80, 80, 78, `fill="${NAVY}"`)}${disc(80, 80, 72, 'fill="#fff"')}${disc(80, 80, 66, 'fill="url(#g)"')}`);
add('slot', 160, 160, slot('#2f78dc', '#14398c'));
add('slot_on', 160, 160, slot('#ffc24a', '#f0561c'));
function button(w, h, r, a, b, side, rim) {
  const d = 13;
  return svg(w, h, `<defs>${bands('g', a, b, 6)}</defs>
${rr(0, 0, w, h, r + 3, `fill="${NAVY}"`)}${rr(4, 6, w - 8, h - 10, r - 1, `fill="${side}"`)}${rr(4, 4, w - 8, h - 8 - d, r - 1, `fill="${rim}"`)}${rr(9, 9, w - 18, h - 18 - d, r - 5, 'fill="url(#g)"')}
${rr(21, 13, w - 42, 6, 0, 'fill="#fff" opacity=".45"')}`);
}
add('btn_main', 136, 120, button(136, 120, 36, '#ffd42e', '#ff8a12', '#b84a08', '#fff0a0'), 50);
add('btn_blue', 136, 120, button(136, 120, 36, '#5cc8ff', '#1f7df0', '#124a9e', '#c8f0ff'), 50);
add('btn_green', 136, 120, button(136, 120, 36, '#a6ee48', '#35b52a', '#1b7020', '#ecffb8'), 50);
add('btn_pink', 136, 120, button(136, 120, 36, '#ff8fc8', '#f0387e', '#981a52', '#ffd6ea'), 50);
add('btn_red', 136, 120, button(136, 120, 36, '#ff7a6a', '#e02c3c', '#8c1424', '#ffd0c8'), 50);
add('btn_violet', 136, 120, button(136, 120, 36, '#c08cff', '#7a3cec', '#451a98', '#ead6ff'), 50);
add('btn_off', 136, 120, button(136, 120, 36, '#a8b4cc', '#7a88a8', '#4a5878', '#d2dbec'), 50);
add('tab', 112, 88, svg(112, 88, `${rr(0, 0, 112, 88, 30, `fill="${NAVY}"`)}${rr(4, 4, 104, 80, 26, 'fill="#2a63c8"')}${rr(4, 4, 104, 38, 26, 'fill="#fff" opacity=".10"')}`), 38);
add('tab_on', 112, 88, svg(112, 88, `<defs>${bands('g', '#fff6b0', '#ffc52e')}</defs>${rr(0, 0, 112, 88, 30, `fill="${NAVY}"`)}${rr(4, 4, 104, 80, 26, 'fill="#fff"')}${rr(8, 8, 96, 72, 22, 'fill="url(#g)"')}`), 38);
// ------------------------------------------------------------------ bars, light, simple shapes (white ones are coloured by the game)
add('bar_bg', 64, 40, svg(64, 40, `${rr(0, 0, 64, 40, 20, `fill="${NAVY}"`)}${rr(4, 4, 56, 32, 16, 'fill="#0b1c4a"')}`), 19);
add('bar', 56, 28, svg(56, 28, `<defs>${lg('g', [0, '#ffffff'], [.5, '#f2f2f2'], [.52, '#d8d8d8'], [1, '#c4c4c4'])}</defs>${rr(0, 0, 56, 28, 14, 'fill="url(#g)"')}`), 13);
add('pip', 48, 40, svg(48, 40, `<path d="M12 2H46L36 38H2Z" fill="#fff"/>`));
add('white', 16, 16, `<div style="width:16px;height:16px;background:#fff"></div>`, 4);
add('round', 64, 64, svg(64, 64, disc(32, 32, 32, 'fill="#fff"', 4)));
add('soft', 96, 96, svg(96, 96, rr(0, 0, 96, 96, 30, 'fill="#fff"')), 32);
add('ring', 160, 160, svg(160, 160, `<mask id="m"><rect width="160" height="160" fill="#fff"/>${disc(80, 80, 60, 'fill="#000"')}</mask><g mask="url(#m)">${disc(80, 80, 78, 'fill="#fff"')}</g>`));
add('glow', 128, 128, `<div style="width:128px;height:128px;background:radial-gradient(circle,rgba(255,255,255,.95),rgba(255,255,255,.35) 35%,rgba(255,255,255,0) 70%)"></div>`);
add('fade_b', 16, 128, `<div style="width:16px;height:128px;background:linear-gradient(0deg,#fff,rgba(255,255,255,0))"></div>`);
add('fade_l', 128, 16, `<div style="width:128px;height:16px;background:linear-gradient(90deg,#fff,rgba(255,255,255,0))"></div>`);
add('rays', 384, 384, svg(384, 384, `<defs><radialGradient id="r" gradientUnits="userSpaceOnUse" cx="192" cy="192" r="192"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs><path fill="url(#r)" d="${Array.from({ length: 12 }, (_, i) => { const a = i * Math.PI / 6, b = a + .26, p = q => `${192 + 192 * Math.cos(q)} ${192 + 192 * Math.sin(q)}`; return `M192 192L${p(a)}L${p(b)}Z`; }).join('')}"/>`));
add('speed', 256, 16, svg(256, 16, `<defs><linearGradient id="g"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".6" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs><path d="M0 8L256 1V15Z" fill="url(#g)"/>`));
add('vign', 256, 144, `<div style="width:256px;height:144px;background:radial-gradient(ellipse at center,rgba(255,255,255,0) 52%,rgba(255,255,255,.95) 100%)"></div>`);
add('ribbon', 320, 96, svg(320, 96, `<defs>${lg('g', [0, '#ff7ab8'], [1, '#e82c74'])}</defs><path d="M4 22H60V92H4L24 57Z" fill="#a01850" stroke="${NAVY}" stroke-width="5" stroke-linejoin="round"/><path d="M316 22H260V92H316L296 57Z" fill="#a01850" stroke="${NAVY}" stroke-width="5" stroke-linejoin="round"/>${rr(34, 3, 252, 76, 16, `fill="url(#g)" stroke="${NAVY}" stroke-width="5"`)}${rr(42, 10, 236, 24, 10, 'fill="#fff" opacity=".28"')}`), 0);
add('check_bg', 128, 64, svg(128, 64, `<defs><pattern id="p" width="32" height="32" patternUnits="userSpaceOnUse"><rect width="32" height="32" fill="#fff"/><rect width="16" height="16" fill="#16204a"/><rect x="16" y="16" width="16" height="16" fill="#16204a"/></pattern></defs><rect width="128" height="64" fill="url(#p)"/>`));
// ------------------------------------------------------------------ touch controls
const pad = (d, a, b, extra) => svg(d, d, `<defs>${bands('g', a, b, 7)}</defs>${disc(d / 2, d / 2, d / 2 - 2, 'fill="#0a1a44" opacity=".55"', 7)}${disc(d / 2, d / 2, d / 2 - 9, 'fill="#fff" opacity=".92"', 7)}${disc(d / 2, d / 2, d / 2 - 16, 'fill="url(#g)" opacity=".95"', 7)}${extra || ''}`);
const arrow = f => `<path transform="translate(${f < 0 ? 0 : 192} 0) scale(${f < 0 ? 1 : -1} 1)" d="M60 96L112 48V74H138V118H112V144Z" fill="#fff" stroke="#123a86" stroke-width="7" stroke-linejoin="round"/>`;
add('pad_left', 192, 192, pad(192, '#56b8ff', '#1c5fd8', arrow(-1)));
add('pad_right', 192, 192, pad(192, '#56b8ff', '#1c5fd8', arrow(1)));
add('pad_drift', 208, 208, pad(208, '#ffb52e', '#f0561c', `<g fill="none" stroke="#fff" stroke-width="15" stroke-linecap="round"><path d="M62 146C62 100 92 74 146 74" stroke="#7a2408" stroke-width="25"/><path d="M96 158C98 128 116 112 146 110" stroke="#7a2408" stroke-width="25"/><path d="M62 146C62 100 92 74 146 74"/><path d="M96 158C98 128 116 112 146 110"/></g><path d="M138 44L172 74L138 106Z" fill="#fff" stroke="#7a2408" stroke-width="6" stroke-linejoin="round"/>`));
add('pad_brake', 136, 136, pad(136, '#ff7a8a', '#d02848', `<path d="M42 58H94M42 80H94" stroke="#fff" stroke-width="13" stroke-linecap="round"/>`));
add('pad_ring', 240, 240, svg(240, 240, `<mask id="m"><rect width="240" height="240" fill="#fff"/>${disc(120, 120, 105, 'fill="#000"', 7)}</mask>${disc(120, 120, 112, 'fill="#0a1a44" opacity=".34"', 7)}<g mask="url(#m)">${disc(120, 120, 112, 'fill="#fff" opacity=".7"', 7)}</g><path d="M26 120L46 102V138ZM214 120L194 102V138Z" fill="#fff" opacity=".8"/>`));
add('pad_cap', 120, 120, pad(120, '#ffffff', '#b8dcff'));
// ------------------------------------------------------------------ simple signs: white with a navy edge
const sign = (name, body) => add('s_' + name, 96, 96, svg(96, 96, `<g stroke="${NAVY}" stroke-width="15" stroke-linejoin="round" stroke-linecap="round" fill="${NAVY}">${body}</g><g stroke="#fff" stroke-width="0" stroke-linejoin="round" stroke-linecap="round" fill="#fff">${body}</g>`));
const line = (name, d, w = 11) => add('s_' + name, 96, 96, svg(96, 96, `<g fill="none" stroke-linejoin="round" stroke-linecap="round"><path d="${d}" stroke="${NAVY}" stroke-width="${w + 12}"/><path d="${d}" stroke="#fff" stroke-width="${w}"/></g>`));
const gear = Array.from({ length: 16 }, (_, i) => { const a = (i - .5) * Math.PI / 8, r = i % 2 ? 26 : 37; return [a + .08, a + Math.PI / 8 - .08].map(q => `${48 + r * Math.cos(q)} ${48 + r * Math.sin(q)}`).join('L'); }).join('L');
add('s_gear', 96, 96, svg(96, 96, `<path d="M${gear}Z" fill="#fff" stroke="${NAVY}" stroke-width="7" stroke-linejoin="round" paint-order="stroke"/><circle cx="48" cy="48" r="12" fill="${NAVY}"/>`));
sign('play', '<path d="M30 18L78 48L30 78Z"/>');
sign('pause', '<path d="M26 20H40V76H26ZM56 20H70V76H56Z"/>');
line('back', 'M58 20L30 48L58 76');
line('next', 'M38 20L66 48L38 76');
line('close', 'M26 26L70 70M70 26L26 70');
line('check', 'M20 50L40 70L76 28');
line('plus', 'M48 22V74M22 48H74');
sign('home', '<path d="M48 14L86 48H74V80H56V58H40V80H22V48H10Z"/>');
line('retry', 'M72 34A30 30 0 1 0 78 54M74 16V36H54', 10);
sign('lock', '<path d="M22 44H74V82H22Z"/><path d="M32 44V32A16 16 0 0 1 64 32V44H54V33A6 6 0 0 0 42 33V44Z"/>');
sign('cart', '<path d="M10 18H24L28 30H86L76 60H34L22 26H10Z"/><circle cx="40" cy="74" r="8"/><circle cx="68" cy="74" r="8"/>');
sign('list', '<path d="M34 20H84V32H34ZM34 42H84V54H34ZM34 64H84V76H34ZM12 20H24V32H12ZM12 42H24V54H12ZM12 64H24V76H12Z"/>');
sign('flag', '<path d="M18 12H28V86H18ZM32 16H82L70 34L82 52H32Z"/>');
add('s_clock', 96, 96, svg(96, 96, `<path d="M39 6H57V20H39Z" fill="#fff" stroke="${NAVY}" stroke-width="7" paint-order="stroke"/><circle cx="48" cy="52" r="33" fill="#fff" stroke="${NAVY}" stroke-width="7"/><path d="M48 34V54L62 62" fill="none" stroke="${NAVY}" stroke-width="8" stroke-linecap="round"/>`));
sign('up', '<path d="M48 14L82 50H62V82H34V50H14Z"/>');
sign('sound', '<path d="M14 36H30L52 18V78L30 60H14Z"/>');
sign('music', '<path d="M34 18L78 10V62A11 11 0 1 1 68 52V30L44 34V72A11 11 0 1 1 34 62Z"/>');
sign('bolt', '<path d="M56 8L22 54H44L38 88L74 40H52Z"/>');
sign('brush', '<path d="M76 10L86 20L52 60L38 46ZM34 50L48 64C46 80 30 86 12 84C22 78 18 58 34 50Z"/>');
sign('person', '<circle cx="48" cy="30" r="17"/><path d="M16 84C16 62 30 54 48 54S80 62 80 84Z"/>');
sign('two', '<circle cx="30" cy="32" r="14"/><path d="M4 80C4 60 15 52 30 52S56 60 56 80Z"/><circle cx="68" cy="38" r="12"/><path d="M62 80C62 68 60 62 56 56C76 48 92 60 92 80Z"/>');
sign('wheel', '<path fill-rule="evenodd" d="M48 10A38 38 0 1 0 48 86A38 38 0 1 0 48 10ZM48 24A24 24 0 0 1 71 42L56 44A9 9 0 0 0 40 44L25 42A24 24 0 0 1 48 24ZM24 52L40 54L44 72A24 24 0 0 1 24 52ZM72 52A24 24 0 0 1 52 72L56 54Z"/>');
sign('mirror', '<path d="M44 14V82H52V14ZM36 26V70L8 70ZM60 26V70L88 70Z"/>');
sign('trophy', '<path d="M26 12H70V20H86C86 40 78 50 66 52C62 60 56 62 54 64V74H66V84H30V74H42V64C40 62 34 60 30 52C18 50 10 40 10 20H26Z"/>');
add('pointer', 56, 64, svg(56, 64, `<path d="M28 60L6 28A26 26 0 1 1 50 28Z" fill="#fff" stroke="${NAVY}" stroke-width="5"/>`));
add('chevron', 64, 64, svg(64, 64, `<path d="M8 10L36 32L8 54V40L20 32L8 24ZM30 10L58 32L30 54V40L42 32L30 24Z" fill="#fff"/>`));
// ------------------------------------------------------------------ the name of the game
// the pictures logo_ru.png and logo_en.png are rendered by tools/kart/blender/build_logo.py
const READY = ['logo_ru', 'logo_en'];

// ------------------------------------------------------------------ браузер
const BROWSER = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Google/Chrome/Application/chrome.exe'].find(p => fs.existsSync(p));
const LOCK = path.join(os.tmpdir(), 'scrap_pit_smoke.lock');
for (let t0 = Date.now(); ;) {
  try { fs.writeFileSync(LOCK, String(process.pid), { flag: 'wx' }); break; } catch {}
  let alive = false; try { process.kill(Number(fs.readFileSync(LOCK, 'utf8')), 0); alive = true; } catch {}
  if (!alive) { try { fs.unlinkSync(LOCK); } catch {} continue; }
  if (Date.now() - t0 > 300000) { console.error('браузер занят'); process.exit(1); }
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 400);
}
process.on('exit', () => { try { if (fs.readFileSync(LOCK, 'utf8') === String(process.pid)) fs.unlinkSync(LOCK); } catch {} });
(async () => {
  const port = 9800 + Math.floor(Math.random() * 100), prof = fs.mkdtempSync(path.join(os.tmpdir(), 'kart_ui_'));
  const proc = spawn(BROWSER, ['--headless=new', '--disable-gpu', `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, '--window-size=900,700', '--no-first-run', 'about:blank'], { stdio: 'ignore' });
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  let page; for (let i = 0; i < 60 && !page; i++) { await sleep(200); try { page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page'); } catch {} }
  const ws = new WebSocket(page.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
  let id = 0; const wait = new Map();
  ws.onmessage = m => { const d = JSON.parse(m.data); if (wait.has(d.id)) { wait.get(d.id)(d.result); wait.delete(d.id); } };
  const cdp = (method, params = {}) => new Promise(r => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  await cdp('Page.enable'); await cdp('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
  const font = fs.readFileSync(path.join(__dirname, 'ui_src', 'Rubik-BlackItalic.ttf')).toString('base64');
  const frame = (await cdp('Page.getFrameTree')).frameTree.frame.id;
  const css = `<style>@font-face{font-family:Rubik;src:url(data:font/ttf;base64,${font})}*{margin:0;padding:0}body{background:transparent;overflow:hidden}svg{display:block}</style>`;
  await cdp('Page.setDocumentContent', { frameId: frame, html: css + '<div style="font-family:Rubik">.</div><div id="x"></div>' });
  await cdp('Runtime.evaluate', { expression: 'document.fonts.load("20px Rubik").then(()=>1)', awaitPromise: true });
  let n = 0;
  for (const s of SPRITES) {
    if (ONLY && !s.name.includes(ONLY)) continue;
    await cdp('Runtime.evaluate', { expression: `document.body.innerHTML=${JSON.stringify(s.html)}` });
    const r = await cdp('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: s.w, height: s.h, scale: 1 } });
    fs.mkdirSync(path.join(ROOT, 'art', 'ui', s.dir), { recursive: true });
    const f = path.join(ROOT, 'art', 'ui', s.dir, s.name + '.png');
    fs.writeFileSync(f, Buffer.from(r.data, 'base64')); n++;
    if (s.name.startsWith('s_')) SIGNS.push(f);
  }
  // signs: 32 x 32 squares of two colours
  for (const f of SIGNS) {
    const t = f + '.tmp.png', w = "gt(r(X,Y),128)";
    spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', f, '-vf', `format=rgba,scale=32:32:flags=area,geq=r='if(${w},255,16)':g='if(${w},255,38)':b='if(${w},255,92)':a='if(gt(alpha(X,Y),110),255,0)',scale=96:96:flags=neighbor`, t]);
    fs.renameSync(t, f);
  }
  ws.close(); spawnSync('taskkill', ['/pid', String(proc.pid), '/T', '/F'], { stdio: 'ignore' });
  await sleep(300); try { fs.rmSync(prof, { recursive: true, force: true }); } catch {}
  const atlas = (name, files) => fs.writeFileSync(path.join(ROOT, 'art', 'ui', name + '.atlas'), files.map(f => `images {\n  image: "/art/ui/${f}"\n}\n`).join('') + 'margin: 0\nextrude_borders: 2\ninner_padding: 1\n');
  atlas('ui', [...SPRITES.map(s => s.name), ...READY].map(n => `ui/${n}.png`));
  const ic = path.join(ROOT, 'art', 'ui', 'icons');
  if (fs.existsSync(ic)) atlas('icons', fs.readdirSync(ic).filter(f => f.endsWith('.png')).map(f => 'icons/' + f));
  const sl = SPRITES.filter(s => s.slice).map(s => `\t${s.name} = ${s.slice},`).join('\n');
  fs.writeFileSync(path.join(ROOT, 'src', 'ui', 'slices.lua'), `-- created by tools/kart/gen_ui.js: borders of the pictures that stretch\nreturn {\n${sl}\n}\n`);
  console.log(`${n} pictures`); process.exit(0);
})();
