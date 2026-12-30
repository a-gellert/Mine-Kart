// Everything the first race needs starts downloading right here, all at once, while the portal wakes up.
// tools/kart/build.py puts this text into the page and fills the lists.
var kartArchive = '/*archive*/';   // what the engine's archive consists of
var kartPacked = {/*packed*/};     // piece of the archive -> its size in the packed file <piece>.z
var kartFiles = {/*files*/};       // pictures of the menu -> size
var kartPics = {/*atlases*/};      // size of a stand-in texture -> the picture that takes its place
var kartEarly = {};

// ------------------------------------------------------------------ progress in bytes
var kartGot = {}, kartAll = 0, kartWasm = /*wasm*/1200000;
function kartCount(name, n) {
    kartGot[name] = n;
    var sum = 0;
    for (var k in kartGot) sum += kartGot[k];
    if (window.kartProgress) window.kartProgress(Math.min(100, sum / kartAll * 100));
}

// ------------------------------------------------------------------ packed files
// Old browsers have no DecompressionStream: a small unpacker of our own.
function kartInflate(src) {
    var pos = 10, flg = src[3], bit = 0, val = 0;
    if (flg & 4) pos += 2 + (src[pos] | src[pos + 1] << 8);
    if (flg & 8) while (src[pos++]) {}
    if (flg & 16) while (src[pos++]) {}
    if (flg & 2) pos += 2;
    var end = src.length, size = (src[end - 4] | src[end - 3] << 8 | src[end - 2] << 16 | src[end - 1] << 24) >>> 0, out = new Uint8Array(size), at = 0;
    var LB = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258], LX = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
    var DB = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577], DX = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13];
    function bits(n) {
        while (bit < n) { val |= src[pos++] << bit; bit += 8; }
        var r = val & ((1 << n) - 1); val >>>= n; bit -= n; return r;
    }
    function tree(len) {
        var count = new Uint16Array(16), first = new Uint16Array(16), sym = new Uint16Array(len.length), i;
        for (i = 0; i < len.length; i++) count[len[i]]++;
        count[0] = 0;
        for (i = 1; i < 16; i++) first[i] = first[i - 1] + count[i - 1];
        for (i = 0; i < len.length; i++) if (len[i]) sym[first[len[i]]++] = i;
        return { count: count, sym: sym };
    }
    function next(t) {
        var code = 0, first = 0, index = 0;
        for (var l = 1; l < 16; l++) {
            if (!bit) { val = src[pos++]; bit = 8; }
            code |= val & 1; val >>>= 1; bit--;
            var c = t.count[l];
            if (code - c < first) return t.sym[index + code - first];
            index += c; first = (first + c) << 1; code <<= 1;
        }
        throw new Error('packed file is broken');
    }
    var last, i, fixed;
    do {
        last = bits(1);
        var kind = bits(2), L, D;
        if (kind === 0) {
            pos -= bit >> 3; bit = 0; val = 0;
            var n = src[pos] | src[pos + 1] << 8; pos += 4;
            out.set(src.subarray(pos, pos + n), at); at += n; pos += n;
            continue;
        }
        if (kind === 1) {
            if (!fixed) { var fl = new Uint8Array(288); for (i = 0; i < 288; i++) fl[i] = i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8; fixed = [tree(fl), tree(new Uint8Array(30).fill(5))]; }
            L = fixed[0]; D = fixed[1];
        } else {
            var hl = bits(5) + 257, hd = bits(5) + 1, hc = bits(4) + 4, cl = new Uint8Array(19), len = new Uint8Array(hl + hd), order = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15];
            for (i = 0; i < hc; i++) cl[order[i]] = bits(3);
            var ct = tree(cl);
            for (i = 0; i < hl + hd;) {
                var s = next(ct), prev = 0, rep;
                if (s < 16) { len[i++] = s; continue; }
                if (s === 16) { prev = len[i - 1]; rep = 3 + bits(2); } else rep = s === 17 ? 3 + bits(3) : 11 + bits(7);
                while (rep--) len[i++] = prev;
            }
            L = tree(len.subarray(0, hl)); D = tree(len.subarray(hl));
        }
        for (;;) {
            var q = next(L);
            if (q < 256) { out[at++] = q; continue; }
            if (q === 256) break;
            q -= 257;
            var length = LB[q] + bits(LX[q]), d = next(D), from = at - DB[d] - bits(DX[d]);
            while (length--) out[at++] = out[from++];
        }
    } while (!last);
    return out.buffer;
}
// Rows of numbers of the models are kept as differences: tools/kart/squeeze.js. Puts the file back byte for byte.
function kartSqueezed(buf) {
    var head = new Uint32Array(buf.slice(0, 28));
    if (head[0] !== 0x3154524B) return buf;
    var orders = new Uint32Array(buf, 28, head[2] * 4), at = 28 + orders.byteLength, out = new Uint8Array(head[1]), o = 0;
    var raw = new Uint8Array(buf, at, head[3]); at += head[3];
    var ints = new Int32Array(buf.slice(at, at + head[4])); at += head[4];
    var shorts = new Uint16Array(buf.slice(at, at + head[5])); at += head[5];
    var bytes = new Uint8Array(buf, at, head[6]);
    var r = 0, w = 0, h = 0, b = 0, f = new Float32Array(1), u = new Uint32Array(f.buffer), i, k, v, x, tag;
    var table = new Uint32Array(256);
    for (i = 0; i < 256; i++) { f[0] = i / 255; table[i] = u[0]; }
    for (k = 0; k < orders.length; k += 4) {
        var kind = orders[k], n = orders[k + 1];
        tag = orders[k + 2];
        if (kind === 0) { out.set(raw.subarray(r, r + n), o); r += n; o += n; }
        else if (kind === 1) {
            var one = 1 / (orders[k + 3] & 65535), lag = orders[k + 3] >>> 16, p = 0, q = 0, s = 0;
            for (i = 0; i < n; i++) {
                x = ints[w++];
                if (lag) { x += p; p = q; q = s; s = x; }
                f[0] = x * one; v = u[0];
                out[o] = tag; out[o + 1] = v; out[o + 2] = v >>> 8; out[o + 3] = v >>> 16; out[o + 4] = v >>> 24; o += 5;
            }
        } else if (kind === 2) {
            for (i = 0; i < n; i++) {
                v = table[bytes[b++]];
                out[o] = tag; out[o + 1] = v; out[o + 2] = v >>> 8; out[o + 3] = v >>> 16; out[o + 4] = v >>> 24; o += 5;
            }
        } else if (kind === 3) for (x = 0, i = 0; i < n; i++) { x = (x + shorts[h++]) & 65535; out[o] = x; out[o + 1] = x >>> 8; o += 2; }
        else for (x = 0, i = 0; i < n; i++) { x = (x + ints[w++]) >>> 0; out[o] = x; out[o + 1] = x >>> 8; out[o + 2] = x >>> 16; out[o + 3] = x >>> 24; o += 4; }
    }
    return out.buffer;
}
// end of kartSqueezed
function kartUnpack(buf) { return Promise.resolve(kartGunzip(buf)).then(kartSqueezed); }
function kartGunzip(buf) {
    var b = new Uint8Array(buf);
    if (b[0] !== 31 || b[1] !== 139) return buf; // the server has already unpacked it
    if (typeof DecompressionStream === 'function' && !/[?&]inflate=1/.test(location.search))
        try { return new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer().catch(function () { return kartInflate(b); }); } catch (e) {}
    return kartInflate(b);
}
// The engine is unpacked on the way: the browser builds it while the rest is still coming.
function kartStream(r) {
    if (!r.ok) throw new Error(r.url + ' ' + r.status);
    var how = { headers: { 'Content-Type': 'application/wasm' } };
    if (!r.body || !r.body.getReader || typeof DecompressionStream !== 'function' || typeof ReadableStream !== 'function' || /[?&]inflate=1/.test(location.search))
        return r.arrayBuffer().then(function (b) { kartCount('wasm', kartWasm); return new Response(kartInflated(b), how); });
    var rd = r.body.getReader(), size = 0;
    return rd.read().then(function (first) {
        var packed = first.value[0] === 31 && first.value[1] === 139;
        var s = new ReadableStream({
            start: function (c) { // reads ahead of the engine, the download never waits for it
                c.enqueue(first.value);
                size = first.value.length;
                (function more() {
                    rd.read().then(function (p) {
                        if (p.done) { c.close(); return; }
                        size += p.value.length;
                        kartCount('wasm', Math.min(kartWasm, size));
                        c.enqueue(p.value);
                        more();
                    }).catch(function (e) { c.error(e); });
                })();
            }
        });
        return new Response(packed ? s.pipeThrough(new DecompressionStream('gzip')) : s, how);
    });
}
function kartInflated(buf) { var b = new Uint8Array(buf); return b[0] === 31 && b[1] === 139 ? kartInflate(b) : buf; }
function kartWait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
// The whole file with progress; a failed one is asked for four times.
function kartGet(url, name, n, tell) {
    return fetch(n > 1 ? url + (url.indexOf('?') < 0 ? '?r=' : '&r=') + n : url).then(function (r) {
        var full = tell ? Number(r.headers.get('content-length')) || 3e6 : 0, seen = tell ? function (size) { tell(Math.min(0.99, size / full)); } : function (size) { kartCount(name, size); };
        if (!r.ok) throw new Error(url + ' ' + r.status);
        if (!r.body || !r.body.getReader) return r.arrayBuffer().then(function (b) { seen(b.byteLength); return b; });
        var rd = r.body.getReader(), list = [], size = 0;
        return (function more() {
            return rd.read().then(function (p) {
                if (!p.done) { list.push(p.value); size += p.value.length; seen(size); return more(); }
                var all = new Uint8Array(size), at = 0;
                list.forEach(function (c) { all.set(c, at); at += c.length; });
                return all.buffer;
            });
        })();
    }).catch(function (e) {
        if (n >= 4) throw e;
        return kartWait(n * 900).then(function () { return kartGet(url, name, n + 1, tell); });
    });
}

