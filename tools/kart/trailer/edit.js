#!/usr/bin/env node
// Puts the trailers together, 30 seconds, 1920 x 1080, 60 frames a second: node tools/kart/trailer/edit.js [--draft] [play pc] [en ru]
//   play -> store/google_play/trailer_<lang>.mp4: only what the phone has; pc -> store/trailer_pc_<lang>.mp4: with the race of two on one screen.
// Before it: captions.py, shoot.js, cover pictures (tools/kart/blender/build_cover.py). The cut follows the music: 160 beats a minute, one bar = 90 frames.
const fs = require('fs'), path = require('path');
const { spawnSync } = require('child_process');
const ROOT = path.resolve(__dirname, '../../..'), T = path.join(ROOT, 'dist', 'trailer'), DRAFT = process.argv.includes('--draft');
const CLIPS = path.join(T, DRAFT ? 'draft' : 'clips'), RATE = DRAFT ? 10 : 60;
const PY = path.resolve(ROOT, '../_tools/blender-5.2.6-windows-x64/5.2/python/bin/python.exe');
const args = process.argv.slice(2).filter(a => !a.startsWith('--')), pick = all => { const l = all.filter(a => args.includes(a)); return l.length ? l : all; };
const FRAMES = 1800;
// clip, first frame of it, frames. A number starts a chapter: caption (captions.py), how long it stays, its sounds.
const FIRST = [['hook_sky', 6, 45], ['hook_castle', 2, 45, 'flash'],
  [1, 150, [[-2, 'upgrade', 0.7]]], ['build_ui', 4, 45], ['build_near', 0, 135],
  ['kart_sheep', 4, 45, 'flash'], ['kart_mummy', 4, 45], ['kart_ghost', 4, 45], ['kart_unicorn', 4, 45],
  [2, 150, [[-4, 'go', 1], [0, 'boost_big', 0.9]]], ['race_desert', 4, 90], ['race_farm', 4, 90], ['race_glide', 4, 90]];
const KNOCK = [[5, 150, [[-4, 'thunder', 0.8]]], ['knock_last', 4, 90], ['knock_out', 4, 90], ['knock_win', 4, 90]];
const LAST = [[4, 130, [[-2, 'win', 1], [10, 'cheer', 1.1]]], ['podium', 0, 135]];
const SMASH = [3, 150, [[-4, 'thunder', 0.8]]];
const CUTS = {
  play: [...FIRST, ['race_castle', 4, 45], ['race_beach', 4, 45], SMASH, ['new_sheep', 4, 90], ['new_mummy', 4, 90], ['new_cannon', 4, 90], ['new_ghost', 4, 90], ...KNOCK, ...LAST],
  pc: [...FIRST, SMASH, ['new_sheep', 4, 90], ['new_mummy', 4, 90], ['new_cannon', 4, 90], ...KNOCK, [6, 150, [[-4, 'go', 1], [0, 'boost_big', 0.9]]], ['duo_race', 4, 90], ['duo_hit', 4, 90], ...LAST],
};
const FILE = { play: ['store', 'google_play', 'trailer_'], pc: ['store', 'trailer_pc_'] };
const TAG = { en: 'Block kart racing', ru: 'Гонки на картах из блоков' };

const run = (exe, args) => { const r = spawnSync(exe, args, { encoding: 'utf8', maxBuffer: 1 << 26 }); if (r.status !== 0) { console.error((r.stderr || r.error || '').toString().slice(-3000)); process.exit(1); } return r.stdout + r.stderr; };

// clips with the screen of the game on them have their own versions
const folder = (clip, kind, lang) => [`${clip}_${lang}_${kind}`, `${clip}_${kind}`, `${clip}_${lang}`, clip].map(n => path.join(CLIPS, n)).find(d => fs.existsSync(d)) || path.join(CLIPS, clip);

