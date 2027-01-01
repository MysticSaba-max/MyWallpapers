'use strict';
/* ASCII wallpaper engine.
   No video and no picture: the scene is a table of characters and colours, typed on screen live with WebGL. */
(() => {
const S = window.SCENE, CH = S.chars, P = Object.assign({}, S.defaults);
const canvas = document.getElementById('screen');
const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!window.ASCII_TEST });
if (!gl) { document.body.textContent = 'WebGL2 is not available.'; return; }

// ------------------------------------------------------------------ programs
const compile = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
const program = (v, f) => {
  const p = gl.createProgram(); gl.attachShader(p, compile(gl.VERTEX_SHADER, v)); gl.attachShader(p, compile(gl.FRAGMENT_SHADER, f)); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name.replace('[0]', '')] = gl.getUniformLocation(p, a.name); }
  return { p, u };
};
let prog, vao, strokeVao, strokeCount = 0;
const tex2d = (filter = gl.NEAREST) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t; };

// ------------------------------------------------------------------ character tables (decoded off the main thread)
const groups = S.groups, CN = S.chunk; let off = 0; for (const p of groups) { p.size = p.w * p.h * p.c; p.off = off; off += p.size; } // letters: y,u,v,glyph   cells: y / u,v
const worker = new Worker(URL.createObjectURL(new Blob([`onmessage=async e=>{const{k,buf,gs,n}=e.data;
  const a=new Uint8Array(await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()),out=new Uint8Array(a.length);let i=0,base=0;
  for(const [s,c] of gs){for(let q=0;q<c;q++){let v=0;for(let x=0;x<s;x++){v=(v+a[i+x])&255;a[i+x]=v;}for(let x=s;x<s*n;x++)a[i+x]=(a[i+x]+a[i+x-s])&255;
    if(c===1)out.set(a.subarray(i,i+s*n),base);else for(let x=0,o=base+q;x<s*n;x++,o+=c)out[o]=a[i+x];i+=s*n;}base+=s*n*c;}
  postMessage({k,out:out.buffer},[out.buffer]);}`], { type: 'text/javascript' })));
const cache = new Map(), waiting = new Map();
const unb64 = s => { if (Uint8Array.fromBase64) return Uint8Array.fromBase64(s); const b = atob(s), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a; };
const chunkLen = k => Math.min(CN, S.frames - k * CN);
window.ASCII_DATA = (k, s) => { const b = unb64(s); worker.postMessage({ k, buf: b.buffer, gs: groups.map(p => [p.w * p.h, p.c]), n: chunkLen(k) }, [b.buffer]); };
worker.onmessage = e => { const { k, out } = e.data; cache.set(k, { a: new Uint8Array(out), n: chunkLen(k), used: performance.now() }); const w = waiting.get(k); waiting.delete(k); if (w) w.done(); trim(); dirty = true; };
const trim = () => { while (cache.size > 6) { let old = null, t = Infinity; for (const [k, c] of cache) if (c.used < t) { t = c.used; old = k; } cache.delete(old); } };
function need(k) {
  const c = cache.get(k); if (c) { c.used = performance.now(); return Promise.resolve(); }
  let w = waiting.get(k); if (w) return w.promise;
  w = {}; w.promise = new Promise(r => { w.done = r; }); waiting.set(k, w);
  const s = document.createElement('script'); s.src = `data/${String(k).padStart(3, '0')}.js`; s.onload = () => s.remove(); s.onerror = () => { s.remove(); waiting.delete(k); }; document.head.append(s); return w.promise;
}
const FMT = { 1: [gl.R8, gl.RED], 2: [gl.RG8, gl.RG], 4: [gl.RGBA8, gl.RGBA] };
class Track {
  constructor() { this.t = -1; this.tex = groups.map(p => { const t = tex2d(p.id[0] === 'p' ? gl.LINEAR : gl.NEAREST); gl.texStorage2D(gl.TEXTURE_2D, 1, FMT[p.c][0], p.w, p.h); return t; }); }
  set(t) {
    if (t === this.t && !this.stale) return true; const k = Math.floor(t / CN), c = cache.get(k); if (!c) { need(k); return false; }
    c.used = performance.now(); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); const j = t - k * CN, view = {}; for (const p of groups) { const o = p.off * c.n + j * p.size; view[p.id] = c.a.subarray(o, o + p.size); }
    patch(view, t); groups.forEach((p, i) => { if (p.id === 'far') return; gl.bindTexture(gl.TEXTURE_2D, this.tex[i]); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, p.w, p.h, FMT[p.c][1], gl.UNSIGNED_BYTE, view[p.id]); });
    this.t = t; this.stale = false; return true;
  }
}
// ------------------------------------------------------------------ small live edits of the table itself
const toY = (r, g, b) => [(r + 2 * g + b) / 4, (r - b) / 2 + 128, (2 * g - r - b) / 4 + 128];
function patch(view) {
  if (S.far && P.farlayer) { // the other banner video sits behind this one
    const a = view.tx = view.tx.slice(), f = view.far; for (let i = 0; i < a.length; i += 4) if (!a[i + 3] && f[i + 3]) { a[i] = f[i]; a[i + 1] = f[i + 1]; a[i + 2] = f[i + 2]; a[i + 3] = f[i + 3]; }
  }
  if (S.caption && P.caption !== S.caption.text) {
    const q = S.caption, a = view.tx = view.tx.slice(), W = S.tx.cols, o = q.row * W, n = [...String(P.caption)].slice(0, 90); let top = 0;
    for (let x = q.x0; x <= q.x1; x++) { const i = (o + x) * 4; if (a[i + 3]) top = Math.max(top, a[i]); a[i + 3] = 0; }
    const x0 = Math.round((q.x0 + q.x1) / 2 - (n.length - 1) * q.step / 2); n.forEach((c, k) => { const x = x0 + k * q.step, i = (o + x) * 4; if (x < 0 || x >= W || c === ' ') return; const y = toY(...q.colors[k % q.colors.length]), f = Math.min(1, top / q.top); a[i] = y[0] * f; a[i + 1] = 128 + (y[1] - 128) * f; a[i + 2] = 128 + (y[2] - 128) * f; a[i + 3] = idOf(c); });
  }
  if (S.vcr && P.vcrclock) {
    const Y = view.py = view.py.slice(), C = view.pc = view.pc.slice(), W = S.px.cols, q = S.vcr, d = new Date(), s = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'), bg = toY(...q.off), on = toY(...q.on);
    const dot = (x, y, c) => { const o = y * W + x; Y[o] = c[0]; C[o * 2] = c[1]; C[o * 2 + 1] = c[2]; };
    for (let j = 0; j < q.h; j++) for (let i = 0; i < q.w; i++) dot(q.x + i, q.y + j, bg);
    let x = q.tx; for (const c of s) { if (c === ':') { if (d.getSeconds() % 2 === 0) for (const r of q.colon) dot(x, q.y + r, on); x += 2; continue; } q.font[c].forEach((r, j) => { for (let i = 0; i < r.length; i++) if (r[i] === '#') dot(x + i, q.ty + j, on); }); x += q.step; }
  }
}

