"""Trees of the Heavenly Realm: trunk, limbs, twigs and leaf clusters as plain geometry in three levels of detail, plus forest clumps (z up, metres). Cached in out/bl/rea_trees.npz"""
import numpy as np, os, time
F = np.float32
def nz(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def tube(P, r, n=5):
    P = np.asarray(P, float); t = nz(np.gradient(P, axis=0)); x = nz(np.cross(t, [.31, .17, .93])); y = np.cross(t, x); a = np.arange(n) / n * 6.2832; V = (P[:, None] + (x[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None]) * np.asarray(r)[:, None, None]).reshape(-1, 3); N = (x[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None]).reshape(-1, 3); i = np.arange(len(P) - 1)[:, None] * n + np.arange(n)[None]; j = np.arange(len(P) - 1)[:, None] * n + (np.arange(n)[None] + 1) % n; return V, N, np.stack([i, j, j + n, i + n], -1).reshape(-1, 4)
def limb(R, p, d, L, n, up=.0, wob=.18):
    """curved branch from p along d"""
    Q = [np.array(p, float)]; d = nz(np.array(d, float)); s = L / n
    for _ in range(n): d = nz(d + R.normal(size=3) * wob + np.array([0, 0, up])); Q.append(Q[-1] + d * s)
    return np.array(Q)
KIND = dict(pine=0, broad=1, bloom=2, spire=3)
def tree(kind, seed, lod=0):
    """-> dict V, N, Q, part (0 bark, 1 leaf), ao, cv"""
    R = np.random.default_rng(seed * 7 + KIND[kind] * 101); T, C = [], []   # tubes; clusters: centre, radii(3), weight
    if kind == 'pine':
        H = 15.; tr = limb(R, (0, 0, -1.5), (R.normal() * .25, R.normal() * .25, 1), H + 1.5, 9, .10, .13); T.append((tr, np.linspace(.42, .10, 10), 6)); nb = 13; a = R.random() * 6
        for i in range(nb):
            u = .36 + .62 * (i / (nb - 1)) ** .8; k = u * 9; q = tr[int(k)] + (tr[min(int(k) + 1, 9)] - tr[int(k)]) * (k % 1); a += 2.4 + R.normal() * .4; L = (7.2 * (1 - u) ** .55 + 1.3) * (.7 + .5 * R.random()); b = limb(R, q, (np.cos(a), np.sin(a), .10 + .3 * u), L, 6, .02, .16); T.append((b, np.linspace(.17 * (1.2 - u), .03, 7), 4))
            for j in (3, 4, 5, 6):
                w = L * .26 * (.7 + .5 * R.random()); C.append((b[j] + np.array([*R.normal(size=2) * w * .55, .35]), (w * 1.05, w * 1.05, w * .30), 1.))
                if lod == 0: T.append((np.array([b[j - 1], (b[j - 1] + C[-1][0]) / 2 - [0, 0, .1], C[-1][0]]), (.05, .035, .015), 3))
        C.append((tr[-1] + [0, 0, .2], (1.7, 1.7, .8), 1.)); leaf = .26; ncl = 175
    elif kind == 'spire':
        H = 19.; tr = limb(R, (0, 0, -1.5), (0, 0, 1), H + 1.5, 8, .2, .03); T.append((tr, np.linspace(.36, .05, 9), 5)); n = 34
        for i in range(n): u = .12 + .88 * i / (n - 1); a = i * 2.4 + R.normal() * .3; L = 3.6 * (1 - u) ** .8 + .35; z = H * u; c = np.array([np.cos(a) * L * .55, np.sin(a) * L * .55, z - L * .16]); C.append((c, (L * .62, L * .62, .75), 1.))
        leaf = .26; ncl = 130
    else:
        bl = kind == 'bloom'; H = 8.5 if bl else 15.; h0 = H * (.20 if bl else .30); tr = limb(R, (0, 0, -1.2), (R.normal() * .15, R.normal() * .15, 1), h0 + 1.2, 4, .1, .14); T.append((tr, np.linspace(.40, .27, 5), 6)); nl = 6 if bl else 7; a = R.random() * 6
        for i in range(nl):
            a += 6.2832 / nl + R.normal() * .25; sp = (.95 if bl else .62) * (.6 + .7 * R.random()) * (0 if i == nl - 1 else 1); L = (H - h0) * (.80 + .3 * R.random()); b = limb(R, tr[-1], (np.cos(a) * sp, np.sin(a) * sp, .75), L, 6, .05, .16); T.append((b, np.linspace(.20, .05, 7), 5))
            for j in range(2, 7):
                for m in range(2 if j < 6 else 1):
                    d = nz(R.normal(size=3) + nz(b[j] - b[0]) * .6); l2 = L * (.34 - .03 * j) * (.7 + .6 * R.random()); e = limb(R, b[j], d, l2, 3, .05, .2); lod == 0 and T.append((e, np.linspace(.07, .02, 4), 3)); w = l2 * (.62 if bl else .85) + .35; C.append((e[-1], (w, w, w * .72), 1.)); (bl and lod == 0) and C.append((e[1], (w * .6, w * .6, w * .4), .5))
        leaf = .20 if bl else .28; ncl = 110 if bl else 125
    k = [1., .14, .020][lod]; big = [1., 2.7, 6.2][lod]; big = big * (.92 if kind == 'bloom' else 1); C0 = np.array([c for c, *_ in C]); rad = np.array([r for _, r, _ in C]); wt = np.array([w for *_, w in C]) * np.prod(rad, 1) ** .62; wt /= wt.sum(); n = int(len(C) * ncl * k); idx = R.choice(len(C), n, p=wt); u = nz(R.normal(size=(n, 3))) * (R.random((n, 1)) ** .42); P = C0[idx] + u * rad[idx]
    cen = np.array([0, 0, np.average(C0[:, 2], weights=wt)]); ext = np.maximum(np.abs(P - cen).max(0), 1e-3); dep = np.linalg.norm((P - cen) / ext, axis=1); out = nz((P - cen) / ext + [0, 0, .25]); ln = nz(u / rad[idx]); N = nz(out * .55 + ln * .75 + R.normal(size=(n, 3)) * .32 + [0, 0, .12]); g = nz(N * .5 + R.normal(size=(n, 3)) * .8); x = nz(np.cross(g, R.normal(size=(n, 3)))); y = np.cross(g, x); s = leaf * big * (.7 + .7 * R.random((n, 1))) * (1.25 if kind != 'pine' else 1.); fl = (np.sum(g * N, 1) < 0)[:, None]; x = np.where(fl, -x, x); e = 1.0 if kind in ('bloom', 'broad') else 1.6
    V = np.stack([P - x * s * .5 * e, P - y * s * .62 + x * s * .1, P + x * s * .5 * e, P + y * s * .62 - x * s * .1], 1).reshape(-1, 3); Q = np.arange(4 * n).reshape(-1, 4); ao = np.clip(.25 + .75 * np.clip(dep * .75 + (u[:, 2] * .5 + .5) * .35, 0, 1) ** 1.4, 0, 1); cv = (R.random(len(C))[idx] * .6 + R.random(n) * .4); rp = lambda a: np.repeat(a, 4, 0)
    LV, LN, LQ, LP, LA, LC = [], [], [], [], [], []; o = 0
    for t, r, m in (T if lod < 2 else []): a, b, c = tube(t, r, m if lod == 0 else 3); LV.append(a); LN.append(b); LQ.append(c + o); o += len(a)
    B_ = o; LV.append(V); LN.append(rp(N)); LQ.append(Q + o); V, N, Q = np.concatenate(LV), np.concatenate(LN), np.concatenate(LQ); part = np.r_[np.zeros(B_), np.ones(4 * n)]; return dict(V=V.astype(F), N=N.astype(F), Q=Q.astype(np.int32), part=part.astype(F), ao=np.r_[np.full(B_, .5), rp(ao)].astype(F), cv=np.r_[np.zeros(B_), rp(cv)].astype(F))
def clump(kinds, seed, n=13, span=46., lod=2):
    """patch of forest for the far distance: n crowns on span x span metres"""
    R = np.random.default_rng(seed); P = []; g = 0
    while len(P) < n and g < 4000:
        g += 1; q = (R.random(2) - .5) * span
        if all(np.hypot(*(q - p)) > span / n ** .5 * .62 for p in P): P.append(q)
    L = []; o = 0; r = {}
    for i, p in enumerate(P):
        k = kinds[R.integers(len(kinds))]; t = tree(k, seed * 13 + i, lod); a = R.random() * 6.28; s = (.75 + .6 * R.random()) * (1.25 if k == 'bloom' else 1.); c, d = np.cos(a), np.sin(a); M = np.array([[c, -d, 0], [d, c, 0], [0, 0, 1]]); L.append(dict(V=(t['V'] * s @ M.T + [*p, -1.]).astype(F), N=(t['N'] @ M.T).astype(F), Q=t['Q'] + o, part=t['part'], ao=t['ao'], cv=np.clip(t['cv'] * .55 + R.random() * .45, 0, 1).astype(F))); o += len(t['V'])
    return {k: np.concatenate([x[k] for x in L]) for k in L[0]}
SET = {}
for q in range(3):
    for k in KIND: SET[f'{k}0{q}'] = (tree, k, q, 0); SET[f'{k}1{q}'] = (tree, k, q, 1)
for q in range(4): SET[f'cpine{q}'] = (clump, ['pine', 'pine', 'spire', 'broad'], q + 1); SET[f'cbroad{q}'] = (clump, ['broad', 'broad', 'broad', 'pine'], q + 11); SET[f'cbloom{q}'] = (clump, ['bloom'], q + 21, 17, 46.)
def build(root):
    f = root + '/out/bl/rea_trees.npz'
    if not os.path.exists(f):
        t = time.time(); D = {}
        for nm, (fn, *a) in SET.items():
            for k, v in fn(*a).items(): D[f'{nm}_{k}'] = v
        np.savez(f, **D); print('note trees', round(time.time() - t, 1), {k[:-2]: len(v) for k, v in D.items() if k.endswith('_Q') and k[-3] == '0'})
    return np.load(f)
if __name__ == '__main__': r = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); f = r + '/out/bl/rea_trees.npz'; os.path.exists(f) and os.remove(f); build(r)
