// Release HTML5 builds for the portals, without Python:
//   node tools/build_release.js --target poki     -> dist/html5_poki/...   + poki.zip
//   node tools/build_release.js --target bridge   -> dist/html5_bridge/... + web_bridge_release.zip
// game.project is switched to the target's template + SDK dependency for the build and ALWAYS
// restored afterwards. The zip has index.html at its root, forward-slash entry names, and must
// stay under the 8 MB portal budget.
const fs = require("fs");
const path = require("path");
const zlib = require("zlib");
const { spawnSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..");
const DEFOLD = process.env.DEFOLD_PACKAGES || "C:/Program Files (x86)/Defold/packages";
const GAME_PROJECT = path.join(ROOT, "game.project");
const MAX_ZIP_MB = 8;

const COMMON_DEPS = [
  "https://github.com/Insality/defold-event/archive/refs/tags/21.zip",
  "https://github.com/Insality/druid/archive/refs/tags/1.3.0.zip",
];
const TARGETS = {
  poki: {
    template: "/res/web/poki_template.html",
    dep: "https://github.com/defold/extension-poki-sdk/archive/3e0c3296e6c4a27b99387d9c54d06626daa94b89.zip",
    out: "dist/html5_poki", zip: "poki.zip",
    must: ["poki-sdk", "PokiSDK.init", "dmloader.js", "canvas-container"],
    mustNot: ["playgama-bridge.js"],
  },
  bridge: {
    template: "/res/web/engine_template.html",
    dep: "https://github.com/playgama/bridge-defold/archive/refs/tags/v2.4.0.zip",
    out: "dist/html5_bridge", zip: "web_bridge_release.zip",
    must: ["playgama-bridge.js", "dmloader.js", "canvas-container"],
    mustNot: [],
  },
};

function arg(name, def) {
  const i = process.argv.indexOf("--" + name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : def;
}

function configureProject(src, t) {
  let out = src.replace(/^htmlfile\s*=.*$/m, `htmlfile = ${t.template}`);
  out = out.replace(/^dependencies#\d+\s*=.*\r?\n/gm, "");
  const deps = [...COMMON_DEPS, t.dep].map((d, i) => `dependencies#${i} = ${d}`).join("\n");
  out = out.replace(/^\[project\]\s*$((?:\r?\n(?!\[).*)*)/m, (m) => m.replace(/\s*$/, "") + "\n" + deps);
  return out;
}

// --- minimal ZIP writer (deflate, CRC32, forward slashes) ------------------------------------
const CRC = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
  return t;
})();
function crc32(buf) {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) c = CRC[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
function writeZip(zipPath, files) {
  const parts = [], central = [];
  let offset = 0;
  for (const { name, data } of files) {
    const nameBuf = Buffer.from(name, "utf8");
    const comp = zlib.deflateRawSync(data, { level: 9 });
    const useStore = comp.length >= data.length;
    const body = useStore ? data : comp;
    const crc = crc32(data);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0); local.writeUInt16LE(20, 4); local.writeUInt16LE(0x0800, 6);
    local.writeUInt16LE(useStore ? 0 : 8, 8); local.writeUInt32LE(0, 10);
    local.writeUInt32LE(crc, 14); local.writeUInt32LE(body.length, 18); local.writeUInt32LE(data.length, 22);
    local.writeUInt16LE(nameBuf.length, 26); local.writeUInt16LE(0, 28);
    parts.push(local, nameBuf, body);
    const cen = Buffer.alloc(46);
    cen.writeUInt32LE(0x02014b50, 0); cen.writeUInt16LE(20, 4); cen.writeUInt16LE(20, 6); cen.writeUInt16LE(0x0800, 8);
    cen.writeUInt16LE(useStore ? 0 : 8, 10); cen.writeUInt32LE(0, 12);
    cen.writeUInt32LE(crc, 16); cen.writeUInt32LE(body.length, 20); cen.writeUInt32LE(data.length, 24);
    cen.writeUInt16LE(nameBuf.length, 28); cen.writeUInt32LE(offset, 42);
    central.push(cen, nameBuf);
    offset += 30 + nameBuf.length + body.length;
  }
  const cenBuf = Buffer.concat(central);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(files.length, 8); end.writeUInt16LE(files.length, 10);
  end.writeUInt32LE(cenBuf.length, 12); end.writeUInt32LE(offset, 16);
  fs.writeFileSync(zipPath, Buffer.concat([...parts, cenBuf, end]));
}
function listFiles(dir, base = dir) {
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, e.name);
    if (e.isDirectory()) out.push(...listFiles(full, base));
    else out.push({ name: path.relative(base, full).split(path.sep).join("/"), data: fs.readFileSync(full) });
  }
  return out.sort((a, b) => a.name.localeCompare(b.name));
}
function findIndex(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, e.name);
    if (e.isFile() && e.name === "index.html") return dir;
    if (e.isDirectory()) { const r = findIndex(full); if (r) return r; }
  }
  return null;
}