// ------------------------------------------------------------------ characters drawn with a real font, at the exact screen size
const SETS = { binary: '01', blocks: '░▒▓█', dots: '.·•●', hex: '0123456789ABCDEF', katakana: 'ｦｱｳｴｵｶｷｹｺｻｼｽｾｿﾀﾂﾃﾅﾆﾇﾈﾊﾋﾎﾏﾐﾑﾒﾓﾔﾕﾗﾘﾜ', matrix: 'ｱ1ｳ0ｴ:ｵ"ｶ=ｷ*ｹ+ｺ-ｻ<ｼ>ｽ¦ｾ|ﾀ_', math: '·+×÷=≠≈∞∑√', braille: '⠁⠃⠇⠏⠟⠿⡿⣿', cards: '♠♥♦♣', stars: '.·*✦★', lines: '-/|\\', shades: ' .:-=+*#%@', ascii: ' .\'`^",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$' };
const FONTS = { consolas: 'Consolas', cascadia: '"Cascadia Mono"', courier: '"Courier New"', lucida: '"Lucida Console"', segoe: '"Segoe UI Mono","Segoe UI"', impact: 'Impact', comic: '"Comic Sans MS"' };
const fontName = () => (P.font === 'custom' && P.fontname ? `"${String(P.fontname).replace(/["\\]/g, '')}",` : '') + (FONTS[P.font] || 'Consolas') + ',Consolas,"MS Gothic","Segoe UI Symbol",monospace';
let ramp = []; const extra = new Map(); const base = [...CH];
const idOf = c => { const i = base.indexOf(c); if (i >= 0) return i; let j = extra.get(c); if (j === undefined) { if (extra.size >= 27) return base.indexOf('*'); j = 100 + extra.size; extra.set(c, j); atlasKey = ''; } return j; };
extra.set('█', 100);
const atlasCv = document.createElement('canvas'), atlasCtx = atlasCv.getContext('2d', { willReadFrequently: true });
function makeAtlas(old, cw, ch, fs, bl) {
  const pad = 2, w = Math.ceil(cw) + 1, h = Math.ceil(ch) + 1, N = 16, W = N * (w + pad * 2), H = N * (h + pad * 2);
  // on screens under 4K, letters are drawn 2 or 3 times bigger then averaged: small text would come out too bold
  const ss = Math.max(1, Math.min(4, Math.round(S.vh / (S.vh > 1200 ? 1 : .5) / Math.max(1, view.sy * S.vh)))), w2 = W * ss, h2 = H * ss; if (atlasCv.width !== w2 || atlasCv.height !== h2) { atlasCv.width = w2; atlasCv.height = h2; }
  const c = atlasCtx; c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, w2, h2); c.setTransform(ss, 0, 0, ss, 0, 0); c.fillStyle = '#fff'; c.textAlign = 'center'; c.textBaseline = 'alphabetic'; const size = fs * ch; c.font = `${P.bold ? '700 ' : ''}${size}px ${fontName()}`; c.lineWidth = Math.max(0, P.thickness / 100 * size * .09); c.strokeStyle = '#fff'; c.lineJoin = 'round';
  const draw = (g, id) => {
    const x = (id % N) * (w + pad * 2) + pad, y = Math.floor(id / N) * (h + pad * 2) + pad; if (!g || g === ' ') return;
    c.save(); c.beginPath(); c.rect(x - pad, y - pad, w + pad * 2 - 1, h + pad * 2 - 1); c.clip();
    if (g === '█') c.fillRect(x - pad, y - pad, w + pad * 2, h + pad * 2); else if (g === '●') { c.beginPath(); c.arc(x + cw / 2, y + ch / 2, Math.min(cw, ch) * .47, 0, 7); c.fill(); }
    else { const yb = y + bl * ch; c.fillText(g, x + cw / 2, yb); if (P.thickness > 0) c.strokeText(g, x + cw / 2, yb); } c.restore();
  };
  base.forEach(draw); extra.forEach((id, g) => draw(g, id)); ramp.slice(0, 127).forEach((g, i) => draw(g, 128 + i));
  const d = c.getImageData(0, 0, w2, h2).data, a = new Uint8Array(W * H), q = 1 / (ss * ss); for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i++) { let v = 0; for (let j = 0; j < ss; j++) for (let k2 = 0, o = ((y * ss + j) * w2 + x * ss) * 4 + 3; k2 < ss; k2++, o += 4) v += d[o]; a[i] = v * q + .5; }
  if (old) gl.deleteTexture(old.t); const t = tex2d(gl.LINEAR); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, W, H, 0, gl.RED, gl.UNSIGNED_BYTE, a); return { t, u: [w, h, N, pad] };
}
// where the ink of each letter of the ramp falls: 9 parts of its cell, and its total
let glyT = null, shapeKey = ''; function shapes() {
  const key = [ramp.join(''), P.font, P.fontname, P.bold, P.thickness].join('|'); if (key === shapeKey) return; shapeKey = key; const w = 30, h = 50, n = Math.max(1, ramp.length), cv = document.createElement('canvas'); cv.width = w; cv.height = h * n; const c = cv.getContext('2d', { willReadFrequently: true }), size = h * 1.1; c.fillStyle = c.strokeStyle = '#fff'; c.textAlign = 'center'; c.font = `${P.bold ? '700 ' : ''}${size}px ${fontName()}`; c.lineWidth = P.thickness / 100 * size * .09;
  ramp.forEach((g, i) => { c.save(); c.beginPath(); c.rect(0, i * h, w, h); c.clip(); if (g === '█') c.fillRect(0, i * h, w, h); else { c.fillText(g, w / 2, i * h + .77 * h); if (P.thickness > 0) c.strokeText(g, w / 2, i * h + .77 * h); } c.restore(); });
  const d = c.getImageData(0, 0, w, h * n).data, v = new Float32Array(n * 9), top = new Float32Array(9), cov = []; for (let i = 0; i < n; i++) { let all = 0; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const a = d[((i * h + y) * w + x) * 4 + 3] / 255; v[i * 9 + Math.floor(y * 3 / h) * 3 + Math.floor(x * 3 / w)] += a; all += a; } cov.push(all / w / h); for (let q = 0; q < 9; q++) top[q] = Math.max(top[q], v[i * 9 + q]); }
  const o = new Uint8Array(128 * 3 * 4); for (let i = 0; i < n; i++) for (let q = 0; q < 9; q++) o[(q >> 2) * 512 + i * 4 + (q & 3)] = v[i * 9 + q] / Math.max(1e-3, top[q]) * 255; for (let i = 0; i < n; i++) { o[1024 + i * 4 + 1] = Math.round(cov[i] / Math.max(...cov, 1e-3) * 255); o[1024 + i * 4 + 2] = Math.round(cov[i] * 255); }
  if (!glyT) glyT = tex2d(); gl.bindTexture(gl.TEXTURE_2D, glyT); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 128, 3, 0, gl.RGBA, gl.UNSIGNED_BYTE, o); if (pick) pick.fresh = true;
}
let atlasKey = '', aTx = null, aPx = null, aOv = null, pick = null;
const letterCell = () => { const h = P.lettersize * S.vh / 2160; return [h * .6, h]; };
const letterScale = () => S.tx ? P.fontsize / 100 : 1;
function pickGrid() { // one texel per letter; two of them, to compare with the letters of the frame before
  const [w, h] = letterCell(), n = [Math.ceil(S.vw / w - .02), Math.ceil(S.vh / h - .02)]; if (pick && pick.n[0] === n[0] && pick.n[1] === n[1]) return; if (pick) for (const q of pick.b) { gl.deleteTexture(q.t); gl.deleteFramebuffer(q.f); }
  pick = { n, i: 0, fresh: true, b: [0, 1].map(() => { const t = target(n[0], n[1], gl.RGBA8, gl.NEAREST); t.f = fbo(t).f; return t; }) };
}
const ovGrid = () => S.tx ? S.tx : { ox: 0, oy: 0, cw: S.vw / 240, ch: S.vh / 90, cols: 240, rows: 90, fs: 1.083, base: .667 };
function refreshAtlases() {
  const o = ovGrid(), lc = letterCell(); const set = P.charset === 'original' ? SETS.ascii : P.charset === 'custom' ? (P.customchars || '@') : SETS[P.charset] || SETS.ascii;
  const key = [view.sx, view.sy, P.font, P.fontname, P.fontsize, P.bold, P.thickness, set, P.lettersize, extra.size].join('|'); if (key === atlasKey) return; atlasKey = key;
  ramp = [...set].slice(0, 127); if (P.charset === 'custom' && ramp.length === 0) ramp = ['@'];
  const K = letterScale(); if (S.tx) { if (aOv === aTx) aOv = null; aTx = makeAtlas(aTx, S.tx.cw * view.sx * K, S.tx.ch * view.sy * K, S.tx.fs, S.tx.base); }
  if (S.px) { aPx = makeAtlas(aPx, lc[0] * view.sx, lc[1] * view.sy, 1.1, .77); pickGrid(); shapes(); }
  aOv = S.tx && K === 1 ? (aOv && gl.deleteTexture(aOv.t), aTx) : makeAtlas(aOv, o.cw * view.sx, o.ch * view.sy, o.fs, o.base); atlasKey = key; touch();
}

