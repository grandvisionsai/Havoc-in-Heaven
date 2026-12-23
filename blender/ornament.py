"""Chinese armour ornament as height images 0..1 (numpy): ornament.py builds out/bl/orn_<name>.npy; sample(name,x,y) looks one up in tile units"""
import os, sys, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = np.float32
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
class Cv:
    """relief canvas: strokes of round section are stamped, highest wins; s,t remember arc length and side for scales"""
    def __init__(c, n, m=None, wrap=True): c.n, c.m, c.w = n, m or n, wrap; c.H = np.zeros((c.m, c.n), F); c.s = np.zeros_like(c.H); c.t = np.zeros_like(c.H); c.i = np.zeros_like(c.H)
    def stroke(c, pts, r, h=1., flat=1., idd=0., step=.22, lift=0.):
        """pts (k,2) in 0..1 (x of width), r radius(s) in the same unit"""
        P = np.asarray(pts, float) * c.n; r = np.broadcast_to(np.asarray(r, float), (len(P),)) * c.n; d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; k = max(2, int(d[-1] / max(step * r.mean(), .6)) + 1); q = np.linspace(0, d[-1], k); X, Y, Rr = np.interp(q, d, P[:, 0]), np.interp(q, d, P[:, 1]), np.interp(q, d, r); dx, dy = np.gradient(X), np.gradient(Y); l = np.maximum(np.hypot(dx, dy), 1e-9); dx /= l; dy /= l; rm = max(r.max(), 1e-6)
        for x, y, a, u, v, sl in zip(X, Y, Rr, dx, dy, q):
            if a < .5: continue
            w = int(a) + 2; i0, j0 = int(np.floor(x)) - w, int(np.floor(y)) - w; I = np.arange(i0, i0 + 2 * w + 2); J = np.arange(j0, j0 + 2 * w + 2)
            if not c.w: I = I[(I >= 0) & (I < c.n)]; J = J[(J >= 0) & (J < c.m)]
            if not len(I) or not len(J): continue
            ex, ey = I - x, (J - y)[:, None]; dd = (ex * ex + ey * ey) / (a * a); z = lift + h * np.sqrt(np.maximum(1 - dd, 0)) ** flat * min(1., a / rm + .25); z = np.where(dd < 1, z, 0); g = np.ix_(J % c.m, I % c.n); o = c.H[g]; m = z > o; c.H[g] = np.where(m, z, o); c.s[g] = np.where(m, sl + ex * u + ey * v, c.s[g]); c.t[g] = np.where(m, (-ex * v + ey * u) / a, c.t[g]); c.i[g] = np.where(m, idd, c.i[g])
        return c
def spiral(cx, cy, r, a0, turns=1.6, sgn=1, n=60, inner=.10): t = np.linspace(0, 1, n); a = a0 + sgn * t * turns * 2 * np.pi; q = r * (1 - t) ** .85 + r * inner * t; return np.c_[cx + q * np.cos(a), cy + q * np.sin(a)]
def bez(*p, n=40):
    t = np.linspace(0, 1, n)[:, None]; P = [np.asarray(q, float)[None] for q in p]
    while len(P) > 1: P = [a * (1 - t) + b * t for a, b in zip(P[:-1], P[1:])]
    return P[0]
def shan(n=768):
    """mountain-pattern armour: closed hexagonal plates, each with a raised three-armed ridge, laid like tiles; tile sqrt3 x 3"""
    W, Hh = np.sqrt(3), 3.; X, Y = np.meshgrid((np.arange(n) + .5) / n * W, (np.arange(n) + .5) / n * Hh); H = np.zeros((n, n), F)
    for cx, cy in ((0, 0), (W / 2, 1.5)):
        for ox in (-W, 0, W):
            for oy in (-Hh, 0, Hh):
                dx, dy = X - cx - ox, Y - cy - oy; e = np.sqrt(3) / 2 - np.maximum.reduce([np.abs(dx), np.abs(dx * .5 + dy * np.sqrt(3) / 2), np.abs(dx * .5 - dy * np.sqrt(3) / 2)]); r = np.hypot(dx, dy); y_ = 0
                for a in (90, 210, 330): t = np.radians(a); u, v = np.cos(t), np.sin(t); q = np.abs(-dx * v + dy * u); s = dx * u + dy * v; w = .30 - .10 * np.clip(s, 0, 1); y_ = np.maximum(y_, np.where(s > -.05, ss(w, w - .10, q) * (.62 + .38 * np.clip(1 - q / w, 0, 1)) * ss(1.02, .90, s), 0))
                g = ss(.50, .46, np.abs(r - .02) * 1.) * 0; z = .20 * ss(0, .07, e) + .14 * (1 - dy / 2) + .52 * y_ * ss(.0, .06, e) + g; H = np.where(e > 0, np.maximum(z, 0) * ss(0, .025, e), H)
    return H / H.max()
