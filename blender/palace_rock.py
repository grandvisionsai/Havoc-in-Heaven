"""Karst towers of the Heavenly Palace, sculpted once with numpy and cached in out/bl/pal_rock_*.npz (metres, film axes, origin at the foot of each tower).
python palace_rock.py            build everything that is missing (12 workers)      python palace_rock.py one <name>
A tower = a bundle of polygonal sandstone columns: every column breaks at its own heights, is cut by joints into blocks and layered by hard and soft beds."""
import sys, os, math, time, subprocess, numpy as np
R_ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R_ + '/blender')
from sculpt import fbm, ridge, noise, ss, smin, smax, vnormals, F
OUT = R_ + '/out/bl/pal2_rock_'
# x, z, R, H, seat half size, seat depth below the terrace top, lean (from the blueprint's city plan)
HW = [118, 176, 96, 82]
CL = [(-960, 3400, 290, 940, 104, 46, 0), (960, 2780, 250, 520, 112, 46, 0), (-650, 2060, 190, 380, 112, 46, 0), (-1460, 2300, 420, 1080, HW[0] * .56, 60, 0), (660, 1560, 170, 470, 52, 30, 0), (1500, 1650, 400, 900, HW[0] * .60, 60, .10), (-520, 960, 150, 300, 84, 46, 0), (545, 640, 150, 400, 84, 46, 0), (-1090, 780, 300, 640, HW[1] * .74, 60, 0), (1150, 330, 270, 760, HW[1] * .74, 60, 0), (-560, -330, 165, 520, 52, 30, 0), (600, -640, 190, 430, 92, 46, 0), (-1260, -860, 350, 900, HW[2] * .86, 60, 0), (1340, -1160, 370, 860, HW[2] * .86, 60, 0), (-800, -1660, 215, 620, 92, 46, 0), (830, -1700, 215, 560, 112, 46, 0), (-2400, 1250, 520, 1500, HW[3] * .74, 60, .10), (2500, 620, 540, 1380, HW[3] * .74, 60, 0), (-2650, -1500, 520, 1250, HW[0] * .9, 60, 0), (2700, -1900, 540, 1560, HW[0] * .9, 60, .10)]
CROT = [.3, 1.9, 2.6, 4.0, 5.0, .8, 1.2, 3.0, 5.5, 2.2, .2, 4.4, 1.4, 3.6, 2.0, 5.2, .9, 2.9, 3.3, 5.9]
ND = [(-420, 3080, 66, 330), (500, 3380, 58, 280), (-1250, 2930, 100, 700), (1260, 2230, 96, 820), (-930, 1500, 84, 600), (880, 1080, 90, 520), (-430, 1500, 52, 400), (430, 1160, 46, 300), (-830, 260, 84, 720), (840, -160, 92, 640), (-1750, 3150, 130, 1050), (1900, 2650, 140, 960), (380, 2560, 40, 230), (-1900, 200, 150, 1300), (1900, -300, 150, 1180), (-430, -1240, 48, 380), (450, -1130, 52, 460)]
FAR = [(-1900, -3300, 480, 1250, 1, 0), (2000, -3500, 480, 1000, 3, 2), (-3500, -4300, 720, 2150, 4, 3), (3700, -4700, 720, 1700, 2, 5), (-4300, -600, 640, 1500, 5, 5), (4400, -900, 660, 2050, .5, 3), (-1300, -6600, 460, 1500, 2.5, 6), (1450, -6900, 520, 1750, 1.1, 1), (-2700, -6800, 700, 1500, .1, 5), (2900, -7400, 760, 2400, 4.7, 3), (-5400, -3600, 800, 2500, 2.2, 3), (5600, -3900, 820, 1900, 3.9, 5)]
FOOT = -210.
ARC = [((-656, 275, 2064), (-1159, 390, 2275), 0), ((1391, 440, 1640), (677, 345, 1564), 0), ((895, 335, 2752), (560, 305, 2568), 1), ((-860, 480, 3384), (-524, 455, 3140), 1), ((-514, 215, 963), (-988, 330, 797), 0), ((1066, 470, 410), (708, 440, 354), 1)]          # x, y, z of both springings; 1 = the second end is a free pier
_T = np.random.default_rng(11).random((4, 65536)).astype(F)
def _hash(i, j, k, s): return ((i * 73856093) ^ (j * 19349663) ^ (k * 83492791) ^ (s * 40503 * 7919)) & 0x7fffffff
def _idx(h): h = ((h ^ (h >> 15)) * 48271) & 0x7fffffff; return (h ^ (h >> 11)) & 65535
def boxcells(x, y, z, s=0, flat=False):
    """boxy Worley cells: distance to the wall (F2-F1) and two random numbers of the block"""
    X, Y, Z = [np.floor(t).astype(np.int64) for t in (x, y, z)]; n = x.shape; f1 = np.full(n, 1e3, F); f2 = f1.copy(); I = np.zeros(n, np.int64)
    for a in (-1, 0, 1):
        for b in ((0,) if flat else (-1, 0, 1)):
            for c in (-1, 0, 1):
                q = _idx(_hash(X + a, Y + b, Z + c, s)); dx = (X + a - x).astype(F) + _T[0][q]; dz = (Z + c - z).astype(F) + _T[2][q]; dx *= dx; dz *= dz; d = dx * dx + dz * dz
                if not flat: dy = (Y + b - y).astype(F) + _T[1][q]; dy *= dy; d += dy * dy
                m = d < f1; f2 = np.where(m, f1, np.minimum(f2, d)); I = np.where(m, q, I); f1 = np.where(m, d, f1)
    return np.sqrt(np.sqrt(f2)) - np.sqrt(np.sqrt(f1)), _T[3][I], _T[0][(I * 31 + 77) & 65535]