// ------------------------------------------------------------------ flowers: a list of places and sizes, drawn with formulas
let flVao = null, flBuf = null, flN = 0, preT = null, preF = null; const FL = S.flowers ? (() => {
  const b = unb64(S.flowers.data), v = new DataView(b.buffer, b.byteOffset, b.byteLength), at = Array.from({ length: S.frames }, () => []); let o = 0;
  while (o < b.length) { const start = v.getUint16(o, true), n = v.getUint16(o + 2, true), kind = v.getUint16(o + 4, true), base = o + 6; for (let i = 0; i < n; i++) if (start + i < S.frames) at[start + i].push([base + i * 14, kind, i + 1 < n]); o = base + n * 14; }
  for (const l of at) l.sort((p, q) => v.getInt16(p[0] + 2, true) - v.getInt16(q[0] + 2, true)); return { b, v, at, out: new Float32Array(12 * 2 * Math.max(...at.map(l => l.length), 1)) };
})() : null;
function placeFlowers(w) {
  const { b, v, at, out } = FL; let n = 0; const petal = P.petalon ? rgb(P.petalcolor) : null, heart = P.petalon ? rgb(P.heartcolor) : null; const put = (f, fade, k) => { if (f < 0 || f >= at.length) return; for (const [o, kind, more] of at[f]) {
    if (n * 12 + 12 > out.length) return; const g = i => v.getInt16(o + i, true) + (k && more ? (v.getInt16(o + 14 + i, true) - v.getInt16(o + i, true)) * k : 0), j = n++ * 12; out[j] = g(0) / 24 + .5; out[j + 1] = g(2) / 24 + .5; out[j + 2] = g(4) / 400; out[j + 3] = kind;
    const lp = petal ? Math.max(b[o + 6], b[o + 7], b[o + 8]) / 200 : 0, lh = petal ? Math.max(b[o + 9], b[o + 10]) / 200 : 0; for (let i = 0; i < 3; i++) { out[j + 4 + i] = (petal ? petal[i] * lp : b[o + 6 + i] / 200); out[j + 8 + i] = (petal ? heart[i] / [.98, .9, .4][i] * lh : b[o + 9 + i] / 200); } out[j + 7] = b[o + 12] / 255 * fade; } };
  if (w.g >= 0 && w.mode === 1) { put(w.f, 1 - w.k, 0); put(w.g, w.k, 0); } else put(w.f, 1, w.g >= 0 ? w.k : 0); flN = n; gl.bindBuffer(gl.ARRAY_BUFFER, flBuf); gl.bufferData(gl.ARRAY_BUFFER, out.subarray(0, n * 12), gl.DYNAMIC_DRAW);
}
const flowersOn = () => FL && P.flowersize > 0;
function drawFlowers() { // into the colour table, before the letters are chosen
  const F = prog.flower, u = F.u, W = preF.w, H = preF.h; gl.useProgram(F.p); gl.bindVertexArray(flVao); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  gl.uniform2f(u.uRes, W, H); gl.uniform2f(u.uOff, 0, H); gl.uniform2f(u.uScl, W / S.vw, -H / S.vh); gl.uniform2f(u.uVirt, S.vw, S.vh); gl.uniform2f(u.uFlip, 0, 0); gl.uniform2f(u.uShift, 0, 0); gl.uniform1f(u.uSize, P.flowersize / 100); gl.uniform1f(u.uK, S.vw / 1280); gl.uniform2fv(u.uKind, S.flowers.kinds.flat()); gl.uniform1f(u.uFade, 1);
  gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, flN); gl.disable(gl.BLEND); gl.bindVertexArray(vao);
}
function chooseLetters(w) {
  const Q = prog.pre; gl.useProgram(Q.p); gl.bindFramebuffer(gl.FRAMEBUFFER, preF.f); gl.viewport(0, 0, preF.w, preF.h); let n = 0; [T0, T1].forEach((t, j) => groups.forEach((p, i) => { const nm = { py: 'pY', pc: 'pC' }[p.id]; if (nm) bind(Q, nm + j, t.tex[i], n++); })); if (plTex) ['plY', 'plC'].forEach((q, i) => bind(Q, q, plTex[i], n++));
  gl.uniform1f(Q.u.uMix, w.g < 0 ? 0 : w.k); gl.uniform1f(Q.u.uPlate, S.plate ? 1 - P.drift / 100 : 0); gl.uniform2f(Q.u.uPx, 1 / preF.w, 1 / preF.h); gl.drawArrays(gl.TRIANGLES, 0, 3); if (flowersOn()) { placeFlowers(w); drawFlowers(); } gl.bindTexture(gl.TEXTURE_2D, preT.t); gl.generateMipmap(gl.TEXTURE_2D);
  const K = prog.pick, old = pick.b[pick.i], to = pick.b[pick.i ^= 1], lc = letterCell(); gl.useProgram(K.p); gl.bindFramebuffer(gl.FRAMEBUFFER, to.f); gl.viewport(0, 0, to.w, to.h); bind(K, 'tPre', preT.t, 0); bind(K, 'tGly', glyT, 1); bind(K, 'tOld', old.t, 2); gl.uniform2f(K.u.uCell, lc[0] / S.vw, lc[1] / S.vh); gl.uniform1i(K.u.uN, ramp.length);
  gl.uniform1i(K.u.uMode, { light: 1, random: 2 }[P.charpick] || 0); gl.uniform1f(K.u.uEdgeK, 1 + P.contour / 100 * 2.4); gl.uniform1f(K.u.uKeep, pick.fresh ? 0 : 1); gl.drawArrays(gl.TRIANGLES, 0, 3); pick.fresh = false; return to.t;
}
function colours(U) {
  const fx = P.audio ? P.audiopower / 100 : 0; gl.uniform4f(U.uGrade, P.hue / 360, P.saturation / 100, P.brightness / 100 * (P.audiobright ? 1 + snd.bass * fx * .55 : 1), P.contrast / 100); gl.uniform1i(U.uPal, palette.mode); gl.uniform3f(U.uColA, ...palette.a); gl.uniform3f(U.uColB, ...palette.b);
  gl.uniform4f(U.uAcc, P.accenton ? 1 : 0, S.accent ? S.accent[0] / 360 : 0, S.accent ? S.accent[1] / 360 : .1, 1); gl.uniform3f(U.uAccTo, ...rgb(P.accentcolor)); gl.uniform4f(U.uNeu, ...rgb(P.neutralcolor), P.neutralon ? 1 : 0);
}

