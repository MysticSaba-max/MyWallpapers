// node previews.mjs <wallpapers folder> [scene ...]   draws preview.gif (square, animated) with the engine itself
import { open } from './browser.mjs'; import { spawnSync } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const [root, ...list] = process.argv.slice(2), names = list.length ? list : fs.readdirSync(root), b = await open(), N = 32, STEP = 3;
const BIG = new Set(['aurora', 'field', 'seaside', 'lakeside', 'sunset', 'waterfall', 'solitude', 'christmas-eve']); // bigger letters, so that they can be read on a small preview
const CENTER = { betrayal: .5, 'betta-fish': .64, 'christmas-tree': .5, jellyfish: .68, malenia: .5, samurai: .45, 'christmas-eve': .45, lakeside: .7, solitude: .55, sunset: .45, waterfall: .5, 'banner-wide-near': .63, 'banner-wide-far': .35 };
try {
  for (const s of names) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'ascii-prev-'));
    try {
      const p = await b.page(path.join(root, s), s.endsWith('far') ? '?brightness=180' : BIG.has(s) ? '?lettersize=24' : ''), [vw, vh] = await p.run('[SCENE.vw,SCENE.vh]'), h = 720, w = Math.round(vw / vh * h / 2) * 2, x = Math.round(Math.max(0, Math.min(w - h, w * (CENTER[s] ?? .5) - h / 2)));
      for (let i = 0; i < N; i++) await p.frame(100 + i * STEP, w, h, path.join(dir, `${String(i).padStart(3, '0')}.png`), 4); await p.close();
      for (const [size, colors] of [[400, 128], [340, 96], [280, 64], [220, 48]]) {
        const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-framerate', '10', '-i', path.join(dir, '%03d.png'), '-vf', `crop=${h}:${h}:${x}:0,scale=${size}:${size}:flags=area,split[a][b];[a]palettegen=max_colors=${colors}:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle`, path.join(root, s, 'preview.gif')], { stdio: ['ignore', 'pipe', 'pipe'] });
        if (r.status !== 0) throw new Error(String(r.stderr)); if (fs.statSync(path.join(root, s, 'preview.gif')).size < 1e6) break;
      }
      console.log(s.padEnd(18), Math.round(fs.statSync(path.join(root, s, 'preview.gif')).size / 1000) + ' KB', p.log.join(' '));
    } finally { fs.rmSync(dir, { recursive: true, force: true }); }
  }
} catch (e) { console.log('ERR', e.message); } finally { await b.close(); }
