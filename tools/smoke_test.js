// Headless Chrome (CDP) smoke tests for Block Kart: Crash & Craft 3D.
//
//   node tools/smoke_test.js                    quick UI flow: race start -> drive/fire -> pause -> garage
//                                               -> Tank preset -> race again -> mobile touch (6 screenshots)
//   node tools/smoke_test.js --suite props      broken shortcut walls / collapsed bridge: colliders off,
//                                               ravine detour drivable (control run with intact walls)
//   node tools/smoke_test.js --suite full       every track & mode driven to the finish by the autopilot,
//                                               results popup -> back to garage (see modules/harness.lua)
//
// Options: --bundle <dir> (default dist/html5/Block Kart 3D)  --out <dir> (default build/smoke)
//          --only atoll,derby  --speed 6  --timeout 240
// Build first: node tools/build_web.js
//
// Synchronisation is event driven: the game publishes beacons into window.__bk (race_start, go, lap,
// pause, garage, preset, finish, results ...). The driver never relies on fixed sleeps to know the
// game state; sleeps are only used for "hold the key for N ms".
const http = require("http");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawn } = require("child_process");

const ROOT = path.resolve(__dirname, "..");
const CHROME = process.env.CHROME_PATH || "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

function arg(name, def) {
  const i = process.argv.indexOf("--" + name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : def;
}
const SUITE = arg("suite", "quick");
const BUNDLE_DIR = path.resolve(ROOT, arg("bundle", path.join("dist", "html5", "Block Kart 3D")));
const OUT_DIR = path.resolve(ROOT, arg("out", path.join("build", "smoke")));
const SPEED = arg("speed", "6");
const RACE_TIMEOUT_S = +arg("timeout", "240");
const ONLY = (arg("only", "") || "").split(",").filter(Boolean);

const MIME = {
  ".html": "text/html", ".js": "application/javascript", ".wasm": "application/wasm",
  ".json": "application/json", ".png": "image/png",
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ---------------------------------------------------------------------------------------------
// Infrastructure: static server, Chrome, CDP
// ---------------------------------------------------------------------------------------------
function startServer() {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      let rel = decodeURIComponent((req.url || "/").split("?")[0]);
      if (rel === "/") rel = "/index.html";
      const full = path.join(BUNDLE_DIR, rel);
      if (!full.startsWith(BUNDLE_DIR) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) {
        res.writeHead(404);
        res.end("Not found");
        return;
      }
      res.writeHead(200, { "Content-Type": MIME[path.extname(full).toLowerCase()] || "application/octet-stream" });
      fs.createReadStream(full).pipe(res);
    });
    srv.listen(0, "127.0.0.1", () => resolve({ srv, url: `http://127.0.0.1:${srv.address().port}/` }));
  });
}

class CDP {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 1;
    this.pending = new Map();
    this.logs = [];
    this.errors = [];
    this.ready = new Promise((res, rej) => { this.ws.onopen = res; this.ws.onerror = rej; });
    this.ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { res, rej } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) rej(new Error(msg.error.message)); else res(msg.result);
      } else if (msg.method === "Runtime.consoleAPICalled") {
        const text = (msg.params.args || []).map((a) => a.value ?? a.description ?? "").join(" ");
        this.logs.push(`[${msg.params.type}] ${text}`);
        // GameAnalytics ships only Android keys; the web debug bundle (full dependency list) logs a
        // harmless missing-key error at boot. Release web builds do not include the extension.
        const knownHarmless = /GAMEANALYTICS: No gameanalytics.game_key set/.test(text);
        if (!knownHarmless && (msg.params.type === "error" || /ERROR:(SCRIPT|GAMESYS|PHYSICS|RENDER|GRAPHICS|RESOURCE)/i.test(text))) {
          this.errors.push(text);
        }
      } else if (msg.method === "Runtime.exceptionThrown") {
        const ex = msg.params.exceptionDetails;
        this.errors.push((ex?.text || "Exception") + " :: " + (ex?.exception?.description || ex?.exception?.value || ""));
      }
    };
  }
  send(method, params = {}) {
    return new Promise((res, rej) => {
      const id = this.id++;
      this.pending.set(id, { res, rej });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async eval(expr) {
    const r = await this.send("Runtime.evaluate", { expression: expr, returnByValue: true });
    return r.result ? r.result.value : undefined;
  }
  close() { try { this.ws.close(); } catch (_) {} }
}

async function launchChrome(port) {
  const userData = fs.mkdtempSync(path.join(os.tmpdir(), "bk_smoke_"));
  const proc = spawn(CHROME, [
    "--headless=new", "--no-sandbox", "--disable-gpu-sandbox", "--enable-webgl",
    "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
    "--autoplay-policy=no-user-gesture-required", "--mute-audio",
    `--remote-debugging-port=${port}`, `--user-data-dir=${userData}`,
    "--window-size=1280,720", "about:blank",
  ], { stdio: "ignore" });
  let targets = null;
  for (let i = 0; i < 60; i++) {
    try {
      targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
      if (targets && targets.some((t) => t.type === "page")) break;
    } catch (_) {}
    await sleep(200);
  }
  const page = targets && targets.find((t) => t.type === "page");
  if (!page) throw new Error("CDP page target not ready");
  const cdp = new CDP(page.webSocketDebuggerUrl);
  await cdp.ready;
  await cdp.send("Page.enable");
  await cdp.send("Runtime.enable");
  // Offline Poki SDK calls otherwise hang 3-5 s each before the engine boots.
  await cdp.send("Network.enable");
  const blocked = ["*geo.poki.io*", "*ads.poki.com*", "*poki-gdn*"];
  // --block-sdk 1: simulate an ad blocker / offline portal SDK (the game must still boot)
  if (arg("block-sdk", "")) blocked.push("*poki-sdk*", "*game-cdn.poki.com*", "*bridge.playgama.com*");
  await cdp.send("Network.setBlockedURLs", { urls: blocked });
  return {
    cdp,
    async close() {
      cdp.close();
      proc.kill("SIGKILL");
      await sleep(300);
      try { fs.rmSync(userData, { recursive: true, force: true }); } catch (_) {}
    },
  };
}

// ---------------------------------------------------------------------------------------------
// Game-aware helpers
// ---------------------------------------------------------------------------------------------
const VW = 1920, VH = 1080; // GUI virtual resolution (game.project display)
// Render clear colours of every biome + derby (tracks_generated.lua / tracks_db.lua)
const SKY_COLORS = [[245, 184, 115], [235, 158, 102], [148, 209, 250], [77, 41, 46], [77, 184, 245]];

async function setViewport(cdp, w, h, mobile = false, dpr = 1) {
  await cdp.send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: dpr, mobile });
  await cdp.send("Emulation.setTouchEmulationEnabled", { enabled: mobile });
  cdp.vp = { w, h };
}

// GUI virtual (x, y from bottom-left, 1920x1080, adjust FIT) -> CSS pixels
function v2s(cdp, vx, vy) {
  const { w, h } = cdp.vp;
  const s = Math.min(w / VW, h / VH);
  const ox = (w - VW * s) / 2, oy = (h - VH * s) / 2;
  return { x: Math.round(ox + vx * s), y: Math.round(h - (oy + vy * s)) };
}

async function key(cdp, type, keyName, code, vk) {
  await cdp.send("Input.dispatchKeyEvent", { type, key: keyName, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk });
}
async function tap(cdp, keyName, code, vk, holdMs = 90) {
  await key(cdp, "keyDown", keyName, code, vk);
  await sleep(holdMs);
  await key(cdp, "keyUp", keyName, code, vk);
}
async function touchTap(cdp, x, y, id = 1, holdMs = 90) {
  await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y, id }] });
  await sleep(holdMs);
  await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
}
async function clickVirtual(cdp, vx, vy) {
  const { x, y } = v2s(cdp, vx, vy);
  await cdp.send("Input.dispatchMouseEvent", { type: "mouseMoved", x, y });
  await cdp.send("Input.dispatchMouseEvent", { type: "mousePressed", x, y, button: "left", clickCount: 1 });
  await sleep(70);
  await cdp.send("Input.dispatchMouseEvent", { type: "mouseReleased", x, y, button: "left", clickCount: 1 });
}