// ------------------------------------------------------------------ view, buffers
const view = { w: 0, h: 0, sx: 1, sy: 1, ox: 0, oy: 0 }; let B = null, forced = null;
function target(w, h, fmt, filter) { const t = tex2d(filter); gl.texStorage2D(gl.TEXTURE_2D, 1, fmt, w, h); return { t, w, h }; }
const fbo = (...ts) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); ts.forEach((t, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t.t, 0)); gl.drawBuffers(ts.map((_, i) => gl.COLOR_ATTACHMENT0 + i)); return { f, w: ts[0].w, h: ts[0].h }; };
function layout() {
  const q = { native: 1, high: .75, low: .5 }[P.quality] || 1, dpr = window.devicePixelRatio || 1; const w = forced ? forced[0] : Math.max(16, Math.round(innerWidth * dpr * q)), h = forced ? forced[1] : Math.max(16, Math.round(innerHeight * dpr * q));
  if (w !== view.w || h !== view.h || !B) {
    canvas.width = view.w = w; canvas.height = view.h = h; if (B) { for (const t of B.all) gl.deleteTexture(t.t); for (const f of B.fb) gl.deleteFramebuffer(f.f); }
    const F = gl.getExtension('EXT_color_buffer_float') ? gl.RGBA16F : gl.RGBA8; gl.getExtension('OES_texture_float_linear');
    const q4 = [Math.max(1, w >> 2), Math.max(1, h >> 2)], q8 = [Math.max(1, w >> 3), Math.max(1, h >> 3)];
    const let0 = target(w, h, gl.RGBA8, gl.LINEAR), let1 = target(w, h, gl.RGBA8, gl.LINEAR), pix = target(w, h, gl.RGBA8, gl.LINEAR), a = target(...q4, F, gl.LINEAR), a2 = target(...q4, F, gl.LINEAR), b = target(...q8, F, gl.LINEAR), b2 = target(...q8, F, gl.LINEAR);
    B = { let: [let0, let1], pix, a, a2, b, b2, all: [let0, let1, pix, a, a2, b, b2] }; B.f = { let: [fbo(let0, pix), fbo(let1, pix)], a: fbo(a), a2: fbo(a2), b: fbo(b), b2: fbo(b2) }; B.fb = [...B.f.let, B.f.a, B.f.a2, B.f.b, B.f.b2]; B.i = 0; clearTrail();
  }
  let sx = w / S.vw, sy = h / S.vh; if (P.fit === 'cover') sx = sy = Math.max(sx, sy); else if (P.fit === 'contain') sx = sy = Math.min(sx, sy);
  const z = P.zoom / 100 * (1 + P.parallax / 100 * .05); sx *= z; sy *= z; view.sx = sx; view.sy = sy; view.ox = (w - S.vw * sx) / 2 + P.panx / 100 * w; view.oy = (h - S.vh * sy) / 2 + P.pany / 100 * h;
}
function clearTrail() { gl.clearColor(0, 0, 0, 0); for (const f of B.f.let) { gl.bindFramebuffer(gl.FRAMEBUFFER, f.f); gl.clear(gl.COLOR_BUFFER_BIT); } }