def relief(x, y, z, r, H, sd):
    """buttresses and gullies of a broad wall: joint-bounded ribs a third of the tower wide, every rib set back above its own ledge; metres outwards"""
    L = min(max(r * .62, 60.), 150.); w = .15 * min(r, 260.); g, a, b = boxcells(x / L, z * 0, z / L, sd, True); t = ss(.02, .34, g); yb = H * (.35 + .6 * b); return (-.9 + t * (.9 + (a - .5) * 1.9)) * w - ss(yb - 5, yb + 5, y) * .55 * w
class Tower:
    def __init__(s, name, seed, cols, top, h, beds=(6, 26), amp=1., lean=(0, 0), H=600.):
        """cols: list of (x, z, r, height, sides, rot, taper)"""
        s.name, s.cols, s.h, s.seed, s.amp, s.lean, s.H, s.top = name, cols, h, seed, amp, lean, H, top; r = np.random.default_rng(seed); th = r.uniform(*beds, 500) * np.where(r.random(500) < .25, .35, 1.); s.by = np.cumsum(th) + FOOT - 60; s.bv = r.uniform(-1, 1, 501); s.bv[r.random(501) < .16] -= 1.3
    def base(s, x, y, z):
        d = None; u = np.clip(y / s.H, 0, 1.2) ** 2; x = x - s.lean[0] * u; z = z - s.lean[1] * u
        for cx, cz, r, H, n, rot, tp in s.cols:
            dx, dz = x - cx, z - cz; e = np.hypot(dx, dz); a = np.arctan2(dz, dx) - rot; w = 2 * np.pi / n; a = (a + w / 2) % w - w / 2; q = e * (np.cos(a) / math.cos(w / 2) * .72 + .28); v = np.clip(y / H, -.5, 1.05); rr = r * (1 + tp * (1 - v) + .10 * tp * np.maximum(-v, 0)); k = q - rr
            if r > 70:
                i = np.nonzero((k > -62) & (k < 48) & (y < H + 60))[0]
                if len(i): k = k.copy(); k[i] -= relief(x[i], y[i], z[i], r, H, s.seed * 17 + 71)
            k = k * .90; t = y - H - (noise(x / 60, z / 60, z * 0, 5) - .5) * min(26., .10 * H) + (e / r) ** 2 * r * .10; c = np.maximum(k, t); c = np.where((k > -14) & (t > -14), smax(k, t, 14.), c); d = c if d is None else np.minimum(d, c)
        return d
    def __call__(s, p):
        x, y, z = p; A = s.amp; sd = s.seed * 17; z0 = np.zeros_like(x); wx = (fbm(x / 130, y / 200, z / 130, 2, sd) - .5) * 60 * A; wz = (fbm(x / 130, y / 200, z / 130, 2, sd + 9) - .5) * 60 * A; X, Z = x + wx, z + wz; d = s.base(x + wx * .55, y, z + wz * .55); near = np.abs(d) < 60 * A + 8; out = d.copy(); i = np.nonzero(near)[0]
        if not len(i): return out
        x, y, z, X, Z, e = x[i], y[i], z[i], X[i], Z[i], d[i]; yw = y + (fbm(X / 260, z0[i], Z / 260, 2, sd + 3) - .5) * 50
        g, a, b = boxcells(X / 46, z0[i], Z / 46, sd + 1, True); br = FOOT + (b * 1.15) * (s.H - FOOT); D = (a - .5) * 13 + ss(br + 5, br - 5, yw) * 9 - 4 - ss(.16, .0, g) * 11          # great columns, each broken at its own height
        j = np.searchsorted(s.by, yw); yb = np.maximum(yw - s.by[np.maximum(j - 1, 0)], 0); yt = s.by[np.minimum(j, 499)] - yw; D += (s.bv[j] + .5 * s.bv[(j * 7 + (a * 91).astype(int)) % 500]) * 2.7 - np.exp(-(np.minimum(yb, yt) / 1.6) ** 2) * 2.2                                      # beds
        g, a, b = boxcells(X / 19, yw / 34 + a * 9, Z / 19, sd + 2); D += (a - .5) * 8.5 - ss(.13, .0, g) * 4.2 + (b - .5) * (yw / 34 % 1 - .5) * 3
        g, a, b = boxcells(X / 7.4, yw / 11, Z / 7.4, sd + 3); D += (a - .5) * 2.7 - ss(.15, .0, g) * 1.5
        D += (fbm(x / 36, y / 52, z / 36, 4, sd + 4) - .5) * 13; D *= A; D *= ss(-16, 10, e + 26) * .35 + .65; out[i] = e - D; return out