async function waitFor(fn, timeoutMs, label) {
  const t0 = Date.now();
  for (;;) {
    const v = await fn();
    if (v) return v;
    if (Date.now() - t0 > timeoutMs) throw new Error(`Timeout (${Math.round(timeoutMs / 1000)}s) waiting for ${label}`);
    await sleep(100);
  }
}

async function beaconCount(cdp) {
  return (await cdp.eval("window.__bk ? window.__bk.events.length : 0")) || 0;
}
// Wait for a beacon of `kind` published after index `since` (and matching optional predicate)
async function waitBeacon(cdp, kind, since, timeoutMs = 30000, pred = null) {
  return waitFor(async () => {
    const evs = await cdp.eval(`window.__bk ? window.__bk.events.slice(${since}) : []`);
    return (evs || []).find((e) => e.kind === kind && (!pred || pred(e)));
  }, timeoutMs, `beacon "${kind}"`);
}
async function gameState(cdp) {
  return cdp.eval("window.__bk ? window.__bk.state : null");
}
// The Playgama Bridge splash covers the canvas until loading completes and fades out.
async function waitCanvasVisible(cdp, timeoutMs = 30000) {
  return waitFor(() => cdp.eval(
    "(function(){var e=document.elementFromPoint(innerWidth/2,innerHeight/2);return !!e&&e.id==='canvas';})()"
  ), timeoutMs, "canvas on top (splash gone)");
}

// Minimal PNG decoder (8-bit RGB/RGBA, non-interlaced: what Chrome's captureScreenshot emits)
function decodePng(buf) {
  const zlib = require("zlib");
  let w = 0, h = 0, ctype = 6; const idat = [];
  for (let off = 8; off < buf.length;) {
    const len = buf.readUInt32BE(off), type = buf.toString("ascii", off + 4, off + 8);
    const data = buf.subarray(off + 8, off + 8 + len);
    if (type === "IHDR") { w = data.readUInt32BE(0); h = data.readUInt32BE(4); ctype = data[9]; }
    else if (type === "IDAT") idat.push(data);
    off += 12 + len;
  }
  const bpp = ctype === 6 ? 4 : 3, stride = w * bpp;
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const px = Buffer.alloc(h * stride);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (stride + 1)], src = y * (stride + 1) + 1, dst = y * stride;
    for (let x = 0; x < stride; x++) {
      const a = x >= bpp ? px[dst + x - bpp] : 0, b = y ? px[dst - stride + x] : 0, c = (x >= bpp && y) ? px[dst - stride + x - bpp] : 0;
      let v = raw[src + x];
      if (f === 1) v += a; else if (f === 2) v += b; else if (f === 3) v += (a + b) >> 1;
      else if (f === 4) { const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c); v += (pa <= pb && pa <= pc) ? a : (pb <= pc ? b : c); }
      px[dst + x] = v & 255;
    }
  }
  return { w, h, bpp, px };
}
// Fraction of pixels in [y0..y1) (0..1 of height) within `tol` of rgb
function colorFraction(img, rgb, y0, y1, tol = 18) {
  let hit = 0, n = 0;
  for (let y = Math.floor(img.h * y0); y < Math.floor(img.h * y1); y += 2) {
    for (let x = 0; x < img.w; x += 2) {
      const i = (y * img.w + x) * img.bpp;
      n++;
      if (Math.abs(img.px[i] - rgb[0]) <= tol && Math.abs(img.px[i + 1] - rgb[1]) <= tol && Math.abs(img.px[i + 2] - rgb[2]) <= tol) hit++;
    }
  }
  return n ? hit / n : 0;
}

class Run {
  constructor(name) {
    this.name = name;
    this.steps = [];
    this.failures = [];
    this.shots = [];
  }
  async step(label, fn) {
    const t0 = Date.now();
    try {
      const info = await fn();
      this.steps.push({ label, ok: true, ms: Date.now() - t0, info: info ?? null });
      console.log(`  ok   ${label} (${Date.now() - t0} ms)${info ? "  " + JSON.stringify(info) : ""}`);
      return info;
    } catch (e) {
      this.steps.push({ label, ok: false, ms: Date.now() - t0, error: e.message });
      this.failures.push(`${label}: ${e.message}`);
      console.log(`  FAIL ${label}: ${e.message}`);
      return null;
    }
  }
  check(cond, msg) {
    if (!cond) { this.failures.push(msg); console.log(`  FAIL ${msg}`); }
    return cond;
  }
  // opts.ground: race frame -> the lower half must be mostly track, not sky/clear colour
  async shot(cdp, file, opts = {}) {
    const res = await cdp.send("Page.captureScreenshot", { format: "png" });
    const buf = Buffer.from(res.data, "base64");
    fs.mkdirSync(OUT_DIR, { recursive: true });
    const out = path.join(OUT_DIR, file);
    fs.writeFileSync(out, buf);
    this.shots.push(out);
    // Blank-frame check on pixels (PNG size depends on scene complexity, e.g. a solo race):
    // a black / splash-only / single-colour frame has almost no luminance spread.
    const img = decodePng(buf);
    let n = 0, sum = 0, sum2 = 0;
    for (let y = 0; y < img.h; y += 6) {
      for (let x = 0; x < img.w; x += 6) {
        const i = (y * img.w + x) * img.bpp;
        const l = 0.299 * img.px[i] + 0.587 * img.px[i + 1] + 0.114 * img.px[i + 2];
        n++; sum += l; sum2 += l * l;
      }
    }
    const lumStd = Math.sqrt(Math.max(0, sum2 / n - (sum / n) ** 2));
    this.check(lumStd > 12, `screenshot ${file} looks blank (luminance std ${lumStd.toFixed(1)})`);
    let extra = "";
    if (opts.ground) {
      const sky = Math.max(...opts.ground.map((c) => colorFraction(img, c, 0.55, 0.95)));
      extra = `, sky in lower half ${(sky * 100).toFixed(0)}%`;
      this.check(sky < 0.35, `screenshot ${file}: lower half is ${(sky * 100).toFixed(0)}% clear colour (track not rendered?)`);
    }
    console.log(`  shot ${out} (${Math.round(buf.length / 1024)} KB${extra})`);
  }
}

