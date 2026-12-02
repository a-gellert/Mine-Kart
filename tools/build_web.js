// HTML5 bundle via Defold Bob for local smoke tests.
// Usage: node tools/build_web.js [--variant debug|release] [--out dist/html5]
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..");
const DEFOLD = process.env.DEFOLD_PACKAGES || "C:/Program Files (x86)/Defold/packages";

function arg(name, def) {
  const i = process.argv.indexOf("--" + name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : def;
}

const variant = arg("variant", "debug");
const out = arg("out", "dist/html5");
const jdk = fs.readdirSync(DEFOLD).find((d) => d.startsWith("jdk"));
const jar = fs.readdirSync(DEFOLD).find((d) => /^defold-.*\.jar$/.test(d));
if (!jdk || !jar) {
  console.error("Defold packages not found in", DEFOLD);
  process.exit(2);
}
const java = path.join(DEFOLD, jdk, "bin", process.platform === "win32" ? "java.exe" : "java");

const t0 = Date.now();
const res = spawnSync(java, [
  "-cp", path.join(DEFOLD, jar), "com.dynamo.bob.Bob",
  "--platform=wasm-web", "--architectures=wasm-web", "--archive",
  `--variant=${variant}`, `--bundle-output=${out}`,
  "resolve", "build", "bundle",
], { cwd: ROOT, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });

const log = (res.stdout || "") + (res.stderr || "");
const interesting = log.split(/\r?\n/).filter((l) => /ERROR|error:|WARNING.*\.(lua|script|gui_script|go|collection|gui)\b/.test(l));
for (const l of interesting) console.log(l);
if (res.status !== 0) {
  console.log(log.split(/\r?\n/).slice(-40).join("\n"));
  console.error(`BUILD FAILED (exit ${res.status})`);
  process.exit(res.status || 1);
}
console.log(`BUILD OK (${variant}) in ${((Date.now() - t0) / 1000).toFixed(0)}s -> ${out}`);
