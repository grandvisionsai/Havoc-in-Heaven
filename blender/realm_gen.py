"""Generated data of the Heavenly Realm (numpy only).  <blender python> blender/realm_gen.py base|land|rock <name>|rocks|mend|place|houses|isles|isles5|falls|fog2|palaces|waves a-b|ring
Film space throughout: x right, y up, z towards the camera (the sun stands over -z), metres, water level y = -3000."""
import sys, os, time, json, glob, subprocess, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/blender'); O = R + '/out/bl/rea_'
from sculpt import *; from sculpt import _h
W0 = -3000.
HERO = (520., -10000.)
FL = np.array([[-430, -1880, -700], [-150, -2420, -1500], [250, -2700, -2150], [700, -2745, -2850], [820, -2690, -3500], [470, -2590, -4120], [40, -2420, -4700], [-130, -2170, -5300]], float)
def flight(n=97):
    u = np.linspace(0, 1, n) * 7; i = np.minimum(u.astype(int), 6); t = (u - i)[:, None]; g = lambda k: FL[np.clip(i + k, 0, 7)]; a, b, c, d = g(-1), g(0), g(1), g(2); return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3)
FP = flight()
def fdist(x, z):
    """horizontal distance to the flight line and height of the line there"""
    m = np.full(x.shape, 1e9, F); y = np.zeros(x.shape, F)
    for p in FP: d = (x - p[0]) ** 2 + (z - p[2]) ** 2; k = d < m; m = np.where(k, d, m); y = np.where(k, p[1], y)
    return np.sqrt(m), y
def fb(x, z, o=4, s=0, g=.5): return fbm(x, z, np.full_like(x, .37), o, s, g)
def rd(x, z, o=4, s=0): return ridge(x, z, np.full_like(x, .37), o, s)
class Grid:
    """bilinear lookup in a field on a rectilinear grid"""
    def __init__(s, xs, zs, **f): s.x, s.z, s.f = np.asarray(xs, float), np.asarray(zs, float), f
    def at(s, x, z, *k):
        i = np.clip(np.interp(x, s.x, np.arange(len(s.x))), 0, len(s.x) - 1.001); j = np.clip(np.interp(z, s.z, np.arange(len(s.z))), 0, len(s.z) - 1.001); a, b = i.astype(int), j.astype(int); u, v = (i - a).astype(F), (j - b).astype(F); r = []
        for q in k or s.f: A = s.f[q]; r.append((A[b, a] * (1 - u) + A[b, a + 1] * u) * (1 - v) + (A[b + 1, a] * (1 - u) + A[b + 1, a + 1] * u) * v)
        return r[0] if len(r) == 1 else r
def blur(A, n):
    for ax in (0, 1):
        for _ in range(2): P = np.concatenate([np.repeat(np.take(A, [0], ax), n + 1, ax), A, np.repeat(np.take(A, [-1], ax), n, ax)], ax); c = np.cumsum(P, ax, dtype=np.float64); k = 2 * n + 1; A = ((np.take(c, range(k, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - k), ax)) / k).astype(F)
    return A
def base():
    """layout of the blueprint: ground, water distance, terraces, orchards, crag positions, buildings"""
    D = R + '/out/bl/film/'; g = json.load(open(D + 'a4_geo.json')); d = json.load(open(D + 'a4_s3.json')); ob = d['objs']; b = np.memmap(D + 'a4_s3.bin', np.uint8, 'r'); A = d['frames'][30]['sub'][0]; gb = b''.join(open(f, 'rb').read() for f in sorted(glob.glob(D + 'a4_geo.bin.*')))
    ga = lambda r: np.frombuffer(gb, {'f4': F, 'u4': np.uint32}[r[2]], r[1], r[0]); sa = lambda r: np.asarray(b[r[0]:r[0] + r[1] * (8 if r[2] == 'f8' else 4)]).view(np.float64 if r[2] == 'f8' else F)
    i = [k for k, o in enumerate(ob) if o['mat'] == 38][0]; q = g['geos'][ob[i]['geo']]['a']; P = ga(q['position']).reshape(1521, 1241, 3); I = ga(q['info']).reshape(1521, 1241, 4); mats = lambda k: sa(A['inst'][str(k)]['m']).reshape(-1, 4, 4).transpose(0, 2, 1); pk, bl = [], {}
    for k, o in enumerate(ob):
        if o['mat'] == 33 and o['kind'] == 'inst': m = mats(k); pk.append(np.c_[m[:, :3, 3], np.linalg.norm(m[:, :3, 0], axis=1), np.linalg.norm(m[:, :3, 1], axis=1), np.arctan2(m[:, 0, 2], m[:, 2, 2])])
        if o['mat'] == 34 and o['kind'] == 'inst': bl[{1726: 'pagoda', 1894: 'hall', 168: 'house', 462: 'pav', 1074: 'bridge'}[g['geos'][o['geo']]['nv']]] = mats(k)
    np.savez(O + 'base.npz', x=P[0, :, 0], z=P[:, 0, 2], h=P[:, :, 1], d=I[..., 0], ter=I[..., 1], orch=I[..., 2], mass=I[..., 3], peaks=np.concatenate(pk), **{'b_' + k: v for k, v in bl.items()}); print('base ok')
_B = {}
def B():
    if not _B: z = np.load(O + 'base.npz'); _B.update(z=z, g=Grid(z['x'], z['z'], h=z['h'].astype(F), d=z['d'].astype(F), ter=z['ter'].astype(F), orch=z['orch'].astype(F), mass=z['mass'].astype(F)))
    return _B
def gully(x, z, h, gx, gz, sc=520., o=5, k=.16):
    """eroded gullies and spurs that run down the slope (cell-based ridges aligned with the gradient, octave by octave)"""
    tot = np.zeros_like(x)
    for q in range(o):
        L_ = sc * .52 ** q; u, v = x / L_, z / L_; i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64); gl = np.sqrt(gx * gx + gz * gz) + 1e-5; sx, sz = -gz / gl, gx / gl; c = np.zeros_like(x); s = np.zeros_like(x); w = np.full_like(x, 1e-4)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1): I, J = i + a, j + b; K = np.zeros_like(I) + q; du = u - I - _h(I, J, K, 5).astype(F); dv = v - J - _h(I, J, K, 6).astype(F); e = np.maximum(np.exp(-(du * du + dv * dv) * 2.2) - .012, 0); ph = (du * sx + dv * sz) * 6.2832 * .85; c += np.cos(ph) * e; s += np.sin(ph) * e; w += e
        c /= w; s /= w; m = ss(.05, .55, gl); amp = L_ * k * m * np.minimum(gl, 1.3); r = 1 - np.sqrt(np.clip(1 - np.clip(c, -1, 1) ** 2, 0, 1) * .5 + .5 * (1 - c)); h = h + amp * c * .5; tot += c * m * .5 ** q; dd = -s * 6.2832 * .85 * amp * .5 / L_; gx = gx + dd * sx * .7; gz = gz + dd * sz * .7
    return h, tot
def gn(x, z, s=0):
    """2D gradient noise, about -.7 .. .7"""
    X, Z = np.floor(x), np.floor(z); u, v = (x - X).astype(F), (z - Z).astype(F); i, j = X.astype(np.int64), Z.astype(np.int64); k = np.zeros_like(i) + 1; r = 0.; fu, fv = [t * t * t * (t * (t * 6 - 15) + 10) for t in (u, v)]
    for a, wa in ((0, 1 - fu), (1, fu)):
        for b, wb in ((0, 1 - fv), (1, fv)): t = _h(i + a, j + b, k, s) * 6.2832; r = r + (np.cos(t) * (u - a) + np.sin(t) * (v - b)) * wa * wb
    return r.astype(F)
def gf(x, z, o=5, s=0, g=.5, rg=False):
    """fbm of gradient noise, every octave turned; rg: ridged 0..1"""
    a, t, n = 1., 0., 0.
    for q in range(o): v = gn(x, z, s + q); t = t + a * ((1 - np.minimum(np.abs(v) * 2.6, 1)) if rg else v); n += a; a *= g; x, z = 1.62 * x + 1.22 * z + 7.3, -1.22 * x + 1.62 * z + 3.1
    return t / n if rg else t
def warp(x, z):
    """bends the symmetric plan of the blueprint into a natural one; the flight line and the central mountain stay"""
    f = fdist(x, z)[0]; k = ss(150, 1700, f) * ss(300, 2600, np.hypot(x - HERO[0], z - HERO[1])); return k * 900 * gf(x / 3100 + 3, z / 3100, 3, 41), k * 900 * gf(x / 3100, z / 3100 + 9, 3, 47)
def unwarp(x, z):
    u, v = x.copy(), z.copy()
    for _ in range(12): a, b = warp(u, v); u, v = x - a, z - b
    return u, v
def surface(x, z):
    """height of the land and its masks for any points"""
    if 'c' not in _B:
        b = B()['g']; X, Z = np.arange(-10000, 10001, 20.), np.arange(-16000, 8001, 20.); x2, z2 = [q.astype(F) for q in np.meshgrid(X, Z)]; a, c = warp(x2, z2); h, ter, d = b.at(x2 + a, z2 + c, 'h', 'ter', 'd'); hs = blur(h, 3); hs = np.where(ter > .02, blur(hs, 2), hs); h2 = blur(hs, 2) + 260 * ss(150, 900, d) * (gf(x2 / 1500, z2 / 1500, 2, 21, rg=True) - .45); gz, gx = np.gradient(h2, 20.); _B['c'] = Grid(X, Z, h=hs, gx=gx.astype(F), gz=gz.astype(F), big=blur(np.maximum(-d, 0), 14))
    b = B()['g']; wx, wz = warp(x, z); d, ter, orch, mass, h0 = b.at(x + wx, z + wz, 'd', 'ter', 'orch', 'mass', 'h'); inn = (np.abs(x) < 9900) & (z > -15900) & (z < 7900); hs, gx, gz, big = _B['c'].at(x, z); hs = np.where(inn, hs, h0); big = np.where(inn, big, 0); f, fy = fdist(x, z)
    lake = ss(60, 420, big); n = gf(x / 780, z / 780, 5, 61); d = d + n * (90 + 420 * lake) + gf(x / 210, z / 210, 3, 67) * 46; isl = gf(x / 420 + 5, z / 420, 3, 71); d = np.maximum(d, (isl - .43) * 900 * lake - 18 * (1 - lake) - 60)
    land = ss(0, 90, d); far = ss(120, 900, d); relief = 260 * (gf(x / 1500, z / 1500, 5, 21, rg=True) - .45) * far; tb = 70 * gf(x / 600, z / 600, 4, 81) * ter; calm = .25 + .75 * ss(260, 1100, f); h = np.maximum(hs, W0 + 2) + relief * calm * (1 - .75 * orch) * (1 - .6 * ter) + tb
    ter = ter * ss(-.42, -.12, gf(x / 500 + 7, z / 500, 3, 83)); orch = np.clip(orch * 1.25 * ss(-.55, .05, gf(x / 330, z / 330, 4, 85)) + .0, 0, 1)
    hg, gu = gully(x, z, h, gx, gz); w = land * (1 - ter * .75) * (1 - .75 * orch); h = h + (hg - h) * w; gu = gu * w; h = h + gf(x / 50, z / 50, 3, 31) * 9 * land * (1 - ter)
    h = np.where(d > 0, np.maximum(np.minimum(h, W0 + d * 1.1 + 1), W0 + np.minimum(d * .045, 1.5)), W0 - np.minimum(-d * .25, 40)); lim = fy - 175; h = np.where((f < 420) & (h > lim), lim + (h - lim) * ss(230, 420, f), h); return h.astype(F), d, ter, orch, mass, gu.astype(F)
