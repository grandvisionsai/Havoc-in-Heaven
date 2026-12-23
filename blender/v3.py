"""long-take film: which take a frame belongs to, how fast time runs, and how values of two old shots melt into each other"""
import os, json, copy, math, numpy as np
ON = os.environ.get('FILM'); START = [(1, 0, 0.), (1, 1, 4.), (1, 2, 7.), (1, 3, 9.), (2, 0, 12.), (2, 1, 15.5), (2, 2, 18.), (2, 3, 20.), (2, 4, 22.5), (2, 5, 25.), (3, 0, 27.5), (3, 1, 29.5), (3, 2, 33.5), (3, 3, 35.5), (3, 4, 39.), (4, 0, 43.), (4, 1, 45.5), (4, 2, 47.5), (4, 3, 49.5), (4, 4, 52.5), (4, 5, 55.)]
JOIN = (12., 29.5, 43., 49.5)      # the world changes here, hidden in cloud or light (52.5 is no join: 4:4 starts 12 frames early and the two ways of rendering dissolve into each other)
t0 = {(a, k): t for a, k, t in START}; HALF = .4
def ss(a, b, x): x = min(max((x - a) / (b - a), 0.), 1.); return x * x * (3 - 2 * x)
def seam(act, k, t):
    """[(act, shot, weight)]: this shot, and close to a former cut also its neighbour"""
    if not ON: return [(act, k, 1.)]
    i = [j for j, q in enumerate(START) if q[:2] == (act, k)][0]; me = START[i]; nx = START[i + 1] if i + 1 < len(START) else None
    if me[2] and me[2] not in JOIN and t - me[2] < HALF: w = .5 * (1 - ss(0, HALF, abs(t - me[2]))); w = 1 - w if t < me[2] else w; return [(act, k, 1 - w), (*START[i - 1][:2], w)]
    if nx and nx[2] not in JOIN and nx[2] - t < HALF: w = .5 * (1 - ss(0, HALF, max(nx[2] - t, 0.))); return [(act, k, 1 - w), (*nx[:2], w)]
    return [(act, k, 1.)]
def num(sh, D, d=0.):
    """value of a per-shot table {shot: number or tuple}, melted across former cuts"""
    q = [(D.get(k if a == sh.act else -1, d), w) for a, k, w in seam(sh.act, sh.k, sh.fr['t'])]; v = sum(np.asarray(x, float) * w for x, w in q); return float(v) if np.ndim(v) == 0 else tuple(v)
def melt(A, B, w, base):
    """A and B are look settings; w = share of B"""
    o = dict(A)
    for k in set(A) | set(B):
        x, y = A.get(k, base.get(k)), B.get(k, base.get(k))
        if x is None or y is None: o[k] = x if w < .5 else y; continue
        try: v = np.asarray(x, float) * (1 - w) + np.asarray(y, float) * w
        except (TypeError, ValueError): o[k] = x if w < .5 else y; continue
        if k.endswith('dir'): v = v / max(np.linalg.norm(v), 1e-9)
        o[k] = float(v) if np.ndim(v) == 0 else (v if isinstance(x, np.ndarray) else tuple(v))
    return o
def dirs(sh, L, c):
    """default directions of the light rig (fx.Rig.set), towards the light"""
    u = lambda v: np.asarray(v, float) / max(np.linalg.norm(v), 1e-9); d = u(c['sun_dir']) if c.get('sun_dir') is not None else u(sh.dirv(L['sunDir'])); C = u(sh.camM[:3, 3]); S = u(np.cross([0, 0, 1.], C)); g = np.sign(np.dot(d, S) or 1)
    return dict(sun_dir=d, sky_el=float(np.arcsin(np.clip(d[2], -1, 1))), key_dir=u(sh.dirv(L['hKeyDir'])), rim_dir=u(d * .8 - C * .55 + [0, 0, .25]), rim2_dir=u(-d * .15 - C * .75 - S * g * .8 + [0, 0, .1]), face_dir=u(C * .62 + S * g * .62 + np.array([0, 0, .55])))
def look(X, sh, fr, opt, base):
    c = _look(X, sh, fr, opt, base); t = fr['t']
    if ON and sh.act in (2, 3) and 27.1 < t < 28.8: c['jin_dens'] = c.get('jin_dens', base['jin_dens']) * (1 - .82 * ss(27.1, 27.5, t) * (1 - ss(28.35, 28.8, t)))      # he is far ahead and the lens looks along his wake: thin enough to see the gate through it
    return c
def _look(X, sh, fr, opt, base):
    if not ON: return X.look(sh, fr, opt)
    q = seam(sh.act, sh.k, fr['t']); B = None
    if len(q) > 1:
        import importlib; a, k = sh.act, sh.k; f2 = dict(fr, L=copy.deepcopy(fr['L']))
        try: sh.act, sh.k = q[1][:2]; B = importlib.import_module(f'act{sh.act}').look(sh, f2, opt)
        finally: sh.act, sh.k = a, k
    A = X.look(sh, fr, opt)
    if B is None: return A
    P, Q = dirs(sh, fr['L'], base | A), dirs(sh, f2['L'], base | B)          # a light direction given on one side only: the other side gets the default of the light rig, so it turns instead of jumping
    for k in P:
        x, y = A.get(k, base.get(k)), B.get(k, base.get(k))
        if (x is None) != (y is None): A[k], B[k] = (P[k], y) if x is None else (x, Q[k])
    return {k: v for k, v in melt(A, B, q[1][2], base).items() if v is not None or base.get(k) is None and k in base}
def rate(sh):
    """seconds of action per second of film at this frame"""
    if not ON: return 1.
    F = sh.frames; n = next(i for i, q in enumerate(F) if q is sh.fr); a, b = F[max(n - 1, 0)], F[min(n + 1, len(F) - 1)]; return max((b['t'] - a['t']) / max(b['T'] - a['T'], 1e-6), .01) if a is not b else 1.
def dt(sh, shutter): return shutter / 24. * rate(sh)
def index(sh, fr):
    """frame number as if the shot ran in real time (the old code counts frames)"""
    return (fr['t'] - t0[(sh.act, sh.k)]) * 24. if ON else sh.frames.index(fr)
def take(D, name, shots, own, k):
    """all frames of the take, the frames of this shot being the very same objects"""
    out = []
    for i in range(shots):
        if i == k: out += own; continue
        f = f'{D}{name}_s{i}.json'
        if os.path.exists(f): out += [dict(t=q['t'], T=q['T'], jin=q['jin'], sub=[{a: q['sub'][0][a] for a in ('cam', 'headM') if a in q['sub'][0]}]) for q in json.load(open(f))['frames']]
    return out