class Arch(Tower):
    """a natural bridge: a level deck of sandstone, thin at the crown, the vault under it opening from cliff to cliff; or one end stands on its own pier"""
    def __init__(s, name, span, **k): super().__init__(name, **k); s.span = span
    def base(s, x, y, z):
        (ax, ay, az), (bx, by, bz), pier = s.span; L = math.hypot(bx - ax, bz - az); ux, uz = (bx - ax) / L, (bz - az) / L; u = (x - ax) * ux + (z - az) * uz; q = np.clip(u / L, 0, 1); v = 2 * q - 1; w = -(x - ax) * uz + (z - az) * ux - 16 * np.sin(q * 3.14 * 1.3 + s.seed); n = noise(u / 70, z * 0, z * 0 + s.seed, 9) - .5; top = ay + (by - ay) * q + 26 * n; e = np.abs(v); th = 48 + 125 * e ** 2.2 + 18 * n; wd = 27 + 28 * e ** 2 + 6 * n
        d = smax(np.abs(w) - wd - .10 * np.clip(top - y, 0, 60), np.maximum(y - top + (w / 24) ** 2 * 3, top - th - y), 14.); d = smax(d, np.abs(u - L / 2) - L / 2, 10.)
        if pier: r = np.hypot(u - L + 26, w); d = smin(d, smax(r - 30 - .055 * np.clip(top - y, 0, 700), y - top, 12.), 30.)
        return d * .92
class Isle(Tower):
    """a floating crag: flat crown, broken roots hanging below (origin at the crown, radius 80)"""
    def __init__(s, name, **k):
        super().__init__(name, **k); r = np.random.default_rng(k['seed']); s.H = 120.; s.by = np.cumsum(r.uniform(4, 14, 500)) - 260; s.rt = [(0., 0., 62., -150.)] + [(math.cos(a) * q, math.sin(a) * q, r.uniform(16, 34), r.uniform(-120, -30)) for a, q in zip(r.random(13) * 6.283, r.uniform(20, 64, 13))]
    def base(s, x, y, z):
        d = np.full(x.shape, 1e3, F)
        for cx, cz, r, b in s.rt: e = np.hypot(x - cx, z - cz); v = np.clip(y / b, 0, 1.2); k = (e - r * (1 - v ** 1.5 * .94)) * .8; d = np.minimum(d, np.maximum(np.maximum(k, (b - y) * .9), y + 2 + (noise(x / 40, z / 40, z * 0, 5) - .5) * 12 + (e / 80) ** 2 * 7))
        return d