def land():
    t = time.time(); out = {}
    for nm, X, Z in (('A', np.arange(-8000, 8001, 10.), np.arange(-13600, 5601, 10.)), ('B', np.arange(-1500, 2301, 4.), np.arange(-6200, -199, 4.)), ('C', np.arange(-60000, 60001, 200.), np.arange(-60000, 40001, 200.))):
        x, z = [q.astype(F) for q in np.meshgrid(X, Z)]; r = [np.concatenate(q) for q in zip(*[surface(a, b) for a, b in zip(np.array_split(x.ravel(), 8), np.array_split(z.ravel(), 8))])]
        for k, v in zip(('h', 'd', 'ter', 'orch', 'mass', 'gu'), r): out[f'{nm}_{k}'] = v.reshape(x.shape).astype(F if k in 'hd' else np.float16)
        out[nm + '_x'], out[nm + '_z'] = X, Z; print(nm, x.shape, round(time.time() - t, 1), flush=True)
    np.savez(O + 'land.npz', **out)
# ---------------------------------------------------------------------------------------------------------------- rock (z up, metres)
def vor(x, y, s, sd):
    """two nearest cells of a jittered grid: distances, centres, ids"""
    u, v = x / s, y / s; i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64); k = np.zeros_like(i) + 7; f1 = np.full(x.shape, 9, F); f2 = f1.copy(); o = [np.zeros(x.shape, F) for _ in range(6)]
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            I, J = i + a, j + b; cx, cy, q = (I + .12 + .76 * _h(I, J, k, sd)).astype(F), (J + .12 + .76 * _h(I, J, k, sd + 1)).astype(F), _h(I, J, k, sd + 2); d = np.hypot(u - cx, v - cy).astype(F); m = d < f1; n = ~m & (d < f2)
            for r, new in zip((3, 4, 5), (cx, cy, q)): o[r] = np.where(m, o[r - 3], np.where(n, new, o[r])); o[r - 3] = np.where(m, new, o[r - 3])
            f2 = np.where(m, f1, np.where(n, d, f2)); f1 = np.where(m, d, f1)
    return f1 * s, f2 * s, (o[0] * s, o[1] * s, o[2]), (o[3] * s, o[4] * s, o[5])
def columns(x, y, z, s, sd, hc, crack=.10, H=900., dome=.12):
    """bundle of joint-bounded columns; hc(cx, cy, id) = height of a column"""
    f1, f2, A, B_ = vor(x, y, s, sd); b = (f2 - f1) * .5; c = s * crack * (.25 + .75 * np.clip(z / H, 0, 1.2)); dm = dome * f1 * f1 / s; h1, h2 = hc(*A), hc(*B_); return np.minimum(smax(z - h1 + dm, c - b, s * .10), smax(z - h2 + dome * s, c + b, s * .10))
def strata(x, y, z, T1, A1, sd, tilt=.04):
    q = (z + tilt * x) / T1 + .9 * noise(x / 420, y / 420, z / 300, sd); i = np.floor(q); w = ss(.74, 1., q - i); k = np.zeros(x.shape, np.int64); i = i.astype(np.int64); return (mix(_h(i, k, k, sd + 1), _h(i + 1, k, k, sd + 1), w) - .5) * A1
def rough(x, y, z, sd, k=1., bed=1.):
    d = strata(x, y, z, 47 * k, 15 * k * bed, sd) + strata(x, y, z, 13 * k, 5.5 * k * bed, sd + 5); d += (ridge(x / (30 * k), y / (30 * k), z / (300 * k), 2, sd + 9) - .6) * 9 * k; d += (fbm(x / (75 * k), y / (75 * k), z / (75 * k), 3, sd + 13) - .5) * 26 * k; f1, _, _ = cells(x / (20 * k), y / (20 * k), z / (27 * k), sd + 17); return d + (f1 - .55) * 5 * k
def bend(x, y, z, sd, a=16., w=190.): return x + (noise(x / w, y / w, z / (w * 1.6), sd + 31) - .5) * 2 * a, y + (noise(x / w + 9, y / w, z / (w * 1.6), sd + 32) - .5) * 2 * a
def skirt(x, y, z, Rs, Hs, sd): r = np.hypot(x, y) * (1 + .5 * (noise(x / 260, y / 260, np.zeros_like(x), sd + 41) - .5)); return (z - Hs * np.maximum(1 - r / Rs, -.5) + (fbm(x / 60, y / 60, z / 60, 3, sd + 43) - .5) * 14) * .72
def pillars(sd, Rf, H, s, towers, bed=1., k=1., crack=.10, sk=.30):
    """Zhangjiajie: towers = [(x, y, radius, height)], sandstone columns with ledges, forested foot"""
    def f(p):
        x, y, z = p; X, Y = bend(x, y, z, sd, 14 * k)
        def hc(cx, cy, q): return np.max([h * (1 - .30 * ss(.25, 1., np.hypot(cx - a, cy - b) / r) - 1.4 * ss(.8, 1.35, np.hypot(cx - a, cy - b) / r)) for a, b, r, h in towers], 0) * (.80 + .30 * q)
        d = columns(X, Y, z, s, sd, hc, crack, H) + rough(x, y, z, sd, k, bed); return smin(d, skirt(x, y, z, Rf * 2.1, H * sk, sd), 30 * k)
    return f, ((-Rf * 1.75, -Rf * 1.75, -60), (Rf * 1.75, Rf * 1.75, H * 1.16))
def karst(sd, hills, k=1.):
    """Guilin: steep green cones with broken pale cliffs; hills = [(x, y, r, h)]"""
    Rf = max(np.hypot(a, b) + r for a, b, r, h in hills); H = max(h for *_, h in hills)
    def f(p):
        x, y, z = p; X, Y = bend(x, y, z, sd, 18 * k, 130 * k); d = None
        for a, b, r, h in hills: q = np.hypot(X - a, Y - b) / r; e = np.minimum(z - h * (1 - np.minimum(q, 1.4) ** 2.6), 90.) * .45; e = np.maximum(e, (q - 1.02) * r * .8); d = e if d is None else smin(d, e, 22 * k)
        d = d + rough(x, y, z, sd, k * .62, 1.1) * .9; return smin(d, skirt(x, y, z, Rf * 1.45, H * .16, sd), 26 * k)
    return f, ((-Rf * 1.4, -Rf * 1.4, -50), (Rf * 1.4, Rf * 1.4, H * 1.14))
def granite(sd, Rf, H, s, peaks, k=1.):
    """Huangshan: sharp jointed granite peaks"""
    def f(p):
        x, y, z = p; X, Y = bend(x, y, z, sd, 26 * k, 260 * k); u, v = X * .94 + Y * .34, Y * .94 - X * .34
        def hc(cx, cy, q): return np.max([h * (1 - (np.hypot(cx - a, cy - b) / r) ** .85 * .92) for a, b, r, h in peaks], 0) * (.82 + .30 * q)
        d = columns(u * 1.25, v * .85, z, s, sd, hc, .07, H, .5); d = d + (ridge(x / (34 * k), y / (34 * k), z / (420 * k), 3, sd + 9) - .6) * 17 * k + (fbm(x / (90 * k), y / (90 * k), z / (120 * k), 4, sd + 13) - .5) * 34 * k + strata(x, y, z, 60 * k, 6 * k, sd, .3); return smin(d, skirt(x, y, z, Rf * 1.9, H * .30, sd), 40 * k)
    return f, ((-Rf * 1.6, -Rf * 1.6, -60), (Rf * 1.6, Rf * 1.6, H * 1.14))
def isle(sd, Rr, depth, k=1.):
    """torn-out mountain: forested hill on top, stratified rock hanging below in broken columns"""
    def f(p):
        x, y, z = p; th = np.arctan2(y, x); c0, s0 = np.cos(th), np.sin(th); rim = Rr * (.86 + .30 * (fbm(c0 * 1.4 + 5, s0 * 1.4, np.zeros_like(x), 4, sd) - .5) * 2); r = np.hypot(x, y); X, Y = bend(x, y, z, sd, 14 * k, 150 * k); q = np.clip(r / rim, 0, 1.6)
        rg = np.random.default_rng(sd); pk = [(Rr * .52 * np.sqrt(rg.random()) * np.cos(t), Rr * .52 * np.sqrt(rg.random()) * np.sin(t), Rr * rg.uniform(.34, .60), Rr * rg.uniform(.30, .74)) for t in rg.random(4) * 6.28]; top = Rr * .06 * (1 - q ** 2) + np.max([h * np.maximum(1 - (np.hypot(X - a, Y - b) / w) ** .9, 0) for a, b, w, h in pk], 0) * (.62 + .55 * ridge(x / 95, y / 95, np.zeros_like(x), 3, sd + 3)) + (fbm(x / 60, y / 60, np.zeros_like(x), 3, sd + 7) - .5) * 24 * k
        tp = [(0., 0., 1.0, 1.)] + [(Rr * rg.uniform(.2, .55) * np.cos(t), Rr * rg.uniform(.2, .55) * np.sin(t), rg.uniform(.30, .5), rg.uniform(.45, .85)) for t in rg.random(4) * 6.28]
        def hc(cx, cy, i): return np.max([depth * h * np.maximum(1 - np.hypot(cx - a, cy - b) / (Rr * w), 0) ** 1.25 for a, b, w, h in tp], 0) * (.72 + .50 * i) + 16 * k
        low = columns(X, Y, -z, 50 * k, sd + 50, hc, .07, depth, .5) + rough(x, y, z, sd, k * .8, 1.5); e = np.maximum(low, (r - rim) * .8 + rough(x, y, z, sd, k * .8, 1.5) * .8 + np.maximum(-z, 0) * .12); return smax(e, (z - top) * .85, 9 * k)
    return f, ((-Rr * 1.3, -Rr * 1.3, -depth * 1.5), (Rr * 1.3, Rr * 1.3, Rr * .95))
