#!/usr/bin/env node
// Сколько игра грузится на медленной сети: невидимый браузер, пустой кэш, время до первого игрового кадра.
//   node tools/kart/load_test.js [dist/web/bridge] [--net=10000,60] [--cpu=1] [--bridge=600] [--runs=1] [--size=844x390] [--list=1] [--fail=music] [--query=]
// --net: килобит в секунду и задержка в мс. --bridge: сколько мс площадка просыпается. --cpu: во сколько раз замедлить процессор.
// Сервер сжимает текст и wasm, как это делают площадки; картинки, звук и архив идут как есть.
const http = require('http'), fs = require('fs'), path = require('path'), os = require('os'), zlib = require('zlib');
const { spawn, spawnSync } = require('child_process');

const opt = { net: '10000,60', cpu: '1', bridge: '600', runs: '1', size: "844x390", list: '', query: '', fail: '', wait: '0', lang: 'ru' };
const args = process.argv.slice(2);
for (const a of args) { const m = /^--(\w+)=(.*)$/.exec(a); if (m) opt[m[1]] = m[2]; }
const DIR = path.resolve(args.find(a => !a.startsWith('--')) || "dist/web/bridge");
const [KBIT, RTT] = opt.net.split(',').map(Number), [VW, VH] = opt.size.split('x').map(Number);
const BROWSER = [process.env.BROWSER, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(p => p && fs.existsSync(p));
const MIME = { '.html': 'text/html', '.js': 'application/javascript', '.wasm': 'application/wasm', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.json': 'application/json', '.ogg': 'audio/ogg' };
const PORT = 8300 + Math.floor(Math.random() * 300), DBG = PORT + 400;

const packed = {};
const srv = http.createServer((req, res) => {
  const url = decodeURIComponent(req.url.split('?')[0]), fp = path.join(DIR, url === '/' ? 'index.html' : url), ext = path.extname(fp);
  if (!fp.startsWith(DIR) || !fs.existsSync(fp) || !fs.statSync(fp).isFile() || (opt.fail && url.includes(opt.fail))) { res.writeHead(404); res.end(); return; }
  let data = fs.readFileSync(fp);
  if (ext === '.html') {
    data = Buffer.from(String(data).replace('<head>', `<head><script>window.__t = {}; Object.defineProperty(navigator, 'language', { get: function () { return '${opt.lang}'; } });</script>`)
      .replace(/bridge\.initialize\(\)/, `new Promise(function (r) { setTimeout(r, ${Number(opt.bridge)}); }).then(function () { return bridge.initialize(); }).then(function () { window.__t.bridge = performance.now(); })`)
      .replace('function kartReady() {', 'function kartReady() { if (!window.__t.ready) window.__t.ready = performance.now();'));
  }
  const head = { 'Content-Type': MIME[ext] || 'application/octet-stream', 'Cache-Control': 'max-age=600' };
  if (/\.(html|js|json|wasm|css)$/.test(ext)) { head['Content-Encoding'] = 'gzip'; data = ext === '.html' ? zlib.gzipSync(data) : packed[fp] = packed[fp] || zlib.gzipSync(data); }
  head['Content-Length'] = data.length;
  res.writeHead(200, head); res.end(data);
});

const sleep = ms => new Promise(r => setTimeout(r, ms));
async function run(k) {
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'load_'));
  const proc = spawn(BROWSER, ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', `--remote-debugging-port=${DBG + k}`,
    `--window-size=${VW},${VH}`, `--user-data-dir=${prof}`, '--no-first-run', '--no-default-browser-check', 'about:blank'], { stdio: 'ignore' });
  let ws;
  for (let i = 0; i < 60 && !ws; i++) {
    await sleep(200);
    try { const p = (await (await fetch(`http://127.0.0.1:${DBG + k}/json`)).json()).find(t => t.type === 'page'); if (p) ws = new WebSocket(p.webSocketDebuggerUrl); } catch {}
  }
  await new Promise(r => ws.addEventListener('open', r));
  let id = 0; const errs = [], net = {};
  const cdp = (method, params = {}) => new Promise(res => {
    const n = ++id, on = e => { const d = JSON.parse(e.data); if (d.id === n) { ws.removeEventListener('message', on); res(d.result); } };
    ws.addEventListener('message', on); ws.send(JSON.stringify({ id: n, method, params }));
  });
  let zero = 0;
  ws.addEventListener('message', e => {
    const d = JSON.parse(e.data), p = d.params;
    if (d.method === 'Network.requestWillBeSent') { zero = zero || p.timestamp; net[p.requestId] = { url: p.request.url.replace(/^http:\/\/[^/]+\//, '').split('?')[0].slice(0, 60) || 'index.html', from: p.timestamp - zero }; }
    else if (d.method === 'Network.loadingFinished' && net[p.requestId]) { net[p.requestId].to = p.timestamp - zero; net[p.requestId].size = p.encodedDataLength; }
    else if (d.method === 'Network.requestServedFromCache' && net[p.requestId]) net[p.requestId].cached = true;
    else if (d.method === 'Runtime.exceptionThrown') errs.push(String(p.exceptionDetails.exception && p.exceptionDetails.exception.description || p.exceptionDetails.text).slice(0, 200));
    else if (d.method === 'Runtime.consoleAPICalled') { const s = p.args.map(a => a.value ?? a.description).join(' '); if (/ERROR:|stack traceback|preload|failed/i.test(s)) errs.push(s.trim().slice(0, 300)); }
    else if (d.method === 'Log.entryAdded' && !/favicon/.test(p.entry.url || '') && /preload|error/i.test(p.entry.text + p.entry.level)) errs.push(p.entry.text.slice(0, 200) + ' ' + (p.entry.url || '').split('/').pop());
  });
  for (const d of ['Runtime', 'Page', 'Network', 'Log']) await cdp(d + '.enable');
  await cdp('Emulation.setDeviceMetricsOverride', { width: VW, height: VH, deviceScaleFactor: 1, mobile: false });
  await cdp('Network.emulateNetworkConditions', { offline: false, latency: RTT, downloadThroughput: KBIT * 125, uploadThroughput: KBIT * 60 });
  if (opt.cpu !== '1') await cdp('Emulation.setCPUThrottlingRate', { rate: Number(opt.cpu) });
  await cdp('Page.navigate', { url: `http://127.0.0.1:${PORT}/${opt.query ? '?' + opt.query : ''}` });
  let t = null;
  for (let i = 0; i < 700; i++) {
    await sleep(100);
    const r = await cdp('Runtime.evaluate', { expression: 'JSON.stringify(window.__t || {})', returnByValue: true });
    t = JSON.parse(r && r.result && r.result.value || '{}');
    if (t.ready || errs.some(e => /ERROR:|Error/.test(e)) && i % 150 === 149) break;
  }
  await sleep(Number(opt.wait) * 1000 + 200);
  const list = Object.values(net).sort((a, b) => a.from - b.from), ready = (t.ready || 0) / 1000;
  const got = list.filter(x => x.to && x.to <= ready + 0.05), sum = l => l.reduce((s, x) => s + (x.size || 0), 0) / 1048576;
  if (opt.list) for (const x of list) console.log(`${x.from.toFixed(2).padStart(6)} -> ${(x.to || 0).toFixed(2).padStart(6)} ${(x.size / 1024 || 0).toFixed(0).padStart(6)} КБ  ${x.url}${x.cached ? ' (кэш)' : ''}`);
  const twice = list.map(x => x.url).filter((u, i, l) => !u.startsWith('blob') && !u.startsWith('data') && l.indexOf(u) !== i && !/favicon|_wasm.js/.test(u)); // движок сам берёт *_wasm.js из кэша второй раз
  if (twice.length) console.log('скачано дважды: ' + twice.join(', '));
  for (const e of [...new Set(errs)].slice(0, 6)) console.log('! ' + e);
  ws.close();
  spawnSync('taskkill', ['/pid', String(proc.pid), '/T', '/F'], { stdio: 'ignore' });
  await sleep(300);
  try { fs.rmSync(prof, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch {}
  return { ready, bridge: (t.bridge || 0) / 1000, mb: sum(got), n: got.length };
}
srv.listen(PORT, '127.0.0.1', async () => {
  const all = [];
  for (let k = 0; k < Number(opt.runs); k++) all.push(await run(k));
  all.sort((a, b) => a.ready - b.ready);
  const m = all[Math.floor(all.length / 2)];
  console.log(`${path.basename(DIR)} сеть ${opt.net} процессор /${opt.cpu}: игра через ${m.ready.toFixed(2)} с (${all.map(x => x.ready.toFixed(2)).join(', ')}), площадка ${m.bridge.toFixed(2)} с, скачано ${m.mb.toFixed(2)} МБ за ${m.n} файлов`);
  srv.close(); process.exit(m.ready ? 0 : 1);
});