// ------------------------------------------------------------------ pictures
// The browser unpacks WebP by itself, away from the game, and gives it straight to the video card.
// The archive holds a tiny texture of a size nobody else uses, the picture is put there when the engine makes it.
var kartArt = (function () {
    var items = {}, keys = {}, ua = navigator.userAgent;
    // Safari and every browser on iOS upload an <img> more reliably than an ImageBitmap
    var bitmaps = typeof createImageBitmap === 'function' && !(/AppleWebKit/.test(ua) && !/Chrome|Chromium/.test(ua)) && !/[?&]img=1/.test(location.search);
    function open(buf) {
        var blob = new Blob([buf], { type: 'image/webp' });
        if (bitmaps) return createImageBitmap(blob, { premultiplyAlpha: 'premultiply', colorSpaceConversion: 'none' });
        return new Promise(function (ok, no) {
            var i = new Image(), url = URL.createObjectURL(blob);
            i.onload = function () { ok(i); }; i.onerror = function () { no(new Error('picture')); };
            i.src = url;
        });
    }
    function put(gl, tex, pic) {
        if (!gl.isTexture(tex)) return;
        var was = gl.getParameter(gl.TEXTURE_BINDING_2D), pre = gl.getParameter(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL);
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, !bitmaps);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, pic);
        gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, pre);
        gl.bindTexture(gl.TEXTURE_2D, was);
    }
    [window.WebGL2RenderingContext, window.WebGLRenderingContext].forEach(function (C) {
        if (!C) return;
        ['texImage2D', 'texSubImage2D'].forEach(function (name) {
            var real = C.prototype[name], sub = name === 'texSubImage2D';
            C.prototype[name] = function (target, level, a, b, c, d) {
                real.apply(this, arguments);
                if (arguments.length < 9 || level !== 0) return;
                var url = keys[sub ? c + 'x' + d : b + 'x' + c];
                if (!url || (!sub && !arguments[8])) return; // memory only, the pixels come with the next call
                put(this, this.getParameter(this.TEXTURE_BINDING_2D), items[url]);
            };
        });
    });
    return {
        first: function () { return Promise.all(Object.keys(kartFiles).map(function (u) { return kartGet(u, u, 1).then(open).then(function (pic) { items[u] = pic; }); })); },
        ready: function () { keys = kartPics; }
    };
})();