function main() {
  const name = arg("target", "");
  const t = TARGETS[name];
  if (!t) { console.error("Usage: node tools/build_release.js --target poki|bridge"); process.exit(2); }
  const jdk = fs.readdirSync(DEFOLD).find((d) => d.startsWith("jdk"));
  const jar = fs.readdirSync(DEFOLD).find((d) => /^defold-.*\.jar$/.test(d));
  const java = path.join(DEFOLD, jdk, "bin", process.platform === "win32" ? "java.exe" : "java");

  const original = fs.readFileSync(GAME_PROJECT, "utf8");
  const outDir = path.join(ROOT, t.out);
  let ok = false;
  try {
    console.log(`[1/5] game.project -> ${name} (template ${t.template})`);
    fs.writeFileSync(GAME_PROJECT, configureProject(original, t), "utf8");
    fs.rmSync(outDir, { recursive: true, force: true });
    fs.mkdirSync(outDir, { recursive: true });

    console.log("[2/5] Bob release bundle (wasm-web + wasm_pthread-web) ...");
    const t0 = Date.now();
    const res = spawnSync(java, ["-cp", path.join(DEFOLD, jar), "com.dynamo.bob.Bob",
      "--platform=wasm-web", "--architectures=wasm-web,wasm_pthread-web", "--archive", "--variant=release",
      `--bundle-output=${t.out}`, "distclean", "resolve", "build", "bundle"],
    { cwd: ROOT, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
    if (res.status !== 0) {
      console.log(((res.stdout || "") + (res.stderr || "")).split(/\r?\n/).slice(-40).join("\n"));
      throw new Error(`Bob failed (exit ${res.status})`);
    }
    console.log(`      done in ${((Date.now() - t0) / 1000).toFixed(0)} s`);

    const bundle = findIndex(outDir);
    if (!bundle) throw new Error("index.html not found in " + outDir);
    console.log(`[3/5] Verify ${path.relative(ROOT, bundle)}/index.html`);
    const html = fs.readFileSync(path.join(bundle, "index.html"), "utf8");
    for (const s of t.must) { if (!html.includes(s)) throw new Error(`index.html lacks "${s}"`); console.log(`      [OK] ${s}`); }
    for (const s of t.mustNot) { if (html.includes(s)) throw new Error(`index.html must not reference "${s}"`); }

    const zipPath = path.join(ROOT, t.zip);
    const files = listFiles(bundle);
    console.log(`[4/5] Zip ${files.length} files -> ${t.zip}`);
    writeZip(zipPath, files);
    const mb = fs.statSync(zipPath).size / (1024 * 1024);
    const raw = files.reduce((a, f) => a + f.data.length, 0) / (1024 * 1024);
    console.log(`[5/5] ${t.zip}: ${mb.toFixed(2)} MB (unpacked ${raw.toFixed(2)} MB), index.html at root: ${files.some((f) => f.name === "index.html")}`);
    if (mb >= MAX_ZIP_MB) throw new Error(`zip ${mb.toFixed(2)} MB exceeds the ${MAX_ZIP_MB} MB budget`);
    if (files.some((f) => f.name.includes("\\"))) throw new Error("backslash in zip entry names");
    console.log(`BUNDLE_DIR=${bundle}`);
    ok = true;
  } catch (e) {
    console.error("FATAL:", e.message);
  } finally {
    fs.writeFileSync(GAME_PROJECT, original, "utf8");
    console.log("game.project restored");
  }
  process.exit(ok ? 0 : 1);
}
main();
