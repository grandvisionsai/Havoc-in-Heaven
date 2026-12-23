"""Time-dependent clouds of act 4 for tools/plates.py: lights inside the clouds, the throat, the parted sea."""
import os, math, numpy as np
R_ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
FILM = os.environ.get('FILM')
def ss(a, b, x): t = min(max((x - a) / (b - a), 0.), 1.); return t * t * (3 - 2 * t)
def bolt(k, b):
    """middle of a lightning bolt from the film data"""
    f = f'{R_}/out/bl/{FILM}/a4_s{k}.bin' if FILM else f'{R_}/out/bl/film2/a4_s{k}.bin'; f = f if os.path.exists(f) else f.replace('film2', 'film'); q = np.fromfile(f, np.float32, b['p'][1], offset=b['p'][0]).reshape(-1, 3); m = np.median(q, 0); return np.array([m[0], -m[2], m[1]], float)
_O = {}
def staff(k, fr):
    """thickness (1 = full size) and height of the head of the giant staff at this frame: it swells after the blow"""
    q = f'{R_}/out/bl/{FILM}/a4_s{k}'
    if k not in _O: import json; _O[k] = next(i for i, o in enumerate(json.load(open(q + '.json'))['objs']) if o['path'].startswith('bigstaff') and o['geo'] == 45)      # the upper head comes first
    c = fr['sub'][0]; M = np.fromfile(q + '.bin', np.float64, c['M'][1], offset=c['M'][0]).reshape(-1, 4, 4); m = M[list(c['ob']).index(_O[k])]; return float(np.linalg.norm(m[1, :3])) / 20., float(m[3, 1])
LEN = [(47.45, 1.7), (47.5, 1.9), (47.72, 26), (48.0, 34), (48.22, 220), (48.5, 280), (48.72, 760), (49.0, 900), (49.38, 1470), (49.5, 4900)]
def act4(k, fr, n, o):
    """-> changes of the world, 40 uniforms: 3 lights (position, size, colour x power, number of lights), h0, h1, thr, em"""
    g = lambda q, d: float(o.get(q, d)); t = {0: 43., 1: 45.5, 2: 47.5, 3: 49.5, 5: 55.}.get(k, 52.5) + n / 24; t = fr['t'] if FILM else t; n = (t - 49.5) * 24 if FILM and k == 3 else n; L = []; W = {}; h0, h1, thr, em = [0.] * 4, [0.] * 4, [0.] * 4, [1., .40, .09, 0.]
    if k == 0:
        H = np.array(fr['sub'][0]['headM'], float).reshape(4, 4).T[:3, 3]; p = np.array([H[0], -H[2], H[1]]); w = max(t - g('t0', 44.78), 0.); h1[0] = 2.; h1[1] = g('glow', .055) * ss(44.3, 44.82, t) ** 1.5 * (1 + 1.6 * ss(44.8, 44.92, t)) * (1 - ss(44.92, 45.08, t)); em = [1., .56, .24, 0.]; h1[2] = g('crack', .34) * ss(44.05, 45.0, t); thr = [g('zc', 440), 26. * ss(0, .05, w) + 520. * (1 - math.exp(-g('tv', 3.) * w)), g('throat', 135), g('ceil', 24)]; A = 1 - ss(44.8, 45.1, t)
        L.append((p + [0, 0, -g('gz', 70)], 8., np.array([1., .42, .10]) * 9e3 * g('gold', 1) * (.25 + .75 * A))); L.append((np.array([20., 60., min(p[2] + 230., 330.)]), 30., np.array([.42, .60, 1.25]) * 3.0e4 * g('cool', 1) * A * (1 - .85 * ss(44.45, 44.75, t))))
        B = [(b, float(b['al'])) for b in fr['bolts']]; al = max([x for _, x in B] or [0.])
        if al > .02 and A > .1: L.append((bolt(k, max(B, key=lambda x: x[1])[0]), 14., np.array([.62, .78, 1.25]) * 2.2e5 * al * g('bolt', 1)))
        elif t > 44.1: L.append((np.array([30., 90., 520.]), 25., np.array([1., .50, .20]) * g('heart', 1) * (3.2e5 * ss(44.05, 44.55, t) + 1.4e6 * ss(44.45, 44.8, t)) * (1 - ss(44.84, 44.98, t))))
        q = ss(44.86, 45.15, t); m = lambda a, b: a + (b - a) * q; W = dict(base=180., opt=dict(ss=str(m(1.6, .5)), albedo=str(m(.985, .9988)), k0=f'190,{m(1.75, 1.5)},{m(2, 4)},{m(16, 45)}'))
    if k == 2 or FILM and k == 1 and t > 47.1:
        bot = 1900 - float(np.interp(t, *zip(*LEN))); u = ss(500, -700, bot); on = ss(48.3, 48.7, t); z = max(bot, -20.); H = max(z - 60., 130.)
        if u > 0: h0[2:] = [420 * u ** 1.5, 8 + 320 * u]; h1[:2] = [1., .25 * u]; thr = [*staff(k, fr), 0., 0.] if FILM and k == 2 else thr      # without it the staff counts as full size, the lens stands inside it and the picture is black (4:2 frames 63-66)
        c = ss(47.1, 48.1, t) if FILM else 1.; W = dict(opt=dict(k0=f'{190 + 40 * c},{1.5 - .35 * c},{4.5 + .5 * c},{52 + 3 * c}', ss=str(.4 - .1 * c)))
        if on > 0: L.append((np.array([0., 0., z]), max(H * .05, 6.), np.array([1., .44, .11]) * 11. * H * H * on * g('tip', 1)))
    if k == 3:
        R = fr['sea']['uHole'][2]; w = (260 + 900 * ss(0, 5200, R) * (1 - .18 * ss(5500, 9300, R))) * g('wave', .85); q = ss(4, 40, n); h0 = [0., 0., R, w]; h1 = [1., g('glow', .02) * (1.3 - 1.1 * q), g('edge', .32) * (1.25 - .75 * q), 1.]; thr = [*staff(k, fr), 0., 0.] if FILM else thr
        L.append((np.array([0., 0., -g('lz', 900) * ss(0, 2500, R)]), 30 + .10 * R, np.array([1., .47, .14]) * ((R + w) ** 2 + 2e5) * (4.5 - 3.4 * q) * g('tip', .32))); s = fr['L']['sunDir']; W = dict(opt=dict(fade0='45000', fade1='70000'), hz=(4500, 42000), base=0., so=(0, 3600), rb=-60000., S=unit((s[0], -s[2], s[1])), sunE=np.array(fr['L']['key'], float) / 1.2)
    if k == 5:
        h0 = [-400., 900., 11500., 820.]; h1 = [1., g('glow', .012), 0., 1.]; s = fr['L']['sunDir']; W = dict(opt=dict(fade0='45000', fade1='70000'), hz=(4500, 42000), base=0., so=(0, 3600), rb=-60000., S=unit((s[0], -s[2], s[1])), sunE=np.array(fr['L']['key'], float) / 1.2)
    X = []
    for i in range(3): p, r, c = L[i] if i < len(L) else ((0, 0, 0), 1., (0, 0, 0)); X += [*p, r, *c, float(len(L))]
    return W, [*X, *h0, *h1, *thr, *em]
