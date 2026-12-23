"""Vegetation of the Heavenly Palace, grown with numpy, cached in out/bl/pal_tree_*.npz (metres, y up, root at the origin): Huangshan pines, shrubs, blossom trees.
python palace_trees.py [name ...]"""
import sys, os, math, numpy as np
R_ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = R_ + '/out/bl/pal_tree_'; F = np.float32
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def turn(v, r, a): p = unit(np.cross(v, r.normal(size=3))); b = r.random() * 6.283; q = p * math.cos(b) + np.cross(v, p) * math.sin(b); return unit(v * math.cos(a) + q * math.sin(a))
class Plant:
    """k: 0 bark, 1 foliage; tn: tone 0..1 (inner to outer)"""
    def __init__(s, seed): s.r = np.random.default_rng(seed); s.P, s.Q, s.k, s.tn = [], [], [], []; s.n = 0; s.tips = []
    def put(s, P, Q, k, tn): P = np.asarray(P, F).reshape(-1, 3); s.P.append(P); s.Q.append(np.asarray(Q) + s.n); s.k.append(np.full(len(P), k, F)); s.tn.append(np.broadcast_to(np.asarray(tn, F), len(P))); s.n += len(P)
    def tube(s, C, r, m=6):
        C = np.asarray(C, float); r = np.asarray(r, float); d = unit(np.gradient(C, axis=0)); a = np.array([0., 0., 1.]) if abs(d[0, 2]) < .8 else np.array([1., 0, 0]); u = unit(np.cross(d, a)); w = np.cross(d, u); t = np.arange(m) * 2 * np.pi / m; knot = 1 + .16 * s.r.normal(size=(len(C), m)); X = C[:, None] + (u[:, None] * np.cos(t)[None, :, None] + w[:, None] * np.sin(t)[None, :, None]) * (r[:, None] * knot)[..., None]; i = np.arange(len(C) - 1)[:, None] * m; j = np.arange(m); s.put(X, np.stack([i + j, i + (j + 1) % m, i + m + (j + 1) % m, i + m + j], -1).reshape(-1, 4), 0, .5)
    def limb(s, p, d, L, r0, r1, wob=.18, up=0., flat=0., n=7, m=6):
        C = [np.array(p, float)]; d = np.array(d, float)
        for _ in range(n): d = unit(d + s.r.normal(size=3) * wob + np.array([0, up, 0])); d[1] *= 1 - flat; d = unit(d); C.append(C[-1] + d * L / n)
        s.tube(C, np.linspace(r0, r1, n + 1), m); return np.array(C), d
    def blades(s, C, D, L, w, spread, per, tn, curl=0.):
        """tufts: per blades of length L, width w, fanned round direction D at each centre C"""
        n = len(C); C = np.repeat(C, per, 0); D = np.repeat(D, per, 0); v = unit(D + s.r.normal(size=C.shape) * spread); a = unit(np.cross(v, s.r.normal(size=C.shape))); l = L * s.r.uniform(.65, 1.15, (len(C), 1)); e = C + v * l; mid = C + v * l * .5 + np.array([0, -curl, 0]) * l * 0; X = np.stack([C - a * w * .35, C + a * w * .35, mid + a * w * .5, e + np.array([0, -curl, 0]) * l, mid - a * w * .5], 1); i = np.arange(len(C))[:, None] * 5; Q = np.concatenate([i + [0, 1, 2, 4], np.c_[i + [4, 2, 3], i[:, 0] + 3]]); s.put(X, Q, 1, np.repeat(np.repeat(np.broadcast_to(tn, n), per), 5))
    def leaves(s, C, size, tn, flower=False):
        """small folded leaves or five-petalled blossoms facing outwards at random"""
        n = len(C); N = unit(s.r.normal(size=(n, 3)) + np.array([0, .55, 0])); a = unit(np.cross(N, s.r.normal(size=(n, 3)))); b = np.cross(N, a); z = size * s.r.uniform(.6, 1.25, (n, 1))
        if not flower: X = np.stack([C - a * z * .5, C + b * z * .28 + N * z * .10, C + a * z * .5, C - b * z * .28 + N * z * .10], 1); s.put(X, np.arange(4 * n).reshape(-1, 4), 1, np.repeat(np.broadcast_to(tn, n), 4)); return
        t = np.arange(5) * 2 * np.pi / 5; X = C[:, None] + (a[:, None] * np.cos(t)[None, :, None] + b[:, None] * np.sin(t)[None, :, None]) * z[:, None] * .5 + N[:, None] * z[:, None] * .16; X = np.concatenate([X, C[:, None]], 1); i = np.arange(n)[:, None] * 6; Q = np.concatenate([i + [5, 0, 1, 2], i + [5, 2, 3, 4], np.c_[i + [5, 4, 0], i[:, 0] + 0]]); s.put(X, Q, 1, np.repeat(np.broadcast_to(tn, n), 6))
    def save(s, nm): P, Q, k, tn = np.concatenate(s.P), np.concatenate(s.Q).astype(np.int32), np.concatenate(s.k), np.concatenate(s.tn); np.savez(OUT + nm + '.npz', P=P, Q=Q, k=k, tn=tn); print(nm, len(P), len(Q), P.min(0).round(1), P.max(0).round(1), flush=True)
