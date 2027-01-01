// node install.mjs <wallpapers folder> [Wallpaper Engine folder]   links every wallpaper into Wallpaper Engine ("My wallpapers"). Nothing is copied or replaced.
import fs from 'node:fs'; import path from 'node:path';
const src = path.resolve(process.argv[2]), dst = path.join(process.argv[3] || 'C:/Program Files (x86)/Steam/steamapps/common/wallpaper_engine', 'projects/myprojects');
for (const n of fs.readdirSync(src)) { if (!fs.existsSync(path.join(src, n, 'project.json'))) continue; const to = path.join(dst, 'ascii_' + n.replaceAll('-', '_')); if (fs.existsSync(to)) { console.log('already there', to); continue; } fs.symlinkSync(path.join(src, n), to, 'junction'); console.log('linked', path.basename(to)); }