// ---------------------------------------------------------------------------------------------
// Suite: quick UI flow
// ---------------------------------------------------------------------------------------------
async function suiteQuick(baseUrl, port) {
  const run = new Run("quick");
  const { cdp, close } = await launchChrome(port);
  try {
    await setViewport(cdp, 1280, 720);
    await cdp.send("Page.navigate", { url: baseUrl + "?bk_test=1" });

    const start = await run.step("boot -> race_start beacon", () => waitBeacon(cdp, "race_start", 0, 60000));
    if (!start) throw new Error("game did not boot");
    run.check(start.mode === "cup" && start.intro === true, `first race must be the intro cup (got ${start.mode}/${start.intro})`);
    await run.step("canvas visible (splash gone)", () => waitCanvasVisible(cdp));
    await run.shot(cdp, "smoke_01_race_start.png", { ground: SKY_COLORS });

    let since = await beaconCount(cdp);
    await run.step("countdown -> go", () => waitBeacon(cdp, "go", 0, 20000));
    await run.step("drive, drift and fire", async () => {
      let maxSpeed = 0;
      const sample = async () => { const s = await gameState(cdp); if (s) maxSpeed = Math.max(maxSpeed, s.speed || 0); };
      await key(cdp, "keyDown", "w", "KeyW", 87);
      for (let i = 0; i < 13; i++) { await sleep(200); await sample(); }
      await key(cdp, "keyDown", "d", "KeyD", 68);
      await key(cdp, "keyDown", "Shift", "ShiftLeft", 16);
      for (let i = 0; i < 6; i++) { await sleep(200); await sample(); }
      await key(cdp, "keyUp", "d", "KeyD", 68);
      await key(cdp, "keyUp", "Shift", "ShiftLeft", 16);
      await tap(cdp, "e", "KeyE", 69);
      await sleep(700);
      await sample();
      return { maxSpeed: +maxSpeed.toFixed(1) };
    }).then((info) => info && run.check(info.maxSpeed > 8, `kart should accelerate on W (max speed ${info.maxSpeed})`));
    await run.shot(cdp, "smoke_02_driving_combat.png", { ground: SKY_COLORS });
    await key(cdp, "keyUp", "w", "KeyW", 87);

    since = await beaconCount(cdp);
    await tap(cdp, "Escape", "Escape", 27);
    await run.step("pause menu", () => waitBeacon(cdp, "pause", since, 5000, (e) => e.paused === true));
    await sleep(250);
    await run.shot(cdp, "smoke_03_pause_menu.png");

    since = await beaconCount(cdp);
    await clickVirtual(cdp, 960, 540 - 135); // pause -> GARAGE
    await run.step("open garage", () => waitBeacon(cdp, "garage", since, 8000));
    await sleep(500);
    await run.shot(cdp, "smoke_04_garage_workbench.png");

    // T4.1 ghost preview: hover the kart -> glowing target voxel (+ mirror pair), click -> placed
    since = await beaconCount(cdp);
    // Off-centre cells must show the Mirror-X pair (centre column x=5 is its own mirror)
    let ghost = null, mirrored = false;
    for (const [hx, hy] of [[560, 420], [720, 420], [600, 450], [700, 380], [520, 380], [640, 330]]) {
      const s0 = await beaconCount(cdp);
      await cdp.send("Input.dispatchMouseEvent", { type: "mouseMoved", x: hx, y: hy });
      const g = await waitBeacon(cdp, "ghost", s0, 1000, (e) => e.valid === true).catch(() => null);
      if (g) {
        if (g.mirror) mirrored = true;
        if (!ghost || (g.mirror && !ghost.mirror)) { ghost = g; cdp.hover = { x: hx, y: hy }; }
        if (mirrored) break;
      }
    }
    run.check(!!ghost, "garage hover never produced a valid placement ghost");
    run.check(mirrored, "Mirror-X is on by default: an off-centre ghost should show the mirrored pair");
    if (ghost) {
      await cdp.send("Input.dispatchMouseEvent", { type: "mouseMoved", x: cdp.hover.x, y: cdp.hover.y });
      await sleep(250);
      await run.shot(cdp, "smoke_04b_garage_ghost_preview.png");
      since = await beaconCount(cdp);
      const { x, y } = cdp.hover;
      await cdp.send("Input.dispatchMouseEvent", { type: "mousePressed", x, y, button: "left", clickCount: 1 });
      await sleep(60);
      await cdp.send("Input.dispatchMouseEvent", { type: "mouseReleased", x, y, button: "left", clickCount: 1 });
      await run.step("click places the previewed block", () => waitBeacon(cdp, "place", since, 3000));
    }

    since = await beaconCount(cdp);
    await clickVirtual(cdp, 1740, 580 - 50); // right panel -> TANK preset
    const preset = await run.step("apply Tank preset", () => waitBeacon(cdp, "preset", since, 5000, (e) => e.id === "tank"));
    if (preset) run.check(preset.blocks > 0, `Tank preset should place blocks (got ${preset.blocks})`);
    await sleep(400);
    await run.shot(cdp, "smoke_05_garage_tank_preset.png");

    since = await beaconCount(cdp);
    await clickVirtual(cdp, 960 + 720, 1020); // top bar -> RACE!
    await run.step("back to race", () => waitBeacon(cdp, "race_start", since, 10000));

    since = await beaconCount(cdp);
    await setViewport(cdp, 844, 390, true, 2);
    // touch buttons are edge-pinned (T4.3): locate them from the layout beacon
    const lay = await waitBeacon(cdp, "layout", since, 3000).catch(() => null);
    const s = Math.min(844 / VW, 390 / VH);
    const tp = lay
      ? { x: Math.round(lay.touch_l_x * 844 + (355 - 150) * s), y: Math.round(390 - lay.touch_l_y * 390) }
      : v2s(cdp, 355, 155);
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x: tp.x, y: tp.y, id: 1 }] });
    await sleep(600);
    await run.shot(cdp, "smoke_06_mobile_touch.png", { ground: SKY_COLORS });
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
    const st = await gameState(cdp);
    run.check(st && st.screen === "race", "game should be racing after touch input");

    // Android regression: tapping the fire pad (or any empty area) used to emit the emulated
    // mouse "touch" action and flip the input device to desktop, hiding all touch pads.
    const fire = lay
      ? { x: Math.round(lay.drift_x * 844), y: Math.round(390 - lay.drift_y * 390 - 230 * s) }
      : v2s(cdp, 1740, 405);
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x: fire.x, y: fire.y, id: 2 }] });
    await sleep(150);
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
    await sleep(250);
    await run.shot(cdp, "smoke_06b_mobile_touch_fire.png", { ground: SKY_COLORS });
    const touchEvs = (await cdp.eval("window.__bk ? window.__bk.events.filter(e=>e.kind==='touch_ui') : []")) || [];
    const lastTouch = touchEvs[touchEvs.length - 1];
    run.check(!!lastTouch && lastTouch.visible === true, "touch controls should stay visible after tapping fire");

    // Pause and resume through touch: utility taps must not reset the control scheme.
    const pausePt = lay
      ? { x: Math.round(lay.pause_x * 844), y: Math.round((1 - lay.pause_y) * 390) }
      : v2s(cdp, 1836, 1000);
    let sincePause = await beaconCount(cdp);
    await touchTap(cdp, pausePt.x, pausePt.y);
    await run.step("mobile pause", () => waitBeacon(cdp, "pause", sincePause, 3000, (e) => e.paused === true));
    const resume = v2s(cdp, 960, 605);
    sincePause = await beaconCount(cdp);
    await touchTap(cdp, resume.x, resume.y);
    await run.step("mobile resume", () => waitBeacon(cdp, "pause", sincePause, 3000, (e) => e.paused === false));
    const touchEvs2 = (await cdp.eval("window.__bk ? window.__bk.events.filter(e=>e.kind==='touch_ui') : []")) || [];
    const lastTouch2 = touchEvs2[touchEvs2.length - 1];
    run.check(!!lastTouch2 && lastTouch2.visible === true, "touch controls should stay visible after pause/resume");
  } catch (e) {
    run.failures.push("fatal: " + e.message);
  } finally {
    run.logs = cdp.logs;
    run.errors = cdp.errors;
    run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
    await close();
  }
  return run;
}

