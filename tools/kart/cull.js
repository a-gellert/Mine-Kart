#!/usr/bin/env node
// Throws away what the camera never sees and finds out which pieces are hidden from which part of the road.
//   node tools/kart/cull.js [track …]     after tools/kart/track.sh, the models of the track are written over
// A browser without a window draws the track from every place where the camera can be, to all six sides, every triangle
// with its own colour. A triangle that never got a pixel goes out of land.glb, walls.glb and props.glb.
// src/data/gen/vis_<track>.lua: for every 20 m of the road the pieces of props and walls that can be seen from it (src/view/world.lua).
const fs = require('fs'), os = require('os'), path = require('path'), http = require('http');
const { spawn, spawnSync } = require('child_process');
const ROOT = path.resolve(__dirname, '..', '..'), LUA = path.resolve(ROOT, '..', '_tools', 'luajit', 'luajit-64.exe');
const FULL = path.join(ROOT, 'dist', 'tracks_full');
const CUT = ['props', 'walls', 'land'], REST = ['road0', 'road1', 'road2', 'road3'], STEP = 20;
const args = process.argv.slice(2), only = args.filter(a => !a.startsWith('--')), DRY = args.includes('--dry');
const TRACKS = only.length ? only : fs.readdirSync(path.join(ROOT, 'art/tracks')).filter(t => fs.existsSync(path.join(ROOT, 'art/tracks', t, 'props.glb')));
const BROWSER = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Google/Chrome/Application/chrome.exe'].find(p => fs.existsSync(p));

const KIND = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array, 5121: Uint8Array }, WIDE = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
function read(file) {
  const b = fs.readFileSync(file), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n)), bin = b.subarray(28 + n);
  const get = i => { const a = j.accessors[i], v = j.bufferViews[a.bufferView], K = KIND[a.componentType], o = (v.byteOffset || 0) + (a.byteOffset || 0), len = a.count * WIDE[a.type]; return new K(new Uint8Array(bin.subarray(o, o + len * K.BYTES_PER_ELEMENT)).buffer.slice(0), 0, len); };
  return { j, meshes: j.meshes.map(m => { const p = m.primitives[0], at = {}; for (const k in p.attributes) at[k] = { data: get(p.attributes[k]), acc: j.accessors[p.attributes[k]] }; return { name: m.name, at, tri: Uint32Array.from(get(p.indices)) }; }) };
}
function write(file, src, meshes) {
  const parts = [], views = [], acc = []; let size = 0;
  const put = (data, base, target) => {
    const raw = Buffer.from(data.buffer, data.byteOffset, data.byteLength), gap = (4 - size % 4) % 4;
    if (gap) { parts.push(Buffer.alloc(gap)); size += gap; }
    views.push({ buffer: 0, byteOffset: size, byteLength: raw.length, target }); parts.push(raw); size += raw.length;
    acc.push({ bufferView: views.length - 1, ...base }); return acc.length - 1;
  };
  const gm = meshes.map(m => {
    const attributes = {};
    for (const k in m.at) {
      const { data, acc: a } = m.at[k], w = WIDE[a.type], q = { componentType: a.componentType, count: data.length / w, type: a.type };
      if (a.normalized) q.normalized = true;
      if (k === 'POSITION') { q.min = [1e9, 1e9, 1e9]; q.max = [-1e9, -1e9, -1e9]; for (let i = 0; i < data.length; i++) { q.min[i % 3] = Math.min(q.min[i % 3], data[i]); q.max[i % 3] = Math.max(q.max[i % 3], data[i]); } }
      attributes[k] = put(data, q, 34962);
    }
    const wide = m.at.POSITION.data.length / 3 > 65535;
    return { name: m.name, primitives: [{ attributes, material: 0, indices: put(wide ? m.tri : Uint16Array.from(m.tri), { componentType: wide ? 5125 : 5123, count: m.tri.length, type: 'SCALAR' }, 34963) }] };
  });
  const bin = Buffer.concat([...parts, Buffer.alloc((4 - size % 4) % 4)]);
  let js = Buffer.from(JSON.stringify({ ...src, asset: { version: '2.0', generator: 'kart-cut' }, scenes: [{ nodes: gm.map((_, i) => i) }], nodes: gm.map((m, i) => ({ name: m.name, mesh: i })), meshes: gm, accessors: acc, bufferViews: views, buffers: [{ byteLength: bin.length }] }));
  js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 32)]);
  const head = Buffer.alloc(20), mid = Buffer.alloc(8);
  head.writeUInt32LE(0x46546C67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(28 + js.length + bin.length, 8); head.writeUInt32LE(js.length, 12); head.writeUInt32LE(0x4E4F534A, 16);
  mid.writeUInt32LE(bin.length, 0); mid.writeUInt32LE(0x004E4942, 4);
  fs.writeFileSync(file, Buffer.concat([head, js, mid, bin]));
}
// Only the chosen triangles, points in the order of use.
function pick(m, keep) {
  const map = new Map(), tri = new Uint32Array(keep.length * 3);
  keep.forEach((t, i) => { for (let k = 0; k < 3; k++) { const v = m.tri[t * 3 + k]; if (!map.has(v)) map.set(v, map.size); tri[i * 3 + k] = map.get(v); } });
  const at = {};
  for (const k in m.at) { const { data, acc } = m.at[k], w = WIDE[acc.type], out = new data.constructor(map.size * w); for (const [a, b] of map) for (let i = 0; i < w; i++) out[b * w + i] = data[a * w + i]; at[k] = { data: out, acc }; }
  return { name: m.name, at, tri };
}

