# Turns the tables read from the videos (<data>/<name>_g.npy, _c.npy, _px.npy) into Wallpaper Engine folders.
# usage: python pack.py <data folder> <output folder> [scene ...] [--code]     --code: only scene.js, project.json and engine
import base64, gzip, json, os, shutil, sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenes import SCENES
import props, workshop
HERE = os.path.dirname(os.path.abspath(__file__)); ENGINE = os.path.join(HERE, '..', 'engine')
CH = ''.join(chr(c) for c in range(32, 127)) + '\u00a8\u00b0\u00b7\u2022'
b64 = lambda a: base64.b64encode(a).decode()
def planes(a): a = a.astype(np.float32); r, g, b = a[..., 0], a[..., 1], a[..., 2]; return (r + 2 * g + b) / 4, (r - b) / 2 + 128, (2 * g - r - b) / 4 + 128
def hold(v, q, t, r, off=0):
    """quantise with a dead zone: a value only changes when it really moved"""
    d = (v - off) / q; return np.round(d) if r is None else np.where(np.abs(d - r) * q > t, np.round(d), r)
def u8(r, q, off=0): return np.clip(r * q + off, 0, 255).astype(np.uint8)
def letters(data, src):
    g = np.load(f'{data}/{src}_g.npy'); c2 = f'{data}/{src}_c2.npy'; c = np.load(c2 if os.path.exists(c2) else f'{data}/{src}_c.npy', mmap_mode='r'); out = np.zeros((4,) + g.shape, np.uint8); st = [None] * 3
    for i in range(len(g)):
        on = g[i] > 0; new = on & (g[i - 1] == 0) if i else on
        for k, (v, (q, t, o)) in enumerate(zip(planes(c[i]), ((2, 2, 0), (3, 3, 128), (3, 3, 128)))):
            n = hold(v, q, t, st[k], o); st[k] = np.where(on, np.where(new, np.round((v - o) / q), n), 0 if st[k] is None else st[k]); out[k, i] = u8(st[k], q, o)
        out[3, i] = g[i]
    return out, g