COURT = [(0, -.70, .47, .11), (-.07, -.59, .38, .22), (.06, -.49, .30, .36), (-.055, -.38, .235, .54), (.05, -.26, .20, .75), (0, -.10, .20, .985)]   # palace courts: x, y (towards the viewer = -y), half size, height
def hero(sd=77):
    """the central mountain: a crown of granite spires over the terraced palace massif; the low sun stands in the saddle on its left"""
    P = [(120, 420, 620, 3080), (-190, 700, 480, 2350), (560, 520, 520, 2420), (-820, 500, 470, 1500), (1010, 420, 520, 1760), (-1330, 260, 430, 980), (1540, 160, 470, 1130), (300, 1050, 700, 2050), (-560, 1100, 640, 1300), (1200, 1150, 720, 1450), (820, -60, 330, 1240), (-620, -30, 300, 1010), (1130, -420, 300, 760), (-980, -380, 280, 640), (-740, -800, 200, 380), (780, -860, 210, 400), (-560, -400, 270, 1190), (590, -470, 260, 1010), (-440, -130, 250, 1720), (470, -40, 260, 2050), (-790, -640, 220, 760), (840, -700, 230, 640), (-330, 220, 300, 2280), (-640, -900, 170, 330)]
    def f(p):
        x, y, z = p; X, Y = bend(x, y, z, sd, 46, 420)
        def hc(cx, cy, q): return np.max([h * (1 - (np.hypot(cx - a, cy - b) / r) ** .80 * .86) for a, b, r, h in P], 0) * (.84 + .26 * q)
        d = columns(X * 1.1, Y * .93, z, 118, sd, hc, .07, 3000., .5) + (ridge(x / 62, y / 62, z / 800, 3, sd + 9) - .6) * 30 + (fbm(x / 170, y / 170, z / 240, 4, sd + 13) - .5) * 64 + strata(x, y, z, 105, 20, sd, .10) + strata(x, y, z, 31, 7, sd + 5, .10)
        for i, (a, b, w, h) in enumerate(COURT):
            u, v = np.abs(x - a * 1400), y - b * 1400; w *= 1400; top = h * 1700 + 40; back = v - w * .9; q = np.maximum(np.maximum(u - w * (.98 + .10 * (noise(z / 90, y / 160, np.zeros_like(x), i) - .5)), -v - w * .93 + (noise(x / 130, z / 200, np.zeros_like(x), i + 4) - .5) * 46), back) + rough(x, y, z, sd + i, 1.25, 1.2) * ss(0, 30, top - z) + np.maximum(top - z, 0) * -.16; q = np.maximum(q * .8, (z - top) + 0 * x); d = smin(d, q, 26)
        r = np.hypot((x - 120) / 1.15, y - 250); sk = (z - 760 * np.maximum(1 - r / 2500, -.3) ** 1.0 * (.55 + .9 * ridge(x / 700, y / 700, np.zeros_like(x), 4, sd + 3)) + (fbm(x / 90, y / 90, z / 90, 3, sd + 43) - .5) * 40) * .66; sk = np.maximum(sk, (-y - 1080 - 260 * noise(x / 500, 0 * x, 0 * x, 5)) * .7); return smin(d, sk, 60)
    return f, ((-2350, -1500, -60), (2550, 2250, 3380))
ROCK = {  # name: (sdf, box), voxel of the finest mesh
  'p0': lambda: (*pillars(1, 270, 980, 84, [(0, 20, 150, 960), (150, -60, 110, 620), (-160, -30, 100, 700), (40, -190, 90, 380), (-90, 170, 90, 520)]), 3.4),
  'p1': lambda: (*pillars(12, 250, 880, 96, [(-20, 0, 130, 860), (110, 90, 100, 740), (130, -110, 90, 450), (-170, -90, 80, 330)]), 3.4),
  'p2': lambda: (*pillars(23, 330, 760, 78, [(-150, 40, 110, 740), (40, -20, 100, 560), (190, 60, 110, 660), (260, -110, 80, 340), (-60, -200, 90, 400), (-260, -60, 70, 280)], k=.95), 3.6),
  'p3': lambda: (*pillars(34, 210, 1080, 104, [(0, 0, 130, 1060), (-120, 60, 80, 560), (90, -120, 80, 410)], bed=1.25, crack=.13), 3.4),
  'g0': lambda: (*granite(45, 380, 1150, 92, [(0, 30, 330, 1130), (190, -60, 230, 760), (-210, 0, 240, 820), (60, -240, 190, 440)]), 4.2),
  'g1': lambda: (*granite(56, 430, 980, 104, [(-130, 40, 300, 960), (180, 10, 300, 840), (30, -200, 220, 520), (330, 120, 200, 460)]), 4.2),
  'k0': lambda: (*karst(67, [(0, 0, 150, 330), (130, 60, 110, 210)]), 2.6),
  'k1': lambda: (*karst(78, [(0, 0, 120, 380), (-110, 40, 100, 250), (70, -100, 80, 150)]), 2.6),
  'k2': lambda: (*karst(89, [(-60, 0, 130, 260), (110, 20, 120, 300), (240, -40, 90, 180)]), 2.8),
  'k3': lambda: (*karst(91, [(0, 0, 105, 300)]), 2.4),
  'i0': lambda: (*isle(101, 300, 560), 3.6), 'i1': lambda: (*isle(112, 300, 700), 3.6), 'i2': lambda: (*isle(123, 300, 480), 3.6),
  'hero': lambda: (*hero(), 12.5) }