// Smaller pieces: squares of so many metres.
function split(meshes, size) {
  const out = [];
  for (const m of meshes) {
    const P = m.at.POSITION.data, by = new Map();
    for (let t = 0; t < m.tri.length / 3; t++) {
      const c = k => (P[m.tri[t * 3] * 3 + k] + P[m.tri[t * 3 + 1] * 3 + k] + P[m.tri[t * 3 + 2] * 3 + k]) / 3, key = Math.floor(c(0) / size) + '_' + Math.floor(c(2) / size);
      (by.get(key) || by.set(key, []).get(key)).push(t);
    }
    for (const [key, list] of by) { const q = pick({ ...m, name: m.name + '_' + key }, list), a = q.at.POSITION, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; a.data.forEach((v, i) => { lo[i % 3] = Math.min(lo[i % 3], v); hi[i % 3] = Math.max(hi[i % 3], v); }); a.acc = { ...a.acc, min: lo, max: hi }; out.push(q); }
  }
  return out;
}

const PAGE = `<canvas id=c width=4096 height=4096></canvas><script>
async function go(P, V, chunkOf, box, sections) {
  const gl = document.getElementById('c').getContext('webgl2', { antialias: false, preserveDrawingBuffer: false });
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  const sh = (k, s) => { const q = gl.createShader(k); gl.shaderSource(q, s); gl.compileShader(q); if (!gl.getShaderParameter(q, gl.COMPILE_STATUS)) throw gl.getShaderInfoLog(q); return q; };
  const pr = gl.createProgram();
  gl.attachShader(pr, sh(gl.VERTEX_SHADER, '#version 300 es\\nin vec3 p; uniform mat3 r; uniform vec3 e; flat out uint id;\\nvoid main(){ vec3 q = r * (p - e); id = uint(gl_VertexID / 3) + 1u; gl_Position = vec4(q.x, q.y, (-q.z * 1.0004) - 0.2, -q.z); }'));
  gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, '#version 300 es\\nprecision highp float; precision highp int; flat in uint id; out vec4 c;\\nvoid main(){ c = vec4(float(id & 255u), float((id >> 8) & 255u), float((id >> 16) & 255u), 255.0) / 255.0; }'));
  gl.linkProgram(pr); gl.useProgram(pr);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, P, gl.STATIC_DRAW);
  const a = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 3, gl.FLOAT, false, 0, 0);
  const R = gl.getUniformLocation(pr, 'r'), E = gl.getUniformLocation(pr, 'e'), T = 512, N = 8, S = T * N;
  const fb = gl.createFramebuffer(), cb = gl.createRenderbuffer(), db = gl.createRenderbuffer();
  gl.bindRenderbuffer(gl.RENDERBUFFER, cb); gl.renderbufferStorage(gl.RENDERBUFFER, gl.RGBA8, S, S);
  gl.bindRenderbuffer(gl.RENDERBUFFER, db); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT32F, S, S);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, cb); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, db);
  gl.enable(gl.DEPTH_TEST); gl.clearColor(0, 0, 0, 0);
  // rows of the matrix: right, up, back
  const side = (f, u) => { const x = [u[1] * -f[2] - u[2] * -f[1], u[2] * -f[0] - u[0] * -f[2], u[0] * -f[1] - u[1] * -f[0]]; return { f, x, u, m: new Float32Array([x[0], u[0], -f[0], x[1], u[1], -f[1], x[2], u[2], -f[2]]) }; };
  const F = [side([0, 0, 1], [0, 1, 0]), side([1, 0, 0], [0, 1, 0]), side([0, 0, -1], [0, 1, 0]), side([-1, 0, 0], [0, 1, 0]), side([0, 1, 0], [0, 0, 1]), side([0, -1, 0], [0, 0, 1])];
  const tris = P.length / 9, chunks = box.length, seen = new Uint32Array(tris + 1), vis = new Uint32Array(chunks * sections), buf = new Uint32Array(S * S), one = new Uint32Array(chunks);
  const slots = []; let views = V.length / 4;
  for (let v = 0; v < views; v++) for (let f = 0; f < 6; f++) slots.push(v * 6 + f);
  let draw = 0, pix = 0, count_ = 0;
  for (let i = 0; i < slots.length; i += N * N) {
    const t0 = performance.now();
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const n = Math.min(N * N, slots.length - i);
    for (let k = 0; k < n; k++) {
      const v = slots[i + k] / 6 | 0, q = F[slots[i + k] % 6], e = [V[v * 4 + 1], V[v * 4 + 2], V[v * 4 + 3]];
      gl.viewport((k % N) * T, (k / N | 0) * T, T, T); gl.uniformMatrix3fv(R, false, q.m); gl.uniform3f(E, e[0], e[1], e[2]);
      let from = -1, to = 0; // pieces in a row go in one call
      const flush = () => { if (from >= 0) gl.drawArrays(gl.TRIANGLES, from, to - from); from = -1; };
      for (const b of box) {
        // the piece is out if all its corners are behind one of the five planes
        const c = [(b[2] + b[5]) / 2 - e[0], (b[3] + b[6]) / 2 - e[1], (b[4] + b[7]) / 2 - e[2]], h = [(b[5] - b[2]) / 2, (b[6] - b[3]) / 2, (b[7] - b[4]) / 2];
        const out = (nx, ny, nz) => c[0] * nx + c[1] * ny + c[2] * nz + h[0] * Math.abs(nx) + h[1] * Math.abs(ny) + h[2] * Math.abs(nz) < 0;
        const f = q.f, x = q.x, u = q.u;
        if (out(f[0], f[1], f[2]) || out(f[0] + x[0], f[1] + x[1], f[2] + x[2]) || out(f[0] - x[0], f[1] - x[1], f[2] - x[2]) || out(f[0] + u[0], f[1] + u[1], f[2] + u[2]) || out(f[0] - u[0], f[1] - u[1], f[2] - u[2])) { flush(); continue; }
        if (from < 0) from = b[0] * 3;
        to = (b[0] + b[1]) * 3;
      }
      flush();
    }
    const t1 = performance.now(); draw += t1 - t0;
    gl.readPixels(0, 0, S, S, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(buf.buffer));
    const t2 = performance.now(); pix += t2 - t1;
    for (let k = 0; k < n; k++) {
      const sec = V[(slots[i + k] / 6 | 0) * 4], X = (k % N) * T, Y = (k / N | 0) * T;
      let last = 0, count = 0; const list = [];
      const put = () => { if (last) { seen[last] += count; if (sec >= 0) { const c = chunkOf[last - 1]; if (!one[c]) list.push(c); one[c] += count; } } };
      for (let y = Y; y < Y + T; y++) for (let p = y * S + X, end = p + T; p < end; p++) { const id = buf[p] & 0xffffff; if (id === last) count++; else { put(); last = id; count = 1; } }
      put();
      for (const c of list) { const w = c * sections + sec; if (one[c] > vis[w]) vis[w] = one[c]; one[c] = 0; } // the best single look
    }
    count_ += performance.now() - t2;
    if (i % (N * N * 8) === 0) { fetch('/say?' + (i + n) + '/' + slots.length + ' ' + Math.round(performance.now()) + ' ' + Math.round(draw) + ' ' + Math.round(pix) + ' ' + Math.round(count_)); await new Promise(r => setTimeout(r)); }
  }
  return { seen, vis, gpu: info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : '' };
}
(async () => {
  const j = await (await fetch('/scene.json')).json(), get = async (n, K) => new K(await (await fetch(n)).arrayBuffer());
  const r = await go(await get('/pos', Float32Array), await get('/views', Float32Array), await get('/chunk', Uint16Array), j.box, j.sections);
  await fetch('/out?gpu=' + encodeURIComponent(r.gpu), { method: 'POST', body: new Blob([r.seen, r.vis]) });
})().catch(e => fetch('/fail', { method: 'POST', body: String(e && e.stack || e) }));
</script>`;