def fish(n=768):
    """imbricated scales, 1 x 1 tile holds two rows; free edge towards -y"""
    x = (np.arange(n) + .5) / n; X, Y = np.meshgrid(x, x); H = np.zeros((n, n), F)
    for row in range(-1, 4):
        cy = row * .5; ox = .5 * (row % 2)
        dx = (X - ox + .5) % 1 - .5; dy = Y - cy; r = np.sqrt((dx / .54) ** 2 + (np.minimum(dy, 0) / .62) ** 2); inn = (r < 1) & (dy < .62); tilt = .42 + .30 * (-dy / .62); z = tilt + .16 * ss(1., .90, r) - .13 * ss(.90, .80, r) + .12 * np.exp(-(dx / .035) ** 2) * ss(.85, .6, r) + .035 * np.cos(dx * 60) * ss(.8, .5, r); z = z * ss(1., .97, r); H = np.where(inn & (dy > -.62), np.maximum(z - .30 * (dy > .1) * ss(.1, .5, dy), H * (dy > -.05)), H) if False else np.maximum(H, np.where(inn, z - .55 * ss(-.05, .5, dy), 0))
    return (H / H.max()).astype(F)
def scroll(n=1280, seed=3, k=26, rr=(.060, .105)):
    """curling cloud / vine scrolls covering a torus tile"""
    g = np.random.default_rng(seed); C = []; tries = 0
    while len(C) < k and tries < 6000:
        tries += 1; r = g.uniform(*rr) * (1 - .45 * min(1, tries / 5000)); p = g.random(2)
        if all(np.hypot(*(np.abs((p - q[:2] + .5) % 1 - .5))) > (r + q[2]) * .98 for q in C): C.append((*p, r))
    c = Cv(n); C = np.array(C)
    for i, (x, y, r) in enumerate(C):
        a = g.uniform(0, 6.28); sg = g.choice((-1, 1)); S = spiral(x, y, r * .96, a, 1.9, sg); t = np.linspace(0, 1, len(S)); c.stroke(S, r * (.155 - .05 * t), 1.); c.stroke([(x, y), (x + 1e-3, y)], r * .20, 1.1)
        d = (C[:, :2] - (x, y) + .5) % 1 - .5; o = np.argsort(np.hypot(*d.T))[1:3]
        for j in o: q = S[0]; e = np.array((x, y)) + d[j]; v = e - q; pn = np.array((-v[1], v[0])) * .45 * sg; L_ = bez(q, q + v * .3 + pn, e - v * .25 + pn * .6, e - v / max(np.hypot(*v), 1e-6) * C[j, 2] * .95); c.stroke(L_, r * (.135 - .06 * np.linspace(0, 1, len(L_))), .85)
        for m in range(5):
            b = a + g.uniform(0, 6.28); p0 = np.array((x + r * .98 * np.cos(b), y + r * .98 * np.sin(b))); dr = np.array((np.cos(b + .9 * sg), np.sin(b + .9 * sg))); L_ = bez(p0, p0 + dr * r * .35, p0 + dr * r * .55 + np.array((-dr[1], dr[0])) * r * .28 * sg, n=16); c.stroke(L_, r * .15 * np.sin(np.linspace(.35, 3.0, 16)) ** .8, .72)
    H = c.H; return (H / H.max()).astype(F)
