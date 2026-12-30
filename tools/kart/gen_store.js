#!/usr/bin/env node
// Обложки, значок и снимки для витрины.
//   blender -b --factory-startup --python tools/kart/blender/build_cover.py   → dist/store_raw/*.png, картинки без надписей
//   node tools/kart/gen_store.js covers                                      → store/cover_*, store/icon_512.png
//   node tools/kart/gen_store.js screens <папка сборки --bench> [--pc|--phone|--play] [ru en …]    → store/screens/<язык>/*.jpg, store/google_play/screens_<ru|en>/*.jpg
const fs = require('fs'), os = require('os'), path = require('path');
const { spawnSync } = require('child_process');
const ROOT = path.resolve(__dirname, '..', '..');
const STORE = path.join(ROOT, 'store'), RAW = path.join(ROOT, 'dist', 'store_raw'), PLAY = path.join(STORE, 'google_play');
const EDGE = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Google/Chrome/Application/chrome.exe'].find(p => fs.existsSync(p));
const url = f => 'file:///' + path.resolve(f).replace(/\\/g, '/');

// Страница → картинка точного размера.
function render(html, w, h, out) {
  const page = path.join(RAW, '_page.html'), png = path.join(RAW, '_out.png');
  fs.writeFileSync(page, `<!doctype html><meta charset="utf-8"><style>*{margin:0;box-sizing:border-box}body{width:${w}px;height:${h}px;overflow:hidden;position:relative;background:#2a8cf0}img,.f{position:absolute}.f{inset:0}</style>` + html);
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'store_'));
  spawnSync(EDGE, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files', '--force-device-scale-factor=1', '--user-data-dir=' + prof, `--window-size=${w},${h + 100}`, '--screenshot=' + png, url(page)], { stdio: 'ignore', timeout: 60000 });
  fs.rmSync(prof, { recursive: true, force: true });
  spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', png, '-vf', `crop=${w}:${h}:0:0`, ...(out.endsWith('.jpg') ? ['-q:v', '2'] : []), out]);
  console.log(path.relative(ROOT, out), Math.round(fs.statSync(out).size / 1024) + ' КБ');
}

const rays = (n, a, color) => `repeating-conic-gradient(from 6deg at 50% 60%,${color} 0 ${360 / n * a}deg,transparent ${360 / n * a}deg ${360 / n}deg)`;
const GRADE = 'saturate(1.32) contrast(1.07) brightness(1.03)';
const COVERS = [ // имя, размер, исходник, точка кадра, ширина логотипа, его центр и верх
  ['cover_1920x1080.jpg', 1920, 1080, 'wide', '50% 50%', .46, .5, .015],
  ['cover_800x470.png', 800, 470, 'wide', '50% 60%', .48, .5, .0],
  ['cover_800x800.png', 800, 800, 'square', '50% 50%', .74, .5, .01],
  ['cover_1080x1920.jpg', 1080, 1920, 'tall', '50% 50%', .92, .5, .06],
];
function covers() {
  for (const [name, w, h, src, at, lw, cx, top] of COVERS) for (const lang of ['ru', 'en']) {
    const logo = url(path.join(ROOT, 'art/ui/ui', `logo_${lang}.png`));
    render(`<img src="${url(path.join(RAW, src + '.png'))}" style="inset:0;width:100%;height:100%;object-fit:cover;object-position:${at};filter:${GRADE}">
      <div class="f" style="background:${rays(26, .16, 'rgba(255,255,255,.20)')};-webkit-mask-image:radial-gradient(ellipse at 50% 60%,transparent 58%,#000 100%)"></div>
      <div class="f" style="background:linear-gradient(rgba(8,60,190,.34),transparent 34%),radial-gradient(ellipse at 50% 62%,transparent 60%,rgba(10,30,110,.34))"></div>
      <img src="${logo}" style="left:${cx * 100}%;top:${top * 100}%;width:${lw * 100}%;transform:translateX(-50%);filter:drop-shadow(0 ${h * .008}px ${h * .012}px rgba(6,20,80,.55))">`, w, h, path.join(STORE, name.replace(/(\.\w+)$/, `_${lang}$1`)));
  }
  fs.mkdirSync(PLAY, { recursive: true });
  for (const lang of ['ru', 'en']) render(`<img src="${url(path.join(RAW, 'wide.png'))}" style="left:0;bottom:-6%;width:100%;filter:${GRADE}">
    <div class="f" style="background:linear-gradient(rgba(8,60,190,.34),transparent 40%),radial-gradient(ellipse at 50% 62%,transparent 60%,rgba(10,30,110,.34))"></div>
    <img src="${url(path.join(ROOT, 'art/ui/ui', `logo_${lang}.png`))}" style="left:50%;top:1%;width:47%;transform:translateX(-50%);filter:drop-shadow(0 4px 6px rgba(6,20,80,.55))">`, 1024, 500, path.join(PLAY, `feature_${lang}.jpg`));
  render(`<div class="f" style="background:radial-gradient(circle at 50% 56%,#fff6a8 0,#ffd23a 26%,#ff9a1f 60%,#f2561c 100%)"></div><div class="f" style="background:${rays(16, .5, 'rgba(255,255,255,.24)')}"></div>
    <img src="${url(path.join(RAW, 'icon.png'))}" style="left:-6%;top:-5%;width:112%;filter:${GRADE} drop-shadow(0 0 0 #fff) drop-shadow(0 10px 14px rgba(90,20,0,.45))">`, 512, 512, path.join(STORE, 'icon_512.png'));
}

