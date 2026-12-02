// Headless Chrome CDP smoke test & screenshot capture for Block Kart: Crash & Craft 3D
const http = require("http");
const fs = require("fs");
const path = require("path");
const { spawn } = require("child_process");

const ROOT = path.resolve(__dirname, "..");
const BUNDLE_DIR = path.join(ROOT, "dist", "html5", "Block Kart 3D");
const OUT_DIR = process.argv[2] || path.join(ROOT, "build", "smoke");
const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

const MIME = {
  ".html": "text/html",
  ".js": "application/javascript",
  ".wasm": "application/wasm",
  ".json": "application/json",
  ".arcd": "application/octet-stream",
  ".arci": "application/octet-stream",
  ".dmanifest": "application/octet-stream",
  ".projectc": "application/octet-stream",
  ".png": "image/png",
};

function startServer() {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const urlPath = (req.url || "/").split("?")[0];
      let rel = urlPath === "/" ? "index.html" : urlPath.replace(/^\/+/, "");
      let full = path.join(BUNDLE_DIR, rel);
      if (!fs.existsSync(full) || fs.statSync(full).isDirectory()) {
        res.writeHead(404);
        res.end("Not found");
        return;
      }
      const ext = path.extname(full).toLowerCase();
      res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream" });
      fs.createReadStream(full).pipe(res);
    });
    srv.listen(0, "127.0.0.1", () => {
      const addr = srv.address();
      resolve({ srv, url: `http://127.0.0.1:${addr.port}/` });
    });
  });
}

