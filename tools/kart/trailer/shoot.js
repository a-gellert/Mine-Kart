#!/usr/bin/env node
// Shoots the clips of the trailer in a hidden browser, frame by frame: node tools/kart/trailer/shoot.js [--draft] [--ru] [clip …] -> dist/trailer/clips/<clip>/*.jpg
// Needs a build with the commands of the checks: python tools/kart/build.py bridge --bench. The clock of the page is ours, so every frame is even.
const path = require('path'), fs = require('fs');
const { spawnSync } = require('child_process');
const ROOT = path.resolve(__dirname, '../../..'), DRAFT = process.argv.includes('--draft'), RU = process.argv.includes('--ru'); // --ru build_ui: the shot with words on it, for the Russian trailer
const want = process.argv.slice(2).filter(a => !a.startsWith('--'));
const FPS = DRAFT ? 10 : 60, SIZE = DRAFT ? '640x360' : '1920x1080', OUT = path.join(ROOT, 'dist', 'trailer', DRAFT ? 'draft' : 'clips');
const G = 'window.__game', c = (...l) => l.map(x => `js:(window.__cmd=window.__cmd||[]).push('${x.replace(/ /g, '~')}')`).join(';');
const calm = `wait:1;until:${G}.ready&&!${G}.curtain,60`;
const go = (id, look) => [c('film off', 'photo 0', 'speed 1', `look ${look}`, `go quick ${id} false`), calm, `until:${G}.phase=='race',20`, c('photo 1', 'auto 1')];
const home = [c('film off', 'photo 0', 'go leave'), calm];
const stand = (look, turn) => [c(`look ${look}`, 'go page garage'), 'wait:0.6', c('photo 1', 'frame 0 5.0 0.15'), 'wait:1.2', c(`film turn ${turn}`)];
const film = (name, secs, ...last) => ({ name, secs, last: last.map(x => x.replace(/ /g, '~')).join('|') });