// ---------------------------------------------------------------------------------------------
// Autopilot race driver shared by "props" and "full"
// ---------------------------------------------------------------------------------------------
async function driveEvent(cdp, run, baseUrl, ev, opts = {}) {
  const q = new URLSearchParams({ bk_test: "1", bk_event: ev.id, bk_autopilot: "1", bk_speed: String(opts.speed || SPEED) });
  if (opts.laps) q.set("bk_laps", String(opts.laps));
  if (opts.breakAll) q.set("bk_break", "1");
  if (opts.lane != null) q.set("bk_lane", String(opts.lane));
  for (const [k, v] of Object.entries(opts.extra || {})) q.set(k, v);
  await cdp.send("Page.navigate", { url: `${baseUrl}?${q}` });
  const start = await run.step(`${ev.id}: race_start`, () => waitBeacon(cdp, "race_start", 0, 60000));
  if (!start) return null;
  run.check(start.mode === ev.mode, `${ev.id}: mode ${start.mode} != ${ev.mode}`);
  if (ev.track) run.check(start.track === ev.track, `${ev.id}: track ${start.track} != ${ev.track}`);
  await waitCanvasVisible(cdp).catch(() => {});

  const t0 = Date.now();
  const watch = { minY: Infinity, maxSpeed: 0, shotsTaken: new Set() };
  const fin = await run.step(`${ev.id}: drive to finish`, () => waitFor(async () => {
    const st = await gameState(cdp);
    if (st && st.screen === "race") {
      watch.minY = Math.min(watch.minY, st.y);
      watch.maxSpeed = Math.max(watch.maxSpeed, st.speed || 0);
      if (opts.onState) await opts.onState(st, watch);
    }
    const evs = await cdp.eval("window.__bk ? window.__bk.events : []");
    return (evs || []).find((e) => e.kind === "finish");
  }, RACE_TIMEOUT_S * 1000, `${ev.id} finish`));
  if (fin && opts.onFinish) await opts.onFinish(fin);
  const evs = (await cdp.eval("window.__bk ? window.__bk.events : []")) || [];
  const laps = evs.filter((e) => e.kind === "lap");
  const respawns = evs.filter((e) => e.kind === "respawn");
  const broken = evs.filter((e) => e.kind === "prop_broken");
  const summary = {
    event: ev.id, finished: !!fin, rank: fin ? fin.rank : null, gameTime: fin ? +fin.time.toFixed(1) : null,
    realSec: Math.round((Date.now() - t0) / 1000), laps: laps.map((l) => l.lap), respawns: respawns.map((r) => r.reason),
    broken: broken.map((b) => b.prop), playerSmash: broken.filter((b) => b.by_player).length,
    bounces: evs.filter((e) => e.kind === "wall_bounce").length,
    ghostHits: evs.filter((e) => e.kind === "ghost_hit").map((e) => `${e.prop}:${e.sub}`),
    botBounces: fin ? fin.bot_bounces : null, botRespawns: fin ? fin.bot_respawns : null,
    botWallHits: fin ? fin.wall_scrapes : null,
    maxSpeed: +watch.maxSpeed.toFixed(1),
    minY: fin ? +(fin.min_y || 0).toFixed(2) : +watch.minY.toFixed(2), maxAir: fin ? +(fin.air || 0).toFixed(2) : null,
  };
  console.log(`  info ${JSON.stringify(summary)}`);
  run.summaries = run.summaries || [];
  run.summaries.push(summary);
  if (!fin) return summary;

  if (ev.mode === "derby") {
    summary.eliminated = evs.filter((e) => e.kind === "eliminated").length;
    summary.tilesDropped = broken.filter((b) => b.prop === "tile").length;
    // The derby autopilot must survive the opening scramble (it used to drive off the edge at ~3 s)
    run.check(fin.time > 12 || summary.eliminated >= 5, `derby: player out after ${fin.time.toFixed(1)} s`);
    console.log(`  info derby eliminations=${summary.eliminated} tiles=${summary.tilesDropped}`);
  }
  if (ev.mode === "cup") {
    const want = start.laps + 1;
    run.check(fin.lap === want, `${ev.id}: finished on lap counter ${fin.lap}, expected ${want}`);
    run.check(laps.length === start.laps, `${ev.id}: ${laps.length} lap beacons, expected ${start.laps}`);
    if (start.laps > 1) run.check(evs.some((e) => e.kind === "final_lap"), `${ev.id}: no FINAL LAP banner`);
    summary.slipstreams = evs.filter((e) => e.kind === "slipstream").length;
  }
  const res = await run.step(`${ev.id}: results popup`, () => waitBeacon(cdp, "results", 0, 8000));
  if (res) run.check(res.rank === fin.rank, `${ev.id}: results rank ${res.rank} != finish rank ${fin.rank}`);
  if (res && ev.mode === "cup") {
    run.check(res.time > 0 && res.best > 0 && res.best <= res.time + 0.001,
      `${ev.id}: results time ${res.time} / best ${res.best}`);
  }
  await sleep(500);
  await run.shot(cdp, `full_${ev.id}_results.png`);
  const since = await beaconCount(cdp);
  await clickVirtual(cdp, 960 - 140, 540 - 200); // results -> GARAGE
  await run.step(`${ev.id}: back to garage`, () => waitBeacon(cdp, "garage", since, 8000));
  return summary;
}

const FULL_EVENTS = [
  { id: "intro", mode: "cup", track: "atoll" },
  { id: "atoll", mode: "cup", track: "atoll" },
  { id: "canyon", mode: "cup", track: "canyon" },
  { id: "peaks", mode: "cup", track: "peaks" },
  { id: "caldera", mode: "cup", track: "caldera" },
  { id: "derby", mode: "derby" },
  { id: "boss", mode: "boss" },
];

async function suiteFull(baseUrl, port) {
  const runs = [];
  const events = FULL_EVENTS.filter((e) => !ONLY.length || ONLY.includes(e.id));
  for (const ev of events) {
    const run = new Run(`full:${ev.id}`);
    const { cdp, close } = await launchChrome(port);
    try {
      await setViewport(cdp, 1280, 720);
      await driveEvent(cdp, run, baseUrl, ev, {
        onState: async (st, w) => {
          // one mid-race frame per event, grounded, to check the biome actually renders
          if (st.time > 8 && st.y > -1 && !st.respawning && !w.shotsTaken.has("race")) {
            w.shotsTaken.add("race");
            await run.shot(cdp, `full_${ev.id}_race.png`, { ground: SKY_COLORS });
          }
        },
      });
    } catch (e) {
      run.failures.push("fatal: " + e.message);
    } finally {
      run.errors = cdp.errors;
      run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
      await close();
    }
    runs.push(run);
  }
  return runs;
}

// T1.3 collision deactivation. The autopilot drives the shortcut-wall lane (bk_lane=3):
//  1) control run, walls intact: the player must actually meet the wall (smash or bounce),
//     which proves the lane really goes through the wall spot;
//  2) everything pre-broken (bk_break=1): no bounce, no raycast hit on any broken prop
//     ("ghost_hit"), the ravine detour under the collapsed bridge is driven, lap finished.
async function suiteProps(baseUrl, port) {
  const runs = [];
  const variants = [
    { name: "props:intact-lane", breakAll: false },
    { name: "props:all-broken", breakAll: true },
  ];
  for (const v of variants) {
    const run = new Run(v.name);
    const { cdp, close } = await launchChrome(port);
    try {
      await setViewport(cdp, 1280, 720);
      const s = await driveEvent(cdp, run, baseUrl, { id: "atoll", mode: "cup", track: "atoll" }, {
        laps: 1, breakAll: v.breakAll, lane: 3, speed: 1,
        onState: async (st, w) => {
          if (v.breakAll && st.y < -1.0 && !w.shotsTaken.has("ravine")) {
            w.shotsTaken.add("ravine");
            await run.shot(cdp, "props_ravine_detour.png", { ground: SKY_COLORS });
          }
        },
      });
      if (s) {
        run.check(s.ghostHits.length === 0, `raycast hit broken props: ${s.ghostHits.join(", ")}`);
        run.check(!s.respawns.includes("no_progress") && !s.respawns.includes("stuck"),
          `kart got stuck: ${s.respawns.join(",")}`);
        if (v.breakAll) {
          run.check(s.broken.filter((b) => b === "wall").length >= 2, `expected >=2 broken walls, got ${s.broken.join(",")}`);
          run.check(s.broken.includes("bridge"), "bridge should be collapsed");
          run.check(s.bounces === 0, `player bounced ${s.bounces}x off broken walls`);
          run.check(s.minY < -1.6, `kart never entered the ravine under the collapsed bridge (min y ${s.minY})`);
        } else {
          run.check(s.playerSmash + s.bounces > 0, "control run: the wall lane never met the shortcut wall");
        }
      }
    } catch (e) {
      run.failures.push("fatal: " + e.message);
    } finally {
      run.errors = cdp.errors;
      run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
      await close();
    }
    runs.push(run);
  }
  return runs;
}

