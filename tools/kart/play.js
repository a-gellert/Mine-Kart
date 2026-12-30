// Сценарии проверки игры в невидимом браузере (один за другим, снимки и ошибки каждого).
//   node tools/kart/play.js <папка сборки> <папка снимков> [имя сценария ...]
// Нужна сборка с командами: python tools/kart/build.py bridge --debug или --bench.
const { spawnSync } = require('child_process');
const path = require('path');
const fs = require('fs');

const [bundle, out, ...only] = process.argv.slice(2);
if (!bundle || !out) { console.error('node tools/kart/play.js <bundle> <out> [scenario ...]'); process.exit(2); }

const c = (...list) => list.map(x => `js:(window.__cmd=window.__cmd||[]).push('${x.replace(/ /g, '~')}')`).join(';');
const G = 'window.__game';
const until = (cond, s = 30) => `until:${cond},${s}`;
const calm = `wait:0.5;${until(`${G}.ready&&!${G}.curtain`, 40)}`; // занавес поднят
const start = `ready;${until(`${G}&&${G}.ready`)};wait:0.4`;
const race = (track, mirror = false) => `${c(`go quick ${track} ${mirror}`)};${calm}`;
const finish = `${c('skip 200')};${until(`${G}.popup=='unlock'||${G}.screen=='result'`, 25)}`;
const menu = `${c('go leave')};${calm}`;
// подставные геймпады: __pad(номер, { b: нажатые кнопки, x: стик }); без точек с запятой, ими разделяются шаги
const PADS = `js:window.__pads=[null,null,null,null],navigator.getGamepads=()=>window.__pads,window.__pad=(i,s={},fresh=!window.__pads[i],on=k=>(s.b||[]).includes(k))=>(window.__pads[i]={id:'Standard Gamepad',index:i,connected:true,mapping:'standard',timestamp:performance.now(),`
  + `axes:[s.x||0,0,0,0],buttons:[...Array(17).keys()].map(k=>({pressed:on(k),touched:on(k),value:on(k)?1:0}))},fresh&&window.dispatchEvent(Object.assign(new Event('gamepadconnected'),{gamepad:window.__pads[i]})),i)`;
const PC = ['--size=1280x720'], PHONE = ['--size=844x390', '--touch=1', '--dpr=2'], FAKE = '--platform=1';
const TRACKS = ['beach', 'jungle', 'candy', 'snow', 'mine', 'neon'], NEW = ['desert', 'farm', 'castle', 'sky'];

