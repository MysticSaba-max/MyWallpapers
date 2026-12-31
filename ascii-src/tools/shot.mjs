// node shot.mjs <folder> <frame> <w> <h> <out.png> [?query]
import { open } from './browser.mjs';
const [folder, f, w, h, out, q = ''] = process.argv.slice(2), b = await open();
try { const p = await b.page(folder, q); await p.frame(+f, +w, +h, out); console.log('gpu', await p.run(`(()=>{const g=document.createElement('canvas').getContext('webgl2'),e=g.getExtension('WEBGL_debug_renderer_info');return g.getParameter(e.UNMASKED_RENDERER_WEBGL)})()`)); if (p.log.length) console.log(p.log.join('\n')); } catch (e) { console.log('ERR', e.message); } finally { await b.close(); }
