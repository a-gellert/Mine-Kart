#!/usr/bin/env node
// Puts the trailer together: node tools/kart/trailer/edit.js [--draft] [en ru] -> store/google_play/trailer_<lang>.mp4, 30 seconds, 1920 x 1080, 60 frames a second.
// Before it: captions.py, shoot.js, cover pictures (tools/kart/blender/build_cover.py). The cut follows the music: 160 beats a minute, one bar = 90 frames.
const fs = require('fs'), path = require('path');
const { spawnSync } = require('child_process');
const ROOT = path.resolve(__dirname, '../../..'), T = path.join(ROOT, 'dist', 'trailer'), DRAFT = process.argv.includes('--draft');
const CLIPS = path.join(T, DRAFT ? 'draft' : 'clips'), OUT = DRAFT ? T : path.join(ROOT, 'store', 'google_play'), RATE = DRAFT ? 10 : 60;
const PY = path.resolve(ROOT, '../_tools/blender-5.2.6-windows-x64/5.2/python/bin/python.exe');
const langs = process.argv.slice(2).filter(a => !a.startsWith('--'));
const FRAMES = 1800;
// clip, first frame of it, frames; flash: a new chapter
const CUTS = [
  ['race_neon', 20, 45], ['smash_neon', 2, 45, 'flash'],
  ['build_ui', 0, 90, 'flash'], ['build_near', 0, 180],
  ['kart_coco', 4, 45], ['kart_hotrod', 4, 45], ['kart_truck', 4, 45], ['kart_ufo', 4, 45],
  ['race_beach', 4, 90, 'flash'], ['race_jungle', 4, 90], ['race_snow', 4, 90], ['race_candy', 4, 90],
  ['smash_beach', 8, 90, 'flash'], ['smash_rocket', 4, 90], ['smash_candy', 8, 90], ['smash_mine', 8, 90],
  ['front_neon', 4, 90], ['race_mine', 30, 45], ['race_neon', 50, 45],
  ['podium', 0, 135, 'flash'],
];
const CAPS = [[1, 180, 165], [2, 540, 150], [3, 900, 150], [4, 1440, 130]]; // which, from, frames
const TAG = { en: 'Block kart racing', ru: 'Гонки на картах из блоков' };

let at = 0;
const cuts = CUTS.map(([clip, from, n, flash]) => { const q = { clip, from, n, at, flash: !!flash }; at += n; q.sounds = JSON.parse(fs.readFileSync(path.join(CLIPS, clip, 'sounds.json'), 'utf8')); return q; });
const END = at;
const edl = { frames: FRAMES, music: 60, cuts, extra: [[2, 'boost_big', 1, 1], [178, 'upgrade', 0.7, 1], [536, 'go', 1, 1], [540, 'boost_big', 0.9, 1], [896, 'thunder', 0.8, 1], [1438, 'win', 1, 1], [1450, 'cheer', 1.1, 1], [END - 2, 'explosion', 0.9, 0.8], [END + 6, 'unlock', 0.9, 1]] };
fs.writeFileSync(path.join(T, 'edl.json'), JSON.stringify(edl));
const run = (exe, args) => { const r = spawnSync(exe, args, { encoding: 'utf8', maxBuffer: 1 << 26 }); if (r.status !== 0) { console.error((r.stderr || r.error || '').toString().slice(-3000)); process.exit(1); } return r.stdout + r.stderr; };
run(PY, [path.join(__dirname, 'audio.py'), path.join(T, 'edl.json'), path.join(T, 'sound.wav')]);
fs.mkdirSync(OUT, { recursive: true });

const W = 1920, H = 1080, GRADE = 'eq=saturation=1.10:contrast=1.03';
const ff = p => p.replace(/\\/g, '/').replace(/:/g, '\\:');
const pop = (w, n) => `scale=w='max(4,2*trunc(${w}/2*(1-exp(-t*11)*cos(t*17))*(1-0.98*clip((t-${(n / 60 - 0.12).toFixed(3)})/0.12,0,1))))':h=-2:eval=frame:flags=bicubic`;
for (const lang of langs.length ? langs : ['en', 'ru']) {
  const inp = [], g = [];
  cuts.forEach((q, i) => {
    const own = path.join(CLIPS, `${q.clip}_${lang}`), dir = fs.existsSync(own) ? own : path.join(CLIPS, q.clip); // shots with words have their own version
    inp.push('-framerate', String(RATE), '-start_number', String(Math.round(q.from * RATE / 60)), '-i', path.join(dir, '%05d.jpg'));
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
  for (const [n, from, len] of CAPS) {
    inp.push('-loop', '1', '-framerate', '60', '-t', String(len / 60), '-i', path.join(T, `cap_${lang}_${n}.png`));
    g.push(`[${k}:v]format=rgba,${pop(1120, len)},setpts=PTS+${from / 60}/TB[p${n}];[v${v}][p${n}]overlay=x='(W-w)/2':y='175-h/2':eof_action=pass:eval=frame[v${v + 1}]`);
    k++; v++;
  }
  inp.push('-loop', '1', '-framerate', '60', '-t', String((rest - 8) / 60), '-i', path.join(ROOT, 'dist', `logo_${lang}.png`));
  g.push(`[${k}:v]format=rgba,${pop(1080, 9999)},setpts=PTS+${(END + 8) / 60}/TB[logo];[v${v}][logo]overlay=x='(W-w)/2':y='270-h/2':eof_action=pass:eval=frame[w]`);
  g.push(`[w]drawtext=fontfile='${ff(path.join(ROOT, 'art/fonts/Rubik-BlackItalic.ttf'))}':text='${TAG[lang]}':fontsize=64:fontcolor=white:borderw=9:bordercolor=0x13255c:x=(w-tw)/2:y=h-128:enable='gte(t,${(END + 34) / 60})',fade=t=out:st=29.75:d=0.25[out]`);
  k++;
  inp.push('-i', path.join(T, 'sound.wav'));
  const file = path.join(OUT, `trailer_${lang}${DRAFT ? '_draft' : ''}.mp4`);
  const graph = path.join(T, `graph_${lang}.txt`);
  fs.writeFileSync(graph, g.join(';\n'));
  run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...inp, '-/filter_complex', graph, '-map', '[out]', '-map', `${k}:a`, '-r', '60', '-frames:v', String(FRAMES), '-c:v', 'libx264', '-preset', DRAFT ? 'veryfast' : 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-af', 'volume=-2dB', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', file]);
  console.log(path.relative(ROOT, file), (fs.statSync(file).size / 1048576).toFixed(1) + ' МБ');
}