// ------------------------------------------------------------------ mouse and sound
const mouse = { x: -1e5, y: -1e5, tx: 0, ty: 0, px: 0, py: 0, rip: [] };
addEventListener('mousemove', e => { const k = view.w / innerWidth; mouse.sx = e.clientX * k; mouse.sy = e.clientY * k; mouse.tx = e.clientX / innerWidth - .5; mouse.ty = e.clientY / innerHeight - .5; mouse.on = true; });
document.addEventListener('mouseleave', () => { mouse.on = false; });
addEventListener('mousedown', e => { if (!P.ripple) return; const k = view.w / innerWidth; mouse.rip.unshift({ x: (e.clientX * k - view.ox) / view.sx, y: (e.clientY * k - view.oy) / view.sy, t: now }); mouse.rip.length = Math.min(4, mouse.rip.length); });
const snd = { raw: new Float32Array(128), sm: new Float32Array(64), bass: 0, mid: 0, all: 0, peak: .05, beat: 0 };
if (window.wallpaperRegisterAudioListener) window.wallpaperRegisterAudioListener(a => { snd.raw.set(a.length === 128 ? a : a.slice(0, 128)); snd.live = performance.now(); });
function hear(dt) {
  if (!P.audio && !P.bars) return; const r = snd.raw, quiet = performance.now() - (snd.live || -1e9) > 500; let m = 0; for (let i = 0; i < 64; i++) { const v = quiet ? 0 : (r[i] + r[i + 64]) * .5; m = Math.max(m, v); snd.sm[i] += (v - snd.sm[i]) * Math.min(1, dt * (v > snd.sm[i] ? 30 : 8)); }
  snd.peak = Math.max(.05, m, snd.peak - dt * .05); let b = 0, d = 0; for (let i = 0; i < 6; i++) b += snd.sm[i]; for (let i = 8; i < 32; i++) d += snd.sm[i]; const nb = Math.min(1, b / 6 / snd.peak * 1.2); snd.beat = Math.max(snd.beat - dt * 3, nb - snd.bass > .18 ? 1 : 0); snd.bass += (nb - snd.bass) * Math.min(1, dt * 14); snd.mid = Math.min(1, d / 24 / snd.peak * 1.6);
}