// T2.2 drive FX: drift tiers 1..3 (sparks), turbo flame and tier-3 fire shield after release.
// Drift right with Shift+D, then counter-steer (A) so the slide stays a wide arc on the road.
async function suiteFx(baseUrl, port) {
  const run = new Run("fx");
  const { cdp, close } = await launchChrome(port);
  try {
    await setViewport(cdp, 1280, 720);
    // solo, no roadside TNT barrels / loot: a bot ram, piston or barrel blast mid-arc
    // legitimately lifts the kart and ends the drift, which made this check flaky
    await cdp.send("Page.navigate", { url: baseUrl + "?bk_test=1&bk_event=atoll&bk_nohazards=1&bk_solo=1" });
    await run.step("race_start", () => waitBeacon(cdp, "race_start", 0, 60000));
    await waitCanvasVisible(cdp).catch(() => {});
    await run.step("go", () => waitBeacon(cdp, "go", 0, 20000));
    await key(cdp, "keyDown", "w", "KeyW", 87);
    await run.step("reach drift speed", () => waitFor(async () => {
      const s = await gameState(cdp); return s && s.speed > 22 ? { speed: +s.speed.toFixed(1) } : null;
    }, 8000, "speed > 22"));
    await key(cdp, "keyDown", "Shift", "ShiftLeft", 16);
    await key(cdp, "keyDown", "d", "KeyD", 68);
    await sleep(160);
    await key(cdp, "keyUp", "d", "KeyD", 68);
    await key(cdp, "keyDown", "a", "KeyA", 65); // counter-steer keeps a wide arc
    for (const tier of [1, 2, 3]) {
      const ok = await run.step(`drift tier ${tier}`, () => waitFor(async () => {
        const s = await gameState(cdp);
        if (s && !s.drifting && s.time > 3) throw new Error(`drift broke off at tier ${s.drift_tier} (speed ${s.speed.toFixed(1)})`);
        return s && s.drift_tier >= tier ? { tier: s.drift_tier } : null;
      }, 6000, `drift tier ${tier}`));
      if (ok) await run.shot(cdp, `fx_drift_tier${tier}.png`, { ground: SKY_COLORS });
    }
    await key(cdp, "keyUp", "a", "KeyA", 65);
    await key(cdp, "keyUp", "Shift", "ShiftLeft", 16);
    const rel = await run.step("release -> turbo + fire shield", () => waitFor(async () => {
      const s = await gameState(cdp);
      return s && s.boost > 0 && s.shield > 0 ? { boost: +s.boost.toFixed(2), boost_tier: s.boost_tier, shield: +s.shield.toFixed(2) } : null;
    }, 2000, "boost & shield"));
    if (rel) {
      run.check(rel.boost_tier === 3, `turbo after a tier-3 drift should be tier 3 (got ${rel.boost_tier})`);
      await sleep(150);
      await run.shot(cdp, "fx_turbo_fire_shield.png", { ground: SKY_COLORS });
    }
    await key(cdp, "keyUp", "w", "KeyW", 87);
  } catch (e) {
    run.failures.push("fatal: " + e.message);
  } finally {
    run.errors = cdp.errors;
    run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
    await close();
  }
  return run;
}

// T2.3 markers: arrows over shortcut walls at the start; meteor warning ring on the leader
async function suiteMarkers(baseUrl, port) {
  const run = new Run("markers");
  const { cdp, close } = await launchChrome(port);
  try {
    await setViewport(cdp, 1280, 720);
    await cdp.send("Page.navigate", { url: baseUrl + "?bk_test=1&bk_give=meteor" });
    await run.step("race_start", () => waitBeacon(cdp, "race_start", 0, 60000));
    await waitCanvasVisible(cdp).catch(() => {});
    await run.step("go", () => waitBeacon(cdp, "go", 0, 20000));
    await run.shot(cdp, "markers_shortcut_arrow.png", { ground: SKY_COLORS });
    const since = await beaconCount(cdp);
    await key(cdp, "keyDown", "w", "KeyW", 87);
    await tap(cdp, "e", "KeyE", 69);
    const w = await run.step("meteor warning ring", () => waitBeacon(cdp, "meteor_warning", since, 3000));
    if (w) {
      await sleep(500);
      await run.shot(cdp, "markers_meteor_ring.png", { ground: SKY_COLORS });
    }
    await run.step("meteor impact (explosion)", () => waitFor(async () => {
      const evs = await cdp.eval("window.__bk.events");
      return evs.some((e) => e.kind === "explosion" && e.weapon === "meteor");
    }, 4000, "meteor explosion beacon"));
    await key(cdp, "keyUp", "w", "KeyW", 87);
  } catch (e) {
    run.failures.push("fatal: " + e.message);
  } finally {
    run.errors = cdp.errors;
    run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
    await close();
  }
  return run;
}

// T2.4 audio: offline WAV checks (no clipping, seamless loops) + in-game engine/drift mixer
function readWav(file) {
  const b = fs.readFileSync(file);
  let off = 12, data = null, bits = 16, ch = 1;
  while (off < b.length - 8) {
    const id = b.toString("ascii", off, off + 4), len = b.readUInt32LE(off + 4);
    if (id === "fmt ") { ch = b.readUInt16LE(off + 10); bits = b.readUInt16LE(off + 22); }
    if (id === "data") { data = b.subarray(off + 8, off + 8 + len); break; }
    off += 8 + len + (len % 2);
  }
  if (!data || bits !== 16) return null;
  const n = data.length / 2 / ch, s = new Float32Array(n);
  for (let i = 0; i < n; i++) s[i] = data.readInt16LE(i * 2 * ch) / 32768;
  return s;
}

async function suiteAudio(baseUrl, port) {
  const run = new Run("audio");
  // Offline asset checks
  const sfxDir = path.join(ROOT, "assets", "sfx");
  for (const f of fs.readdirSync(sfxDir).filter((x) => x.endsWith(".wav"))) {
    const s = readWav(path.join(sfxDir, f));
    if (!s) continue;
    let peak = 0;
    for (const v of s) peak = Math.max(peak, Math.abs(v));
    run.check(peak < 0.995, `${f}: clipping (peak ${peak.toFixed(3)})`);
    if (/_loop\.wav$/.test(f)) {
      // seam: jump between last and first sample vs. typical sample-to-sample step
      let avg = 0;
      for (let i = 1; i < s.length; i++) avg += Math.abs(s[i] - s[i - 1]);
      avg /= s.length - 1;
      const seam = Math.abs(s[0] - s[s.length - 1]);
      console.log(`  info ${f}: peak ${peak.toFixed(2)}, seam ${seam.toFixed(3)} vs avg step ${avg.toFixed(3)}`);
      run.check(seam < avg * 4 + 0.02, `${f}: loop seam click (${seam.toFixed(3)} vs avg step ${avg.toFixed(3)})`);
    }
  }

  const { cdp, close } = await launchChrome(port);
  try {
    await setViewport(cdp, 1280, 720);
    await cdp.send("Page.navigate", { url: baseUrl + "?bk_test=1&bk_event=atoll" });
    await run.step("race_start", () => waitBeacon(cdp, "race_start", 0, 60000));
    await run.step("go", () => waitBeacon(cdp, "go", 0, 20000));
    const idle = await run.step("engine idle", () => waitFor(async () => {
      const s = await gameState(cdp);
      return s && s.eng_on && s.eng_gain > 0.12 ? { pitch: +s.eng_pitch.toFixed(2), gain: +s.eng_gain.toFixed(2) } : null;
    }, 3000, "engine loop running"));
    if (idle) run.check(idle.pitch < 0.9, `idle pitch should be ~0.75 (got ${idle.pitch})`);
    await key(cdp, "keyDown", "w", "KeyW", 87);
    const fast = await run.step("engine pitch follows speed", () => waitFor(async () => {
      const s = await gameState(cdp);
      return s && s.speed > 25 && s.eng_pitch > 1.2 ? { speed: +s.speed.toFixed(1), pitch: +s.eng_pitch.toFixed(2) } : null;
    }, 6000, "pitch > 1.2 at speed"));
    if (fast) run.check(fast.pitch <= 1.65, `pitch above 1.65 (${fast.pitch})`);
    await key(cdp, "keyDown", "Shift", "ShiftLeft", 16);
    await key(cdp, "keyDown", "d", "KeyD", 68);
    await sleep(160);
    await key(cdp, "keyUp", "d", "KeyD", 68);
    await key(cdp, "keyDown", "a", "KeyA", 65);
    await run.step("drift squeal fades in", () => waitFor(async () => {
      const s = await gameState(cdp);
      return s && s.drifting && s.drift_gain > 0.2 ? { drift_gain: +s.drift_gain.toFixed(2) } : null;
    }, 3000, "drift loop gain > 0.2"));
    await key(cdp, "keyUp", "a", "KeyA", 65);
    await key(cdp, "keyUp", "Shift", "ShiftLeft", 16);
    await run.step("drift squeal stops after release", () => waitFor(async () => {
      const s = await gameState(cdp); return s && !s.drifting && s.drift_gain < 0.03;
    }, 2000, "drift loop silent"));
    const since = await beaconCount(cdp);
    await tap(cdp, "Escape", "Escape", 27);
    await waitBeacon(cdp, "pause", since, 3000, (e) => e.paused === true);
    // the race stops updating while paused, but the audio mixer keeps fading -> read it via state
    await run.step("pause silences engine", () => waitFor(async () => {
      const s = await gameState(cdp); return s && s.eng_gain < 0.02 ? { gain: +s.eng_gain.toFixed(3) } : null;
    }, 1500, "engine gain ~0 while paused"));
    await tap(cdp, "Escape", "Escape", 27);
    await run.step("resume restores engine", () => waitFor(async () => {
      const s = await gameState(cdp); return s && s.eng_gain > 0.15;
    }, 2000, "engine gain back"));
    await key(cdp, "keyUp", "w", "KeyW", 87);
  } catch (e) {
    run.failures.push("fatal: " + e.message);
  } finally {
    run.errors = cdp.errors;
    run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
    await close();
  }
  return run;
}

