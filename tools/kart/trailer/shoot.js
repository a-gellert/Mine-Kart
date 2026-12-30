#!/usr/bin/env node
// Shoots the clips of the trailer in a hidden browser, frame by frame: node tools/kart/trailer/shoot.js [--draft] [--ru] [--pc] [clip or roll …] -> dist/trailer/clips/<clip>[_ru][_pc]/*.jpg
// Needs a build with the commands of the checks: python tools/kart/build.py bridge --bench. The clock of the page is ours, so every frame is even.
// Clips with the screen of the game on them (WORDS) have their own version for the Russian trailer (--ru) and for the one of the computer (--pc, no buttons for fingers).
const path = require('path'), fs = require('fs');
const { spawnSync } = require('child_process');
const has = f => process.argv.includes(f);
const ROOT = path.resolve(__dirname, '../../..'), DRAFT = has('--draft'), RU = has('--ru'), PC = has('--pc');
const WORDS = ['build_ui', 'knock_last', 'knock_out', 'knock_win', 'duo_race', 'duo_hit'];
const want = process.argv.slice(2).filter(a => !a.startsWith('--'));
if ((RU || PC) && !want.length) want.push(...WORDS.filter(n => PC || !n.startsWith('duo')));
if (want.some(n => n.startsWith('knock'))) want.push('knock'); // the shots of the knockout go together: each one leaves fewer karts
const FPS = DRAFT ? 10 : 60, SIZE = DRAFT ? '640x360' : '1920x1080', OUT = path.join(ROOT, 'dist', 'trailer', DRAFT ? 'draft' : 'clips');
const G = 'window.__game', c = (...l) => l.map(x => `js:(window.__cmd=window.__cmd||[]).push('${x.replace(/ /g, '~')}')`).join(';');
const calm = `wait:1;until:${G}.ready&&!${G}.curtain,60`;
const start = order => [c(order), calm, `until:${G}.phase=='race',20`];
const go = (id, look, ...more) => [c('film off', 'photo 0', 'speed 1', `look ${look}`, ...more), ...start(`go quick ${id} false`), c('photo 1', 'auto 1')];
const home = [c('film off', 'photo 0', 'speed 1', 'go leave'), calm];
const stand = (look, turn) => [c(`look ${look}`, 'go page garage'), 'wait:0.6', c('photo 1', 'frame 0 5.0 0.15'), 'wait:1.2', c(`film turn ${turn}`)];
const film = (name, secs, ...last) => ({ name, secs, last: last.map(x => x.replace(/ /g, '~')).join('|') });