// ------------------------------------------------------------------ time line
let T0, T1, now = 0, clock = 0, tick = -1, dirty = true, ready = false; const live = new LiveLayer(); let ovTex = null, occTex = null, plTex = null;
const touch = () => { dirty = true; if (T0) { T0.stale = T1.stale = true; } };
function where(c) { // clock in frames -> frame number, second frame, amount
  const m = (S.chapters || []).find(x => x.id === P.moment), a = m ? m.a : 0, L = (m ? m.b : S.frames) - a; if (P.still) return { f: a + Math.min(L - 1, Math.floor(P.stillat / 100 * (L - 1))), g: -1, k: 0 };
  if (P.loopmode === 'pingpong') { const q = c % (2 * L - 2); return { f: a + Math.floor(q < L ? q : 2 * L - 2 - q), g: -1, k: 0 }; }
  const D = P.loopmode === 'dissolve' ? Math.min(Math.round(P.loopfade * S.fps), Math.floor(L / 3)) : 0, per = L - D, n = Math.floor(c / per), q = c - n * per, i = Math.floor(q), rev = P.loopmode === 'reverse';
  if (rev) return { f: a + L - 1 - i, g: -1, k: 0 }; if (D && n > 0 && i < D) return { f: a + i, g: a + per + i, k: 1 - q / D, mode: 1 };
  if (P.smooth && i + 1 < L) return { f: a + i, g: a + i + 1, k: q - i, mode: 2 }; return { f: a + i, g: -1, k: 0 };
}
const rgb = s => String(s).split(/\s+/).map(Number), rgb255 = s => rgb(s).map(v => v * 255);
function typeLive(dt) {
  const o = ovGrid(); live.aspect = o.ch / o.cw; live.resize(o.cols, o.rows); const on = P.weather !== 'none' || P.clock || (P.message && P.message.trim()) || P.bars; if (!on) return false; live.buf.fill(0);
  live.weather({ kind: P.weather, amount: P.wamount, speed: P.wspeed / 100, wind: P.wwind / 100, chars: P.wchars, color: P.wcoloron ? rgb255(P.wcolor) : null }, dt, now, idOf);
  if (P.bars) live.bars(f => Math.pow(Math.max(0, snd.sm[Math.min(63, Math.floor(Math.pow(f, 1.25) * 60))]) / snd.peak, .8), { count: P.barcount, height: P.barheight / 100, width: P.barwidth / 100, y: P.bary / 100, chars: P.barchars, color: rgb255(P.barcolor) }, idOf);
  if (P.clock) {
    const d = new Date(), h = P.clock24 ? d.getHours() : (d.getHours() % 12 || 12), z = v => String(v).padStart(2, '0'); const t = z(h) + ':' + z(d.getMinutes()) + (P.clocksec ? ':' + z(d.getSeconds()) : ''), c = rgb255(P.clockcolor); const r = live.big(t, P.clocksize, P.clockx / 100, P.clocky / 100, c, P.clockchars, idOf, fontName(), 1);
    if (P.clockdate) live.line(d.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' }).toUpperCase(), P.clockx / 100, r.y1 + 1, c.map(v => v * .8), idOf);
  }
  if (P.message && P.message.trim()) { const c = rgb255(P.messagecolor); if (P.messagesize <= 3) live.line(P.message, P.messagex / 100, Math.round(o.rows * P.messagey / 100), c, idOf); else live.big(P.message, P.messagesize, P.messagex / 100, P.messagey / 100, c, P.clockchars, idOf, fontName(), 1); }
  gl.bindTexture(gl.TEXTURE_2D, ovTex); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, o.cols, o.rows, 0, gl.RGBA, gl.UNSIGNED_BYTE, live.buf); return true;
}
const bind = (pr, name, t, i) => { if (!pr.u[name]) return; gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(pr.u[name], i); };
function draw(w, dt, stepped) {
  const U = prog.cells.u, fx = P.audio ? P.audiopower / 100 : 0; const hasOv = typeLive(dt); refreshAtlases(); const o = ovGrid();
  const src = stepped ? 1 - B.i : B.i; // while no new frame came, keep blending with the same past
  const dst = B.f.let[src], past = B.let[1 - src]; B.i = src;
  gl.bindVertexArray(vao); gl.disable(gl.BLEND); const chosen = S.px ? chooseLetters(w) : null;
  gl.useProgram(prog.cells.p); gl.bindFramebuffer(gl.FRAMEBUFFER, dst.f); gl.viewport(0, 0, view.w, view.h);
  const v2 = (n, a, b) => gl.uniform2f(U[n], a, b), f1 = (n, a) => gl.uniform1f(U[n], a), i1 = (n, a) => gl.uniform1i(U[n], a);
  const p2 = P.parallax / 100, sh = k => [-mouse.px * S.vw * .05 * p2 * k, -mouse.py * S.vh * .05 * p2 * k];
  v2('uRes', view.w, view.h); v2('uOff', view.ox, view.oy); v2('uScl', view.sx, view.sy); v2('uVirt', S.vw, S.vh); v2('uFlip', P.fliph ? 1 : 0, P.flipv ? 1 : 0); f1('uMix', w.g < 0 ? 0 : w.k); i1('uMixMode', w.g < 0 ? 0 : w.mode); f1('uTime', now % 1000); i1('uEdge', P.edge === 'repeat' ? 2 : 1);
  let n = 0; i1('uHasTx', S.tx ? 1 : 0); // every sampler gets its own unit
  if (S.tx) [T0, T1].forEach((t, j) => bind(prog.cells, 'tT' + j, t.tex[groups.findIndex(p => p.id === 'tx')], n++));
  if (S.tx) { const a = sh(1); f1('uTxK', letterScale()); i1('uCap', S.caption ? S.caption.row : -9); v2('uTxO', S.tx.ox, S.tx.oy); v2('uTxC', S.tx.cw, S.tx.ch); gl.uniform2i(U.uTxN, S.tx.cols, S.tx.rows); v2('uTxShift', ...a); bind(prog.cells, 'aTx', aTx.t, n++); gl.uniform4f(U.uATx, ...aTx.u); f1('uOccMin', (1 - P.drift / 100) * .55); if (occTex) bind(prog.cells, 'tOcc', occTex, n++); }
  i1('uChar', P.charset === 'original' ? 0 : P.charpick === 'random' ? 2 : 1); i1('uRampN', ramp.length); f1('uScr', P.scramble / 100 * .5 + (P.audioscramble ? snd.beat * fx * .22 : 0)); f1('uLetGain', P.lettergain / 100);
  i1('uHasPx', S.px ? 1 : 0); if (S.px) { gl.uniform2i(U.uPxN, ...pick.n); v2('uLC', ...letterCell()); v2('uPxShift', ...sh(1)); f1('uPxFill', P.cellfill / 100); f1('uPxGain', P.cellgain / 100 * (S.boost || 1)); f1('uInk', 1 + P.inkpower / 100 * 3.2); bind(prog.cells, 'tPick', chosen, n++); bind(prog.cells, 'tGly', glyT, n++); bind(prog.cells, 'aPx', aPx.t, n++); gl.uniform4f(U.uAPx, ...aPx.u); }
  bind(prog.cells, 'aOv', aOv.t, n++); gl.uniform4f(U.uAOv, ...aOv.u);
  i1('uHasOv', hasOv ? 1 : 0); if (hasOv) { v2('uOvO', o.ox, o.oy); v2('uOvC', o.cw, o.ch); gl.uniform2i(U.uOvN, o.cols, o.rows); bind(prog.cells, 'tOv', ovTex, n++); }
  bind(prog.cells, 'tPrev', past.t, n++); const tr = P.trail / 100; v2('uTrail', tr, tr > 0 ? .012 : 0);
  const mfx = { none: 0, push: 1, pull: 2, light: 3, spot: 4 }[P.mousefx] || 0; i1('uMouseFx', mouse.on ? mfx : 0); gl.uniform4f(U.uMouse, (mouse.sx - view.ox) / view.sx, (mouse.sy - view.oy) / view.sy, P.mousesize * S.vh / 2160, P.mousepower / 100);
  for (let i = 0; i < 4; i++) { const r = mouse.rip[i], a = r ? now - r.t : 9; gl.uniform4f(gl.getUniformLocation(prog.cells.p, `uRip[${i}]`), r ? r.x : 0, r ? r.y : 0, a, r && a < 3 ? 1 : 0); }
  f1('uWave', P.audiowave ? snd.bass * fx : 0); colours(U);
  gl.drawArrays(gl.TRIANGLES, 0, 3);

  // glow
  const g = P.glow / 100 * (S.glowt ? S.glowt[w.f] ?? 1 : 1) * (P.audioglow ? 1 + snd.bass * fx * 1.6 : 1), G = S.glow, kPx = S.glowpx || 0, scl = view.sy, sig = (s, d) => Math.max(.3, Math.sqrt(Math.max(.1, (s * scl * P.glowsize / 100) ** 2 - d * d * .25)) / d);
  if (g > 0) {
    const D = prog.down, Q = prog.blur; const down = (to, a, b, k) => { gl.useProgram(D.p); gl.bindFramebuffer(gl.FRAMEBUFFER, to.f); gl.viewport(0, 0, to.w, to.h); bind(D, 'tA', a.t, 0); bind(D, 'tB', b.t, 1); gl.uniform1f(D.u.uB, k); gl.uniform2f(D.u.uPx, 1 / to.w, 1 / to.h); gl.drawArrays(gl.TRIANGLES, 0, 3); };
    const blur = (a, fa, b, fb, s) => { gl.useProgram(Q.p); gl.uniform1f(Q.u.uS, s); for (const [src, to, x, y] of [[a, fb, 1 / a.w, 0], [b, fa, 0, 1 / a.h]]) { gl.bindFramebuffer(gl.FRAMEBUFFER, to.f); gl.viewport(0, 0, to.w, to.h); bind(Q, 'tA', src.t, 0); gl.uniform2f(Q.u.uD, x, y); gl.drawArrays(gl.TRIANGLES, 0, 3); } };
    down(B.f.a, B.let[src], B.pix, kPx); down(B.f.b, B.a, B.a, 0); blur(B.a, B.f.a, B.a2, B.f.a2, sig(G[1], 4)); blur(B.b, B.f.b, B.b2, B.f.b2, sig(G[3], 8));
  }
  const Z = prog.final; gl.useProgram(Z.p); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, view.w, view.h); bind(Z, 'tLet', B.let[src].t, 0); bind(Z, 'tPix', B.pix.t, 1); bind(Z, 'tG1', B.a.t, 2); bind(Z, 'tG2', B.b.t, 3); gl.uniform2f(Z.u.uRes, view.w, view.h);
  gl.uniform4f(Z.u.uGlow, G[0] * g, G[2] * g, 0, 0); const bg = P.bgon ? rgb(P.bgcolor) : S.base.map(v => v / 255); gl.uniform3f(Z.u.uBase, ...bg); gl.uniform4f(Z.u.uFx, P.vignette / 100, P.scanlines / 100, P.curve / 100, P.split / 100); gl.uniform2f(Z.u.uFx2, P.grain / 100, 0); gl.uniform1f(Z.u.uTime, now % 100); gl.uniform1f(Z.u.uVh, Math.max(2, P.scansize * view.h / 2160)); gl.drawArrays(gl.TRIANGLES, 0, 3);
  if (strokeCount && P.wind) {
    const K = prog.stroke; gl.useProgram(K.p); gl.bindVertexArray(strokeVao); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.uniform2f(K.u.uRes, view.w, view.h); gl.uniform2f(K.u.uOff, view.ox, view.oy); gl.uniform2f(K.u.uScl, view.sx, view.sy); gl.uniform2f(K.u.uVirt, S.vw, S.vh); gl.uniform2f(K.u.uFlip, P.fliph ? 1 : 0, P.flipv ? 1 : 0);
    gl.uniform1f(K.u.uW, 3.6 * P.windwidth / 100); gl.uniform1f(K.u.uT, w.f + (P.smooth && w.g >= 0 ? w.k : 0)); gl.uniform1f(K.u.uA, P.windpower / 100); gl.uniform1f(K.u.uL, P.windlength / 100); gl.uniform3f(K.u.uC, ...rgb(P.windcolor)); gl.drawArrays(gl.TRIANGLES, 0, strokeCount); gl.disable(gl.BLEND);
  }
}
const palette = { mode: 0, a: [1, 1, 1], b: [1, 1, 1] };
const PAL = { matrix: [1, [.1, 1, .35]], amber: [1, [1, .69, .12]], ice: [2, [.05, .2, .75], [.85, .97, 1]], fire: [2, [.65, .04, 0], [1, .86, .3]], vapor: [2, [.38, .1, .85], [1, .45, .8]], gameboy: [2, [.06, .22, .06], [.61, .74, .06]], mono: [1, [.94, .94, .94]], sepia: [2, [.28, .14, .05], [1, .88, .66]], blood: [2, [.3, 0, .02], [1, .22, .18]], ocean: [2, [0, .18, .36], [.45, 1, .88]], rainbow: [3] };
function setPalette() { if (P.palette === 'one') Object.assign(palette, { mode: 1, a: rgb(P.colora) }); else if (P.palette === 'two') Object.assign(palette, { mode: 2, a: rgb(P.colora), b: rgb(P.colorb) }); else { const q = PAL[P.palette]; palette.mode = q ? q[0] : 0; if (q && q[1]) palette.a = q[1]; if (q && q[2]) palette.b = q[2]; } }

