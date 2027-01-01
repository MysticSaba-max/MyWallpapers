# Publishes or updates the wallpapers on the Steam Workshop through the running Steam client (official steam_api64.dll
# that ships with Wallpaper Engine). No password: Steam must be open and signed in.
# usage: python publish.py <wallpapers folder> <scene ...|all> [--check | --public | --private | --dry | --queue]
#   no option: create the page (private) or update it   --check: read the page back   --public / --private: only change who sees it
#   --queue: Steam limits how many pages can be created in a row (code 84): one try at a time with breaks, resumes where it stopped
import ctypes as C, json, os, subprocess, sys, time
# Locked on 2027-01-01: Steam banned the first page minutes after a batch of creations by this script. Spam can lead to a permanent upload ban,
# so only --check and --dry work. New pages go through the Wallpaper Engine editor, by hand. Empty this text only if support says it is fine.
HOLD = "Script verrouillé : Steam a banni une page le 1er janvier 2027. Rien n'a été envoyé. Voir steam-workshop.md."
APP = 431960; WE = os.environ.get('WE_DIR', r'C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine')
VIS = {'public': 0, 'friends': 1, 'private': 2, 'unlisted': 3}; u64, u32, i32, vp, cp = C.c_uint64, C.c_uint32, C.c_int32, C.c_void_p, C.c_char_p
class Created(C.Structure): _fields_ = [('result', i32), ('id', u64), ('legal', C.c_bool)]
class Submitted(C.Structure): _fields_ = [('result', i32), ('legal', C.c_bool), ('id', u64)]
class Queried(C.Structure): _fields_ = [('handle', u64), ('result', i32), ('n', u32), ('total', u32), ('cached', C.c_bool), ('cursor', C.c_char * 256)]
class Strings(C.Structure): _fields_ = [('items', C.POINTER(cp)), ('n', i32)]
class Details(C.Structure): _fields_ = [('id', u64), ('result', i32), ('type', i32), ('creator', u32), ('consumer', u32), ('title', C.c_char * 129), ('desc', C.c_char * 8000), ('owner', u64), ('created', u32), ('updated', u32), ('added', u32), ('vis', i32), ('banned', C.c_bool), ('accepted', C.c_bool), ('cut', C.c_bool), ('tags', C.c_char * 1025), ('file', u64), ('preview', u64), ('name', C.c_char * 260), ('size', i32), ('psize', i32), ('url', C.c_char * 256), ('up', u32), ('down', u32), ('score', C.c_float), ('children', u32), ('total', u64), ('spare', C.c_char * 4096)]
class TooMany(RuntimeError): pass
class Steam:
    def __init__(s):
        os.environ['SteamAppId'] = os.environ['SteamGameId'] = str(APP); s.d = C.CDLL(os.path.join(WE, 'bin', 'steam_api64.dll')); e = C.create_string_buffer(1024)
        r = s.f('InitFlat', i32, cp)(e)
        if r: sys.exit(f'Steam ne répond pas ({r}) : {e.value.decode(errors="replace")}')
        s.ugc, s.utl, usr = (vp(s.f(n, vp)()) for n in ('SteamUGC_v020', 'SteamUtils_v010', 'SteamUser_v023'))
        if not s.f('ISteamUser_BLoggedOn', C.c_bool, vp)(usr): sys.exit("Steam est ouvert mais pas connecté")
    def f(s, n, res=None, *a): g = getattr(s.d, 'SteamAPI_' + n); g.restype = res; g.argtypes = list(a); return g
    def u(s, n, res, *a):
        g = s.f('ISteamUGC_' + n, res, vp, *[t for t, _ in a]); return g(s.ugc, *[v for _, v in a])
    def wait(s, call, T, num, limit=300, tick=None):
        bad = C.c_bool(); t = time.time(); done = s.f('ISteamUtils_IsAPICallCompleted', C.c_bool, vp, u64, vp); get = s.f('ISteamUtils_GetAPICallResult', C.c_bool, vp, u64, vp, i32, i32, vp); run = s.f('RunCallbacks')
        while not done(s.utl, call, C.byref(bad)):
            if time.time() - t > limit: raise TimeoutError('Steam ne répond plus')
            run(); time.sleep(.1)
        r = T()
        if not get(s.utl, call, C.byref(r), C.sizeof(r), num, C.byref(bad)) or bad.value: raise RuntimeError('appel Steam raté')
        return r
    def create(s): return s.wait(s.u('CreateItem', u64, (u32, APP), (i32, 0)), Created, 3403)
    def update(s, id, note='', **k):
        h = s.u('StartItemUpdate', u64, (u32, APP), (u64, id)); ok = []
        for n in ('Title', 'Description', 'Content', 'Preview'):
            if n in k: ok.append(s.u('SetItem' + n, C.c_bool, (u64, h), (cp, k[n].encode())))
        if 'Tags' in k: t = [x.encode() for x in k['Tags']]; a = Strings((cp * len(t))(*t), len(t)); ok.append(s.u('SetItemTags', C.c_bool, (u64, h), (vp, C.cast(C.byref(a), vp)), (C.c_bool, False)))
        if 'Visibility' in k: ok.append(s.u('SetItemVisibility', C.c_bool, (u64, h), (i32, VIS[k['Visibility']])))
        if not all(ok): raise RuntimeError(f'valeur refusée par Steam : {ok}')
        return s.wait(s.u('SubmitItemUpdate', u64, (u64, h), (cp, note.encode())), Submitted, 3404)
    def read(s, ids):
        a = (u64 * len(ids))(*ids); q = s.u('CreateQueryUGCDetailsRequest', u64, (vp, C.cast(a, vp)), (u32, len(ids))); s.u('SetReturnLongDescription', C.c_bool, (u64, q), (C.c_bool, True))
        r = s.wait(s.u('SendQueryUGCRequest', u64, (u64, q)), Queried, 3401, 60); out = []
        for i in range(r.n): d = Details(); s.u('GetQueryUGCResult', C.c_bool, (u64, q), (u32, i), (vp, C.cast(C.byref(d), vp))); out.append(d)
        s.u('ReleaseQueryUGCRequest', C.c_bool, (u64, q)); return out