// ------------------------------------------------------------------ tracks
// The game asks for a track and looks how it goes: "0.42" - the share that has come, "blob:…" - ready, "fail".
// The unpacked file is handed over as an address, the engine reads it like any other.
var kartTracks = {};
function kartTrack(id, url) {
    var t = kartTracks[id];
    if (t && t.state === 'fail') { delete kartTracks[id]; return 'fail'; } // the game hears it once and decides itself whether to try again
    if (!t) {
        t = kartTracks[id] = { state: '0' };
        kartGet(url, 'track:' + id, 3, function (part) { t.state = part.toFixed(3); }).then(kartUnpack).then(function (b) {
            t.state = URL.createObjectURL(new Blob([b]));
        }).catch(function (e) { console.warn('track ' + id, e); t.state = 'fail'; });
    }
    return t.state;
}
function kartTrackDone(id) {
    var t = kartTracks[id];
    if (t && /^blob:/.test(t.state)) URL.revokeObjectURL(t.state);
    delete kartTracks[id];
    return '';
}

// ------------------------------------------------------------------ start
var kartPictures;
(function () {
    var k;
    kartAll = kartWasm;
    for (k in kartPacked) kartAll += kartPacked[k];
    for (k in kartFiles) kartAll += kartFiles[k];
    for (k in kartPacked) (function (name) { kartEarly[name] = kartGet(name + '.z', name, 1).then(kartUnpack); kartEarly[name].catch(function () {}); })(k);
    kartPictures = kartArt.first();
    kartPictures.catch(function () {});
    // the engine asks for its own files one after another: they are asked for here and handed over later
    var real = window.fetch, early = {}, JS = '{{exe-name}}_wasm.js', WASM = '{{exe-name}}.wasm';
    function engine(n) {
        return real(WASM + '.z' + (n > 1 ? '?r=' + n : '')).then(kartStream).catch(function (e) {
            if (n >= 4) throw e;
            return kartWait(n * 900).then(function () { return engine(n + 1); });
        });
    }
    early[JS] = real(JS).then(function (r) { return r.ok ? r : real(JS + '?r=2'); }, function () { return real(JS + '?r=2'); });
    early[WASM] = engine(1);
    early[JS].catch(function () {}); early[WASM].catch(function () {});
    window.fetch = function (u) {
        var e = early[u];
        if (!e) return u === WASM ? engine(1) : real.apply(window, arguments);
        delete early[u];
        return e;
    };
})();