class CDP {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 1;
    this.pending = new Map();
    this.logs = [];
    this.errors = [];
    this.ready = new Promise((res, rej) => {
      this.ws.onopen = res;
      this.ws.onerror = rej;
    });
    this.ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { res, rej } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) rej(new Error(msg.error.message));
        else res(msg.result);
      } else if (msg.method === "Runtime.consoleAPICalled") {
        const text = (msg.params.args || []).map((a) => a.value ?? a.description ?? "").join(" ");
        this.logs.push(`[${msg.params.type}] ${text}`);
        if (msg.params.type === "error" || /ERROR:(SCRIPT|GAMESYS|PHYSICS|RENDER)/i.test(text)) {
          this.errors.push(text);
        }
      } else if (msg.method === "Runtime.exceptionThrown") {
        const ex = msg.params.exceptionDetails;
        const txt = (ex?.text || "Exception") + " :: " + (ex?.exception?.description || ex?.exception?.value || "");
        this.errors.push(txt);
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
  close() {
    this.ws.close();
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function key(cdp, type, keyName, code, vk) {
  await cdp.send("Input.dispatchKeyEvent", {
    type,
    key: keyName,
    code,
    windowsVirtualKeyCode: vk,
    nativeVirtualKeyCode: vk,
  });
}

async function click(cdp, x, y) {
  await cdp.send("Input.dispatchMouseEvent", { type: "mouseMoved", x, y });
  await cdp.send("Input.dispatchMouseEvent", { type: "mousePressed", x, y, button: "left", clickCount: 1 });
  await sleep(60);
  await cdp.send("Input.dispatchMouseEvent", { type: "mouseReleased", x, y, button: "left", clickCount: 1 });
}

async function shot(cdp, filename) {
  const res = await cdp.send("Page.captureScreenshot", { format: "png" });
  const out = path.join(OUT_DIR, filename);
  fs.mkdirSync(OUT_DIR, { recursive: true });
  fs.writeFileSync(out, Buffer.from(res.data, "base64"));
  console.log("Saved screenshot:", out);
}

async function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const { srv, url } = await startServer();
  const userData = path.join(ROOT, "build", "chrome_profile_" + Date.now());
  fs.mkdirSync(userData, { recursive: true });

  const port = 9231;
  const proc = spawn(CHROME, [
    "--headless=new",
    "--no-sandbox",
    "--disable-gpu-sandbox",
    "--enable-webgl",
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${userData}`,
    "--window-size=1280,720",
    "about:blank",
  ], { stdio: "ignore" });

  let cdp = null;
  try {
    let targets = null;
    for (let i = 0; i < 40; i++) {
      try {
        const r = await fetch(`http://127.0.0.1:${port}/json`);
        targets = await r.json();
        if (targets && targets.length > 0) break;
      } catch (_) {}
      await sleep(200);
    }
    if (!targets || !targets[0]) throw new Error("CDP targets not ready");
    cdp = new CDP(targets[0].webSocketDebuggerUrl);
    await cdp.ready;
    await cdp.send("Page.enable");
    await cdp.send("Runtime.enable");
    await cdp.send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });

    await cdp.send("Page.navigate", { url });
    // Wait for WASM boot and Race 1 start
    await sleep(5000);
    await click(cdp, 640, 360); // focus canvas
    await sleep(1200);
    await shot(cdp, "smoke_01_race_start.png");

    // Drive forward into Item Box & Drift!
    await key(cdp, "keyDown", "w", "KeyW", 87);
    await sleep(2600);
    await key(cdp, "keyDown", "d", "KeyD", 68);
    await key(cdp, "keyDown", "Shift", "ShiftLeft", 16);
    await sleep(1300);
    await key(cdp, "keyUp", "d", "KeyD", 68);
    await key(cdp, "keyUp", "Shift", "ShiftLeft", 16);
    await key(cdp, "keyDown", "e", "KeyE", 69); // fire Creeper Torpedo!
    await sleep(100);
    await key(cdp, "keyUp", "e", "KeyE", 69);
    await sleep(800);
    await shot(cdp, "smoke_02_driving_combat.png");
    await key(cdp, "keyUp", "w", "KeyW", 87);

    // Pause -> Open Garage (Pause modal Garage button is at virtual (960, 540-135=405) -> screen Y = (1080-405)/1080*720 = 450)
    await key(cdp, "keyDown", "Escape", "Escape", 27);
    await sleep(100);
    await key(cdp, "keyUp", "Escape", "Escape", 27);
    await sleep(500);
    await shot(cdp, "smoke_03_pause_menu.png");

    await click(cdp, 640, 450); // GARAGE button
    await sleep(1000);
    await shot(cdp, "smoke_04_garage_workbench.png");

    // Click TANK preset on right panel: virtual (1740, 580-50=530) -> screen X = 1740/1920*1280 = 1160, Y = (1080-530)/1080*720 = 366
    await click(cdp, 1160, 366);
    await sleep(600);
    await shot(cdp, "smoke_05_garage_tank_preset.png");

    // Click RACE! button at top-right: virtual (960+720=1680, 1020) -> screen X = 1120, Y = 40
    await click(cdp, 1120, 40);
    await sleep(1200);

    // Emulate Mobile Touch viewport & tap right touch button
    await cdp.send("Emulation.setDeviceMetricsOverride", { width: 844, height: 390, deviceScaleFactor: 2, mobile: true });
    await cdp.send("Emulation.setTouchEmulationEnabled", { enabled: true });
    await cdp.send("Input.dispatchTouchEvent", {
      type: "touchStart",
      touchPoints: [{ x: 156, y: 334, id: 1 }],
    });
    await sleep(600);
    await shot(cdp, "smoke_06_mobile_touch.png");
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });

    console.log("\n=== CONSOLE LOGS (ALL) ===");
    for (const l of cdp.logs) console.log(l);
    console.log("\n=== ERRORS COUNT:", cdp.errors.length, "===");
    for (const e of cdp.errors) console.error("ERR:", e);
    if (cdp.errors.length > 0) process.exitCode = 1;
  } finally {
    if (cdp) cdp.close();
    proc.kill("SIGKILL");
    srv.close();
    await sleep(300);
    try { fs.rmSync(userData, { recursive: true, force: true }); } catch (_) {}
  }
}

main().catch((e) => {
  console.error("Smoke test failed:", e);
  process.exit(1);
});