def rock(nm):
    t = time.time(); f, (lo, hi), h = ROCK[nm](); out = {}
    for l, m in enumerate((1., 2.3, 5.) if nm != 'hero' else (1., 2.4)):
        P, Q = mesh(f, lo, hi, h * m, coarse=4); N = vnormals(P, Q); q = P + N * 14 * (3 if nm == 'hero' else 1); a = np.concatenate([f([e[:, 0], e[:, 1], e[:, 2]]) for e in np.array_split(q, max(1, len(q) // 1000000))]) / (14 * (3 if nm == 'hero' else 1)); out[f'P{l}'], out[f'Q{l}'], out[f'N{l}'], out[f'ao{l}'] = P, Q, N.astype(np.float16), np.clip(a, -.5, 1.5).astype(np.float16)
        if l == 0: up = np.nonzero((N[:, 2] > .52) & (a > .35) & (P[:, 2] > 8))[0]; r = np.random.default_rng(5); up = r.permutation(up)[:60000]; c = np.floor(P[up] / 7.5).astype(np.int64); _, k = np.unique(c[:, 0] * 1000003 + c[:, 1] * 10007 + c[:, 2], return_index=True); k = r.permutation(k); out['T'] = P[up[k]]; out['TN'] = N[up[k]]
        print(nm, l, len(P), round(time.time() - t, 1), flush=True)
    np.savez(O + f'rock_{nm}.npz', **out)
def par(L, n=10):
    env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1'); q = [[str(v) for v in x] for x in L]; P = []; bad = 0
    while q or P:
        while q and len(P) < n: P.append(subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), *q.pop(0)], env=env))
        E = [(p, p.poll()) for p in P]; bad += sum(1 for _, r in E if r); P = [p for p, r in E if r is None]; time.sleep(.05)
    if bad: sys.exit(f'{bad} parts failed')
# ---------------------------------------------------------------------------------------------------------------- placement
HT = {'p0': 960, 'p1': 860, 'p2': 740, 'p3': 1060, 'g0': 1130, 'g1': 960, 'k0': 330, 'k1': 380, 'k2': 300, 'k3': 300}
def land_grid():
    z = np.load(O + 'land.npz'); return {n: Grid(z[n + '_x'], z[n + '_z'], **{k: z[f'{n}_{k}'].astype(F) for k in ('h', 'd', 'ter', 'orch', 'mass', 'gu')}) for n in 'ABC'}
def land_at(G, x, z, *k):
    r = [G['A'].at(x, z, q) for q in k]; m = (np.abs(x) > 7980) | (z < -13580) | (z > 5580); b = (x > -1490) & (x < 2290) & (z > -6190) & (z < -210); r = [np.where(b, G['B'].at(x, z, q), np.where(m, G['C'].at(x, z, q), v)) for q, v in zip(k, r)]; return r[0] if len(r) == 1 else r
def place():
    t = time.time(); G = land_grid(); R_ = np.random.default_rng(11); P = B()['z']['peaks']; x, z = P[:, 0].astype(F), P[:, 2].astype(F); u, v = unwarp(x, z); in_ = (np.abs(x) < 9500) & (z > -15000) & (z < 7000); x, z = np.where(in_, u, x), np.where(in_, v, z); h = P[:, 4]; hm = np.hypot(P[:, 0] - HERO[0], P[:, 2] - HERO[1]) < 2300; keep = ~hm; x, z, h = x[keep], z[keep], h[keep]
    rows = []; fd = lambda a, b: fdist(np.atleast_1d(a).astype(F), np.atleast_1d(b).astype(F))[0]
    def put(x, z, h, k, sq=1., dy=0.): rows.append((k, x, z, h / HT[k], sq, R_.random() * 6.2832, dy))
    for i in range(len(x)):
        q = R_.random(); far = np.hypot(x[i], z[i] + 3000) > 9500; k = (['p0', 'p1', 'p2', 'p3', 'p0', 'g0', 'g1', 'p3'][int(q * 8)] if h[i] > 520 else ['p1', 'p2', 'p3', 'k1', 'k0'][int(q * 5)] if h[i] > 300 else ['k0', 'k1', 'k2', 'k3'][int(q * 4)]) if not far else ['g0', 'g1', 'p2', 'p0', 'g0', 'p1'][int(q * 6)]; put(x[i], z[i], h[i] * (1.05 if h[i] > 520 else 1.2), k, .92 + .25 * R_.random())
    # karst hills on the plains, in drifts, and a forest of towers beyond the lakes
    n = 0; L_ = []
    for _ in range(9000):
        a, b = R_.uniform(-7600, 7600), R_.uniform(-9000, 5000); m = gf(np.array([a / 1500], F), np.array([b / 1500], F), 3, 91)[0]
        if m < .10 + .25 * R_.random() or n > 420: continue
        d, ter, orch, mass, hh = [q[0] for q in land_at(G, np.array([a], F), np.array([b], F), 'd', 'ter', 'orch', 'mass', 'h')]; f = fd(a, b)[0]
        if d < (60 if R_.random() < .93 else -160) or ter > .2 or f < 560 or np.hypot(a, b) < 900 or np.hypot(a - HERO[0], b - HERO[1]) < 2600 or (orch > .3 and R_.random() < .8): continue
        if any(abs(a - p) + abs(b - q) < 300 for p, q in L_): continue
        L_.append((a, b)); n += 1; put(a, b, 130 + 330 * R_.random() ** 1.6 + 120 * max(m, 0), ['k0', 'k1', 'k2', 'k3', 'k1', 'k0', 'p2'][R_.integers(7)], .9 + .5 * R_.random(), -12)
    n = 0
    for _ in range(6000):
        a, b = R_.uniform(-17000, 17000), R_.uniform(-24000, -9000)
        if n > 330: break
        if np.hypot(a - HERO[0], b - HERO[1]) < 3300 or abs(a) < 900 and b > -13000 or gf(np.array([a / 2600], F), np.array([b / 2600], F), 3, 95)[0] < .02 + .2 * R_.random(): continue
        if any(abs(a - p) + abs(b - q) < 420 for p, q in L_): continue
        L_.append((a, b)); n += 1; put(a, b, 420 + 900 * R_.random() ** 1.5, ['p0', 'p1', 'p2', 'p3', 'g0', 'g1'][R_.integers(6)], .9 + .3 * R_.random())
    ks = list(HT); K = np.array([ks.index(r[0]) for r in rows]); X, Z, S, SQ, RY = [np.array([r[i] for r in rows], F) for i in range(1, 6)]; DY = np.array([r[6] for r in rows], F); rk = {k: np.load(O + f'rock_{k}.npz') for k in ks}
    # keep the flight line free: push rocks sideways until every vertex is 150 m away
    for i in np.nonzero(fdist(X, Z)[0] < 1500)[0]:
        V = rk[ks[K[i]]]['P2'][::3]; c, s = np.cos(RY[i]), np.sin(RY[i]); bx, bz = (V[:, 0] * c - V[:, 1] * s) * S[i], -(V[:, 0] * s + V[:, 1] * c) * S[i]; by = V[:, 2] * S[i] * SQ[i]
        for it in range(40):
            y0 = land_at(G, X[i:i + 1], Z[i:i + 1], 'h')[0] - 20 * S[i]; dx, dy, dz = FP[:, 0][:, None] - bx - X[i], FP[:, 1][:, None] - by - y0, FP[:, 2][:, None] - bz - Z[i]; D = np.sqrt(dx * dx + dz * dz + np.where(dy > 0, dy, 0) ** 2); j = np.unravel_index(D.argmin(), D.shape)
            if D[j] > 165: break
            n = np.array([X[i] - FP[j[0], 0], Z[i] - FP[j[0], 2]]); n /= max(np.hypot(*n), 1); X[i] += n[0] * 40; Z[i] += n[1] * 40
    a = np.linspace(0, 6.28, 9)[:8]; r0 = np.array([110. if ks[k][0] == 'k' else 200. for k in K])[:, None] * S[:, None]; Y = land_at(G, (X[:, None] + np.cos(a) * r0).ravel().astype(F), (Z[:, None] + np.sin(a) * r0).ravel().astype(F), 'h').reshape(len(X), 8); Rk = np.array([np.hypot(rk[k]['P2'][:, 0], rk[k]['P2'][:, 1]).max() for k in ks])[K] * S * .92; hh = np.array([HT[k] for k in ks])[K] * S * SQ; Yo = land_at(G, (X[:, None] + np.cos(a) * Rk[:, None]).ravel().astype(F), (Z[:, None] + np.sin(a) * Rk[:, None]).ravel().astype(F), 'h').reshape(len(X), 8).min(1); Y = np.maximum(np.minimum(np.sort(Y, 1)[:, 2], Yo), np.sort(Y, 1)[:, 2] - .42 * hh) - 14 * S + DY; dist = np.where(fdist(X, Z)[0] < 1500, 0, np.where(np.hypot(X, Z + 3500) < 7500, 1, 2)); print('rocks', len(X), np.bincount(dist), round(time.time() - t, 1), flush=True)
    out = dict(rK=K, rX=np.c_[X, Y, Z], rS=S, rQ=SQ, rR=RY, rL=dist, rN=np.array(ks))
    # trees that cling to the rocks
    TR = []
    for i in np.nonzero(np.hypot(X, Z + 4000) < 13500)[0]:
        T, N = rk[ks[K[i]]]['T'], rk[ks[K[i]]]['TN']; near = dist[i] == 0; n = int(min(len(T), (9000 if near else 560 if dist[i] == 1 else 190) * S[i] ** 1.6 * (1 if ks[K[i]][0] != 'k' else .7))); j = R_.choice(len(T), n, replace=False) if n < len(T) else np.arange(len(T)); c, s = np.cos(RY[i]), np.sin(RY[i]); p = T[j] * S[i]; TR.append(np.c_[X[i] + p[:, 0] * c - p[:, 1] * s, Y[i] + p[:, 2] * SQ[i], Z[i] - p[:, 0] * s - p[:, 1] * c, np.full(n, dist[i]), N[j, 2]])
    TR = np.concatenate(TR); f = fdist(TR[:, 0].astype(F), TR[:, 2].astype(F))[0]; out['cling'] = np.c_[TR, f].astype(F); hp = np.load(O + 'rock_hero.npz')['T'] if os.path.exists(O + 'rock_hero.npz') else np.zeros((9, 3), F); j = R_.permutation(len(hp))[:9000]; hp = hp[j]; ok = np.ones(len(hp), bool)
    for a, b, w, h in COURT: ok &= ~((np.abs(hp[:, 0] - a * 1400) < w * 1400 * .97) & (np.abs(hp[:, 1] - b * 1400) < w * 1400 * .9) & (np.abs(hp[:, 2] - h * 1700 - 40) < 14) & (R_.random(len(hp)) < .72))
    hp = hp[ok]; out['hero'] = np.c_[HERO[0] + hp[:, 0], W0 + hp[:, 2], HERO[1] - hp[:, 1]].astype(F); print('cling', len(TR), len(hp), round(time.time() - t, 1), flush=True)
    # forest, orchards, meadows with single trees
    def forest(sp, box, lo, hi):
        gx, gz = np.meshgrid(np.arange(box[0], box[1], sp), np.arange(box[2], box[3], sp)); n = gx.size; x = (gx.ravel() + R_.random(n) * sp).astype(F); z = (gz.ravel() + R_.random(n) * sp).astype(F); f = fdist(x, z)[0]; m = (f >= lo) & (f < hi); x, z, f = x[m], z[m], f[m]; h, d, ter, orch, mass = land_at(G, x, z, 'h', 'd', 'ter', 'orch', 'mass'); e = 8.; sl = np.hypot(land_at(G, x + e, z, 'h') - h, land_at(G, x, z + e, 'h') - h) / e
        n1 = gf(x / 700, z / 700, 5, 101); n2 = gf(x / 160, z / 160, 3, 107); fo = ss(-.12, .12, mass * 1.1 + n1 * .8 + n2 * .35 - .02 + .35 * ss(3500, 7000, np.hypot(x, z + 3500)) + .25 * ss(.15, .5, sl)) * (1 - .9 * ter) * ss(6, 30, d); fo = np.maximum(fo, .10 * ss(8, 30, d) * (1 - ter)); r = R_.random(len(x)); ob = R_.random(len(x)) < orch * 1.1; wild = (n1 > .20) & (R_.random(len(x)) < .22) & (mass < .3); bl = (ob | (wild & (r < fo))) & (d > 7); k = np.where(bl, 2, np.where(gf(x / 420 + 9, z / 420, 3, 111) + .35 * mass - .06 > 0, 0, 1)); m = ((r < fo) | ob) & (d > 6) & (sl < 1.7); return np.c_[x, h, z, k, f, sl][m].astype(F)
    out['f0'] = forest(10.5, (-1500, 2300, -6200, 200), 0, 420); out['f1'] = forest(12.5, (-2600, 3400, -7400, 1000), 420, 1500); out['f2'] = forest(37., (-8000, 8000, -13600, 5600), 1500, 1e9); out['f2all'] = forest(37., (-8000, 8000, -13600, 5600), 0, 1500)
    a = forest(78., (-17000, 17000, -21000, 11000), 0, 1e9); out['f3'] = a[(np.abs(a[:, 0]) > 7990) | (a[:, 2] < -13590) | (a[:, 2] > 5590)]
    print({k: len(v) for k, v in out.items()}, round(time.time() - t, 1)); np.savez(O + 'place.npz', **out)
def houses():
    """temples and villages of the blueprint on the new ground at a believable size, the palace city on the central mountain, shrines on towers and islands. rows: kind, x, y, z, scale, yaw"""
    G = land_grid(); b = B()['z']; R_ = np.random.default_rng(21); K = ['pagoda', 'hall', 'house', 'pav']; out = []
    for k, nm in enumerate(K):
        M = b['b_' + nm]; P = M[:, :3, 3]; g = B()['g'].at(P[:, 0], P[:, 2], 'h'); m = (np.abs(P[:, 1] - g) < 40) & (np.hypot(P[:, 0], P[:, 2]) > 1700) & (np.hypot(P[:, 0] - HERO[0], P[:, 2] - HERO[1]) > 2300); M, P = M[m], P[m]; x, z = unwarp(P[:, 0].astype(F), P[:, 2].astype(F)); h, d, ter = land_at(G, x, z, 'h', 'd', 'ter'); ok = d > 12; s = np.linalg.norm(M[:, :3, 0], axis=1) * [.42, .46, .52, .42][k]; ry = np.arctan2(M[:, 0, 2], M[:, 2, 2]); out.append(np.c_[np.full(ok.sum(), k), x[ok], h[ok] + .1 * s[ok], z[ok], s[ok], ry[ok]])
        if nm in ('house', 'hall'):   # denser villages: every house gets neighbours
            for q in range(4 if nm == 'house' else 1): x2, z2 = x + R_.normal(size=len(x)) * 42, z + R_.normal(size=len(x)) * 42; h2, d2 = land_at(G, x2.astype(F), z2.astype(F), 'h', 'd'); ok = (d2 > 12) & (np.abs(h2 - h) < 16); out.append(np.c_[np.full(ok.sum(), 2), x2[ok], h2[ok] + .8, z2[ok], 7 + 5 * R_.random(ok.sum()), ry[ok] + (R_.random(ok.sum()) < .3) * 1.57])
    cx_ = [0.]; put = lambda k, x, y, z, s, r=0.: out.append(np.array([[k, HERO[0] + cx_[0] + x, W0 + z, HERO[1] - y, s, r]]))
    fr = [b_ * 1400 - w * 1400 * .90 for a_, b_, w, h in COURT]
    for i, (a_, b_, w, h) in enumerate(COURT):
        cx_[0] = a_ * 1400; y0 = fr[i]; y1 = fr[i + 1] if i < 5 else 160.; z = h * 1700 + 40; wd = w * 1400 * .86; dp = y1 - y0
        if i < 5: put(1, 0, (y0 + y1) / 2 + 8, z + 3, 26 if i else 30)
        else: put(1, 0, -60, z + 3, 44); put(1, 0, -210, z + 2, 24); put(0, -210, -40, z + 2, 24); put(0, 210, -40, z + 2, 24)
        for sg in (-1, 1):
            x = 92.
            while x < wd: s = R_.uniform(9, 16); k = 1 if R_.random() < .62 else 3 if R_.random() < .7 else 0; put(k, sg * x, y0 + dp * R_.uniform(.35, .75), z + 2, s if k else s * .95, R_.choice([0, 0, 0, 1.57, -1.57])); x += s * R_.uniform(3.6, 6.)
            x = 60.
            while x < wd: put(2, sg * x, y0 + dp * R_.uniform(.10, .25) + 6, z + 1, R_.uniform(7, 10)); x += R_.uniform(24, 60)
    out = np.concatenate(out); q = dict(np.load(O + 'place.npz')); X, S, KK, L = q['rX'], q['rS'], q['rK'], q['rL']; T = []
    for i in np.nonzero((L < 2) & (S > .45))[0]:   # shrines on the towers
        if R_.random() > .5: continue
        t = np.load(O + f"rock_{q['rN'][KK[i]]}.npz") if q['rN'][KK[i]] not in _BL else _BL[q['rN'][KK[i]]]; _BL[q['rN'][KK[i]]] = t if isinstance(t, dict) else dict(P2=t['P2']); P = _BL[q['rN'][KK[i]]]['P2']; j = np.argsort(-P[:, 2])[:25]; p = P[R_.choice(j)] * S[i]; c, s = np.cos(q['rR'][i]), np.sin(q['rR'][i]); T.append([R_.choice([0, 3, 1]), X[i, 0] + p[0] * c - p[1] * s, X[i, 1] + p[2] * q['rQ'][i] - 5, X[i, 2] - p[0] * s - p[1] * c, R_.uniform(8, 13), R_.random() * 6.28])
    for n, (x, y, z, r) in enumerate(ISLES):   # hermitages on the floating islands
        t = np.load(O + f'rock_i{n % 3}.npz'); k = r / 300.; P, N = t['P1'], t['N1'].astype(F); c, s = np.cos(n * 1.7), np.sin(n * 1.7); up = np.nonzero((N[:, 2] > .86) & (P[:, 2] > 5))[0]
        if len(up) < 5: continue
        j = up[R_.choice(len(up), 5, replace=False)]; tp = up[np.argmax(P[up, 2])]
        for i, u in enumerate([tp, *j]): p = P[u] * k; T.append([[0, 1, 3, 2, 2, 1][i], x + p[0] * c - p[1] * s, y + p[2] - 1.5, z - p[0] * s - p[1] * c, R_.uniform(9, 14) if i != 1 else 17, R_.random() * 6.28])
    q['house'] = np.concatenate([out, np.array(T)]).astype(F); np.savez(O + 'place.npz', **q); print('buildings', len(q['house']), 'shrines', len(T))
def fog(two=False):
    """morning mist: banks that fill the valleys, lie on the water and lap at the feet of the towers"""
    import openvdb as vdb
    G = land_grid(); v = 56. if two else 36.; X, Z = (np.arange(-16500, 16501, v), np.arange(-19000, 10001, v)) if two else (np.arange(-8600, 8601, v), np.arange(-14500, 5601, v)); bd = lambda q, a: ss(a[0], a[0] + 2600, q) * ss(a[-1], a[-1] - 2600, q); Yh = np.arange(-3012, -2050, 26.); x, z = [q.astype(F).ravel() for q in np.meshgrid(X, Z, indexing='ij')]; h, d = land_at(G, x, z, 'h', 'd'); h = np.maximum(h, W0); f = fdist(x, z)[0]; b1 = gf(x / 2300 + 2, z / 2300, 4, 131); b2 = gf(x / 800, z / 800, 4, 137); hs = blur(h.reshape(len(X), len(Z)), 14).ravel(); low = ss(60, -80, h - hs + 0 * h); top = W0 + 70 + 210 * np.clip(b1 + .30, 0, 1) + 130 * np.clip(b2 + .1, 0, 1) + .25 * (hs - W0) + 160 * ss(4500, 8000, np.hypot(x, z + 3300)); cov = ss(*((-.38, .32) if two else (-.20, .34)), b1 * .8 + b2 * .55 + .16 * low + .22 * ss(4000, 7500, np.hypot(x, z + 3300)) - .06) * (.05 + .95 * ss(250, 1100, f)) * bd(x, X) * bd(z, Z); D = np.zeros((len(X), len(Yh), len(Z)), F)
    for k, y in enumerate(Yh): e = bil((x, z, np.full_like(x, y * 1.6)), 2600.) * .6 + bil((x + 300, z, np.full_like(x, y * 1.7)), 900.) * .4; a = cov * np.clip((top + 40 * two - y) / (190 if two else 110) + (e - .62) * 2.6 - .1 * two, 0, 1) * (y > h - 60); D[:, k] = (a ** (1.6 if two else 1.3)).reshape(len(X), len(Z))
    D = np.transpose(D, (0, 2, 1))[:, ::-1]; g = vdb.FloatGrid(0.); g.name = 'density'; g.copyFromArray(np.ascontiguousarray(D), tolerance=.004); g.gridClass = vdb.GridClass.FOG_VOLUME; g.saveFloatAsHalf = True; g.transform = vdb.createLinearTransform([[v, 0, 0, 0], [0, v, 0, 0], [0, 0, 26., 0], [float(X[0]), float(-Z[-1]), float(Yh[0]), 1]]); vdb.write(O + f'fog{2 if two else str()}.vdb', grids=[g]); print('fog', D.shape, 'fill %.3f' % (D > .01).mean(), '%.0f MB' % (os.path.getsize(O + f'fog{2 if two else str()}.vdb') / 1e6))
def falls():
    """waterfalls: ribbons that follow a crag or leap from the rim of an island. each: rows x cols x 3 points, width, foam"""
    q = np.load(O + 'place.npz'); R_ = np.random.default_rng(31); L = []; G = land_grid()
    def cliff(P, az, z0, z1, w, xf):
        t = np.arctan2(P[:, 1], P[:, 0]); C, Rw = 10, 90; zz = np.linspace(z0, z1, Rw); rho = np.zeros((Rw, C)); hit = np.zeros((Rw, C)); prev = None
        r = np.hypot(P[:, 0], P[:, 1])
        for i in range(C):
            off = (i / (C - 1) - .5) * w; cur = None
            for j, y in enumerate(zz):
                m = np.abs(P[:, 2] - y) < abs(z1 - z0) / Rw * 1.6
                if not m.any(): rho[j, i] = cur or 10; continue
                rb = max(cur or 40., 20.); a = az + np.arctan2(off, rb); dd = np.abs((t[m] - a + np.pi) % (2 * np.pi) - np.pi) * rb; n = dd < max(w * .16, 6.); f_ = r[m][n].max() if n.any() else (cur or 20.)
                if cur is None: cur = f_ + 1
                else: cur += .5; hit[j, i] = min(max((f_ + 2 - cur) / 8, 0), 1); cur = max(cur, f_ + 2)
                rho[j, i] = cur
        rho = np.maximum(rho, (np.roll(rho, 1, 1) + np.roll(rho, -1, 1)) / 2 - 2); o = (np.linspace(0, 1, C) - .5)[None] * w * (.9 + 1.2 * np.linspace(0, 1, Rw)[:, None]); x = np.cos(az) * rho - np.sin(az) * o; y = np.sin(az) * rho + np.cos(az) * o; return xf(np.stack([x, y, np.repeat(zz[:, None], C, 1)], -1).reshape(-1, 3)).reshape(Rw, C, 3), w, hit
    def free(p, d, w, drop):
        C, Rw = 8, 70; v = np.linspace(0, 1, Rw)[:, None]; u = np.linspace(-.5, .5, C)[None]; r = w * .8 * np.sqrt(v); ww = w * (.8 + 2.4 * v ** .8); s = R_.random() * 6; px, pz = -d[1], d[0]; sw = w * .2 * np.sin(v * 3 + s) * v; x = p[0] + d[0] * r + px * (u * ww + sw); z = p[2] + d[1] * r + pz * (u * ww + sw); y = p[1] - drop * v + 0 * u; return np.stack([x + 0 * u, y, z + 0 * u], -1), w, np.zeros((Rw, C))
    X, S, Q, Ry, K = q['rX'], q['rS'], q['rQ'], q['rR'], q['rK']; near = np.nonzero((q['rL'] == 0) & (X[:, 1] * 0 + S * np.array([HT[n] for n in q['rN']])[K] > 420))[0]; mids = np.nonzero((q['rL'] == 1) & (S > .8))[0]; mids = R_.choice(mids, min(34, len(mids)), replace=False)
    for i in np.r_[near, mids]:
        nm = q['rN'][K[i]]; P = np.load(O + f'rock_{nm}.npz')['P1' if i in near else 'P2'] * [S[i], S[i], S[i] * Q[i]]; h = P[:, 2].max(); c, s = np.cos(Ry[i]), np.sin(Ry[i]); xf = lambda p: np.stack([X[i, 0] + p[:, 0] * c - p[:, 1] * s, X[i, 1] + p[:, 2], X[i, 2] - p[:, 0] * s - p[:, 1] * c], 1); f = FP[np.argmin((FP[:, 0] - X[i, 0]) ** 2 + (FP[:, 2] - X[i, 2]) ** 2)]; tx, tz = (f[0] - X[i, 0], f[2] + 500 - X[i, 2]) if i in near else (-X[i, 0] * .5, 2500 - X[i, 2]); wa = np.arctan2(-tz, tx) - Ry[i] + R_.normal() * .35; L.append(cliff(P, wa, h * R_.uniform(.5, .72), h * .10, R_.uniform(12, 24) * (1 if i in near else 1.5), xf))
    if os.path.exists(O + 'rock_hero.npz'):
        P = np.load(O + 'rock_hero.npz')['P1']; xf = lambda p: np.stack([HERO[0] + p[:, 0], W0 + p[:, 2], HERO[1] - p[:, 1]], 1)
        for i in range(5, -1, -1):
            a_, b_, w, h = COURT[i]
            for sg in ((-1, 1) if i % 2 else (1, -1))[:2 if i in (1, 3, 5) else 1]: x = a_ * 1400 + sg * w * 1400 * (.55 + .2 * R_.random()); z1 = COURT[i - 1][3] * 1700 + 40 if i else 0.; y = b_ * 1400 - w * 1400 * .99; L.append(free((HERO[0] + x, W0 + h * 1700 + 36, HERO[1] - y), (0., 1.), 30 - 2 * i, h * 1700 + 40 - z1))
        for x, y, z0, z1, w in ((-560, -160, 900, 200, 26), (900, -260, 1050, 260, 30), (1250, -200, 700, 160, 22), (-1050, 0, 640, 120, 22)): L.append(free((HERO[0] + x, W0 + z0, HERO[1] - y + 60), (.1, 1.), w, z0 - z1))
    ni = len(L)
    for (x, y, z, r), n in zip(ISLES, range(99)):
        P = np.load(O + f'rock_i{n % 3}.npz')['P1'] * r / 300.; a0 = n * 1.7
        for wa in (np.arctan2(-1., -np.sign(x) * .7) + R_.normal() * .3, R_.random() * 6.28)[:2 if r > 300 else 1]:
            la = wa - a0; t = np.arctan2(P[:, 1], P[:, 0]); m = (np.abs((t - la + np.pi) % (2 * np.pi) - np.pi) < .12) & (P[:, 2] > -60) & (P[:, 2] < 60); e = P[m][np.argmax(np.hypot(P[m][:, 0], P[m][:, 1]))]; c, s = np.cos(a0), np.sin(a0); gx, gz = x + e[0] * c - e[1] * s, z - e[0] * s - e[1] * c; g = land_at(G, np.array([gx], F), np.array([gz], F), 'h')[0]; dr = min(y + e[2] - max(g, W0), r * R_.uniform(1.1, 1.9)); L.append(free((gx, y + e[2] + 3, gz), (np.cos(wa), -np.sin(wa)), r * R_.uniform(.05, .09), dr))
    V, U, A, N = [], [], [], []; o = 0; iv = sum(p.shape[0] * p.shape[1] for p, _, _ in L[:ni])
    for i, (p, w, hit) in enumerate(L): Rw, C = p.shape[:2]; ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, C // 2], axis=0), axis=1))]; V.append(p.reshape(-1, 3)); U.append(np.stack([np.repeat(np.linspace(-1, 1, C)[None], Rw, 0) * w * .5, np.repeat(ln[:, None], C, 1)], -1).reshape(-1, 2)); A.append(np.stack([np.repeat(np.linspace(-1, 1, C)[None], Rw, 0), np.repeat(np.linspace(0, 1, Rw)[:, None], C, 1), hit, np.full((Rw, C), i * .618 % 1)], -1).reshape(-1, 4)); k = (np.arange(Rw - 1)[:, None] * C + np.arange(C - 1)[None] + o).ravel(); N.append(np.stack([k, k + 1, k + C + 1, k + C], 1)); o += Rw * C
    foot = np.array([[*p[-1, p.shape[1] // 2], w, i] for i, (p, w, h) in enumerate(L)]); np.savez(O + 'falls.npz', V=np.concatenate(V).astype(F), U=np.concatenate(U).astype(F), A=np.concatenate(A).astype(F), Q=np.concatenate(N).astype(np.int32), foot=foot.astype(F), iv=iv); print('falls', iv, len(L))
ISLES = [(330, -2235, -3190, 235), (-690, -1905, -4640, 320), (1120, -1590, -7050, 360), (-1230, -1430, -7550, 400), (-1950, -1640, -2300, 370), (3000, -1430, -1500, 410), (-3500, -1230, -2700, 500), (4700, -1180, -3300, 500), (-5200, -1450, -400, 460), (5300, -1330, 700, 480), (-2750, -1000, -8050, 440), (3150, -930, -7950, 460), (-1500, -1960, 760, 240), (1560, -1840, 1080, 230)]
def isles():
    """what grows on and hangs from the floating islands: trees on every ledge, roots and vines under the rim, rubble that never fell"""
    R_ = np.random.default_rng(41); T, V, Q, W, D = [], [], [], [], []; o = 0
    for n, (x, y, z, r) in enumerate(ISLES):
        q = np.load(O + f'rock_i{n % 3}.npz'); k = r / 300.; P, N = q['P1'], q['N1'] if 'N1' in q.files else vnormals(q['P1'], q['Q1']); a0 = n * 1.7; c, s = np.cos(a0), np.sin(a0); wl = lambda p: np.stack([x + (p[:, 0] * c - p[:, 1] * s) * k, y + p[:, 2] * k, z - (p[:, 0] * s + p[:, 1] * c) * k], 1); up = np.nonzero((N[:, 2] > .52) & (P[:, 2] > -90))[0]; m = int(420 * k * k * 4); m = int(m * 1.5); w_ = ss(-.10, .16, gf(P[up, 0] / 130 + n * 7, P[up, 1] / 130, 4, 61)) + .03; t = R_.choice(up, min(m, len(up)), replace=False, p=w_ / w_.sum()); T.append(np.c_[wl(P[t]), np.full(len(t), n)])
        dn = np.nonzero((N[:, 2] < -.05) & (P[:, 2] < 10) & (P[:, 2] > -260))[0]
        for i in R_.choice(dn, 150 if r < 400 and n < 5 else 70, replace=False):
            L = R_.gamma(2.2, 26.) + 14; m = 9; u = np.linspace(0, 1, m); ph = R_.random(4) * 6.28; am = L * .05; p = P[i] * k; w = R_.uniform(.5, 1.5) * (1 + L / 120); out_ = N[i, :2] / max(np.hypot(*N[i, :2]), .2); cx = p[0] - out_[0] * 3 + out_[0] * 5 * np.sin(u * 1.6) + am * np.sin(u * 5 + ph[0]) * u; cy = p[1] - out_[1] * 3 + out_[1] * 5 * np.sin(u * 1.6) + am * np.sin(u * 6 + ph[1]) * u; cz = p[2] + 4 - L * u; rd_ = w * (1 - .85 * u); ang = np.arange(4) * 1.5708 + ph[2]; ring = np.stack([cx[:, None] + rd_[:, None] * np.cos(ang), cy[:, None] + rd_[:, None] * np.sin(ang), np.repeat(cz[:, None], 4, 1)], -1).reshape(-1, 3); V.append(np.stack([x + ring[:, 0] * c - ring[:, 1] * s, y + ring[:, 2], z - ring[:, 0] * s - ring[:, 1] * c], 1)); j = (np.arange(m - 1)[:, None] * 4 + np.arange(4)).ravel(); j2 = (np.arange(m - 1)[:, None] * 4 + (np.arange(4) + 1) % 4).ravel(); Q.append(np.stack([j, j2, j2 + 4, j + 4], 1) + o); o += len(ring)
        for _ in range(9): a = R_.random() * 6.28; rr = r * R_.uniform(.5, 1.45); D.append([x + rr * np.cos(a), y - r * R_.uniform(.35, 1.3), z + rr * np.sin(a), r / 300 * R_.uniform(.02, .10) * R_.uniform(.4, 1.3), R_.random() * 6.28])
    np.savez(O + 'isles.npz', I=np.array(ISLES, F), T=np.concatenate(T).astype(F), V=np.concatenate(V).astype(F), Q=np.concatenate(Q).astype(np.int32), D=np.array(D, F)); print('isles trees', sum(map(len, T)), 'roots', len(V), 'rubble', len(D))
# ---------------------------------------------------------------------------------------------------------------- the parting of the cloud sea
_BL = {}
def bil(q, per):
    """trilinear lookup of the periodic billow field"""
    if 'a' not in _BL: _BL['a'] = np.load(R + '/out/bl/billow.npy').astype(F).ravel(); _BL['n'] = round(len(_BL['a']) ** (1 / 3))
    A, N = _BL['a'], _BL['n']; r = 0.; I = []
    for v in q: u = v / per * N; i = np.floor(u); f = (u - i).astype(F); i = i.astype(np.int64) % N; I.append((i, (i + 1) % N, f))
    for a in (0, 1):
        for b in (0, 1):
            k = (I[0][a] * N + I[1][b]) * N; w = (I[0][2] if a else 1 - I[0][2]) * (I[1][2] if b else 1 - I[1][2]); r = r + w * (A[k + I[2][0]] * (1 - I[2][2]) + A[k + I[2][1]] * I[2][2])
    return r
def cam3(n):
    d = _BL.get('s3') or _BL.setdefault('s3', json.load(open(R + '/out/bl/film/a4_s3.json'))); f = d['frames'][n]; c = f['sub'][0]['cam']; return np.array(c['pos']), np.array(c['target']), c['fov'], f['sea']['uHole'], n / 24
def wave_height(Rh): return 260 + 900 * ss(0, 5200, Rh) * (1 - .18 * ss(5500, 9300, Rh))
def wave(n, still=None, cell=None, part=None):
    """density and glow of the cloud wall around the hole at frame n of shot 3 (blender axes, film origin); still = (R, cx, cz, cam) for the last shot"""
    import openvdb as vdb
    t0 = time.time()
    if still: Rh, cx, cz, cp, ct, fov, tt = still
    else: cp, ct, fov, h, tt = cam3(n); Rh, cx, cz = h[2], h[0], h[1]
    H = float(wave_height(np.float32(Rh))) if not still else 820.; vx = cell or float(np.clip(Rh / 190., 9., 30.)); ro = Rh + 3.4 * H; hw = int(np.ceil(ro / vx)) + 1; g = (np.arange(-hw, hw + 1) * vx).astype(F); zz = np.arange(-560., H * 1.35 + 520, vx).astype(F); gx = g[part[0]:part[1]] if part else g; X, Y = np.meshgrid(gx, g, indexing='ij'); r = np.hypot(X, Y); m = (r > Rh - 3.2 * H - 900) & (r < ro)
    cb, tb = np.array([cp[0] - cx, -(cp[2] - cz), cp[1]]), np.array([ct[0] - cx, -(ct[2] - cz), ct[1]]); fw = tb - cb; fw /= np.linalg.norm(fw); dx, dy = X - cb[0], Y - cb[1]; fh = np.hypot(*fw[:2]); al = (dx * fw[0] + dy * fw[1]) / fh; si = np.abs(-dx * fw[1] + dy * fw[0]) / fh; dep = al * fh + 3000 * (1 - fh); az = np.degrees(np.arctan2(X, Y)); m &= (az > -999) if part else (al > -900) & (si < 1500 + np.maximum(dep, 0) * np.tan(np.radians(fov / 2)) * 16 / 9 * 1.12)      # part: the whole ring, the long take looks all the way round
    if part and not m.any(): return
    I, J = np.nonzero(m); th = np.arctan2(Y[I, J], X[I, J]); r = r[I, J]; c, s = np.cos(th), np.sin(th); z0 = np.zeros_like(c); D = np.zeros((*X.shape, len(zz)), F); E = np.zeros_like(D); arc = th * 6000.; big = 6000. / max(Rh, 700.); big = min(big, 3.2)
    lob = fbm(c * 3.1 + 5, s * 3.1, z0 + tt * .25, 4, 5) - .5; lob2 = fbm(c * 13 + 3, s * 13, z0 + tt * .5, 3, 9) - .5; Rl = Rh * (1 + .11 * lob + .035 * lob2) + H * .30 * lob2; hl = H * (.62 + .95 * np.clip(fbm(c * 4.2 + 9, s * 4.2, z0 + tt * .3, 3, 15), 0, 1) ** 1.3 + .5 * lob2)
    xs, ys = X[I, J], Y[I, J]; sd = r - Rl; e0 = sd / H; deck = 150 + 120 * (fbm(xs / 1400, ys / 1400, z0, 3, 27) - .5) * 2; top = deck + hl * ss(-.34, .40, e0) * np.where(e0 > .5, np.exp(-np.maximum(e0 - .5, 0) / 1.05), 1.); fade = 1 - ss(1.9, 3.3, e0); roll = tt * 210.
    th2 = th + .22 * (fbm(c * 2.6 + 1, s * 2.6, r / 2600., 3, 31) - .5); c2, s2 = np.cos(th2), np.sin(th2); f1 = fbm(c2 * 6.5 + 3, s2 * 6.5, r / 3600. + .5 - tt * .25, 5, 33, .56); f2 = fbm(xs / 420, ys / 420 + 7, z0 + tt * .4, 4, 37); f3 = fbm(c * 10 + 5, s * 10, z0 + tt * .6, 3, 45); wz = -150 + 420 * (fbm(c * 5, s * 5 + 3, r / 1900., 2, 39) - .5) * 2; age = np.clip(-e0 / 3.6, 0, 1)
    for k, z in enumerate(zz):
        lean = np.clip((z - deck) / np.maximum(hl, 60), -1.5, 1.4); curl = e0 + .34 * lean - .30 * np.maximum(lean - .45, 0) ** 1.5; q = np.nonzero((z < top + 460) & (curl > -.75) & (z > -520))[0]
        if len(q):
            ln = np.maximum(z - deck[q], 0) / H; dl = roll * 1.4 * ln; u, v, w = (xs[q] + c[q] * dl) * big, (ys[q] + s[q] * dl) * big, (z - roll * np.exp(-np.maximum(e0[q], 0) / .8)) * big; d = np.maximum(z - top[q], (-.30 - curl[q]) * H * .55) * big; d = np.where(d > 0, d * .8, d); b1 = bil((u, v, w), 5200.); b2 = bil((u + 900, v, w * 1.05), 1900.); b3 = bil((u, v + 700, w), 760.); d = d + (.80 - b1) * 2500 + (.80 - b2) * 1150 + (.80 - b3) * 430 + (.80 - bil((u + 90, v + 40, w), 330.)) * 210; a = np.clip(-d / 60, 0, 1) ** .9 * fade[q] * ss(-520, -330, z + 130 * lob2[q]); D[I[q], J[q], k] = a; gl = np.exp(-((curl[q] + .16) / .17) ** 2) * np.exp(-np.maximum(z - deck[q] + 120, 0) / (H * .55)) * (.45 + 1.0 * ss(.36, .72, f3[q])); E[I[q], J[q], k] = a * gl
        q = np.nonzero((e0 < .05) & (np.abs(z - wz) < 240) & (age < .98))[0]   # torn wisps and streamers left behind
        if len(q): p = np.abs(z - wz[q]) / 240; a = ss(.545, .80, f1[q] * .70 + f2[q] * .36 - .13 * age[q] - .12 * p) * (1 - p) ** .7 * (1 - ss(.55, .98, age[q])) * .34 * ss(-.02, -.5, e0[q]); w = a > .004; q = q[w]; D[I[q], J[q], k] = np.maximum(D[I[q], J[q], k], a[w]); E[I[q], J[q], k] = np.maximum(E[I[q], J[q], k], a[w] * .30 * np.exp(-age[q] * 3.))
    if part and D.max() <= .004: return
    if part: q = np.nonzero(D > .004); np.savez(O + f'ring_{part[0]:05d}.npz', i=(q[0] + part[0]).astype(np.int16), j=q[1].astype(np.int16), k=q[2].astype(np.int16), d=D[q].astype(np.float16), e=E[q].astype(np.float16), g=np.array([vx, g[0] + cx, g[0] - cz, zz[0]])); print('ring', part, len(q[0]), round(time.time() - t0, 1), flush=True); return
    ix = np.nonzero(D.max((1, 2)) > .004)[0]; jx = np.nonzero(D.max((0, 2)) > .004)[0]; D, E = D[ix[0]:ix[-1] + 1, jx[0]:jx[-1] + 1], E[ix[0]:ix[-1] + 1, jx[0]:jx[-1] + 1]; lo = [float(g[ix[0]] + cx), float(g[jx[0]] - cz), float(zz[0])]; G = []
    for nm, A in (('density', D), ('glow', E)): q = vdb.FloatGrid(0.); q.name = nm; q.copyFromArray(np.ascontiguousarray(A), tolerance=.004); q.gridClass = vdb.GridClass.FOG_VOLUME; q.saveFloatAsHalf = True; q.transform = vdb.createLinearTransform([[vx, 0, 0, 0], [0, vx, 0, 0], [0, 0, vx, 0], [*lo, 1]]); G.append(q)
    f = O + (f'wave_{n:03d}.vdb' if not still else 'wave_end.vdb'); vdb.write(f, grids=G); print('wave', n, 'R', round(Rh), 'H', round(H), 'vx', round(vx, 1), D.shape, 'fill %.3f' % (D > .01).mean(), '%.0f MB' % (os.path.getsize(f) / 1e6), round(time.time() - t0, 1), flush=True)
def ring_join(w=64):
    """strips -> one volume, a slab at a time"""
    import openvdb as vdb
    t0 = time.time(); fs = sorted(glob.glob(O + 'ring_*.npz')); G = {k: vdb.FloatGrid(0.) for k in ('density', 'glow')}; n = 0
    for f in fs:
        z = np.load(f); i, j, k = [z[c].astype(int) for c in 'ijk']; o = [i.min(), j.min(), k.min()]; sh = [i.max() - o[0] + 1, j.max() - o[1] + 1, k.max() - o[2] + 1]; n += len(i); gg = z['g']
        for nm, c in (('density', 'd'), ('glow', 'e')): A = np.zeros(sh, F); A[i - o[0], j - o[1], k - o[2]] = z[c]; G[nm].copyFromArray(A, ijk=tuple(int(v) for v in o), tolerance=.004)
    for nm, q in G.items(): q.name = nm; q.gridClass = vdb.GridClass.FOG_VOLUME; q.saveFloatAsHalf = True; q.transform = vdb.createLinearTransform([[gg[0], 0, 0, 0], [0, gg[0], 0, 0], [0, 0, gg[0], 0], [*gg[1:], 1]])
    f = O + 'wave_ring.vdb'; vdb.write(f, grids=list(G.values())); print('ring joined', len(fs), 'strips', n, 'cells', '%.0f MB' % (os.path.getsize(f) / 1e6), G['density'].evalActiveVoxelBoundingBox(), round(time.time() - t0, 1), flush=True)
def mend(nm, lim=4.5):
    """the mesher throws single vertices far off the surface at overhangs: pull them back between their healthy neighbours"""
    f = O + f'rock_{nm}.npz'; z = dict(np.load(f)); t = []
    for l in range(3):
        if f'P{l}' not in z or not len(z[f'P{l}']): continue
        P0 = z[f'P{l}']; P, Q = P0.astype(np.float64), z[f'Q{l}']; n = len(P); a, b = Q.ravel(), np.roll(Q, -1, 1).ravel(); a, b = np.r_[a, b], np.r_[b, a]; med = np.median(np.linalg.norm(P[Q[:, 0]] - P[Q[:, 1]], axis=1)); e0 = np.linalg.norm(P[a] - P[b], axis=1).max(); done = np.zeros(n, bool)
        for it in range(6):
            e = np.linalg.norm(P[a] - P[b], axis=1); bad = np.zeros(n, bool); bad[a[e > lim * med]] = True; bad |= done & (np.bincount(a, bad[b], n) > 0)
            if not (e > lim * med).any(): break
            w = np.where(bad, 1e-3, 1.); done |= bad
            for k in range(50):
                v = w[b]; s = np.bincount(a, v, n); q = np.stack([np.bincount(a, P[b, j] * v, n) for j in range(3)], 1) / np.maximum(s, 1e-12)[:, None]; P[bad] = q[bad]; w = np.where(bad, np.minimum(w * 1.6, 1.), 1.)
        e1 = np.linalg.norm(P[a] - P[b], axis=1).max(); z[f'P{l}'] = P.astype(P0.dtype); z[f'N{l}'] = vnormals(z[f'P{l}'], Q).astype(z[f'N{l}'].dtype) * (1 if (vnormals(P0, Q) * z[f'N{l}']).sum(1).mean() > 0 else -1); t.append(f'L{l} med {med:.1f} max {e0:.0f}->{e1:.0f} moved {done.sum()} of {n}')
        if l == 0 and 'T' in z:
            key = lambda p: np.ascontiguousarray(p.astype(np.float32)).view([('', np.float32)] * 3).ravel(); o = np.argsort(key(P0)); K = key(P0)[o]; i = np.clip(np.searchsorted(K, key(z['T'])), 0, n - 1); hit = K[i] == key(z['T']); i = o[i]; keep = ~(hit & done[i]); t.append(f'sites {len(keep)} known {hit.sum()} kept {keep.sum()}'); z['T'], z['TN'] = z['T'][keep], z['TN'][keep]
    np.savez(f, **z); print(nm, ' | '.join(t), flush=True)
# ---------------------------------------------------------------------------------------------------------------- palaces that read from miles away
ISLE5 = [(-3700, 60, -8300, 520), (-1650, -760, -10100, 420), (4550, 260, -9100, 540), (2350, -420, -10700, 430)]   # only behind him in the last shot
def palaces():
    """heavenly palaces at a heavenly size. rows: kind (0 pagoda 1 hall 2 house 3 pavilion 4 terrace 5 lantern), x, y, z, sx, sy, sz, yaw, when (0 always, 1 not in the low flight, 2 last shot only); clear: x, z, radius, y"""
    G = land_grid(); R_ = np.random.default_rng(77); W, C, GA = [], [], []
    def put(k, x, y, z, s, r=0., when=0): s = np.broadcast_to(np.asarray(s, float), 3); W.append((k, x, y, z, *s, r, when))
    def group(x, y, z, a, S, when=0, deep=1., small=False):
        c, s = np.cos(a), np.sin(a); at = lambda u, v: (x + u * S * c + v * S * s, z - u * S * s + v * S * c); hw, hd = (3.3, 2.7) if small else (4.9, 4.2)
        P = lambda k, u, v, sc, r=0., up=0.: put(k, at(u, v)[0], y + up * S, at(u, v)[1], sc * S, a + r, when); q = at(0, 0); put(4, q[0], y, q[1], (hw * S, S * deep, hd * S), a, when); put(4, *(lambda p: (p[0], y + .30 * S, p[1]))(at(0, -.2)), (2.35 * S, .55 * S, 2.25 * S), a, when)
        P(1, 0, -.2, 1., 0, .62); [P(0, sg * (2.75 if small else 4.1), -1.9 if small else -3.2, .62 if small else .80, 0, .22) for sg in (-1, 1)]
        if not small:
            P(1, 0, -3.35, .72, 0, .40); [P(1, sg * 3.55, -.4, .52, -sg * 1.571, .30) for sg in (-1, 1)]; [P(3, sg * 2.6, 2.7, .50, 0, .2) for sg in (-1, 1)]; P(1, 0, 3.55, .36, 0, .2)
            for sg in (-1, 1): [P(2, sg * u, 3.85, .36, 0, .13) for u in np.arange(1.1, 4.7, .60)]; [P(2, sg * 4.55, v, .36, 1.571, .13) for v in np.arange(-2.3, 3.4, .60)]
        for u, v in [(sg * u, hd * .97) for sg in (-1, 1) for u in (.5, hw * .5, hw * .96)] + [(sg * hw * .97, v) for sg in (-1, 1) for v in (-hd * .5, 0, hd * .5)]: P(5, u, v, .085, 0, .16)
        for _ in range(70):   # blossom gardens in the courts
            u, v = R_.uniform(-hw, hw) * .93, R_.uniform(-hd, hd) * .93; b = np.abs(u)
            if b < .55 or (b < 2.6 and abs(v + .2) < 2.45) or (not small and ((abs(b - 3.55) < .85 and abs(v + .4) < 1.15) or (b < 1.3 and v > 2.9) or v > 3.45 or b > 4.2)) or np.hypot(b - (2.75 if small else 4.1), v - (-1.9 if small else -3.2)) < .9: continue
            p = at(u, v); GA.append((p[0], y, p[1], when))
        C.append((x, z, np.hypot(hw, hd) * S * .86, y))
    # the city on the mountain
    fr = [b_ * 1400 - w * 1400 * .90 for a_, b_, w, h in COURT]
    for i, (a_, b_, w, h) in enumerate(COURT):
        cx = HERO[0] + a_ * 1400; y0 = fr[i]; dp = (fr[i + 1] if i < 5 else 160.) - y0; z = W0 + h * 1700 + 40; wd = w * 1400 * .90; q = lambda k, x, y, s, r=0., up=0.: put(k, cx + x, z + up, HERO[1] - y, s, r)
        S = 62. if i < 5 else 88.; yc = y0 + (dp * .56 if i < 5 else 270.); q(4, 0, yc, (S * 2.3, S * .5, min(S * 2., dp * .46)), 0, S * .28); q(1, 0, yc, S, 0, S * .74); x = S * 3.2; j = 0
        while x < wd - 40:
            s = (36., 26., 40., 28.)[j % 4] * R_.uniform(.92, 1.08); k = (0, 1, 1, 0)[(j + i) % 4]
            for sg in (-1, 1): q(k, sg * x, yc + R_.uniform(-14, 14), s if k else s * 1.05, 0, s * .45)
            x += s * (3.3 if k else 1.9) + 14; j += 1
        for x in np.arange(-wd, wd, 24.5): q(2, x, y0 + 12, 15., 0, 5.6)
        for x in np.arange(-wd, wd, 74.): q(5, x, y0 + 2, 5., 0, 9.)
        [q(0, sg * (wd - 12), y0 + 34, 34., 0, 13.) for sg in (-1, 1)]
    if os.path.exists(O + 'rock_hero.npz'): pass
    # palaces on the floating islands: the flattest place near the front rim
    for n, last, (x, y, z, r) in [(i, 0, q) for i, q in enumerate(ISLES)] + [(i, 1, q) for i, q in enumerate(ISLE5)]:
        t = np.load(O + f'rock_i{n % 3}.npz'); k = r / 300.; P, N = t['P1'].astype(float) * k, t['N1']; m = (N[:, 2] > .2) & (P[:, 2] > -80 * k); c, s = np.cos(n * 1.7), np.sin(n * 1.7); X, Z, H = (P[m, 0] * c - P[m, 1] * s), -(P[m, 0] * s + P[m, 1] * c), P[m, 2]; S = r * (.082 if last else .072); best = (1e9,)
        for a in np.arange(0, 6.28, .26):
            for q in (.15, .3, .42, .52):
                u, v = q * r * np.cos(a), q * r * np.sin(a); w = np.hypot(X - u, Z - v) < 3.4 * S
                if w.sum() < 30: continue
                lo, hi = np.percentile(H[w], (12, 88)); hw, hd = (3.3, 2.7) if r < 330 else (4.9, 4.2); gap = [np.hypot(X - u - i_ * hw * S, Z - v - j_ * hd * S).min() for i_ in (-1, 0, 1) for j_ in (-1, 0, 1)]; e = (hi - lo) - .16 * v - .03 * w.sum() / 30 + 6. * sum(max(0., g_ - .30 * S) for g_ in gap)
                if e < best[0]: best = (e, u, v, lo * .35 + hi * .65)
        if len(best) > 1: group(x + best[1], y + best[3] + 2, z + best[2], np.arctan2(-(x + best[1]) * .10, 900.) * .6, S, 2 if last else 0, 1.3, small=r < 330)
    # pagodas on the tallest towers
    q = dict(np.load(O + 'place.npz')); X, S, K, SQ, Ry = q['rX'], q['rS'], q['rK'], q['rQ'], q['rR']; hs = S * SQ * np.array([HT[k] for k in q['rN']])[K]; near = (np.abs(X[:, 0]) < 7500) & (X[:, 2] < 4200) & (X[:, 2] > -13500) & (hs > 480); o = np.nonzero(near)[0]; o = o[np.argsort(-hs[o] + R_.uniform(0, 260, len(o)))][:90]; B_ = {}
    for i in o:
        nm = q['rN'][K[i]]; P = B_.setdefault(nm, np.load(O + f'rock_{nm}.npz')['P2']) * [S[i], S[i], S[i] * SQ[i]]; tp = P[np.argsort(-P[:, 2])[:18]]; p = tp[0]; w = np.hypot(P[:, 0] - p[0], P[:, 1] - p[1]) < 34; y = np.percentile(P[w & (P[:, 2] > p[2] - 120), 2], 55); c, s = np.cos(Ry[i]), np.sin(Ry[i]); x, z = X[i, 0] + p[0] * c - p[1] * s, X[i, 2] - p[0] * s - p[1] * c; f = fdist(np.array([x], F), np.array([z], F))[0][0]; H = float(np.clip(hs[i] * .040, 24, 46)); put(4, x, X[i, 1] + y + 4, z, (H * .95, H * .9, H * .95), 0, 0 if f > 420 else 1); put(0, x, X[i, 1] + y + 4 + H * .3, z, H, 0, 0 if f > 420 else 1)
    # towns on the shore, two palaces on the water
    for a, r0, S in ((8, 2350, 58), (172, 2500, 54), (325, 2250, 60), (38, 2500, 46), (118, 2600, 50), (208, 2700, 56), (298, 2500, 48), (75, 2900, 46), (345, 3300, 50), (192, 3700, 50), (312, 4300, 54), (228, 4700, 54)):
        best = (1e9,)
        for da in np.arange(-16, 17, 2.):
            for dr in np.arange(-500, 700, 60.):
                t = np.radians(a + da); x, z = (r0 + dr) * np.cos(t), (r0 + dr) * np.sin(t); u = np.arange(0, 6.28, .785); h, d = land_at(G, np.r_[x, x + np.cos(u) * 3.6 * S].astype(F), np.r_[z, z + np.sin(u) * 3.6 * S].astype(F), 'h', 'd'); f = fdist(np.array([x], F), np.array([z], F))[0][0]
                e = np.ptp(h) + max(0, 60 - d.min()) * 1.2 + abs(d[0] - 260) * .06 + max(0, 620 - f)
                if e < best[0]: best = (e, x, z, np.percentile(h, 70), f)
        _, x, z, h, f = best; w = 0 if f > 1100 else 1; ya = np.arctan2(-x * .25, 5500 - z); group(x, h + 9, z, ya, S, w, .9)
        for _ in range(120):
            u, v = R_.normal(size=2) * 520; x2, z2 = x + u, z + v; h2, d2 = [q_[0] for q_ in land_at(G, np.array([x2], F), np.array([z2], F), 'h', 'd')]
            if d2 < 14 or np.hypot(u, v) < 5.6 * S or fdist(np.array([x2], F), np.array([z2], F))[0][0] < 480: continue
            k = R_.choice([2, 2, 2, 1, 0]); s = R_.uniform(17, 26) if k == 2 else R_.uniform(16, 24); put(k, x2, h2 + s * .33, z2, s, ya + R_.normal() * .12, w)
    for x, z, S in ((1050, 560, 46), (-1180, 260, 42)): group(x, W0 + 14, z, np.arctan2(-x * .2, 5500 - z), S, 1, .6)
    np.savez(O + 'palace.npz', rows=np.array(W, F), clear=np.array(C, F), garden=np.array(GA, F)); w = np.array(W); print('palace pieces', len(W), [int((w[:, 0] == k).sum()) for k in range(6)], 'sites', len(C))
def isles5(): globals()['ISLES'], keep = ISLE5, ISLES; o = O + 'isles.npz'; os.replace(o, o + '.keep'); isles(); os.replace(o, O + 'isles5.npz'); os.replace(o + '.keep', o); globals()['ISLES'] = keep
if __name__ == '__main__':
    if sys.argv[1] == 'palaces': palaces()
    if sys.argv[1] == 'isles5': isles5()
    if sys.argv[1] == 'mend': [mend(k) for k in sys.argv[2:]] if len(sys.argv) > 2 else par([['mend', os.path.basename(g)[9:-4]] for g in glob.glob(O + 'rock_*.npz')], 6)
    a = sys.argv[1:]
    if a[0] == 'base': base()
    if a[0] == 'land': land()
    if a[0] == 'rock': rock(a[1])
    if a[0] == 'rocks': par([['rock', k] for k in (a[1:] or ROCK)])
    if a[0] == 'place': place()
    if a[0] == 'wave': [wave(int(v)) for v in a[1].split(',')]
    if a[0] == 'waves': n0, n1 = [int(v) for v in a[1].split('-')]; q = list(range(n0, n1 + 1)); par([['wave', ','.join(str(v) for v in q[i::8])] for i in range(8)], 8)
    if a[0] == 'houses': houses()
    if a[0] == 'fog': fog()
    if a[0] == 'fog2': fog(True)
    if a[0] == 'falls': falls()
    if a[0] == 'isles': isles()

    if a[0] in ('ring', 'ringpart'):
        h = json.load(open(R + '/out/bl/film/a4_s5.json'))['frames'][75]; c = h['sub'][0]['cam']; h = h['sea']['uHole']; S = (h[2], h[0], h[1], np.array(c['pos']), np.array(c['target']), 78., 7.); N = 2 * (int(np.ceil((h[2] + 3.4 * 820.) / 20.)) + 1) + 1
        if a[0] == 'ringpart': [wave(999, S, 20., (int(i), min(int(i) + 48, N))) for i in a[1].split(',')]
        else: [os.remove(f) for f in glob.glob(O + 'ring_*.npz')]; q = list(range(0, N, 48)); m = int(a[1]) if len(a) > 1 else 8; par([['ringpart', ','.join(map(str, q[i::m]))] for i in range(m)], m); ring_join()
    if a[0] == 'ringjoin': ring_join()
    if a[0] == 'end':
        d = json.load(open(R + '/out/bl/film/a4_s5.json'))['frames'][75]; c = d['sub'][0]['cam']; h = d['sea']['uHole']; p, q = np.array(c['pos']), np.array(c['target']); print('cam', p, q, c['fov'], h); wave(999, (h[2], h[0], h[1], p, q, 78., 7.))