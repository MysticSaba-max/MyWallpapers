// Banc d'essai : horloge simulée, faux son et fausse musique (rien n'est joué).
// Chargé avant le script du fond, il en intercepte les entrées et lit ce qui part au GPU.
// u_swap part à chaque image de l'œil ; u_grow (les fissures) seulement quand il y a du verre cassé.
let T = 0, queue = [];
performance.now = () => T;
window.requestAnimationFrame = (f) => { queue.push(f); return 1; };
const tick = (ms) => { T += ms; const q = queue; queue = []; q.forEach((f) => f(T)); };
const run = (sec, each) => { for (let i = 0; i < Math.round(sec * 120); i++) { if (each) each(i / 120, i); tick(1000 / 120); } };

let audio;
const media = {};
window.wallpaperRegisterAudioListener = (f) => { audio = f; };
for (const k of ['Thumbnail', 'Properties', 'Playback']) window[`wallpaperRegisterMedia${k}Listener`] = (f) => { media[k] = f; };
const bass = (v) => { const a = new Array(128).fill(0); for (let i = 0; i < 10; i++) a[i] = a[i + 64] = v * 0.7; audio(a); };
// Tout le spectre, 30 fois par seconde : f(case 0 à 63, temps).
const sound = (sec, f) => run(sec, (t, i) => { if (i % 4 === 0) audio(Array.from({ length: 128 }, (_, k) => f(k % 64, t))); });

const V = {}, names = new WeakMap();
let draws = 0;
const GL = WebGL2RenderingContext.prototype, { getUniformLocation, uniform1f, uniform1fv, uniform3fv, uniform4fv } = GL;
GL.getUniformLocation = function (p, n) { const l = getUniformLocation.call(this, p, n); if (l) names.set(l, n); return l; };
GL.uniform1f = function (l, v) { const n = l && names.get(l); if (n) { V[n] = v; if (n === 'u_swap') { draws++; V.u_grow = 0; } } return uniform1f.call(this, l, v); };
GL.uniform1fv = function (l, v) { if (l) V[names.get(l)] = [...v]; return uniform1fv.call(this, l, v); };
GL.uniform3fv = function (l, v) { if (l) V[names.get(l)] = [...v]; return uniform3fv.call(this, l, v); };
GL.uniform4fv = function (l, v) { if (l) V[names.get(l)] = [...v]; return uniform4fv.call(this, l, v); };

const move = (x, y) => dispatchEvent(new MouseEvent('mousemove', { clientX: innerWidth * x, clientY: innerHeight * y }));
const click = () => dispatchEvent(new MouseEvent('mousedown'));
const clicks = (n) => { for (let i = 0; i < n; i++) { click(); run(0.12); } };
const set = (o) => wallpaperPropertyListener.applyUserProperties(Object.fromEntries(Object.entries(o).map(([k, v]) => [k, { value: v }])));
const appFps = (fps) => wallpaperPropertyListener.applyGeneralProperties({ fps });

const sheet = Object.assign(document.createElement('canvas'), { width: 2560, height: 1440 });
const pen = sheet.getContext('2d');
let shots = 0;
function shot(name) {
  const w = 2560 / 3, h = 480, x = (shots % 3) * w, y = Math.floor(shots / 3) * h;
  pen.imageSmoothingQuality = 'high';
  pen.drawImage(document.getElementById('c'), x, y, w, h);
  pen.fillStyle = '#fff';
  pen.font = 'bold 22px Segoe UI';
  pen.fillText(name, x + 12, y + 28);
  shots++;
}

const report = (ok, name, detail) => console.log(`BANC ${ok ? 'OK' : 'ECHEC'} | ${name} | ${detail}`);
const near = (name, value, want, tol) => report(Math.abs(value - want) <= tol, name, `${(+value).toFixed(3)} (attendu ${want} ± ${tol})`);
addEventListener('error', (e) => report(false, 'erreur', e.message));

function scene(play) {
  addEventListener('load', () => setTimeout(() => {
    appFps(360);
    set({ maxfps: 360, asciidetail: 320, eyesize: 0.95, mousesensitivity: 1.1, accentcolor: '0.10 0.15 1', worldpalette: 'accent' });
    try { play(); } catch (e) { report(false, 'exception', e.stack); }
    sheet.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;z-index:9';
    document.body.appendChild(sheet);
    report(true, 'fin', '');
  }, 300));
}