let last = 0, lastDraw = 0, fpsCap = 0, wf = -1;
function busy() { return P.smooth || P.weather !== 'none' || P.bars || (P.audio && snd.bass > .01) || P.scramble > 0 || P.grain > 0 || P.palette === 'rainbow' || (P.mousefx !== 'none' && mouse.on) || mouse.rip.some(r => now - r.t < 3) || Math.abs(mouse.px - mouse.gx) + Math.abs(mouse.py - mouse.gy) > .0005; }
function loop(ms) {
  requestAnimationFrame(loop); const dt0 = (ms - lastDraw) / 1000, cap = fpsCap || 60; if (dt0 < 1 / cap - .0015) return; lastDraw = ms;
  const dt = Math.min(.1, (ms - last) / 1000 || 0); last = ms; now += dt; hear(dt); const p = P.parallax > 0; mouse.gx = p ? mouse.tx : 0; mouse.gy = p ? mouse.ty : 0; mouse.px += (mouse.gx - mouse.px) * Math.min(1, dt * 5); mouse.py += (mouse.gy - mouse.py) * Math.min(1, dt * 5);
  const next = clock + dt * S.fps * P.speed / 100, w = where(next); const moved = w.f !== wf;
  if (moved || dirty || busy()) { layout(); refreshAtlases(); need(Math.floor(w.f / CN)); const ahead = Math.floor(where(next + CN * .8).f / CN); need(ahead); if (CN < 30) need(Math.floor(where(next + CN * 1.8).f / CN)); if (!T0.set(w.f) || (w.g >= 0 && !T1.set(w.g))) return; const sec = Math.floor(Date.now() / 1000); if (P.vcrclock && sec !== loop.s) { loop.s = sec; touch(); } dirty = false; wf = w.f; draw(w, dt, moved); ready = true; }
  clock = next;
}
// ------------------------------------------------------------------ Wallpaper Engine
function apply(p) { for (const k in p) { const v = p[k] && typeof p[k] === 'object' && 'value' in p[k] ? p[k].value : p[k]; if (v === undefined || v === null || !(k in S.defaults)) continue; const d = S.defaults[k]; P[k] = typeof d === 'number' ? Number(v) : typeof d === 'boolean' ? (v === true || v === 'true' || v === 1) : v; if (k === 'moment') clock = 0; } setPalette(); live.bmp.clear(); atlasKey = ''; touch(); }
window.wallpaperPropertyListener = { applyUserProperties: apply, applyGeneralProperties: g => { if (g.fps) fpsCap = Math.max(10, Number(g.fps)); }, setPaused: () => { last = performance.now(); } };
addEventListener('resize', touch);