// Clips of one track go one after another: a track is loaded once.
const boom = (at, n, r, ...more) => [`later ${at} boom ${n} ${r}`, ...more.map(q => `later ${at} smash ${q} 40`), `later ${at + 0.06} speed 0.4`, `later ${at + 1.1} speed 1`];
const ROLLS = [
  ['beach', [
    ...go('beach', 'fox buggy 3'), c('skip 2'),
    film('race_beach', 1.6, 'at 70 -1', 'pack 7 -2.6 11 -1 16 -3 -4 -3.4 22 0.5 28 -2 -9 -2', 'nitro 0.7', 'film low me 6 1.5 1.0'),
    film('smash_beach', 1.7, 'at 170 0.5', 'pack 9 -1.8 12 1.6 15.5 -0.4 -14 -2.4 30 0 40 0 50 0', 'film low me 6 1.2 1.0', ...boom(0.3, 2, 10, 1, 2, 3)),
    ...home, c('look fox buggy 3', 'blocks 90', 'go page build'), 'wait:1.2', film('build_ui', 1.6, 'craft buggy 2.8'),
    c('photo 1', 'frame 0 4.6 0.15'), 'wait:1', film('build_near', 3.1, 'craft buggy 2.2', 'film turn 1.1'), c('film off', 'photo 0')]],
  ['candy', [
    ...go('candy', 'frog coco 3'), c('skip 6'), film('race_candy', 1.6, 'at 72 0.5', 'pack 6 -2 10 -0.5 15 -2.6 -4 -3 24 1 30 -1 -9 -2', 'nitro 0.8', 'film low me 5.6 1.4 1.0'),
    film('smash_candy', 1.7, 'at 120 -1.5', 'pack 4 2 9 -1 14 1 -7 -2 40 0 50 0 60 0', 'film side 1 4.4 1.5', 'later 0.35 strike 1 flip', 'later 0.35 smash 1 40', 'later 0.4 speed 0.4', 'later 1.3 speed 1'),
    ...home, ...stand('frog coco 3', 1.4), film('kart_coco', 0.9)]],
  ['jungle', [
    ...go('jungle', 'bull hotrod 3'), c('skip 5'), film('race_jungle', 1.6, 'at 316 0.5', 'pack 7 -2 11 -0.5 16 -2.4 -4 -3 24 1 30 -1 -9 -2', 'nitro 0.8', 'film low me 5.6 1.4 1.0'),
    film('smash_rocket', 1.6, 'at 200 0', 'pack -5.5 0.3 40 -2 48 2 -14 -3 60 0 70 0 80 0', 'foe 1 rocket', 'film front me 6.5 1.4', 'later 0.5 speed 0.6')]],
  ['snow', [
    ...go('snow', 'penguin bath 3'), c('skip 3'), film('race_snow', 1.7, 'wait glide', 'film side me 6 1'),
    ...home, ...stand('shark truck 3', 1.4), film('kart_truck', 0.9)]],
  ['mine', [
    ...go('mine', 'bull hotrod 3'), c('skip 2'), film('race_mine', 1.6, 'at 130 0', 'pack 8 -2 13 2 20 0 -5 -2.4 -8 2 40 0 50 0', 'nitro 1', 'film top me 7 4'),
    c('skip 4'), film('smash_mine', 1.7, 'pack 9 -1.5 12 1.8 15 0 -6 2 40 0 50 0 60 0', 'film low me 5.6 1.0 1.0', ...boom(0.25, 2, 10, 1, 2, 3)),
    ...home, ...stand('bull hotrod 3', 1.4), film('kart_hotrod', 0.9)]],
  ['neon', [
    ...go('neon', 'cat ufo 3'), c('skip 8'), film('race_neon', 1.6, 'at 40 0', 'pack 7 -2.4 12 2.2 18 0 -5 2.4 26 -2 34 2 -9 -2', 'nitro 2.2', 'film low me 5 0.4'),
    film('smash_neon', 1.0, 'at 150 0', 'pack 8 -1.6 11 1.8 14 0 -7 2 40 0 50 0 60 0', 'film low me 5.6 -1.0 1.0', ...boom(0.12, 2, 10, 1, 2, 3)),
    film('front_neon', 1.7, 'at 45 0', 'speed 1', 'pack -3.6 2.2 -4.4 -2.3 -8 0.3 -11 2.2 -12 -2.2 -16 1 -17 -1', 'film front me 6.5 0.9'),
    ...home, ...stand('cat ufo 3', 1.4), film('kart_ufo', 0.9), c('film off'),
    c('podium frog panda'), 'wait:1.2', c('photo 1'), film('podium', 2.4, 'film podium 8.6 2.0 0.05')]],
];
const clips = r => r.filter(x => x.name).map(x => x.name);
for (const [id, list] of ROLLS) {
  if (want.length && !want.includes(id) && !clips(list).some(n => want.includes(n))) continue;
  const steps = ['ready', `until:${G}&&${G}.ready,60`, 'wait:0.4', c('go leave'), calm, c('go popup', 'all', 'stars 3'), 'wait:0.3',
    ...list.filter(x => !x.name || !want.length || want.includes(id) || want.includes(x.name)).map(x => x.name ? `film:${x.name},${x.secs},${FPS},${x.last}` : x)].join(';');
  const tmp = path.join(OUT, '_' + id);
  const r = spawnSync(process.execPath, [path.join(ROOT, 'tools/kart/web_smoke.js'), path.join(ROOT, 'dist/web/bridge_bench'), tmp, '--size=' + SIZE, '--platform=1', '--vtime=1', '--touch=1', '--lang=' + (RU ? 'ru' : 'en'), '--steps=' + steps], { encoding: 'utf8', maxBuffer: 1 << 28 });
  const bad = (r.stdout + r.stderr).split('\n').filter(l => /\[lua-err\]|\[js-err\]|\[fail\]|unknown|ERROR/.test(l));
  if (bad.length) { console.error(id, bad.join('\n')); process.exitCode = 1; }
  for (const n of clips(list)) {
    const from = path.join(tmp, n), to = path.join(OUT, n + (RU ? '_ru' : ''));
    if (!fs.existsSync(from)) continue;
    fs.rmSync(to, { recursive: true, force: true }); fs.renameSync(from, to);
    console.log(n, fs.readdirSync(to).length - 1, 'frames');
  }
  fs.rmSync(tmp, { recursive: true, force: true });
}