function look(scene) { // the browser -> how many pixels every triangle got
  return new Promise((ok, no) => {
    const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'cull_')); let proc;
    const srv = http.createServer((q, r) => {
      const u = q.url.split('?')[0], send = d => { r.writeHead(200, { 'Content-Type': u === '/' ? 'text/html' : 'application/octet-stream' }); r.end(d); };
      if (q.method === 'POST') {
        const l = []; q.on('data', d => l.push(d)).on('end', () => { r.end(); srv.close(); srv.closeAllConnections(); spawnSync('taskkill', ['/pid', String(proc.pid), '/T', '/F'], { stdio: 'ignore' }); setTimeout(() => { try { fs.rmSync(prof, { recursive: true, force: true }); } catch {} u === '/out' ? ok({ body: Buffer.concat(l), gpu: decodeURIComponent(q.url.split('gpu=')[1]) }) : no(new Error(Buffer.concat(l).toString())); }, 300); });
      } else if (u === '/say') { if (process.env.V) console.log(decodeURIComponent(q.url)); send(''); } else send(u === '/' ? PAGE : u === '/scene.json' ? JSON.stringify({ box: scene.box, sections: scene.sections }) : u === '/pos' ? Buffer.from(scene.pos.buffer) : u === '/views' ? Buffer.from(scene.views.buffer) : u === '/chunk' ? Buffer.from(scene.chunk.buffer) : '');
    }).listen(0, '127.0.0.1', () => { proc = spawn(BROWSER, ['--headless=new', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--disable-gpu-watchdog', `--user-data-dir=${prof}`, '--no-first-run', '--window-size=600,400', `http://127.0.0.1:${srv.address().port}/`], { stdio: 'ignore' }); });
  });
}

(async () => {
  for (const id of TRACKS) {
    const t0 = Date.now(), dir = path.join(ROOT, 'art/tracks', id), tmp = path.join(os.tmpdir(), `views_${id}.txt`);
    const l = spawnSync(LUA, ['tools/kart/dump_views.lua', id, tmp], { cwd: ROOT, encoding: 'utf8' });
    if (l.status) throw new Error(l.stderr);
    const views = Float32Array.from(fs.readFileSync(tmp, 'utf8').trim().split(/\s+/).map(Number)).slice(0, 4 * (+process.env.VIEWS || 1e9)), sections = +/(\d+) sections/.exec(l.stdout)[1];
    const files = {}, list = [];
    for (const n of [...CUT, ...REST]) {
      let f = path.join(dir, n + '.glb'); const full = path.join(FULL, id, n + '.glb');
      if (!fs.existsSync(f)) continue;
      if (CUT.includes(n)) { // the whole model is kept in dist: the tool can run again without a new bake
        if (read(f).j.asset.generator !== 'kart-cut') { fs.mkdirSync(path.dirname(full), { recursive: true }); fs.copyFileSync(f, full); }
        f = full;
      }
      files[n] = read(f);
      if (n === 'walls') files[n].meshes = split(files[n].meshes, 90);
      files[n].meshes.forEach(m => list.push({ file: n, m }));
    }
    const total = list.reduce((a, q) => a + q.m.tri.length / 3, 0), pos = new Float32Array(total * 9), chunk = new Uint16Array(total), box = [];
    let at = 0;
    list.forEach((q, c) => {
      const p = q.m.at.POSITION, d = p.data, n = q.m.tri.length / 3;
      q.from = at; box.push([at, n, ...p.acc.min, ...p.acc.max]);
      for (let i = 0; i < n * 3; i++) for (let k = 0; k < 3; k++) pos[(at * 3 + i) * 3 + k] = d[q.m.tri[i] * 3 + k];
      chunk.fill(c, at, at + n); at += n;
    });
    const r = await look({ pos, views, chunk, box, sections });
    const all = new Uint32Array(new Uint8Array(r.body).buffer), seen = all.subarray(1, total + 1), vis = all.subarray(total + 1);
    const say = [];
    for (const n of CUT) {
      const mine = list.filter(q => q.file === n), out = []; let was = 0, now = 0, v0 = 0, v1 = 0;
      for (const q of mine) {
        const T = q.m.tri, P = q.m.at.POSITION.data, cnt = T.length / 3, ok = new Uint8Array(cnt);
        for (let t = 0; t < cnt; t++) ok[t] = seen[q.from + t] > 0 ? 1 : 0;
        // the other half of a seen rectangle stays too: a thin triangle can fall between the pixels
        const edge = new Map(), key = (a, b) => { const s = i => P[i * 3] + ',' + P[i * 3 + 1] + ',' + P[i * 3 + 2], x = s(a), y = s(b); return x < y ? x + '|' + y : y + '|' + x; };
        const nrm = t => { const [a, b, c] = [T[t * 3], T[t * 3 + 1], T[t * 3 + 2]], u = [0, 1, 2].map(k => P[b * 3 + k] - P[a * 3 + k]), w = [0, 1, 2].map(k => P[c * 3 + k] - P[a * 3 + k]), n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], l = Math.hypot(...n) || 1; return n.map(v => v / l); };
        const long = t => { let best = 0, e = 0; for (let k = 0; k < 3; k++) { const a = T[t * 3 + k], b = T[t * 3 + (k + 1) % 3], d = (P[a * 3] - P[b * 3]) ** 2 + (P[a * 3 + 1] - P[b * 3 + 1]) ** 2 + (P[a * 3 + 2] - P[b * 3 + 2]) ** 2; if (d > best) { best = d; e = k; } } return key(T[t * 3 + e], T[t * 3 + (e + 1) % 3]); };
        for (let t = 0; t < cnt; t++) { const k = long(t); (edge.get(k) || edge.set(k, []).get(k)).push(t); }
        const more = [];
        for (const g of edge.values()) if (g.length > 1 && g.some(t => ok[t]) && g.some(t => !ok[t])) for (const t of g) if (!ok[t]) { const a = nrm(t); if (g.some(s => { if (!ok[s]) return false; const b = nrm(s); return a[0] * b[0] + a[1] * b[1] + a[2] * b[2] > 0.99; })) more.push(t); }
        more.forEach(t => ok[t] = 1);
        const keep = []; for (let t = 0; t < cnt; t++) if (ok[t]) keep.push(t);
        was += cnt; now += keep.length; v0 += P.length / 3;
        q.left = keep.length; // a piece without a single seen triangle is gone, there is nothing to switch
        if (keep.length) { const m = pick(q.m, keep); v1 += m.at.POSITION.data.length / 3; out.push(m); }
      }
      say.push(`${n} ${(v0 / 1000).toFixed(0)}k → ${(v1 / 1000).toFixed(0)}k`);
      if (!DRY) write(path.join(dir, n + '.glb'), files[n].j, out);
    }
    // which pieces are seen from every section, the neighbours count too: the camera hangs behind the kart
    const rows = [], cs = list.map((q, c) => ({ ...q, c })).filter(q => q.file !== 'land' && CUT.includes(q.file) && q.left); let share = 0;
    for (let s = 0; s < sections; s++) {
      let row = '';
      for (const q of cs) { let n = 0; for (const d of [-1, 0, 1]) n = Math.max(n, vis[q.c * sections + (s + d + sections) % sections]); const on = n > 7; row += on ? '1' : '0'; share += on ? q.m.tri.length : 0; }
      rows.push(row);
    }
    share /= sections * cs.reduce((a, q) => a + q.m.tri.length, 0);
    if (!DRY) fs.writeFileSync(path.join(ROOT, 'src/data/gen', `vis_${id}.lua`), `-- created by tools/kart/cull.js: what can be seen from every ${STEP} m of the road\nreturn {\nstep=${STEP},\nnames={${cs.map(q => `"${q.file}/${q.m.name}"`).join(',')}},\nrows={\n${rows.map(r => `"${r}"`).join(',\n')},\n},\n}\n`);
    console.log(`${id}: ${say.join(', ')} вершин; с участка дороги видно в среднем ${(share * 100).toFixed(0)}%; ${views.length / 4} камер, ${((Date.now() - t0) / 1000).toFixed(0)} с, ${r.gpu.slice(0, 70)}`);
  }
})().catch(e => { console.error(e); process.exit(1); });
