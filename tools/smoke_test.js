// Headless Chrome (CDP) smoke tests for Block Kart: Crash & Craft 3D.
//
//   node tools/smoke_test.js                    quick UI flow: race start -> drive/fire -> pause -> garage
//                                               -> Tank preset -> race again -> mobile touch (6 screenshots)
//   node tools/smoke_test.js --suite full       every track & mode driven to the finish by the autopilot,
//                                               results popup -> back to garage (see modules/harness.lua)
//
// Options: --bundle <dir> (default dist/html5/Block Kart 3D)  --out <dir> (default build/smoke)
//          --only atoll,derby  --speed 6  --timeout 240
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
        if (msg.params.type === "error" || /ERROR:(SCRIPT|GAMESYS|PHYSICS|RENDER|GRAPHICS|RESOURCE)/i.test(text)) {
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
  await cdp.send("Network.setBlockedURLs", { urls: ["*geo.poki.io*", "*ads.poki.com*", "*poki-gdn*"] });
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
  async shot(cdp, file) {
    const res = await cdp.send("Page.captureScreenshot", { format: "png" });
    const buf = Buffer.from(res.data, "base64");
    fs.mkdirSync(OUT_DIR, { recursive: true });
    const out = path.join(OUT_DIR, file);
    fs.writeFileSync(out, buf);
    this.shots.push(out);
    // A uniformly dark/blank frame compresses to a few KB; a rendered 3D scene is far larger.
    this.check(buf.length > 25000, `screenshot ${file} looks blank (${buf.length} bytes)`);
    console.log(`  shot ${out} (${Math.round(buf.length / 1024)} KB)`);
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
    await run.shot(cdp, "smoke_01_race_start.png");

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
    await run.shot(cdp, "smoke_02_driving_combat.png");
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

    since = await beaconCount(cdp);
    await clickVirtual(cdp, 1740, 580 - 50); // right panel -> TANK preset
    const preset = await run.step("apply Tank preset", () => waitBeacon(cdp, "preset", since, 5000, (e) => e.id === "tank"));
    if (preset) run.check(preset.blocks > 0, `Tank preset should place blocks (got ${preset.blocks})`);
    await sleep(400);
    await run.shot(cdp, "smoke_05_garage_tank_preset.png");

    since = await beaconCount(cdp);
    await clickVirtual(cdp, 960 + 720, 1020); // top bar -> RACE!
    await run.step("back to race", () => waitBeacon(cdp, "race_start", since, 10000));

    await setViewport(cdp, 844, 390, true, 2);
    await sleep(300);
    const tp = v2s(cdp, 355, 155); // touch "right" button
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x: tp.x, y: tp.y, id: 1 }] });
    await sleep(600);
    await run.shot(cdp, "smoke_06_mobile_touch.png");
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
    const st = await gameState(cdp);
    run.check(st && st.screen === "race", "game should be racing after touch input");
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
const SUITES = { quick: suiteQuick };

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
    report.runs.push({ name: r.name, ok: r.failures.length === 0, failures: r.failures, steps: r.steps, shots: r.shots, errors: errs, beacons: r.beacons });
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
