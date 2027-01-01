# Colour pass for the letter scenes: brightness comes from the letters, hue from the mean colour of each cell once the glow of its neighbours is removed.
# usage: python tone.py <data folder> <video folder> [scene ...]   writes <data>/<name>_c2.npy
import json, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenes import SCENES
COV = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coverage.json')))
def means(video, s, n):
    t = SCENES[s]['tx']; big = 'vw' not in SCENES[s]; vw, vh = (3840, 2160) if big else (SCENES[s]['vw'], SCENES[s]['vh']); W, H = (vw, vh) if not big else (1280, 720) if '4k' not in video else (3840, 2160); k = W / vw; x, y = round(-t['ox'] * k), round(-t['oy'] * k); w, h = round(t['cw'] * t['cols'] * k), round(t['ch'] * t['rows'] * k)
    vf = (f'pad={max(w, W + x)}:{max(h, H + y)}:{x}:{y},' if x or y else '') + f"scale={t['cols']}:{t['rows']}:flags=area"
    if not big: vf = f"scale={t['cols']}:{t['rows']}:flags=area"; vf = f'crop={w}:{h}:0:0,' + vf if (w <= vw and h <= vh) else vf
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-vf', 'scale=flags=full_chroma_int+full_chroma_inp+accurate_rnd,format=gbrp,' + vf, '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'gbrp16le', '-'], capture_output=True, stdin=subprocess.DEVNULL).stdout
    return np.moveaxis(np.frombuffer(p, '<u2').reshape(-1, 3, t['rows'], t['cols'])[:, [2, 0, 1]], 1, -1).astype(np.float32) / 257
def kern(sig, step, n=9):
    """share of one cell's light that lands in the cell d steps away, along one axis"""
    d = np.arange(-n, n + 1); u = (np.arange(24) + .5) / 24 - .5; q = (d[:, None, None] + u[None, :, None] - u[None, None, :]) * step; g = np.exp(-.5 * (q / sig) ** 2) / (sig * np.sqrt(2 * np.pi)) * step; return g.mean((1, 2)).astype(np.float32)
def conv(a, ky, kx):
    n = len(ky) // 2; p = np.pad(a, ((n, n), (n, n), (0, 0))); o = sum(k * p[i:i + a.shape[0]] for i, k in enumerate(ky)); return sum(k * o[:, i:i + a.shape[1]] for i, k in enumerate(kx))
def job(a):
    s, data, vids = a; sc = SCENES[s]; src = sc['src']; t = sc['tx']; G = np.load(f'{data}/{src}_g.npy'); C = np.load(f'{data}/{src}_c.npy', mmap_mode='r'); f4 = f'{vids}/4k/{s}-3840x2160.mp4'
    video = f4 if os.path.exists(f4) else f'{vids}/apercus-720p/{src}.mp4' if '720p' in src else f'{vids}/banniere/{src}.mp4'; M = means(video, s, len(G)) - np.array(sc.get('base', [0, 0, 0]), np.float32); n = min(len(G), len(M))
    cov = np.array(COV[s], np.float32)[:, 1]; k1, s1, k2, s2 = sc['glow']; asp = t['cw'] / t['ch']; K = [(k, kern(q, 1), kern(q, asp)) for k, q in ((k1, s1), (k2, s2))]; self_ = 1 + sum(k * y[len(y) // 2] * x[len(x) // 2] for k, y, x in K); O = np.zeros(C.shape, np.uint8); u = None
    mask = np.load(f'{data}/../samurai_mask.npy', mmap_mode='r') if s == 'samurai' else None; LW = np.array([.299, .587, .114], np.float32); pulse = []
    for i in range(n):
        c = C[i].astype(np.float32) * sc['gain']; l = c @ LW; on = G[i] > 0; w = cov[G[i]]; m = M[i]; tgt = m - (m @ LW)[..., None]; u = np.where(on[..., None], c - l[..., None], 0) if u is None else np.where(on[..., None], u, 0); hold = None if mask is None else np.asarray(mask[i]).reshape(on.shape); old = u
        e = (w * l)[..., None]; g = sum(k * conv(e, y, x) for k, y, x in K); pulse.append(float(((m @ LW)[..., None] - e).ravel() @ g.ravel() / max(1e-6, g.ravel() @ g.ravel())))
        trust = (w * l / (w * l + 1.2))[..., None]
        for it in range(8 if i == 0 else 4):
            e = u * w[..., None]; r = e + sum(k * conv(e, y, x) for k, y, x in K); u = u + .8 * (tgt - r) / (w[..., None] * self_ + .03) * on[..., None]
            lo = (l[..., None] + u).min(-1); hi = (l[..., None] + u).max(-1); f = np.minimum(1, np.minimum(l / np.maximum(l - lo, 1e-3), (255 - l) / np.maximum(hi - l, 1e-3))); u = u * np.maximum(f, 0)[..., None]
        if hold is not None: u = np.where(hold[..., None], old, u)
        O[i] = np.clip(np.round(l[..., None] + u * trust), 0, 255) * on[..., None]
    q = np.array(pulse); q = np.convolve(np.pad(q, 2, 'edge'), [.1, .2, .4, .2, .1], 'valid') / np.median(q); json.dump(np.clip(q, .4, 2.5).round(3).tolist(), open(f'{data}/{src}_glow.json', 'w'))   # the glow breathes with time
    np.save(f'{data}/{src}_c2.npy', O); return s, n, 'glow pulse %.2f..%.2f' % (q.min(), q.max()), 'mean colour before', np.round(C[n // 2][G[n // 2] > 0].mean(0)).tolist(), 'after', np.round(O[n // 2][G[n // 2] > 0].mean(0)).tolist()
if __name__ == '__main__':
    data, vids = sys.argv[1:3]
    with ProcessPoolExecutor(10) as ex:
        for r in ex.map(job, [(s, data, vids) for s in (sys.argv[3:] or [k for k in SCENES if SCENES[k].get('glow')])]): print(*r, flush=True)