const S = {
  first: [[...PC, '--lang=ru'], [start, `expect:${G}.screen=='race'`, 'shot:start', 'keydown:ArrowUp', until(`${G}.t>4`), `expect:${G}.v>18`, 'shot:drive',
    'key:Escape', 'wait:0.4', `expect:${G}.paused`, 'shot:pause', 'tap:resume', 'wait:0.4', `expect:!${G}.paused`,
    'hide', 'wait:0.8', `expect:${G}.popup=='pause'`, 'show', 'tap:resume', 'keyup:ArrowUp', finish, 'wait:2.5', 'shot:result', `expect:${G}.races==1&&${G}.coins>0`,
    'tap:next', calm, 'wait:0.8', `expect:${G}.screen=='menu'`, 'shot:menu', `expect:window.__log.indexOf('game_ready')>=0`]],
  drive: [[...PC], [start, until(`${G}.phase=='race'`), c('wait at 205', 'auto 0'), until(`${G}.dist>190`), 'keydown:ArrowUp', 'keydown:ArrowLeft', 'keydown:Space', 'wait:0.45', `expect:${G}.drift==-1`, 'shot:drift', 'keyup:Space', 'keyup:ArrowLeft',
    c('item rocket'), until(`${G}.item=='rocket'`, 3), `expect:${G}.item=='rocket'`, 'shot:item', 'key:KeyE', until(`${G}.item==''`, 3), `expect:${G}.item==''`, 'shot:rocket', 'keyup:ArrowUp']],
  touch: [[...PHONE], [start, `expect:${G}.touch`, until(`${G}.t>3`), `expect:${G}.v>18`, c('wait at 205', 'auto 0'), until(`${G}.dist>190`), 'down:1,54,325', 'down:2,780,319', 'wait:0.45', `expect:${G}.drift==-1`, 'shot:drift', 'up:2', 'up:1',
    c('item rocket'), 'wait:0.3', 'down:3,782,220', 'wait:0.2', 'up:3', 'wait:0.3', `expect:${G}.item==''`, 'shot:item', 'size:390,844', 'wait:0.8', `expect:${G}.paused`, 'shot:portrait', 'size:844,390', 'wait:0.6', 'shot:back']],
  cup: [[...PC, FAKE], [start, menu, c('go popup'), c('go cup 1 1'), calm, 'shot:race1', finish, 'wait:2.5', 'shot:table', 'tap:next', calm, 'wait:1', until(`${G}.track=='jungle'&&${G}.screen=='race'`), calm, finish, 'wait:2', 'tap:next', 'wait:1', until(`${G}.track=='candy'&&${G}.screen=='race'`, 40), calm,
    finish, 'wait:2', 'shot:last', 'tap:next', 'wait:1', until(`${G}.screen=='podium'`), calm, 'wait:2.5', 'shot:podium', 'tap:next', 'wait:1.5', calm, 'shot:news', `expect:window.__log.some(x=>x=='ad:interstitial')`]],
  shop: [[...PC, FAKE], [start, menu, c('go popup', 'coins 0'), 'wait:0.4', c('go page shop'), 'wait:0.9', 'shot:shop', 'tap:iap_coins_s', 'wait:0.9', `expect:${G}.coins==5000`, `expect:window.__log.indexOf('consume:coins_s')>0`, 'shot:bought', 'tap:ok', 'wait:0.4',
    'tap:iap_starter', 'wait:0.9', `expect:${G}.coins==9000&&${G}.noads&&${G}.karts==2`, 'shot:starter', 'tap:ok', 'wait:0.5', 'tap:free', 'wait:1.6', `expect:${G}.coins==9200`, 'shot:free', 'js:window.__payFail=1', 'tap:iap_coins_m', 'wait:0.8', `expect:${G}.coins==9200`]],
  menu: [[...PC, FAKE], [start, menu, 'wait:1', c('go popup gift'), 'wait:0.6', 'shot:gift', 'tap:gift_ad', 'wait:1.8', `expect:${G}.coins==300&&${G}.gift==1`, 'shot:gift2', c('go popup tasks'), 'wait:0.6', 'shot:tasks', c('go popup'), c('go board'), 'wait:0.8', 'shot:board', c('go popup settings'), 'wait:0.6', 'shot:settings',
    'tap:auth', 'wait:0.8', `expect:window.__log.indexOf('authorize')>0`, 'tap:lang_en', 'wait:0.5', `expect:${G}.lang=='en'`, 'shot:english']],
  garage: [[...PC, FAKE], [start, menu, c('go popup', 'coins 9000', 'go page garage'), 'wait:0.8', 'shot:karts', c('go pick kart coco'), 'wait:0.5', 'shot:look', c('go buy kart coco'), 'wait:0.6', `expect:${G}.kart=='coco'&&${G}.coins==7800`, c('go tab up'), 'wait:0.5', c('go upgrade engine'), 'wait:0.4', `expect:${G}.coins<7800`, 'shot:up',
    c('go tab driver'), 'wait:0.6', 'shot:drivers', c('go tab paint'), 'wait:0.6', c('go pick paint bubble'), 'wait:0.4', 'shot:paint', c('go tab trail'), 'wait:0.6', c('go pick trail rainbow'), 'wait:0.5', 'shot:trail', c('go try dragster'), 'wait:1.5', calm, `expect:${G}.screen=='race'`, 'wait:3', 'shot:try']],
  // мастерская: снять, поставить, вернуть; гонка на том, что собрано
  build: [[...PC, FAKE], [start, menu, c('go popup', 'blocks 20', 'go page build'), 'wait:1.2', `expect:${G}.blocks>20`, 'shot:open', c('go tool clear'), 'wait:0.4', c('go tool stock'), 'wait:0.6', 'shot:reset', c('go block motor'), 'wait:0.3', 'shot:motor', 'tap:drive', 'wait:1', until(`${G}.screen=='race'`), calm, until(`${G}.phase=='race'`), c('auto 1', 'skip 5', [1, 2, 3, 4, 5, 6, 7, 8].map(n => `strike ${n} flip`).join('|')), until(`${G}.lost>0`, 3), 'shot:blocks', `expect:${G}.lost>0`]],
  // щит на соперниках в конце одной гонки не должен ломать следующую
  again: [[...PC], [start, menu, ...['beach', 'candy', 'beach'].map(t => `${race(t)};${until(`${G}.phase=='race'`)};${c('auto 1|skip 3|foe 1 bubble|foe 2 bubble|foe 3 bubble')};wait:0.6`), 'shot:end']],
  inflate: [[...PC, '--query=inflate=1&img=1'], [start, menu, race('mine'), 'wait:1', 'shot:mine', `expect:${G}.track=='mine'`]],
  trial: [[...PC], [start, menu, c('go trial beach false'), calm, finish, 'wait:2.5', 'shot:first', until(`${G}.record>60`, 5), 'tap:again', 'wait:1', calm, until(`${G}.ghost`, 5), c('skip 3'), 'wait:0.8', 'shot:ghost']],
  tracks: [[...PC], [start, ...TRACKS.map((t, i) => `${race(t, i % 2 === 1)};${c('skip 25')};wait:0.6;shot:${t};${c('wait glide')};wait:0.3;shot:${t}_air;${finish};wait:0.5;expect:${G}.track=='${t}'`)]],
  tracks2: [[...PC], [start, ...NEW.map((t, i) => `${race(t, i % 2 === 1)};${c('skip 25')};wait:0.6;shot:${t};${c('wait glide')};wait:0.3;shot:${t}_air;${finish};wait:0.5;expect:${G}.track=='${t}'`)]],
  pages: [[...PC, FAKE], [start, menu, c('go popup', 'stars 1', 'go page cups'), 'wait:0.8', 'shot:cups', c('go page quick'), 'wait:0.8', 'shot:quick', c('go mirror true'), 'wait:0.6', 'shot:mirror', c('go page trial'), 'wait:0.8', 'shot:trial', c('stars 0', 'go page quick'), 'wait:0.6', 'shot:locked']],
  pages_phone: [[...PHONE, FAKE], [start, menu, c('go popup', 'stars 1', 'go page cups'), 'wait:0.8', 'shot:cups', c('go page quick'), 'wait:0.8', 'shot:quick', c('go page trial'), 'wait:0.8', 'shot:trial']],
  // гонка на вылет: отсчёт, вылет соперника, вылет игрока, победа
  knock: [[...PC, FAKE], [start, menu, c('go popup'), 'wait:0.5', 'shot:home', 'tap:knock', 'wait:0.8', 'shot:page', c('go knock beach false'), calm, until(`${G}.phase=='race'`), `expect:${G}.mode=='knock'&&${G}.alive==8`, c('auto 1', 'skip 6', 'lead 10', 'clock 4.4'), 'wait:1', 'shot:count',
    until(`${G}.alive==7`, 8), 'wait:0.35', 'shot:gone', `expect:!${G}.out`, c('auto 0', 'clock 9'), 'wait:7', c('clock 0.4'), until(`${G}.out`, 5), 'wait:0.4', 'shot:out', until(`${G}.screen=='result'`, 12), 'wait:2.5', 'shot:lost', `expect:${G}.races==1`,
    'tap:again', 'wait:1', until(`${G}.screen=='race'`), calm, until(`${G}.phase=='race'`), c('auto 1', 'skip 4'), ...[1, 2, 3, 4, 5, 6, 7].flatMap(n => [c('lead 14', 'clock 0.2'), until(`${G}.alive==${8 - n}`, 6)]), 'wait:0.6', 'shot:won', until(`${G}.screen=='result'`, 12), 'wait:2.5', `expect:${G}.place==1`, 'shot:first']],
  // вдвоём: выбор, клавиши обоих, предметы, итог; потом на вылет
  duo: [[...PC, FAKE], [start, menu, c('go popup', 'all', 'go page duo'), 'wait:0.8', 'shot:setup', 'tap:driver2_next', 'wait:0.3', 'tap:kart2_next', 'wait:0.3', `js:window.__p2=${G}.p2`, 'tap:kart2_next', 'wait:0.3', `expect:${G}.p2!=window.__p2`, 'shot:chosen', 'tap:next', 'wait:0.8', 'shot:tracks',
    c('go duo candy false'), calm, 'shot:intro', until(`${G}.phase=='race'`), `expect:${G}.duo`, 'wait:2.5', `expect:${G}.v>12&&${G}.v2>12`, 'shot:go', c('as 1', 'item nitro', 'as 2', 'item coconut'), until(`${G}.item2=='coconut'`, 3), `expect:${G}.item=='nitro'&&${G}.item2=='coconut'`, 'shot:items', 'key:KeyL', 'wait:0.2', `expect:${G}.item2==''||${G}.stun2>0`, 'wait:1.5', 'key:KeyL', until(`${G}.item2==''`, 3), `expect:${G}.item2==''&&${G}.item=='nitro'`, 'key:KeyE', until(`${G}.item==''`, 3),
    'keydown:ArrowLeft', 'keydown:Enter', 'wait:0.5', `expect:${G}.drift2!=0&&${G}.drift==0`, 'shot:drift', 'keyup:Enter', 'keyup:ArrowLeft', 'keydown:KeyK', 'wait:0.4', 'shot:back', 'keyup:KeyK', 'key:Escape', 'wait:0.5', `expect:${G}.paused`, 'shot:pause', 'tap:resume', c('skip 30'), 'wait:1.5', 'shot:mid', c('skip 200'), until(`${G}.screen=='result'`, 20), 'wait:2.5', 'shot:result', `expect:!${G}.duo`,
    'tap:next', 'wait:1', calm, `expect:${G}.page=='duo'`]],
  duo_knock: [[...PC, FAKE], [start, menu, c('go popup', 'all', 'go two_knock true', 'go duo castle true'), 'wait:1', until(`${G}.screen=='race'`), calm, until(`${G}.phase=='race'`), c('as 1', 'auto 1', 'as 2', 'auto 1', 'skip 5', 'as 1', 'lead 12', 'as 2', 'clock 4.2'), 'wait:1', 'shot:count', 'wait:4', ...[1, 2, 3, 4, 5, 6].flatMap(() => [c('as 1', 'lead 14', 'clock 0.2'), 'wait:0.4']), 'wait:0.5', 'shot:second_out', 'wait:3', 'shot:watch',
    ...[1, 2, 3, 4, 5, 6].flatMap(() => [c('lead 14', 'clock 0.2'), 'wait:0.4']), until(`${G}.screen=='result'`, 15), 'wait:2.5', 'shot:result']],
  // геймпады: один у второго игрока, два делятся по номерам, в меню работают крестик и кружок
  pads: [[...PC, FAKE], [start, menu, c('go popup'), PADS, 'js:window.__pad(0)', 'wait:0.4', c('go duo beach false'), 'wait:1', until(`${G}.screen=='race'`), calm, until(`${G}.phase=='race'`), 'wait:2.5', 'js:window.__pad(0,{b:[5],x:-1})', 'wait:0.5', `expect:${G}.drift2!=0&&${G}.drift==0`, 'shot:one', 'js:window.__pad(0)', 'wait:0.4',
    c('as 1', 'item nitro', 'as 2', 'item nitro'), until(`${G}.item2=='nitro'`, 3), 'js:window.__pad(0,{b:[2]})', until(`${G}.item2==''`, 3), `expect:${G}.item=='nitro'`, 'js:window.__pad(0)', 'js:window.__pad(1)', 'wait:0.4', 'js:window.__pad(0,{b:[2]})', until(`${G}.item==''`, 3), 'js:window.__pad(0)',
    'js:window.__pad(1,{b:[5],x:1})', 'wait:0.5', `expect:${G}.drift2!=0&&${G}.drift==0`, 'shot:two', 'js:window.__pad(1)', 'js:window.__pad(0,{b:[9]})', 'wait:0.4', `expect:${G}.paused`, 'js:window.__pad(0)', 'wait:0.2', 'js:window.__pad(0,{b:[0]})', 'wait:0.4', `expect:!${G}.paused`]],
  // длинные слова в новых окнах на всех языках
  duo_lang: [[...PC, FAKE], [start, menu, c('go popup', 'all'), ...['ru', 'en', 'tr', 'es', 'pt', 'de'].flatMap(l => [c('go lang ' + l, 'go page home'), 'wait:0.6', `shot:${l}_home`, c('go page duo'), 'wait:0.6', `shot:${l}_duo`])]],
  // новые гонщики и блоки на дороге
  fresh: [[...PC], [start, menu, c('all', 'blocks 20', 'look ghost buggy 3'), race('castle'), until(`${G}.phase=='race'`), c('auto 1', 'skip 8', 'pack 8 2 12 -2 16 1 20 0 -8 2 -12 -2 5 -3', 'item special'), 'wait:0.1', c('use'), 'wait:0.7', 'shot:ghost', 'wait:1.2', 'shot:ghost2',
    menu, c('look mummy buggy 3'), race('desert'), until(`${G}.phase=='race'`), c('auto 1', 'skip 8', 'pack 14 1 22 -2 30 1 36 0 -8 2 -12 -2 40 -3', 'item special'), 'wait:0.1', c('use'), 'wait:0.35', 'shot:mummy', 'wait:0.5', 'shot:mummy2',
    menu, c('look sheep buggy 3'), race('farm'), until(`${G}.phase=='race'`), c('auto 1', 'skip 8', 'pack 14 1 22 -2 30 1 36 0 -8 2 -12 -2 40 -3', 'item special'), 'wait:0.1', c('use'), 'wait:0.4', 'shot:sheep', 'wait:0.5', 'shot:sheep2',
    menu, c('look unicorn buggy 3'), race('sky'), until(`${G}.phase=='race'`), c('auto 1', 'skip 8', 'item special'), 'wait:0.1', c('use'), 'wait:1', 'shot:unicorn', 'wait:1', 'shot:unicorn2']],
  // новые блоки на карте: мастерская, выстрел пушки, шипы, прыжок
  parts: [[...PC, FAKE], [start, menu, c('go popup', 'blocks 20', 'fit cannon 3 prop 4 spring 4 spikes 6', 'go page build'), 'wait:1', c('go block cannon'), 'wait:0.4', 'shot:build', 'tap:drive', 'wait:1', until(`${G}.screen=='race'`), calm, until(`${G}.phase=='race'`), c('auto 1', 'skip 6', 'pack 14 0 24 0 32 1 40 -1 -8 2 -12 -2 46 2'), 'wait:0.8', 'shot:a', 'wait:0.8', 'shot:b', 'wait:0.8', 'shot:c', 'wait:0.8', 'shot:d']],
  nopack: [[...PC, '--cfg=packs.url=nowhere/'], [start, c('go quick snow false'), 'wait:7', until(`${G}.screen=='menu'`, 20), calm, 'wait:0.5', 'shot:sorry', `expect:${G}.track=='beach'`]],
};
for (const l of ['ru', 'en', 'tr', 'es', 'pt', 'de']) {
  S['lang_' + l] = [[...PHONE, FAKE, '--lang=' + l], [start, menu, c('go popup', 'coins 3000'), 'wait:0.5', 'shot:home', c('go page garage'), c('go tab up'), 'wait:0.6', 'shot:up', c('go tab driver'), 'wait:0.6', 'shot:driver', c('go page shop'), 'wait:0.6', 'shot:shop', c('go page cups'), 'wait:0.6', 'shot:cups',
    c('go page home', 'go popup settings'), 'wait:0.7', 'shot:settings', c('go popup tasks'), 'wait:0.6', 'shot:tasks', c('go popup'), race('beach'), 'wait:4', 'shot:tip', finish, 'wait:2.5', 'shot:result']];
}