def dragon(n=1400):
    """coiled dragon roundel, unit square, radius .5"""
    c = Cv(n, wrap=False); g = np.random.default_rng(8); t = np.linspace(0, 1, 420); a = 2.45 + t * 2 * np.pi * 1.72; q = .125 + .245 * ss(0, .42, t) - .02 * t; wob = .024 * np.sin(t * 38) * ss(.1, .3, t); B = np.c_[.5 + (q + wob) * np.cos(a), .5 + (q + wob) * np.sin(a)]; rad = .052 * (.62 + .38 * ss(0, .16, t)) * (1 - .86 * ss(.62, 1., t)); c.stroke(B, rad, 1., idd=1.)
    T = np.gradient(B, axis=0); T /= np.hypot(*T.T)[:, None]; Nn = np.c_[-T[:, 1], T[:, 0]]
    for i in range(14, 400, 7): p = B[i] - Nn[i] * rad[i] * .85; L_ = bez(p, p - Nn[i] * rad[i] * .75 + T[i] * .012, p - Nn[i] * rad[i] * 1.05 + T[i] * .034, n=9); c.stroke(L_, rad[i] * np.linspace(.26, .05, 9), .62, idd=2.)
    for i, sd in ((95, 1), (170, -1), (235, 1), (300, -1)):
        p = B[i]; e = p + Nn[i] * sd * .085 + T[i] * .05; c.stroke(bez(p, p + Nn[i] * sd * .07, e, n=14), np.linspace(.024, .015, 14), .9, idd=3.)
        for w in (-.8, -.25, .3, .85): v = np.array((np.cos(w), np.sin(w))); u = Nn[i] * sd; dd = u * v[0] + T[i] * v[1]; c.stroke(bez(e, e + dd * .028, e + dd * .042 - T[i] * .012, n=9), np.linspace(.0085, .002, 9), .95, idd=3.)
    h = np.array((.5, .5)); S = lambda p, r, z, i=4.: c.stroke([h + p, h + np.asarray(p) + (1e-3, 0)], r, z, idd=i)
    for p, r, z in (((-.045, -.030), .060, 1.25), ((.005, -.012), .048, 1.32), ((.050, .004), .036, 1.30), ((.078, .010), .027, 1.36), ((.040, .040), .024, 1.05), ((.062, .046), .018, 1.0)): S(p, r, z)
    for y in (-.022, .012): c.stroke(bez(h + (-.03, y), h + (-.09, y - .05), h + (-.13, y - .13 if y < 0 else y + .02), n=20), np.linspace(.015, .003, 20), 1.35, idd=5.)
    for p in ((.000, -.036), (.012, .014)): S(p, .013, 1.62, 6.)
    for k, w in enumerate(np.linspace(1.9, 4.4, 9)): u = np.array((np.cos(w), np.sin(w))); p = h + u * .065 + (-.04, -.015); c.stroke(bez(p, p + u * .05, p + u * .075 + (.0, .03 * (1 if k % 2 else -1)), n=14), np.linspace(.014, .002, 14), 1.1, idd=5.)
    for y in (-1, 1): c.stroke(bez(h + (.082, .008), h + (.13, y * .05), h + (.09, y * .12), h + (.13, y * .15), n=26), np.linspace(.007, .002, 26), 1.1, idd=5.)
    H = c.H; s, tt = c.s / n, c.t; u = s / .0215; row = np.floor(tt * 3.2); f = (u + .5 * (row % 2)) % 1; v = tt * 3.2 - row; sc = 1 - np.sqrt((f - .1) ** 2 + ((v - .5) * 1.1) ** 2); H = H + np.where(c.i == 1, .22 * (ss(.35, .75, sc) - .5), 0)
    bg = Cv(n, wrap=False)
    for k in range(70):
        w, r = g.uniform(0, 6.28), g.uniform(.10, .455); p = (.5 + r * np.cos(w), .5 + r * np.sin(w)); rr = g.uniform(.018, .034)
        if c.H[int(p[1] * n) % n, int(p[0] * n) % n] < .05: bg.stroke(spiral(*p, rr, g.uniform(0, 6.28), 1.35, g.choice((-1, 1)), 26), rr * .19, .34); bg.stroke(bez(np.array(p) + (rr, 0), np.array(p) + (rr * 2.2, rr * .2), np.array(p) + (rr * 3, -rr * .4), n=10), np.linspace(rr * .2, .001, 10), .3)
    return (np.maximum(H, bg.H) / 1.6).astype(F)
def meander(n=512):
    """thunder pattern, 1 x 1 tile"""
    c = Cv(n); P = np.array([(-.2, .1), (.88, .1), (.88, .88), (.16, .88), (.16, .34), (.66, .34), (.66, .64), (.40, .64)]); Q = np.array([(.88, .1), (1.2, .1)]); [c.stroke(p, .055, 1., flat=.35) for p in (P, Q)]; return (c.H / c.H.max()).astype(F)
def lotus(n=512):
    """row of lotus petals, tips towards -y"""
    x = (np.arange(n) + .5) / n; X, Y = np.meshgrid(x, x); H = np.zeros((n, n), F)
    for ox, k in ((.5, .45), (0., .85)): dx = np.abs((X - ox + .5) % 1 - .5); w = .46 * np.clip((Y - .04) / .5, 0, 1) ** .55 * (1 - .25 * ss(.6, 1., Y)); e = w - dx; H = np.where(e > 0, np.maximum(k * (.55 + .45 * ss(0, .07, e) - .32 * ss(.08, .16, e) + .28 * ss(.18, .34, e) * (.6 + .4 * np.cos(dx * 40))), .05), H)
    return (H / H.max()).astype(F)
def rope(n=256):
    """twisted cord, x along (tile), y across 0..1"""
    x = (np.arange(n) + .5) / n; X, Y = np.meshgrid(x, x); t = 2 * Y - 1; a = (X * 2 + t * .55) % 1; z = np.sqrt(np.maximum(1 - t * t, 0)); return (z * (.62 + .38 * np.sqrt(np.maximum(1 - (2 * a - 1) ** 2, 0))) * (1 + .06 * np.sin((X * 26 - t * 6) * 6.283))).astype(F)
_o = {}
def sample(nm, x, y, wrap=True):
    if nm not in _o: _o[nm] = np.load(f'{R}/out/bl/orn_{nm}.npy')
    A = _o[nm]; m, n = A.shape; u, v = np.asarray(x) * n - .5, np.asarray(y) * m - .5; i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64); a, b = u - i, v - j
    if wrap: f = lambda p, q: A[q % m, p % n]
    else: f = lambda p, q: A[np.clip(q, 0, m - 1), np.clip(p, 0, n - 1)]
    return (f(i, j) * (1 - a) + f(i + 1, j) * a) * (1 - b) + (f(i, j + 1) * (1 - a) + f(i + 1, j + 1) * a) * b
if __name__ == '__main__':
    for nm in sys.argv[1:] or ('shan', 'fish', 'scroll', 'dragon', 'meander', 'lotus', 'rope'): np.save(f'{R}/out/bl/orn_{nm}.npy', globals()[nm]()); print(nm, _o.get(nm) is None)