// T3.1 gadget feedback: incoming torpedo banner + blast flash; roadside loot burst & pickup
async function suiteGadgets(baseUrl, port) {
  const runs = [];
  {
    const run = new Run("gadgets:incoming");
    const { cdp, close } = await launchChrome(port);
    try {
      await setViewport(cdp, 1280, 720);
      await cdp.send("Page.navigate", { url: baseUrl + "?bk_test=1&bk_event=atoll&bk_incoming=torpedo&bk_nohazards=1" }); // no roadside barrels/crates in the torpedo path
      await run.step("race_start", () => waitBeacon(cdp, "race_start", 0, 60000));
      await run.step("go", () => waitBeacon(cdp, "go", 0, 20000));
      // the portal loader overlay (remote Playgama Bridge v2) fades 2-3 s after GO; the QA torpedo
      // launches 4 s (game time) after GO
      await waitCanvasVisible(cdp, 10000).catch(() => {});
      const inc = await run.step("incoming torpedo warning", () => waitFor(async () => {
        const s = await gameState(cdp); return s && s.incoming === "torpedo" ? { dist: +s.incoming_dist.toFixed(1) } : null;
      }, 10000, "state.incoming == torpedo"));
      if (inc) await run.shot(cdp, "gadgets_incoming_torpedo.png", { ground: SKY_COLORS });
      const hit = await run.step("torpedo hits -> blast + flash", () => waitFor(async () => {
        const s = await gameState(cdp);
        const evs = await cdp.eval("window.__bk.events");
        return s && s.flash > 0.1 && evs.some((e) => e.kind === "explosion" && e.weapon === "torpedo") ? { flash: +s.flash.toFixed(2) } : null;
      }, 5000, "explosion + screen flash"));
      if (hit) await run.shot(cdp, "gadgets_blast_flash.png");
      await run.step("warning cleared after impact", () => waitFor(async () => {
        const s = await gameState(cdp); return s && s.incoming === "";
      }, 2000, "no incoming"));
    } catch (e) {
      run.failures.push("fatal: " + e.message);
    } finally {
      run.errors = cdp.errors;
      run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
      await close();
    }
    runs.push(run);
  }
  {
    const run = new Run("gadgets:loot");
    const { cdp, close } = await launchChrome(port);
    try {
      await setViewport(cdp, 1280, 720);
      const s = await driveEvent(cdp, run, baseUrl, { id: "atoll", mode: "cup", track: "atoll" }, {
        laps: 1, lane: -5, speed: 2,
        onState: async (st, w) => {
          if (st.looted > 0 && !w.shotsTaken.has("loot")) {
            w.shotsTaken.add("loot");
            await run.shot(cdp, "gadgets_loot_pickup.png", { ground: SKY_COLORS });
          }
        },
      });
      if (s) {
        const evs = run.beacons = (await cdp.eval("window.__bk.events").catch(() => [])) || [];
        const byPlayer = evs.filter((e) => e.kind === "loot_break" && e.by_player).length;
        console.log(`  info loot broken by player: ${byPlayer}`);
        // the autopilot cuts corners between checkpoints, so it only crosses some loot spots
        run.check(byPlayer >= 1, `player should burst roadside loot on its lane (got ${byPlayer})`);
        run.check(run.shots.some((x) => /loot_pickup/.test(x)), "no loot block was collected");
      }
    } catch (e) {
      run.failures.push("fatal: " + e.message);
    } finally {
      run.errors = cdp.errors;
      run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
      await close();
    }
    runs.push(run);
  }
  return runs;
}

// T3.3 Boss Duel: phase-2 start, traps / telegraphed ram dash, win -> trophy -> RAM preset
async function suiteBoss(baseUrl, port) {
  const run = new Run("boss");
  const { cdp, close } = await launchChrome(port);
  try {
    await setViewport(cdp, 1280, 720);
    const s = await driveEvent(cdp, run, baseUrl, { id: "boss", mode: "boss" }, {
      speed: 2, extra: { bk_boss_hits: "1" },
      onState: async (st, w) => {
        if (st.boss_windup && !w.shotsTaken.has("windup")) {
          w.shotsTaken.add("windup");
          await run.shot(cdp, "boss_ram_windup.png", { ground: SKY_COLORS });
        }
      },
    });
    const evs = (await cdp.eval("window.__bk.events").catch(() => [])) || [];
    const traps = evs.filter((e) => e.kind === "boss_trap").length;
    const dashes = evs.filter((e) => e.kind === "boss_dash").length;
    const phases = evs.filter((e) => e.kind === "boss_phase").map((e) => e.phase);
    console.log(`  info boss traps=${traps} dashes=${dashes} phases=${phases.join(",")}`);
    run.check(phases.includes(2), "boss should start in phase 2 (bk_boss_hits=1)");
    run.check(traps + dashes > 0, "boss never attacked (no trap, no ram dash)");
    if (s && s.rank === 1) {
      run.check(evs.some((e) => e.kind === "trophy"), "first boss win must grant the trophy");
      // driveEvent already went back to the garage: the RAM preset button is now available
      await sleep(400);
      const since = await beaconCount(cdp);
      await clickVirtual(cdp, 1740, 580 - 245);
      const pr = await run.step("apply trophy RAM preset", () => waitBeacon(cdp, "preset", since, 4000, (e) => e.id === "ram"));
      if (pr) run.check(pr.blocks >= 15, `RAM preset placed ${pr.blocks} blocks`);
      await sleep(400);
      await run.shot(cdp, "boss_trophy_ram_garage.png");
    }
  } catch (e) {
    run.failures.push("fatal: " + e.message);
  } finally {
    run.errors = cdp.errors;
    run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
    await close();
  }
  return run;
}