function init() {
  prog = { cells: program(SHADERS.quad, SHADERS.cells), down: program(SHADERS.quad, SHADERS.down), blur: program(SHADERS.quad, SHADERS.blur), final: program(SHADERS.quad, SHADERS.final), stroke: program(SHADERS.strokeV, SHADERS.strokeF), pre: program(SHADERS.quad, SHADERS.pre), pick: program(SHADERS.quad, SHADERS.pick), flower: program(SHADERS.flowerV, SHADERS.flowerF) }; vao = gl.createVertexArray(); B = null; aTx = aPx = aOv = pick = glyT = null; atlasKey = shapeKey = ''; T0 = new Track(); T1 = new Track(); ovTex = tex2d();
  const still = (s, w, h, c, lin) => { const t = tex2d(lin ? gl.LINEAR : gl.NEAREST); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, FMT[c][0], w, h, 0, FMT[c][1], gl.UNSIGNED_BYTE, unb64(s)); if (lin) gl.generateMipmap(gl.TEXTURE_2D); return t; };
  occTex = S.occ ? still(S.occ, S.tx.cols, S.tx.rows, 1, false) : null; plTex = S.plate ? ['py', 'pc'].map((id, i) => { const p = groups.find(g => g.id === id); return still(S.plate[i], p.w, p.h, p.c, false); }) : null;
  if (FL) { flVao = gl.createVertexArray(); flBuf = gl.createBuffer(); gl.bindVertexArray(flVao); gl.bindBuffer(gl.ARRAY_BUFFER, flBuf); for (let i = 0; i < 3; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 48, i * 16); gl.vertexAttribDivisor(i, 1); } gl.bindVertexArray(null); }
  if (S.px) { const t = gl.createTexture(), W = FL ? 1280 : S.px.cols, H = FL ? 720 : S.px.rows; gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, Math.floor(Math.log2(Math.max(W, H))) + 1, gl.RGBA8, W, H); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); preT = { t, w: W, h: H }; preF = fbo(preT); }
  if (S.strokes) { const v = []; for (const s of S.strokes) { const n = s.length / 3, P_ = i => [s[i * 3], s[i * 3 + 1], s[i * 3 + 2]], N = i => { const a = P_(Math.max(0, i - 1)), b = P_(Math.min(n - 1, i + 1)), dx = (b[0] - a[0]) * S.vw, dy = (b[1] - a[1]) * S.vh, l = Math.hypot(dx, dy) || 1; return [-dy / l, dx / l]; }; for (let i = 0; i < n - 1; i++) { const a = P_(i), b = P_(i + 1), na = N(i), nb = N(i + 1), V = (p, q, k) => v.push(p[0], p[1], q[0], q[1], k * (p[2] + 1000)); V(a, na, 1); V(a, na, -1); V(b, nb, 1); V(b, nb, 1); V(a, na, -1); V(b, nb, -1); } }
    strokeCount = v.length / 5; strokeVao = gl.createVertexArray(); gl.bindVertexArray(strokeVao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 20, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 20, 16); gl.bindVertexArray(null); }
}
canvas.addEventListener('webglcontextlost', e => e.preventDefault()); canvas.addEventListener('webglcontextrestored', () => { init(); touch(); });
init(); setPalette(); { const q = new URLSearchParams(location.search), o = {}; for (const [k, v] of q) o[k] = v; if (Object.keys(o).length) apply(o); }
// test hook: draw one exact frame, with the trail of the frames before it
window.ASCII = { P, apply, get ready() { return ready; }, async renderAt(f, w, h, warm = 8) { forced = [w, h]; layout(); refreshAtlases(); clearTrail(); for (let i = Math.max(0, f - warm); i <= f; i++) { await need(Math.floor(i / CN)); T0.set(i); draw({ f: i, g: -1, k: 0 }, 1 / 30, true); } wf = f; }, free() { forced = null; touch(); } };
if (!window.ASCII_TEST) requestAnimationFrame(loop); else window.ASCII.loop = () => requestAnimationFrame(loop);
})();