// The engine loads side by side with the portal; its main function waits for the pictures and for kartOpen().
var kartGate = { portal: false, art: false, main: null };
function kartOpen(what) {
    if (what) kartGate[what] = true;
    if (!kartGate.portal || !kartGate.art || !kartGate.main) return;
    var main = kartGate.main;
    kartGate.main = null;
    main();
}
function kartStart(fail) {
    var main = Module._callMain, load = FileLoader.load;
    Module._callMain = function () { kartGate.main = function () { main.call(Module); }; kartOpen(); };
    FileLoader.load = function (url, type, onprogress, onerror, onload, onretry, onverify) {
        var name = typeof url === 'function' ? url(0) : url, e = kartEarly[name];
        if (!e) { load.apply(FileLoader, arguments); return; }
        delete kartEarly[name];
        e.then(function (data) {
            var bad = onverify && onverify(data);
            if (bad) throw new Error(name + ': ' + bad);
            onprogress(data.byteLength);
            onload(data, name);
        }).catch(function (err) { console.error(err); onerror(String(err)); fail(); });
    };
    GameArchiveLoader.loadArchiveDescription = function () { this.onReceiveDescription(kartArchive); };
    kartPictures.then(function () { kartArt.ready(); kartOpen('art'); }, function (err) { console.error(err); fail(); });
    EngineLoader.load('canvas', '{{exe-name}}');
}