def cells(data, src, q, gain=1):
    p = np.load(f'{data}/{src}_px.npy', mmap_mode='r'); F, H, W = p.shape[:3]; qy, ty, qc, tc, half = q; h, w = (H // 2, W // 2) if half else (H, W); Y = np.zeros((1, F, H, W), np.uint8); C = np.zeros((2, F, h, w), np.uint8); a = b = c = None
    for i in range(F):
        y, u, v = planes(p[i] * np.float32(gain))
        if half: u, v = [x.reshape(h, 2, w, 2).mean((1, 3)) for x in (u, v)]
        a = hold(y, qy, ty, a); b = hold(u, qc, tc, b, 128); c = hold(v, qc, tc, c, 128); Y[0, i] = u8(a, qy); C[0, i] = u8(b, qc, 128); C[1, i] = u8(c, qc, 128)
    return Y, C
def write_chunks(folder, groups, CN):
    shutil.rmtree(folder, ignore_errors=True); os.makedirs(folder); F = groups[0].shape[1]
    def one(k):
        parts = []
        for g in groups:
            for comp in g:
                x = comp[k * CN:(k + 1) * CN]; x = x.reshape(len(x), -1); d = x.copy(); d[1:] -= x[:-1]; d[0, 1:] -= x[0, :-1]; parts.append(d.tobytes())
        s = f'ASCII_DATA({k},"{b64(gzip.compress(b"".join(parts), 9, mtime=0))}")'
        with open(f'{folder}/{k:03d}.js', 'w', newline='\n') as f: f.write(s)
        return len(s)
    with ThreadPoolExecutor(8) as ex: return sum(ex.map(one, range((F + CN - 1) // CN)))
def pack(a):
    name, data, out, code = a; s = SCENES[name]; d = f'{out}/{name}'; os.makedirs(d, exist_ok=True); meta = f'{d}/scene.js'; mp = f'{data}/{name}_meta.json'; tot = 0
    if not code:
        groups, info, m = [], [], {}
        if s.get('tx'):
            L, g = letters(data, s['src']); groups.append(L); info.append(dict(id='tx', w=g.shape[2], h=g.shape[1], c=4)); m['frames'] = len(g)
            if s.get('drift'): m['occ'] = b64(np.round((g > 0).mean(0) * 255).astype(np.uint8).tobytes())
        if s.get('far'): L, g = letters(data, s['far']); groups.append(L); info.append(dict(id='far', w=g.shape[2], h=g.shape[1], c=4))
        if s.get('px'):
            Y, C = cells(data, s['src'], s['q'], s.get('pgain', 1)); groups += [Y, C]; info += [dict(id='py', w=Y.shape[3], h=Y.shape[2], c=1), dict(id='pc', w=C.shape[3], h=C.shape[2], c=2)]; m['frames'] = Y.shape[1]
            if s.get('plate'): m['plate'] = [b64(np.median(Y[0, ::5], 0).astype(np.uint8).tobytes()), b64(np.stack([np.median(c[::5], 0) for c in C], -1).astype(np.uint8).tobytes())]
        n = min(g_.shape[1] for g_ in groups); m['frames'] = n; tot = write_chunks(f'{d}/data', [g_[:, :n] for g_ in groups], s.get('chunk', 30)); m['groups'] = info; json.dump(m, open(mp, 'w'))
    m = json.load(open(mp)); vw, vh = s.get('vw', 3840), s.get('vh', 2160); sc = dict(chars=CH, fps=30, chunk=s.get('chunk', 30), vw=vw, vh=vh, base=s.get('base', [0, 0, 0]), accent=list(s['accent'][:2])); sc.update(m)
    if s.get('tx'): sc['tx'] = s['tx']
    if s.get('px'): py = next(g for g in m['groups'] if g['id'] == 'py'); sc['px'] = dict(cols=py['w'], rows=py['h']); sc['boost'] = s.get('boost', 1.2)
    dot = s.get('dotglow')
    if s.get('glow'): k = s['glow']; ch = s['tx']['ch']; sc['glow'] = [k[0], k[1] * ch, k[2], k[3] * ch]; gp = f"{data}/{s['src']}_glow.json"; sc['glowt'] = json.load(open(gp))[:m['frames']] if s.get('near') and os.path.exists(gp) else None
    elif dot: k = s['dotglow']; sc['glow'] = [k[0], k[1] * vw / sc['px']['cols'], 0, 60]; sc['glowpx'] = 1
    else: sc['glow'] = [.18, 14, .3, 60]; sc['glowpx'] = 1
    if s.get('far'): sc['far'] = True
    if s.get('caption'): sc['caption'] = s['caption']
    if s.get('vcr'): sc['vcr'] = s['vcr']
    if s.get('chapters'): sc['chapters'] = [dict(id=c['id'], a=c['a'], b=c['b']) for c in s['chapters']]
    if s.get('strokes'): sc['strokes'] = json.load(open(os.path.join(HERE, 'samurai_strokes.json')))
    for k in ('flowers',):      # daisies are drawn with formulas: places and sizes
        if s.get(k): sc[k] = json.load(open(os.path.join(HERE, 'tables', f'{name}_{k}.json')))
    P = props.build(dict(s, glow_default=100 if s.get('glow') or dot else 0)); sc['defaults'] = props.defaults(P)
    with open(meta, 'w', encoding='utf-8', newline='\n') as f: f.write('window.SCENE=' + json.dumps(sc, ensure_ascii=False, separators=(',', ':')) + ';\n')
    pj = props.project(P, s); pj['description'] = workshop.text(name, s); pj['visibility'] = 'private'; old = f'{d}/project.json'
    if os.path.exists(old): o = json.load(open(old, encoding='utf-8-sig')); pj.update({k: o[k] for k in ('workshopid', 'workshopurl', 'visibility') if k in o})      # once published, updates must go to the same Workshop page
    with open(old, 'w', encoding='utf-8', newline='\n') as f: json.dump(pj, f, ensure_ascii=False, indent=1)
    for n in ('index.html', 'shaders.js', 'live.js', 'engine.js'): shutil.copyfile(os.path.join(ENGINE, n), f'{d}/{n}')
    return name, m['frames'], tot, len(P)
if __name__ == '__main__':
    A = [x for x in sys.argv[1:] if x != '--code']; code = '--code' in sys.argv; data, out = A[:2]; todo = A[2:] or list(SCENES)
    with ProcessPoolExecutor(1 if code else 6) as ex:
        for r in ex.map(pack, [(n, data, out, code) for n in todo]): print(r[0].ljust(20), r[1], 'frames', '%.1f MB' % (r[2] / 1e6), r[3], 'settings', flush=True)