let bad = 0;
const names = only.length ? Object.keys(S).filter(n => only.some(o => n === o || (o.endsWith('*') && n.startsWith(o.slice(0, -1))))) : Object.keys(S);
for (const name of names) {
  const [flags, steps] = S[name];
  const dir = path.join(out, name);
  fs.rmSync(dir, { recursive: true, force: true });
  const t0 = Date.now();
  const r = spawnSync(process.execPath, [path.join(__dirname, 'web_smoke.js'), bundle, dir, ...flags, '--steps=' + steps.join(';')], { encoding: 'utf8', maxBuffer: 1 << 26 });
  const lines = (r.stdout + '\n' + r.stderr).split('\n').filter(l => /\[lua-err\]|\[js-err\]|\[fail\]|stack|^\s+\S+\.lua|\.script:|unknown|WARN/.test(l));
  const ok = r.status === 0 && !lines.some(l => /\[/.test(l));
  if (!ok) bad++;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name} ${((Date.now() - t0) / 1000).toFixed(0)} с`);
  if (!ok) console.log(lines.slice(0, 14).map(l => '     ' + l.trim().slice(0, 400)).join('\n'));
}
console.log(bad ? `не прошло: ${bad}` : `все сценарии прошли: ${names.length}`);
process.exit(bad ? 1 : 0);
