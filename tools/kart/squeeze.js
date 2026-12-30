#!/usr/bin/env node
// Packs pieces of the archive and tracks for the way to the player: node tools/kart/squeeze.js <file> <packed file> [<file> <packed file> …]
// Models are long rows of numbers and gzip is bad at them. Here points turn into differences of whole numbers, colours into bytes,
// triangles into steps from one point to the next, and only then gzip. kartSqueezed() in webres/web/kart_load.js puts everything back, byte for byte.
//
// Inside gzip: "KRT1", size of the original u32, number of orders u32, orders (kind, a, b, c - u32 each), four streams one after another
// (their sizes first): bytes, i32, u16, u8. Kinds: 0 = a bytes as they are; 1 = a numbers with the tag byte b, whole numbers of 1 / (c & 65535), difference
// with the number c >> 16 places back (0 = as they are); 2 = a colours with the tag byte b, k/255; 3 = a indices, u16; 4 = a indices, u32.
const fs = require('fs'), path = require('path'), zlib = require('zlib');
const LEAST = 48; // shorter rows are not worth an order

function pack(src) {
  const orders = [], raw = [], ints = [], shorts = [], bytes = [];
  const f = new Float32Array(1), fb = new Uint8Array(f.buffer);
  let done = 0, i = 0;
  const flush = to => { if (to > done) { orders.push(0, to - done, 0, 0); raw.push(src.subarray(done, to)); } };
  const varint = p => { let v = 0, s = 0, c; do { c = src[p++]; v += (c & 127) * 2 ** s; s += 7; } while (c > 127); return [v, p]; };
  while (i < src.length) {
    const t = src[i];
    if ((t !== 0x1D && t !== 0x35 && t !== 0x3D) || src[i + 5] !== t || src[i + 10] !== t || src[i + 5 * LEAST - 5] !== t) { i++; continue; }
    let n = 0;
    while (i + n * 5 + 4 < src.length && src[i + n * 5] === t) n++;
    if (n < LEAST) { i++; continue; }
    const v = new Float32Array(n), vb = new Uint8Array(v.buffer);
    for (let k = 0; k < n; k++) for (let q = 0; q < 4; q++) vb[k * 4 + q] = src[i + k * 5 + 1 + q];
    let ok = false;
    // colours
    const u = new Uint8Array(n);
    ok = v.every((x, k) => { const q = Math.round(x * 255); if (q < 0 || q > 255 || Math.fround(q / 255) !== x || Object.is(x, -0)) return false; u[k] = q; return true; });
    if (ok && t === 0x35) { flush(i); orders.push(2, n, t, 0); bytes.push(u); }
    else {
      ok = false;
      for (const k of [64, 256, 1024, 4096]) {
        if (!v.every(x => Number.isInteger(x * k) && Math.abs(x * k) < 2 ** 30 && !Object.is(x, -0))) continue;
        const w = Int32Array.from(v, x => x * k), d = new Int32Array(n);
        const lag = t === 0x1D ? 3 : 0;
        for (let q = 0; q < n; q++) d[q] = w[q] - (lag && q >= lag ? w[q - lag] : 0);
        flush(i); orders.push(1, n, t, k | lag << 16); ints.push(d); ok = true; break;
      }
    }
    if (!ok) { i += n * 5; continue; }
    i += n * 5; done = i;
    if (t !== 0x3D) continue;
    // the triangles stand right after the last row of numbers of a mesh: small fields, then field 11
    let p = i, len = 0;
    for (let k = 0; k < 8 && p < src.length; k++) {
      const tag = src[p];
      if (tag === 0x5A) { [len, p] = varint(p + 1); break; }
      if ((tag & 7) === 0) p = varint(p + 1)[1]; else break;
    }
    if (!len || p + len > src.length) continue;
    // 16 or 32 bits: the wrong width gives far bigger steps
    const wide = len % 4 === 0 && src[p + 2] === 0 && src[p + 3] === 0 && src[p + 6] === 0 && src[p + 7] === 0;
    const size = wide ? 4 : 2, cnt = len / size, d = wide ? new Int32Array(cnt) : new Uint16Array(cnt);
    if (len % size) continue;
    let was = 0;
    for (let k = 0; k < cnt; k++) { const o = p + k * size, x = wide ? src.readUInt32LE(o) : src.readUInt16LE(o); d[k] = x - was; was = x; }
    flush(p); orders.push(wide ? 4 : 3, cnt, 0, 0); (wide ? ints : shorts).push(d);
    i = done = p + len;
  }
  flush(src.length);
  const join = l => Buffer.concat(l.map(a => Buffer.from(a.buffer, a.byteOffset, a.byteLength)));
  const s = [join(raw), join(ints), join(shorts), join(bytes)], head = new Uint32Array([0x3154524B, src.length, orders.length / 4, ...s.map(q => q.length), ...orders]);
  return Buffer.concat([Buffer.from(head.buffer), ...s]);
}

const page = fs.readFileSync(path.join(__dirname, '..', '..', 'webres', 'web', 'kart_load.js'), 'utf8');
const back = new Function(page.slice(page.indexOf('function kartSqueezed('), page.indexOf('// end of kartSqueezed')) + '; return kartSqueezed;')();
const args = process.argv.slice(2);
for (let i = 0; i < args.length; i += 2) {
  const src = fs.readFileSync(args[i]), z = pack(src);
  const same = Buffer.from(back(z.buffer.slice(z.byteOffset, z.byteOffset + z.length)));
  if (Buffer.compare(same, src)) { console.error('Распаковка не сошлась: ' + args[i]); process.exit(1); }
  const a = zlib.gzipSync(z, { level: 9, memLevel: 9 }), b = zlib.gzipSync(src, { level: 9, memLevel: 9 });
  fs.writeFileSync(args[i + 1], a.length < b.length ? a : b);
  console.log(path.basename(args[i + 1]), Math.round(src.length / 1024), 'КБ, gzip', Math.round(b.length / 1024), '→', Math.round(a.length / 1024));
}