// Clips of one track go one after another: a track is loaded once.
const boom = (at, n, r, ...more) => [`later ${at} boom ${n} ${r}`, ...more.map(q => `later ${at} smash ${q} 40`), `later ${at + 0.06} speed 0.4`, `later ${at + 1.1} speed 1`];
const PACK = 'pack 7 -2.6 11 -1 16 -3 -4 -3.4 22 0.5 28 -2 -9 -2', FAR = '40 0 50 0 60 0';
const NEW = 'fit cannon 5 spring 4 prop 4 spikes 5'; // the kart of the workshop shots shows the new blocks
const ROLLS = [
  ['beach', [
    ...go('beach', 'fox buggy 3'), c('skip 2'), film('race_beach', 1.0, 'at 70 -1', PACK, 'nitro 0.7', 'film low me 6 1.5 1.0'),
    ...home, c('look fox buggy 3', NEW, 'blocks 90', 'go page build'), 'wait:1.2', film('build_ui', 1.0, 'craft buggy 1.9'),
    c('photo 1', 'frame 0 4.6 0.15'), 'wait:1', film('build_near', 2.4, 'craft buggy 1.7', 'film turn 1.1'), c('film off', 'photo 0')]],
  ['desert', [
    ...go('desert', 'mummy hotrod 3'), c('skip 2'), film('race_desert', 1.7, 'at 484 -1', 'pack 7 -2.6 11 -1 16 -3 -7 -4 22 0.5 28 -2 -14 -2', 'nitro 1.2', 'film low me 6 1.4 1.0'),
    film('new_mummy', 1.7, 'lap', 'at 128 1.5', 'pack 13 -2 24 1 30 -3 -8 -2.4 -12 2 60 0 70 0', 'film top me 5.6 3.2 1.0', 'later 0.05 item special', 'later 0.25 use'),
    ...home, ...stand('mummy hotrod 3', 0.45), film('kart_mummy', 0.9)]],
  ['farm', [
    ...go('farm', 'sheep truck 3'), c('skip 3'), film('race_farm', 1.7, 'at 684 -1', PACK, 'nitro 1.2', 'film low me 6 1.4 1.0'),
    film('new_sheep', 1.7, 'at 176 0', 'pack 10 -1.8 13 1.8 17 0 -8 -2.4 60 0 70 0 80 0', 'film top me 6 3.6 1.0', 'later 0.02 item special', 'later 0.15 use', 'later 0.5 speed 0.45', 'later 1.5 speed 1'),
    ...home, ...stand('sheep truck 3', 0.45), film('kart_sheep', 0.9)]],
  ['sky', [
    ...go('sky', 'unicorn ufo 3'), c('skip 2'), film('hook_sky', 1.0, 'at 178 0', PACK, 'item special', 'use', 'film low me 6 1.2 1.1'),
    c('skip 3'), film('race_glide', 1.7, 'wait glide', 'film side me 6 1'),
    ...home, ...stand('unicorn ufo 3', 0.45), film('kart_unicorn', 0.9), c('film off'),
    c('look fox buggy 3', 'podium ghost sheep'), 'wait:1.2', c('photo 1'), film('podium', 2.4, 'film podium 8.6 2.0 0.05')]],
  ['candy', [
    ...go('candy', 'bull hotrod 3', 'fit cannon 8'), c('skip 2', 'lap', 'at 112 0', 'pack 200 0 210 0 220 0 230 0 240 0 250 0 260 0', 'skip 6'), // nobody near: the cannon waits loaded
    film('new_cannon', 1.7, 'lap', 'at 122 0.8', 'speed 0.3', 'pack 9.5 0.4 16 3 23 -2 -12 -2.8 90 0 100 0 110 0', 'film top me 4.8 3.0 0.95', 'later 0.85 speed 0.55', 'later 1.4 speed 1')]],
  ['castle', [
    ...go('castle', 'ghost hotrod 3'), c('skip 2'), film('race_castle', 1.0, 'at 470 -1', PACK, 'nitro 1.2', 'film low me 6 1.4 1.0'),
    film('hook_castle', 1.0, 'at 300 -1', 'pack 8 -2 11 1.4 14 0 -7 2 ' + FAR, 'film low me 5.6 -1.0 1.0', ...boom(0.12, 2, 10, 1, 2, 3)),
    film('new_ghost', 1.7, 'at 300 0', 'pack 8 -0.6 13 0.8 18 -0.4 -6 -2.4 24 1 30 -1 60 0', 'item special', 'use', 'film low me 6.5 1.8 1.0'),
    ...home, ...stand('ghost hotrod 3', 0.45), film('kart_ghost', 0.9)]],
  // not in the trailer: gen_store.js takes two screenshots from here
  ['snow', [...go('snow', 'penguin bath 3'), c('skip 3'), film('race_snow', 1.7, 'wait glide', 'film side me 6 1')]],
  ['mine', [...go('mine', 'bull hotrod 3'), c('skip 6'), film('smash_mine', 1.7, 'pack 9 -1.5 12 1.8 15 0 -6 2 ' + FAR, 'film low me 5.6 1.0 1.0', ...boom(0.25, 2, 10, 1, 2, 3))]],
  // the last one is out: the bomb on the screen counts down
  ['knock', [
    c('film off', 'photo 0', 'speed 1', 'look ghost hotrod 3'), ...start('go knock castle false'), c('auto 1'), 'wait:9.5', // the hint leaves
    film('knock_last', 1.7, 'lap', 'at 262 0.4', 'pack 4 -4 9 4.4 16 -3.6 -9 4 24 3 30 -3 36 1', 'clock 3.4', 'item bomb', 'nitro 1.2', 'film low me 4.6 1.2 1.1'),
    film('knock_out', 1.7, 'lap', 'at 122 -1', 'pack 20 -2 26 1 32 -3 -4.2 1.8 38 0.5 44 -2 50 1', 'clock 0.75', 'film orbit me 0.2 0.45 7.5', 'later 0.78 speed 0.4'),
    c('film off', 'speed 1', 'lead 40', 'skip 0.05', ...Array(5).fill(['clock 0.01', 'skip 0.1']).flat(), 'clock 99', 'lead -200', 'skip 0.05', 'lead 3', 'wait at 588', 'lead -60', 'skip 0.05', 'lead 6'), 'wait:1.2', c('lead -60', 'skip 0.05', 'lead 6'), 'wait:0.2',
    film('knock_win', 1.7, 'clock 0.6', 'film orbit me 0.15 0.4 7', 'later 0.62 speed 0.4')]],
  // two on one screen: only for the trailer of the computer
  ['duo', [
    c('film off', 'photo 0', 'speed 1', 'look cat buggy 3', 'go two_knock false'), ...start('go duo candy false'), c('as 1', 'auto 1', 'as 2', 'auto 1', 'skip 3'),
    film('duo_race', 1.7, 'as 1', 'at 66 -2', 'as 2', 'at 60 2', 'as 1', 'pack 10 -2.8 16 1 -20 0 22 -2 30 0 36 -2', 'item rocket', 'nitro 1.2', 'as 2', 'item bomb', 'nitro 1.2'),
    film('duo_hit', 1.7, 'as 1', 'at 150 -1', 'as 2', 'at 141 1.5', 'as 1', 'pack 14 -2.8 6.5 -1 11 1 26 -2 34 0 40 -2', 'as 2', 'item bomb', 'later 0.25 boom 2 8', 'later 0.25 smash 3 40', 'later 0.32 speed 0.5', 'later 1.3 speed 1'), c('as 1')]],
];
const clips = r => r.filter(x => x.name).map(x => x.name);
for (const [id, list] of ROLLS) {
  if (id === 'duo' && !PC) continue;
  if (want.length && !want.includes(id) && !clips(list).some(n => want.includes(n))) continue;
  const steps = ['ready', `until:${G}&&${G}.ready,60`, 'wait:0.4', c('go leave'), calm, c('go popup', 'all', 'stars 3'), 'wait:0.3',
    ...list.filter(x => !x.name || !want.length || want.includes(id) || want.includes(x.name)).map(x => x.name ? `film:${x.name},${x.secs},${FPS},${x.last}` : x)].join(';');
  const tmp = path.join(OUT, '_' + id);
  const r = spawnSync(process.execPath, [path.join(ROOT, 'tools/kart/web_smoke.js'), path.join(ROOT, 'dist/web/bridge_bench'), tmp, '--size=' + SIZE, '--platform=1', '--vtime=1', '--touch=' + (PC ? 0 : 1), '--lang=' + (RU ? 'ru' : 'en'), '--steps=' + steps], { encoding: 'utf8', maxBuffer: 1 << 28 });
  const bad = (r.stdout + r.stderr).split('\n').filter(l => /\[lua-err\]|\[js-err\]|\[fail\]|unknown|ERROR/.test(l));
  if (bad.length) { console.error(id, bad.join('\n')); process.exitCode = 1; }
  for (const n of clips(list)) {
    const from = path.join(tmp, n), to = path.join(OUT, n + (RU ? '_ru' : '') + (PC ? '_pc' : ''));
    if (!fs.existsSync(from)) continue;
    fs.rmSync(to, { recursive: true, force: true }); fs.renameSync(from, to);
    console.log(n, fs.readdirSync(to).length - 1, 'frames');
  }
  fs.rmSync(tmp, { recursive: true, force: true, maxRetries: 20, retryDelay: 200 }); // the browser lets its profile go a little later
}