def pine(nm, seed, H=11., lean=.25, layers=6, tufts=26, side=0.):
    """Huangshan pine: crooked bole, limbs held out flat in tiers, a level crown; side > 0 grows out of a cliff face"""
    s = Plant(seed); r = s.r; d = unit(np.array([side + lean * r.normal(), 1., lean * r.normal()])); C, _ = s.limb((0, -1.2, 0), d, H * 1.1, .34 * H / 11, .10 * H / 11, .20, .10 + side * .22, n=12, m=8); T = []
    for k in range(layers):
        q = .34 + .62 * k / max(layers - 1, 1); p = C[int(q * 12)]; L = H * (.46 - .22 * q) * r.uniform(.8, 1.25)
        for j in range(3 if k < layers - 1 else 4):
            a = r.random() * 6.283 + j * 2.1; B, bd = s.limb(p, unit(np.array([math.cos(a) + side * .5, .20, math.sin(a)])), L, .10 * H / 11, .03, .22, .015, .25, 7, 5)
            for z in range(2, 8):
                for sg in (-1, 1): e = unit(np.cross(unit(B[z] - B[z - 1]), [0, 1, 0]) * sg + unit(B[z] - B[z - 1]) * .8 + np.array([0, .16, 0])); l = L * .30 * (1.15 - z / 9); t, _ = s.limb(B[z], e, l, .025, .010, .25, .03, .15, 4, 3); T += [t[2], t[3], t[4]]
            T.append(B[-1])
    T = np.array(T); T = np.concatenate([T, T + r.normal(size=T.shape) * [.34, .10, .34]]); c = T - T.mean(0); o = np.clip(np.linalg.norm(c * [1, .5, 1], axis=1) / (H * .42), 0, 1); s.blades(T, np.broadcast_to([0, .9, 0], T.shape) + unit(c) * .35, .50, .050, .62, tufts, o, .05); s.save(nm)
def shrub(nm, seed, R=1.6, n=2600, size=.24):
    s = Plant(seed); r = s.r; [s.limb((0, -.4, 0), unit(np.array([math.cos(a) * .9, .9, math.sin(a) * .9])), R * .9, .05, .015, .25, .05, n=5, m=4) for a in np.arange(7) * .9]; K = np.c_[r.normal(size=(11, 2)) * R * .48, r.uniform(.25, .75, 11) * R][:, [0, 2, 1]]; w = r.integers(0, 11, n); v = unit(r.normal(size=(n, 3))); q = r.random((n, 1)) ** .35; X = K[w] + v * q * R * .42 * [1, .75, 1]; X = X[X[:, 1] > -.2]; s.leaves(X, size, np.clip(q[:len(X), 0] ** 2 * .7 + .3 * np.clip(X[:, 1] / R, 0, 1), 0, 1)); s.save(nm)
def broad(nm, seed, H=8., n=9000, size=.20, flower=True, depth=4, spread=.62):
    """old plum or cherry: short twisted trunk, wide zig-zag boughs, bloom along every twig"""
    s = Plant(seed); r = s.r; tw = []
    def grow(p, d, L, rad, k):
        C, e = s.limb(p, d, L, rad, rad * .62, .22 if k else .13, .03 + .02 * k, n=6, m=8 if k == 0 else 5 if k < 3 else 3)
        if k >= depth - 1: tw.append(C)
        if k < depth: [grow(C[-1 - (j > 1) * 2], turn(e, r, spread * r.uniform(.6, 1.25)), L * r.uniform(.62, .86), rad * .58, k + 1) for j in range(3 if k < depth - 1 else 2)]
    grow(np.array([0., -.6, 0]), unit(np.array([.15 * r.normal(), 1, .15 * r.normal()])), H * .30, .040 * H, 0); T = np.concatenate(tw); i = r.integers(0, len(T) - 1, n); q = r.random((n, 1)); X = T[i] * (1 - q) + T[np.minimum(i + 1, len(T) - 1)] * q; bad = np.linalg.norm(T[i] - T[np.minimum(i + 1, len(T) - 1)], axis=1) > H * .2; X[bad] = T[i[bad]]; X = X + r.normal(size=X.shape) * H * .020; c = X - X.mean(0); s.leaves(X, size, np.clip(np.linalg.norm(c, axis=1) / (H * .5), 0, 1), flower); s.save(nm)
ALL = dict(pine0=lambda n: pine(n, 1), pine1=lambda n: pine(n, 5, 13., .45, 7), pine2=lambda n: pine(n, 9, 8., .3, 5, side=.9), pinef=lambda n: pine(n, 3, 11., .3, 5, 8), shrub0=lambda n: shrub(n, 2), shrub1=lambda n: shrub(n, 4, 2.2, 3200, .30), leaf0=lambda n: broad(n, 6, 9., 7000, .34, False), plum0=lambda n: broad(n, 21, 8., 15000, .17), plum1=lambda n: broad(n, 27, 9.5, 18000, .18, spread=.75), plumn=lambda n: broad(n, 33, 8.5, 46000, .115, depth=5))
if __name__ == '__main__':
    for k in (sys.argv[1:] or ALL): ALL[k](k)
