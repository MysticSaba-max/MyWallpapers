'use strict';
// Live letters: weather, clock, free text and sound bars. Everything here is typed into a grid of characters.
class LiveLayer {
  constructor() { this.cols = 0; this.rows = 0; this.parts = []; this.stamp = ''; this.cv = document.createElement('canvas'); this.ctx = this.cv.getContext('2d', { willReadFrequently: true }); this.bmp = new Map(); }
  resize(c, r) { if (c === this.cols && r === this.rows) return; this.cols = c; this.rows = r; this.buf = new Uint8Array(c * r * 4); this.parts = []; }
  put(x, y, id, r, g, b) {
    x |= 0; y |= 0; if (x < 0 || y < 0 || x >= this.cols || y >= this.rows || id <= 0) return;
    const i = (y * this.cols + x) * 4, B = this.buf; B[i] = r; B[i + 1] = g; B[i + 2] = b; B[i + 3] = id;
  }
  static KINDS = {
    snow: { chars: '.*+•', vy: [3, 9], vx: 1.2, sway: 1.6, col: [225, 238, 255] },
    rain: { chars: "|'", vy: [55, 85], vx: 4, sway: 0, col: [130, 170, 215] },
    embers: { chars: '.*^', vy: [-10, -4], vx: 1.5, sway: 2.2, col: [255, 140, 50] },
    petals: { chars: 'o@~,', vy: [2.5, 6], vx: -7, sway: 2.8, col: [230, 45, 50] },
    leaves: { chars: '&%~,', vy: [3, 7], vx: 4, sway: 3.2, col: [226, 130, 40] },
    fireflies: { chars: '.*•', vy: [-.8, .8], vx: 0, sway: 2.4, col: [170, 255, 90], blink: 1 },
    stars: { chars: '.+*', vy: [0, 0], vx: 0, sway: 0, col: [205, 215, 255], blink: 1 },
    matrix: { chars: '01<>[]{}#$%&*+=', vy: [9, 26], vx: 0, sway: 0, col: [70, 255, 120], tail: 12 },
    bubbles: { chars: 'oO°.', vy: [-9, -3], vx: 0, sway: 1.8, col: [130, 205, 240] },
  };
  weather(o, dt, t, idOf) {
    const K = LiveLayer.KINDS[o.kind]; if (!K || o.amount <= 0) { this.parts.length = 0; return; }
    const N = Math.round(o.amount / 100 * (K.tail ? this.cols * .9 : this.cols * this.rows * .035)), C = this.cols, R = this.rows, rnd = Math.random;
    if (this.kind !== o.kind) { this.parts.length = 0; this.kind = o.kind; }
    while (this.parts.length < N) this.parts.push({ x: rnd() * C, y: rnd() * R, v: rnd(), p: rnd() * 6.283, c: rnd(), z: .35 + rnd() * .65 });
    this.parts.length = N;
    const ch = o.chars && o.chars.trim() ? [...o.chars.replace(/\s/g, '')] : [...K.chars], col = o.color || K.col, sp = o.speed, wind = o.wind;
    for (const q of this.parts) {
      const vy = K.vy[0] + (K.vy[1] - K.vy[0]) * q.v; q.y += vy * sp * q.z * dt; q.x += (K.vx + wind * 14) * sp * q.z * dt + Math.sin(t * 1.3 * sp + q.p) * K.sway * sp * dt;
      if (q.y > R + (K.tail || 0)) { q.y = -1; q.x = rnd() * C; } else if (q.y < -1) { if (vy < 0) { q.y = R; q.x = rnd() * C; } }
      if (q.x < 0) q.x += C; else if (q.x >= C) q.x -= C;
      let a = q.z; if (K.blink) a *= Math.pow(.5 + .5 * Math.sin(t * (1 + q.v * 1.6) * Math.max(.3, sp) + q.p), 2.2);
      if (K.tail) {
        for (let k = 0; k < K.tail; k++) {
          const f = (k === 0 ? 1 : (1 - k / K.tail) * .8) * a, y = Math.floor(q.y) - k, w = k === 0 ? 90 : 0;
          const g = ch[(Math.floor(q.p * 99) + Math.abs(y) * 7 + (k === 0 ? Math.floor(t * 9) : 0)) % ch.length];
          this.put(q.x, y, idOf(g), Math.min(255, col[0] * f + w), Math.min(255, col[1] * f + w), Math.min(255, col[2] * f + w));
        }
        continue;
      }
      if (a > .05) this.put(q.x, q.y, idOf(ch[Math.min(ch.length - 1, Math.floor(q.c * ch.length))]), col[0] * a, col[1] * a, col[2] * a);
    }
  }
  // text -> on/off cells, using the system font drawn very small
  bitmap(text, h, font) {
    const key = text + '|' + h + '|' + font; let b = this.bmp.get(key); if (b) return b;
    const c = this.ctx, asp = this.aspect || 1.5, S = 4; c.font = `700 ${h * S}px ${font}`; const w = Math.max(1, Math.ceil(c.measureText(text).width / S * asp)) + 2, H = Math.ceil(h * 1.25);
    this.cv.width = w * S; this.cv.height = H * S; c.setTransform(asp, 0, 0, 1, S, 0); c.font = `700 ${h * S}px ${font}`; c.textBaseline = 'alphabetic'; c.fillStyle = '#fff'; c.fillText(text, 0, h * S * .98);
    const d = c.getImageData(0, 0, w * S, H * S).data, on = new Uint8Array(w * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < w; x++) { let s = 0; for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) s += d[((y * S + j) * w * S + x * S + i) * 4 + 3]; on[y * w + x] = s / (255 * S * S) > .42 ? 1 : 0; }
    b = { w, h: H, on }; if (this.bmp.size > 60) this.bmp.clear(); this.bmp.set(key, b); return b;
  }
  big(text, h, fx, fy, col, fill, idOf, font, dim) {
    const b = this.bitmap(text, h, font), x0 = Math.round(this.cols * fx - b.w / 2), y0 = Math.round(this.rows * fy - b.h / 2), fc = fill && fill.trim() ? [...fill.replace(/\s/g, '')] : null; let n = 0;
    for (let y = 0; y < b.h; y++) for (let x = 0; x < b.w; x++) if (b.on[y * b.w + x]) { const g = fc ? fc[(x + y * 3) % fc.length] : '█'; this.put(x0 + x, y0 + y, idOf(g), col[0] * dim, col[1] * dim, col[2] * dim); n++; }
    return { y1: y0 + b.h };
  }
  line(text, fx, y, col, idOf) { const s = [...text], x0 = Math.round(this.cols * fx - s.length / 2); s.forEach((c, i) => { if (c !== ' ') this.put(x0 + i, y, idOf(c), col[0], col[1], col[2]); }); }
  bars(spec, o, idOf) {
    const n = o.count, C = this.cols, R = this.rows, H = Math.round(R * o.height), w = Math.max(1, Math.floor(C * o.width / n)), x0 = Math.round((C - w * n) / 2), fc = [...(o.chars && o.chars.trim() ? o.chars.replace(/\s/g, '') : '|')], base = Math.round(R * o.y);
    for (let i = 0; i < n; i++) { const v = Math.min(1, spec(i / n)) * H; for (let k = 0; k < v; k++) for (let j = 0; j < Math.max(1, w - 1); j++) { const f = .45 + .55 * k / H; this.put(x0 + i * w + j, base - k, idOf(fc[(k + i) % fc.length]), o.color[0] * f, o.color[1] * f, o.color[2] * f); } }
  }
}