// T4.2 first 60 seconds: instant race -> finish -> garage pulses the gifted Slime block ->
// pick it, place it -> RACE! pulses -> next race starts, onboarding marked done
async function suiteOnboarding(baseUrl, port) {
  const run = new Run("onboarding");
  const { cdp, close } = await launchChrome(port);
  try {
    await setViewport(cdp, 1280, 720);
    const s = await driveEvent(cdp, run, baseUrl, { id: "intro", mode: "cup", track: "atoll" }, {});
    const boot = (run.steps.find((x) => /race_start/.test(x.label)) || {}).ms;
    console.log(`  info zero-friction start: race_start ${boot} ms after navigation`);
    run.check(boot !== undefined && boot < 15000, `first race should start right away (${boot} ms)`);
    if (s) {
      await run.step("garage pulses the Slime gift", () => waitBeacon(cdp, "onboard", 0, 3000, (e) => e.stage === "slime"));
      const g = await cdp.eval("window.__bk.events.filter(e=>e.kind==='garage').pop()");
      run.check(g && g.slime >= 6, `race-1 gift should give >= 6 slime (got ${g && g.slime})`);
      await sleep(300);
      await run.shot(cdp, "onboarding_1_slime_pulse.png");
      await clickVirtual(cdp, 960, 100); // palette: slime slot (4th of 7, centred)
      await sleep(300);
      let placed = null;
      for (const [hx, hy] of [[560, 420], [720, 420], [600, 450], [640, 330], [700, 380]]) {
        const s0 = await beaconCount(cdp);
        await cdp.send("Input.dispatchMouseEvent", { type: "mouseMoved", x: hx, y: hy });
        const g = await waitBeacon(cdp, "ghost", s0, 800, (e) => e.valid === true).catch(() => null);
        if (!g) continue;
        await cdp.send("Input.dispatchMouseEvent", { type: "mousePressed", x: hx, y: hy, button: "left", clickCount: 1 });
        await sleep(60);
        await cdp.send("Input.dispatchMouseEvent", { type: "mouseReleased", x: hx, y: hy, button: "left", clickCount: 1 });
        placed = await waitBeacon(cdp, "place", s0, 1500).catch(() => null);
        if (placed) break;
      }
      run.check(placed && placed.sub === "slime", `slime block should be placed (got ${placed && placed.sub})`);
      await run.step("RACE! button pulses next", () => waitBeacon(cdp, "onboard", 0, 3000, (e) => e.stage === "race"));
      await sleep(300);
      await run.shot(cdp, "onboarding_2_race_pulse.png");
      const since = await beaconCount(cdp);
      await clickVirtual(cdp, 960 + 720, 1020);
      await run.step("onboarding done -> race 2", async () => {
        await waitBeacon(cdp, "onboard", since, 3000, (e) => e.stage === "done");
        return waitBeacon(cdp, "race_start", since, 10000);
      });
    }
  } catch (e) {
    run.failures.push("fatal: " + e.message);
  } finally {
    run.errors = cdp.errors;
    run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
    await close();
  }
  return run;
}

// T4.3 adaptive UI: HUD corner groups hug the real screen edges on 16:9, 21:9, 4:3 and a phone
// in landscape (with emulated notch safe-area when the CDP build supports it); garage panels too.
async function suiteLayout(baseUrl, port) {
  const run = new Run("layout");
  const { cdp, close } = await launchChrome(port);
  const VIEWS = [
    { name: "16x9", w: 1280, h: 720 },
    { name: "21x9", w: 2560, h: 1080 },
    { name: "4x3", w: 1024, h: 768 },
    { name: "phone", w: 844, h: 390, mobile: true, dpr: 2, safe: { top: 0, left: 47, bottom: 21, right: 47 } },
  ];
  try {
    await setViewport(cdp, 640, 360); // start elsewhere so every view below is a real resize
    await cdp.send("Page.navigate", { url: baseUrl + "?bk_test=1" + (arg("nopin", "") ? "&bk_nopin=1" : "") });
    await run.step("race_start", () => waitBeacon(cdp, "race_start", 0, 60000));
    await waitCanvasVisible(cdp).catch(() => {});
    for (const v of VIEWS) {
      const since = await beaconCount(cdp);
      let safeOk = false;
      if (v.safe) {
        safeOk = await cdp.send("Emulation.setSafeAreaInsetsOverride", { insets: v.safe }).then(() => true).catch(() => false);
      }
      await setViewport(cdp, v.w, v.h, !!v.mobile, v.dpr || 1);
      const L = await run.step(`${v.name}: layout beacon`, () => waitBeacon(cdp, "layout", since, 4000));
      if (!L) continue;
      await sleep(300);
      await run.shot(cdp, `layout_${v.name}_race.png`, { ground: SKY_COLORS });
      const r = (x) => +x.toFixed(3);
      console.log(`  info ${v.name}: ex=${L.ex.toFixed(0)} ey=${L.ey.toFixed(0)} safeL=${L.safe_l.toFixed(0)} rank@${r(L.tl_x)},${r(L.tl_y)} pause@${r(L.pause_x)} touchL@${r(L.touch_l_x)} drift@${r(L.drift_x)} bottom@${r(L.bottom_y)}${v.safe ? " safe-area emu " + (safeOk ? "on" : "unsupported") : ""}`);
      // rank panel centre within ~200 virtual px of the left edge, pause button near the right edge
      const s = Math.min(v.w / VW, v.h / VH) * (v.dpr || 1);
      const W = v.w * (v.dpr || 1), H = v.h * (v.dpr || 1);
      const leftPx = L.tl_x * W, rightGap = W - L.pause_x * W, topGap = H - L.tl_y * H;
      run.check(leftPx < 260 * s + (L.safe_l || 0) * s, `${v.name}: rank panel not at the left edge (${leftPx.toFixed(0)} px)`);
      run.check(rightGap < 120 * s + (L.safe_r || 0) * s, `${v.name}: pause button not at the right edge (gap ${rightGap.toFixed(0)} px)`);
      run.check(topGap < 140 * s, `${v.name}: top HUD not at the top edge (gap ${topGap.toFixed(0)} px)`);
      run.check(L.bottom_y * H < 140 * s, `${v.name}: speed panel not at the bottom edge`);
      if (v.safe && safeOk) run.check(L.safe_l > 0, `${v.name}: safe-area insets were not applied`);
    }
    await cdp.send("Emulation.setSafeAreaInsetsOverride", { insets: {} }).catch(() => {});
  } catch (e) {
    run.failures.push("fatal: " + e.message);
  } finally {
    run.errors = cdp.errors;
    run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
    await close();
  }
  return run;
}

// Perf probe: real frames per second (requestAnimationFrame) and race seconds per real second,
// in the garage, on the grid and while driving. --only atoll,canyon,... picks the tracks.
async function suitePerf(baseUrl, port) {
  const runs = [];
  const tracks = ONLY.length ? ONLY : ["atoll"];
  for (const tr of tracks) {
    const run = new Run("perf_" + tr);
    const { cdp, close } = await launchChrome(port);
    try {
      const [vw, vh] = (arg("vp", "1280x720")).split("x").map(Number);
      await setViewport(cdp, vw, vh);
      await cdp.send("Page.navigate", { url: baseUrl + `?bk_test=1&bk_event=${tr}` + (arg("extra", "") ? "&" + arg("extra", "") : "") });
      await run.step("race_start", () => waitBeacon(cdp, "race_start", 0, 60000));
      // grid: same camera every run (countdown), comparable between builds
      await cdp.eval("window.__pg={n:0,t0:performance.now(),on:true};(function f(){if(!window.__pg.on)return;window.__pg.n++;requestAnimationFrame(f);})()");
      await run.step("go", () => waitBeacon(cdp, "go", 0, 30000));
      const g = await cdp.eval("(function(){var p=window.__pg;p.on=false;return {n:p.n,ms:performance.now()-p.t0};})()");
      const gmsg = `grid: ${(g.n / (g.ms / 1000)).toFixed(1)} fps (${g.n} frames)`;
      console.log("   " + gmsg);
      (run.summaries = run.summaries || []).push(gmsg);
      await key(cdp, "keyDown", "w", "KeyW", 87);
      await sleep(1500);
      const measure = async (label) => {
        await cdp.eval("window.__pf={n:0,t0:performance.now(),on:true};(function f(){if(!window.__pf.on)return;window.__pf.n++;requestAnimationFrame(f);})()");
        await cdp.send("Performance.enable").catch(() => {});
        const pm = async () => Object.fromEntries(((await cdp.send("Performance.getMetrics").catch(() => ({ metrics: [] }))).metrics || []).map((m) => [m.name, m.value]));
        const m0 = await pm();
        const s0 = await gameState(cdp);
        const t0 = Date.now();
        await sleep(4000);
        const r = await cdp.eval("(function(){var p=window.__pf;p.on=false;return {n:p.n,ms:performance.now()-p.t0};})()");
        const s1 = await gameState(cdp);
        const real = (Date.now() - t0) / 1000;
        const fps = r.n / (r.ms / 1000);
        const ratio = s0 && s1 ? (s1.time - s0.time) / real : 0;
        const m1 = await pm();
        const cpu = (k) => ((m1[k] || 0) - (m0[k] || 0)) / real;
        const msg = `${label}: ${fps.toFixed(1)} fps, race ${ratio.toFixed(2)} s/s, speed ${s1 ? s1.speed.toFixed(1) : "?"}, main-thread script ${(cpu("ScriptDuration") * 100).toFixed(0)}% task ${(cpu("TaskDuration") * 100).toFixed(0)}%, 3D scale ${await cdp.eval("window.__bk_res")}`;
        console.log("   " + msg);
        (run.summaries = run.summaries || []).push(msg);
      };
      await measure("driving");
      await run.shot(cdp, `perf_${tr}.png`);
      await key(cdp, "keyUp", "w", "KeyW", 87);
    } catch (e) {
      run.failures.push("fatal: " + e.message);
    } finally {
      run.errors = cdp.errors;
      run.beacons = [];
      await close();
    }
    runs.push(run);
  }
  return runs;
}