// Снимки: восемь с компьютера и три с телефона. Для Google Play те же восемь, но с управлением для пальцев, на русском и английском.
const c = (...list) => list.map(x => `js:(window.__cmd=window.__cmd||[]).push('${x.replace(/ /g, '~')}')`).join(';');
const G = 'window.__game';
const calm = `wait:1.1;until:${G}.ready&&!${G}.curtain,40`;
const race = (id, mirror = false) => `${c('speed 1', `go quick ${id} ${mirror}`)};${calm}`;
const RICH = [c('go leave'), calm, c('go popup', 'all', 'stars 3', 'coins 12400', 'blocks 60'), 'wait:0.4'];
const SLOW = 'speed 0.12'; // искры и пламя успевают разгореться, а машина почти стоит
// на вылет: три секунды до взрыва последнего
const KNOCK = [c('speed 1', 'go knock castle false'), calm, c('skip 5', 'at 300 -1|pack 7 -2.8 12 0.6 17 -3 -5 -3.2 24 0.5 30 -2 -9 -2|clock 3.2|item bomb|nitro 1|boom 3 5|speed 0.12'), 'wait:1.5'].join(';');
// вдвоём на одном экране: только снимки с компьютера
const DUO = [c('speed 1', 'look cat buggy 3', 'go two_knock false', 'go duo candy false'), calm, c('skip 5', 'as 1', 'at 150 -2', 'as 2', 'at 143 2', 'as 1|pack 10 -2.8 16 1 -20 0 22 -2 30 0 36 -2|item rocket|nitro 1|as 2|item bomb|nitro 1|speed 0.12'), 'wait:1.6', 'shot:6_duo', c('as 1', 'speed 1')].join(';');
const SHOTS = {
  pc: ['1920x1080', [], [
    c('look fox buggy 3', 'go page build'), 'wait:1.6', 'shot:1_build',
    race('beach'), c('skip 5', 'at 70 -1|pack 7 -2.6 11 -1 16 -3 -5 -3.4 22 0.5 28 -2 -9 -2|item rocket|nitro 1|speed 0.12'), 'wait:1.6', 'shot:2_race',
    c('look cat ufo 3'), race('sky'), c('skip 6', 'at 185 -1|pack 8 -2.6 13 1 19 -3 -6 -3.4 26 0.5 32 -2 -9 -2|item nitro|nitro 1|speed 0.12'), 'wait:1.6', 'shot:4_sky',
    c('look ghost hotrod 3'), KNOCK, 'shot:7_knock',
    c('look penguin bath 3'), race('farm'), c('skip 3', SLOW, 'wait drift 1', 'item bomb|pack 9 -2 13 1.4 18 -1 24 2 30 0 36 -2 42 0'), 'wait:1.3', 'shot:5_drift',
    c('look fox buggy 3', 'podium frog panda'), 'wait:4', 'shot:8_podium']],
  phone: ['960x540', ['--touch=1', '--dpr=2'], [
    c('look bull hotrod 3'), race('mine'), c('skip 4', SLOW, 'wait drift 1', 'item nitro3 3'), 'wait:1.3', 'shot:1_mine',
    c('look frog coco 3'), race('castle'), c('skip 12', 'at 470 0', 'speed 0.3', 'nitro 1', 'item coconut'), 'wait:1.2', 'shot:2_castle',
    c('speed 1', 'go leave'), calm, c('go page build'), 'wait:1.4', 'shot:3_build']],
};
SHOTS.play = ['960x540', ['--touch=1', '--dpr=2'], [...SHOTS.pc[2]]];
SHOTS.pc[2].push(DUO);
// Взрыв и прыжок ловить на ходу трудно, поэтому это кадры ролика (tools/kart/trailer/shoot.js): надписей на них нет, подходят всем языкам.
const FRAMES = { '3_smash': 'smash_mine/00044.jpg', '6_glide': 'race_snow/00030.jpg' };
function screens(bundle, langs, only) { // only: --pc, --phone или --play, переснять часть
  for (const lang of langs) for (const [kind, [size, flags, steps]] of Object.entries(SHOTS)) {
    if ((only && only !== '--' + kind) || (kind === 'play' && lang !== 'ru' && lang !== 'en')) continue;
    const dir = kind === 'play' ? path.join(PLAY, 'screens_' + lang) : path.join(STORE, 'screens', lang), name = kind === 'play' ? '' : kind;
    fs.mkdirSync(dir, { recursive: true });
    for (const f of fs.readdirSync(dir)) if (f.startsWith(name)) fs.rmSync(path.join(dir, f));
    const raw = path.join(RAW, `${lang}_${kind}`);
    fs.rmSync(raw, { recursive: true, force: true });
    const r = spawnSync(process.execPath, [path.join(__dirname, 'web_smoke.js'), bundle, raw, '--size=' + size, '--platform=1', '--lang=' + lang, ...flags, '--steps=' + ['ready', `until:${G}&&${G}.ready,30`, 'wait:0.4', ...RICH, ...steps].join(';')], { encoding: 'utf8', maxBuffer: 1 << 26 });
    const bad = (r.stdout + r.stderr).split('\n').filter(l => /\[lua-err\]|\[js-err\]|\[fail\]|unknown/.test(l));
    if (r.status !== 0 || bad.length) { console.error(bad.join('\n') || r.stderr); process.exitCode = 1; }
    for (const f of fs.readdirSync(raw).filter(f => f.endsWith('.png'))) spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', path.join(raw, f), '-q:v', '2', path.join(dir, `${name}${f.replace(/_\d+x\d+\.png$/, '.jpg')}`)]);
    if (kind !== 'phone') for (const [shot, frame] of Object.entries(FRAMES)) {
      if (kind === 'pc' && shot === '6_glide') continue; // на компьютере шестой снимок занят игрой вдвоём
      const f = path.join(ROOT, 'dist', 'trailer', 'clips', frame);
      if (fs.existsSync(f)) fs.copyFileSync(f, path.join(dir, `${name}${shot}.jpg`)); else console.error('нет кадра ' + frame + ': сначала shoot.js');
    }
    console.log(lang, kind, fs.readdirSync(dir).length + ' снимков в папке');
  }
}

fs.mkdirSync(RAW, { recursive: true });
fs.mkdirSync(STORE, { recursive: true });
const [, , what, ...rest] = process.argv;
if (what === 'covers') covers();
else if (what === 'screens' && rest[0]) {
  const langs = rest.slice(1).filter(a => !a.startsWith('--'));
  screens(path.resolve(rest[0]), langs.length ? langs : ['ru', 'en', 'tr', 'es', 'pt', 'de'], rest.find(a => a.startsWith('--')));
}
else { console.error('covers | screens <папка сборки> [языки]'); process.exit(2); }