def make(nm, a): return (Isle if nm[0] == 'i' else Arch if nm[:2] == 'ar' else Tower)(nm, **a)
def surf(sdf, lo, hi, h, coarse=5):
    import openvdb as vdb
    lo = np.array(lo, F); n = np.ceil((np.array(hi) - lo) / h).astype(int) + 1; n = ((n + coarse - 1) // coarse) * coarse; g = [np.arange(m // coarse) * h * coarse + lo[i] + h * (coarse - 1) / 2 for i, m in enumerate(n)]; C = np.meshgrid(*[x.astype(F) for x in g], indexing='ij'); d = np.concatenate([sdf([c.ravel()[q] for c in C]) for q in np.array_split(np.arange(C[0].size), max(1, C[0].size // 1500000))]).reshape(C[0].shape); m = np.abs(d) < h * coarse * 1.6 + 7 * sdf.amp + (14 if any(q[2] > 70 for q in sdf.cols) else 0)
    m2 = m.copy()
    for ax in range(3): r = np.roll(d > 0, 1, ax) != (d > 0); r[tuple(slice(0, 1) if q == ax else slice(None) for q in range(3))] = False; m2 |= r | np.roll(r, -1, ax)
    A = np.repeat(np.repeat(np.repeat(np.where(d > 0, 4 * h, -4 * h).astype(F), coarse, 0), coarse, 1), coarse, 2); I = np.argwhere(m2); o = np.stack(np.meshgrid(*[np.arange(coarse)] * 3, indexing='ij'), -1).reshape(-1, 3); J = (I[:, None] * coarse + o[None]).reshape(-1, 3)
    for q in np.array_split(np.arange(len(J)), max(1, len(J) // 1500000)): K = J[q]; A[K[:, 0], K[:, 1], K[:, 2]] = np.clip(sdf([(K[:, i] * h + lo[i]).astype(F) for i in range(3)]), -4 * h, 4 * h)
    G = vdb.FloatGrid(4 * h); G.copyFromArray(A.astype(np.float64)); P, T, Q = G.convertToPolygons(0., 0.); P = P.astype(F) * h + lo; Q = np.concatenate([Q, np.c_[T, T[:, 2]]]) if len(T) else Q; return P, Q[:, ::-1].astype(np.int32)
def drop_islands(P, Q, frac=.02):
    """remove floating crumbs"""
    L = np.arange(len(P)); 
    for _ in range(200):
        m = L[Q].min(1); N = L.copy(); [np.minimum.at(N, Q[:, k], m) for k in range(4)]; N = N[N]
        if (N == L).all(): break
        L = N
    c = np.bincount(L, minlength=len(P)); ok = c[L] > max(frac * len(P), 60); u = np.cumsum(ok) - 1; K = ok[Q].all(1); return P[ok], u[Q[K]].astype(np.int32)
def finish(t, P, Q):
    P, Q = drop_islands(P, Q); N = vnormals(P, Q); c = P[Q[:500]].mean(1); a = P[Q[:, 1]] - P[Q[:, 0]]
    k = np.random.default_rng(1).integers(0, len(P), 20000); s = np.sign((t.base(*(P[k] + N[k] * 6).astype(F).T) - t.base(*(P[k] - N[k] * 6).astype(F).T)).sum())          # orientation from the smooth body: the carved field jumps at every joint
    if s < 0: Q = Q[:, ::-1]; N = -N
    ao = np.zeros(len(P), F)
    for d, w in ((7., .30), (20., .35), (55., .35)): ao += w * np.clip(t([(P[:, i] + N[:, i] * d).astype(F) for i in range(3)]) / d, 0, 1)
    np.savez(OUT + t.name + '.npz', P=P.astype(F), Q=Q, N=N.astype(np.float16), ao=ao.astype(np.float16), top=np.array(t.top, F).reshape(-1, 5)); print(t.name, len(P), len(Q), 'ao %.2f' % ao.mean(), flush=True)
def cluster(seed, R, H, seat, core, flat=True, ring=1.):
    """a central tower that carries the building and lesser towers crowding round it; tops: (x, y, z, r, kind) of the free summits"""
    r = np.random.default_rng(seed); C, T = [], []; core_r = max(seat * 1.32, .50 * R); C.append((0., 0., core_r, core, r.integers(5, 8), r.random() * 6, .30)); n = int(np.clip(R / 24, 5, 17) * ring); a0 = r.random() * 6
    for k in range(n):
        a = a0 + (k + r.random() * .7) / n * 6.283; q = core_r * .72 + (R * 1.02 - core_r * .62) * r.random() ** .7; rr = R * r.uniform(.15, .30); hh = H * r.uniform(.34, .97) * (1 - .25 * q / R); hh = min(hh, core - 8) if q < core_r * 1.15 else min(hh, core * 1.06); C.append((math.cos(a) * q, math.sin(a) * q, rr, hh, r.integers(4, 7), r.random() * 6, r.uniform(.10, .34))); T.append((math.cos(a) * q, hh, math.sin(a) * q, rr, 0))
    for k in range(int(n * .6)):
        a = r.random() * 6.283; q = R * r.uniform(1.08, 1.42); rr = R * r.uniform(.05, .11) + 5; hh = H * r.uniform(.12, .58); C.append((math.cos(a) * q, math.sin(a) * q, rr, hh, r.integers(4, 7), r.random() * 6, r.uniform(.15, .5))); T.append((math.cos(a) * q, hh, math.sin(a) * q, rr, 1))
    return C, T
def spec():
    """name -> (builder arguments, world x, z)"""
    S = {}
    for i, (x, z, R, H, seat, sh, le) in enumerate(CL):
        ox = le * R * .75; lx, lz = ox * math.cos(CROT[i]), -ox * math.sin(CROT[i]); Y = H * .86 + 26; core = Y - sh + 5; C, T = cluster(100 + i, R, H, seat, core); C = [(c[0] + lx, c[1] + lz, *c[2:]) if k == 0 else c for k, c in enumerate(C)]; near = min(math.hypot(x, z - zz) for zz in range(0, 5000, 200)); h = 3.0 if near < 760 else 3.6 if near < 1300 else 5.0; S[f'c{i}'] = (dict(seed=100 + i, cols=C, top=T, h=h, H=H), x, z, 0.)
    for i, (x, z, R, H) in enumerate(ND):
        r = np.random.default_rng(300 + i); core = H * .86 + 5 if i % 3 != 2 else H * .95; C = [(0, 0, R * .66, core, 5, r.random() * 6, .55)]; T = [(0, core, 0, R * .66, 2)] if i % 3 == 2 else []
        for k in range(4): a = r.random() * 6.3; q = R * r.uniform(.45, .95); hh = H * r.uniform(.25, .74); C.append((math.cos(a) * q, math.sin(a) * q, R * r.uniform(.22, .40), hh, r.integers(4, 7), r.random() * 6, .4)); T.append((math.cos(a) * q, hh, math.sin(a) * q, R * .3, 1))
        S[f'n{i}'] = (dict(seed=300 + i, cols=C, top=T, h=2.4 if R < 70 else 3.0 if R < 110 else 4., H=H, amp=.55 if R < 70 else .75), x, z, 0.)
    for i, s in enumerate((-1, 1)): C, T = cluster(400 + i, 175, 504, 20, 244 + 236); C = [(c[0], c[1], c[2], c[3] - 246, *c[4:]) for c in C]; S[f'g{i}'] = (dict(seed=400 + i, cols=C, top=[(t[0], t[1] - 246, *t[2:]) for t in T], h=2.6, H=250, amp=.9), s * 190, 2385, 0.)
    for i, (x, z, R, H, ry, ty) in enumerate(FAR): Y = H * .86 + 40; C, T = cluster(500 + i, R, H, 170, Y - 108); S[f'f{i}'] = (dict(seed=500 + i, cols=C, top=T, h=8. if abs(z) < 5000 else 10., H=H, amp=1.5, beds=(10, 44)), x, z, 0.)
    r = np.random.default_rng(77); C = [(0., -60., 1060., 1370., 6, .52, .22), (0, 0, 1180, 760, 7, .1, .14)]; T = []                                                        # the citadel's mountain: open to the south for the grand stair
    for k in range(46):
        a = r.random() * 6.283; q = r.uniform(1020, 1650); x, z = math.sin(a) * q, math.cos(a) * q; front = ss(-.1, .75, math.cos(a)); lim = 1650 * (1 - front) + front * (300 + .42 * abs(x))
        if front > .4 and abs(x) < 420: continue
        hh = min(r.uniform(.35, 1.) * 1700, lim); rr = r.uniform(80, 210); C.append((x, z, rr, float(hh), r.integers(4, 7), r.random() * 6, .25)); T.append((x, float(hh), z, rr, 0))
    S['cit'] = (dict(seed=77, cols=C, top=T, h=8., H=1650, amp=1.5, beds=(10, 44)), 0, -4300, 0.)
    C = [(0., 0., 60., 196., 7, .3, .42), (38, 30, 26, 120, 5, 1, .5), (-44, 18, 24, 60, 5, 2, .5), (10, -46, 28, 20, 6, 0, .5), (-22, 52, 20, -20, 5, 2, .5), (56, -14, 18, 10, 5, 3, .5)]; S['altar'] = (dict(seed=88, cols=C, top=[], h=1.9, H=300, amp=.5, beds=(4, 15)), 0, 0, 0.)
    for i, (A_, B_, pier) in enumerate(ARC):
        c = (A_[0] + B_[0]) / 2, (A_[2] + B_[2]) / 2; A_, B_ = [(q[0] - c[0], q[1], q[2] - c[1]) for q in (A_, B_)]; S[f'ar{i}'] = (dict(seed=600 + i, span=(A_, B_, pier), cols=[(q[0], q[2], 45., q[1], 6, 0., 0.) for q in (A_, B_)], top=[], h=2.2, H=max(A_[1], B_[1]) + 30., amp=.66, beds=(5, 20)), c[0], c[1], 0.)
    for i in range(3): S[f'i{i}'] = (dict(seed=900 + i, cols=[(0, 0, 80, 0, 6, .4 * i, 0.)], top=[], h=2.2, H=120, amp=.55, beds=(4, 14)), 0, 0, 0.)
    return S
def build(nm):
    t0 = time.time(); a = spec()[nm][0]; t = make(nm, a); m = 34 * t.amp + 8; c = np.array([(q[0], q[1], q[2] * (1.05 + q[6] * 1.45), q[3]) for q in t.cols]); lo = [(c[:, 0] - c[:, 2]).min() - m, FOOT, (c[:, 1] - c[:, 2]).min() - m]; hi = [(c[:, 0] + c[:, 2]).max() + m, c[:, 3].max() + m, (c[:, 1] + c[:, 2]).max() + m]; lo, hi = ([-120, -190, -120], [120, 45, 120]) if nm[0] == 'i' else (lo, hi); lo = [lo[0], FOOT if nm[:2] != 'ar' or a['span'][2] else min(q[1] for q in a['span'][:2]) - 175, lo[2]]; P, Q = surf(t, lo, hi, t.h); finish(t, P, Q); print(nm, round(time.time() - t0, 1), 's', flush=True)
def repair():
    """towers whose normals came out inwards (mean occlusion near zero): turn them round and bake the occlusion again"""
    for k, v in spec().items():
        f = OUT + k + '.npz'
        if os.path.exists(f):
            z = np.load(f)
            if z['ao'].astype(F).mean() < .2: print('repair', k, flush=True); finish(make(k, v[0]), z['P'], z['Q'])
def main(only=None, n=11):
    S = spec(); L = [k for k in S if (only is None or any(k.startswith(o) for o in only)) and not os.path.exists(OUT + k + '.npz')]; L.sort(key=lambda k: -len(S[k][0]['cols']) * (S[k][0]['H'] / S[k][0]['h'] ** 1.5)); env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1'); P = []; bad = 0
    while L or P:
        while L and len(P) < n: k = L.pop(0); P.append(subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), 'one', k], env=env))
        E = [(p, p.poll()) for p in P]; bad += sum(1 for _, r in E if r); P = [p for p, r in E if r is None]; time.sleep(.2)
    if bad: sys.exit(f'{bad} rocks failed')
if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'one': build(sys.argv[2])
    elif sys.argv[1:] == ['repair']: repair()
    else: main(sys.argv[1:] or None)