const W = 1920, H = 1080, GRADE = 'eq=saturation=1.10:contrast=1.03';
const ff = p => p.replace(/\\/g, '/').replace(/:/g, '\\:');
const pop = (w, n) => `scale=w='max(4,2*trunc(${w}/2*(1-exp(-t*11)*cos(t*17))*(1-0.98*clip((t-${(n / 60 - 0.12).toFixed(3)})/0.12,0,1))))':h=-2:eval=frame:flags=bicubic`;
for (const kind of pick(['play', 'pc'])) for (const lang of pick(['en', 'ru'])) {
  const name = `${kind}_${lang}`, cuts = [], CAPS = [], extra = [[2, 'boost_big', 1]];
  let END = 0, flash = false;
  for (const [a, b, c, d] of CUTS[kind]) {
    if (typeof a === 'number') { CAPS.push([a, END, b]); for (const [t, ...q] of c) extra.push([END + t, ...q]); flash = true; continue; }
    const dir = folder(a, kind, lang);
    cuts.push({ clip: a, dir, from: b, n: c, at: END, flash: flash || !!d, sounds: JSON.parse(fs.readFileSync(path.join(dir, 'sounds.json'), 'utf8')) });
    END += c; flash = false;
  }
  extra.push([END - 2, 'explosion', 0.9, 0.8], [END + 6, 'unlock', 0.9]);
  const sound = path.join(T, `sound_${name}.wav`), edl = path.join(T, `edl_${name}.json`);
  fs.writeFileSync(edl, JSON.stringify({ frames: FRAMES, music: 60, cuts, extra: extra.map(q => [q[0], q[1], q[2], q[3] || 1]) }));
  run(PY, [path.join(__dirname, 'audio.py'), edl, sound]);
  const inp = [], g = [];
  cuts.forEach((q, i) => {
    inp.push('-framerate', String(RATE), '-start_number', String(Math.round(q.from * RATE / 60)), '-i', path.join(q.dir, '%05d.jpg'));
    // every cut comes with a push of the camera
    g.push(`[${i}:v]fps=60,scale=${W}:${H},trim=end_frame=${q.n},setpts=PTS-STARTPTS,scale=w='2*trunc(${W}/2*(1+0.09*exp(-n/4.5)))':h='2*trunc(${H}/2*(1+0.09*exp(-n/4.5)))':eval=frame:flags=bilinear,crop=${W}:${H},setsar=1${q.flash ? ',fade=t=in:st=0:d=0.16:color=white' : ''}[c${i}]`);
  });
  let k = cuts.length;
  // the last picture: the cover, slowly closer, and the name
  const rest = FRAMES - END;
  inp.push('-loop', '1', '-framerate', '60', '-t', String(rest / 60), '-i', path.join(ROOT, 'dist/store_raw/wide.png'));
  g.push(`[${k}:v]scale=2304:-2,scale=w='2*trunc(${W}/2*(1.02+0.05*t/${(rest / 60).toFixed(2)}+0.12*exp(-t*9)))':h=-2:eval=frame:flags=bilinear,crop=${W}:${H},setsar=1,eq=saturation=1.25:contrast=1.06:brightness=0.02,trim=end_frame=${rest},fade=t=in:st=0:d=0.25:color=white[c${k}]`);
  g.push(cuts.map((_, i) => `[c${i}]`).join('') + `concat=n=${cuts.length}:v=1:a=0,${GRADE}[cut];[cut][c${k}]concat=n=2:v=1:a=0,format=yuv420p[v0]`);
  k++;
  let v = 0;
  for (const [n, from, len] of CAPS) { // the fifth is lower: the bomb with the seconds is above it
    inp.push('-loop', '1', '-framerate', '60', '-t', String(len / 60), '-i', path.join(T, `cap_${lang}_${n}.png`));
    g.push(`[${k}:v]format=rgba,${pop(1120, len)},setpts=PTS+${from / 60}/TB[p${n}];[v${v}][p${n}]overlay=x='(W-w)/2':y='${n === 5 ? 300 : 175}-h/2':eof_action=pass:eval=frame[v${v + 1}]`);
    k++; v++;
  }
  inp.push('-loop', '1', '-framerate', '60', '-t', String((rest - 8) / 60), '-i', path.join(ROOT, 'dist', `logo_${lang}.png`));
  g.push(`[${k}:v]format=rgba,${pop(1080, 9999)},setpts=PTS+${(END + 8) / 60}/TB[logo];[v${v}][logo]overlay=x='(W-w)/2':y='270-h/2':eof_action=pass:eval=frame[w]`);
  g.push(`[w]drawtext=fontfile='${ff(path.join(ROOT, 'art/fonts/Rubik-BlackItalic.ttf'))}':text='${TAG[lang]}':fontsize=64:fontcolor=white:borderw=9:bordercolor=0x13255c:x=(w-tw)/2:y=h-128:enable='gte(t,${(END + 34) / 60})',fade=t=out:st=29.75:d=0.25[out]`);
  k++;
  inp.push('-i', sound);
  const file = DRAFT ? path.join(T, `draft_${name}.mp4`) : path.join(ROOT, ...FILE[kind]) + lang + '.mp4';
  const graph = path.join(T, `graph_${name}.txt`);
  fs.writeFileSync(graph, g.join(';\n'));
  run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...inp, '-/filter_complex', graph, '-map', '[out]', '-map', `${k}:a`, '-r', '60', '-frames:v', String(FRAMES), '-c:v', 'libx264', '-preset', DRAFT ? 'veryfast' : 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-af', 'volume=-2dB', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', file]);
  console.log(path.relative(ROOT, file), (fs.statSync(file).size / 1048576).toFixed(1) + ' МБ');
}