def load(p): return json.load(open(p, encoding='utf-8-sig'))
def save(p, j):
    with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f: json.dump(j, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)
def tags(j): return ['Web', *j['tags'], 'Wallpaper'] + (['Audio responsive'] if j.get('general', {}).get('supportsaudioprocessing') else []) + ['Customizable', 'Dynamic resolution', j['contentrating']]
def attempt(root, n, *o):
    """its own process, so Steam does not show the app as running during the breaks"""
    try: r = subprocess.run([sys.executable, os.path.abspath(__file__), root, n, *o], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900); return r.returncode, (r.stdout + r.stderr).strip()[-300:]
    except subprocess.TimeoutExpired: return 1, 'trop long'
def queue(root, names, hours=24, attempt=attempt, sleep=time.sleep):
    log = lambda *a: print(time.strftime('%d/%m %H:%M'), *a, flush=True); t0 = time.time(); left = []; lost = []; pause = 15; fails = 0
    for n in names:
        if load(os.path.join(root, n, 'project.json')).get('workshopid') and attempt(root, n, '--check')[0] == 0: log('déjà en ligne', n)
        else: left.append(n)
    while left and time.time() - t0 < hours * 3600:
        n = left[0]; code, msg = attempt(root, n)
        if code == 0:
            left.pop(0); pause = 15; fails = 0; log('ok', n, f'reste {len(left)}')
            if left: sleep(120)
            continue
        if code != 84:
            fails += 1; log('RATÉ', n, msg)
            if fails == 3: lost.append(left.pop(0)); fails = 0
        if left: log(f'pause de {pause} min, reste {len(left)}'); sleep(pause * 60); pause = min(60, pause * 2)
    log('fini, ratés :', lost, 'pas envoyés :', left); return len(lost) + len(left)
def main():
    sys.stdout.reconfigure(encoding='utf-8'); a = sys.argv[1:]; opt = {x for x in a if x.startswith('--')}; root, *names = [x for x in a if not x.startswith('--')]; root = os.path.abspath(root)
    if names == ['all']: names = sorted(n for n in os.listdir(root) if os.path.exists(f'{root}/{n}/project.json'))
    P = {n: os.path.join(root, n, 'project.json') for n in names}; J = {n: load(p) for n, p in P.items()}; bad = 0
    if HOLD and not opt & {'--check', '--dry'}: sys.exit(HOLD)
    if '--queue' in opt: sys.exit(queue(root, names))
    if '--dry' in opt:
        for n, j in J.items(): print(n, '|', j['title'], '|', j['visibility'], '|', tags(j), '|', j.get('workshopid', 'nouvelle page'))
        return
    s = Steam()
    if '--check' in opt:
        ids = {int(j['workshopid']): n for n, j in J.items() if j.get('workshopid')}; seen = {d.id: d for d in (s.read(list(ids)) if ids else [])}
        for n, j in J.items():
            d = seen.get(int(j.get('workshopid', 0)))
            if not d or d.result != 1: print(n, 'ABSENT', d.result if d else ''); bad += 1; continue
            t = d.tags.decode().split(','); ok = d.title.decode() == j['title'] and set(t) >= set(tags(j)) and d.desc.decode().replace('\r', '') == j['description'] and d.vis == VIS[j['visibility']] and d.preview > 0 and (d.total or d.size) > 0
            bad += not ok; print('ok ' if ok else 'NON', n, d.id, [k for k, v in VIS.items() if v == d.vis][0], f'{(d.total or d.size) / 1e6:.1f} Mo', f'aperçu {d.psize / 1e3:.0f} Ko', t, 'BANNI' if d.banned else '')
        sys.exit(bad)
    for n, j in J.items():
        d = os.path.dirname(P[n]); t0 = time.time()
        try:
            if opt & {'--public', '--private'}:
                v = 'public' if '--public' in opt else 'private'; r = s.update(int(j['workshopid']), Visibility=v)
                if r.result == 1: j['visibility'] = v; save(P[n], j)
            else:
                if not j.get('workshopid'):
                    c = s.create()
                    if c.result == 84: raise TooMany('Steam demande une pause (code 84, trop de créations à la suite)')
                    if c.result != 1: raise RuntimeError(f'création refusée (code {c.result})')
                    j.update(workshopid=str(c.id), workshopurl=f'steam://url/CommunityFilePage/{c.id}'); save(P[n], j)      # kept at once: a retry updates this page instead of making a second one
                r = s.update(int(j['workshopid']), Title=j['title'], Description=j['description'], Content=d, Preview=os.path.join(d, j['preview']), Tags=tags(j), Visibility=j['visibility'])
            if r.result != 1: raise RuntimeError(f'envoi refusé (code {r.result})')
            print(f"ok {n} {j['workshopid']} {j['visibility']} {time.time() - t0:.0f} s", '>>> CONTRAT STEAM À ACCEPTER' if r.legal else '', flush=True)
        except TooMany as e: print('PAUSE', n, e, flush=True); sys.exit(84)
        except Exception as e: bad += 1; print('RATÉ', n, j.get('workshopid', ''), e, flush=True)
    sys.exit(bad)
if __name__ == '__main__': main()