// Debug probe for one scenario: polls window.__bk.state every 50 ms for N seconds after GO
async function suiteProbe(baseUrl, port) {
  const run = new Run("probe");
  const { cdp, close } = await launchChrome(port);
  try {
    await setViewport(cdp, 1280, 720);
    await cdp.send("Page.navigate", { url: baseUrl + "?bk_test=1&" + arg("extra", "bk_event=atoll") });
    await run.step("race_start", () => waitBeacon(cdp, "race_start", 0, 60000));
    console.log("   top element:", await cdp.eval("(function(){var e=document.elementFromPoint(innerWidth/2,innerHeight/2);if(!e)return 'none';var p=e;var chain=[];while(p&&chain.length<6){chain.push(p.tagName+'#'+(p.id||'')+'.'+(typeof p.className==='string'?p.className:''));p=p.parentElement;}return chain.join(' < ');})()"));
    if (arg("js", "")) console.log("   js:", JSON.stringify(await cdp.eval(arg("js", ""))));
    await run.step("go", () => waitBeacon(cdp, "go", 0, 30000));
    const keys = arg("keys", "time,incoming,incoming_dist,flash,speed").split(",");
    const t0 = Date.now();
    let last = "";
    while (Date.now() - t0 < +arg("secs", "4") * 1000) {
      const s = await gameState(cdp);
      const ov = await cdp.eval("!!document.getElementById('loading-overlay')");
      const line = (s ? keys.map((k) => `${k}=${typeof s[k] === "number" ? s[k].toFixed(2) : s[k]}`).join(" ") : "no state") + ` overlay=${ov}`;
      if (line !== last) console.log(`   +${Date.now() - t0}ms ${line}`);
      last = line;
      await sleep(50);
    }
  } catch (e) {
    run.failures.push("fatal: " + e.message);
  } finally {
    run.errors = cdp.errors;
    run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
    await close();
  }
  return run;
}

// Race logic: rocket start (pedal in the last 0.9 s of the countdown), WRONG WAY when
// reversing against the track, then an autopilot race: FINISH outro -> results with time/best
async function suiteRace(baseUrl, port) {
  const runs = [];
  {
    const run = new Run("race:start");
    const { cdp, close } = await launchChrome(port);
    try {
      await setViewport(cdp, 1280, 720);
      await cdp.send("Page.navigate", { url: baseUrl + "?bk_test=1&bk_event=atoll&bk_nohazards=1" });
      await run.step("race_start", () => waitBeacon(cdp, "race_start", 0, 60000));
      await run.step("countdown window", () => waitFor(async () => {
        const s = await gameState(cdp);
        return s && s.countdown > 0.1 && s.countdown < 0.6 ? { cd: +s.countdown.toFixed(2) } : null;
      }, 20000, "countdown in the rocket window"));
      await key(cdp, "keyDown", "w", "KeyW", 87);
      await run.step("rocket start", () => waitBeacon(cdp, "rocket_start", 0, 4000));
      await sleep(1800);
      await key(cdp, "keyUp", "w", "KeyW", 87);
      await waitCanvasVisible(cdp, 10000).catch(() => {});
      await key(cdp, "keyDown", "s", "KeyS", 83);
      const ww = await run.step("wrong way banner", () => waitBeacon(cdp, "wrong_way", 0, 12000));
      if (ww) {
        await sleep(300);
        await run.shot(cdp, "race_wrong_way.png", { ground: SKY_COLORS });
      }
      await key(cdp, "keyUp", "s", "KeyS", 83);
      const st = await gameState(cdp);
      run.check(st && st.banner === "wrong_way", `banner should still read WRONG WAY (got ${st && st.banner})`);
    } catch (e) {
      run.failures.push("fatal: " + e.message);
    } finally {
      run.errors = cdp.errors;
      run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
      await close();
    }
    runs.push(run);
  }
  {
    const run = new Run("race:finish");
    const { cdp, close } = await launchChrome(port);
    try {
      await setViewport(cdp, 1280, 720);
      let outroShot = false;
      const s = await driveEvent(cdp, run, baseUrl, { id: "atoll", mode: "cup", track: "atoll" }, {
        laps: 2, speed: 2,
        onFinish: async () => {
          const st = await gameState(cdp);
          outroShot = !!(st && st.outro);
          if (outroShot) await run.shot(cdp, "race_finish_outro.png", { ground: SKY_COLORS });
        },
      });
      run.check(outroShot, "no finish outro after crossing the line (results came up at once)");
      if (s) console.log(`  info finish rank=${s.rank} time=${s.gameTime} slipstreams=${s.slipstreams}`);
    } catch (e) {
      run.failures.push("fatal: " + e.message);
    } finally {
      run.errors = cdp.errors;
      run.beacons = (await cdp.eval("window.__bk ? window.__bk.events : []").catch(() => [])) || [];
      await close();
    }
    runs.push(run);
  }
  return runs;
}

const SUITES = { race: suiteRace, quick: suiteQuick, props: suiteProps, full: suiteFull, fx: suiteFx, markers: suiteMarkers, audio: suiteAudio, gadgets: suiteGadgets, boss: suiteBoss, onboarding: suiteOnboarding, layout: suiteLayout, perf: suitePerf, probe: suiteProbe };

async function main() {
  if (!fs.existsSync(path.join(BUNDLE_DIR, "index.html"))) {
    console.error("Bundle not found:", BUNDLE_DIR, "\nBuild first: node tools/build_web.js");
    process.exit(2);
  }
  const suite = SUITES[SUITE];
  if (!suite) { console.error("Unknown suite:", SUITE, "available:", Object.keys(SUITES).join(", ")); process.exit(2); }
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const { srv, url } = await startServer();
  console.log(`Suite "${SUITE}" on ${url}`);
  let runs = [];
  try {
    const res = await suite(url, 9231);
    runs = Array.isArray(res) ? res : [res];
  } finally {
    srv.close();
  }

  let failed = 0;
  const report = { suite: SUITE, when: new Date().toISOString(), runs: [] };
  for (const r of runs) {
    const errs = r.errors || [];
    if (errs.length) r.failures.push(`${errs.length} console error(s)`);
    report.runs.push({ name: r.name, ok: r.failures.length === 0, failures: r.failures, summaries: r.summaries || [], steps: r.steps, shots: r.shots, errors: errs, beacons: r.beacons });
    console.log(`\n[${r.name}] ${r.failures.length === 0 ? "PASS" : "FAIL"}`);
    for (const f of r.failures) console.log("   - " + f);
    for (const e of errs) console.log("   ERR: " + e);
    if (r.failures.length) failed++;
  }
  fs.writeFileSync(path.join(OUT_DIR, `report_${SUITE}.json`), JSON.stringify(report, null, 2));
  const totalErrors = runs.reduce((a, r) => a + (r.errors || []).length, 0);
  console.log(`\n=== ERRORS COUNT: ${totalErrors} === RUNS: ${runs.length - failed}/${runs.length} passed ===`);
  process.exitCode = failed ? 1 : 0;
}

main().catch((e) => {
  console.error("Smoke test crashed:", e);
  process.exit(1);
});
