"""Pattern plates for the palace, drawn once with numpy (16-bit PNG, R height, G gilding mask, B second mask; *_c = colour): cloud scrolls, thunder meander, painted beams, colonnade floor, silk, armour of the generals.
python palace_tex.py [name ...]"""
import sys, os, math, zlib, struct, numpy as np
R_ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R_ + '/blender'); OUT = R_ + '/out/bl/pal_tex_'; F = np.float32; pi = math.pi
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def save(nm, a):
    a = (np.clip(a[::-1], 0, 1) * 65535 + .5).astype('>u2'); h, w, c = a.shape; raw = b''.join(b'\0' + a[y].tobytes() for y in range(h)); k = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); open(OUT + nm + '.png', 'wb').write(b'\x89PNG\r\n\x1a\n' + k(b'IHDR', struct.pack('>IIBBBBB', w, h, 16, {1: 0, 3: 2}[c], 0, 0, 0)) + k(b'IDAT', zlib.compress(raw, 4)) + k(b'IEND', b'')); print(nm, w, h, flush=True)
class Cv:
    """periodic drawing plate, W×H metres, n pixels per metre; y up"""
    def __init__(s, W, H, n): s.W, s.H, s.n = W, H, n; s.w, s.h = round(W * n), round(H * n); s.Z = np.zeros((s.h, s.w), F); s.id = np.zeros((s.h, s.w), F)
    def grid(s): return np.meshgrid((np.arange(s.w) + .5) / s.n, (np.arange(s.h) + .5) / s.n)
    def stroke(s, P, r, hgt=1., ident=1.):
        """raised cord along the points P with radius r (scalar or per point)"""
        P = np.asarray(P, np.float64); r = np.broadcast_to(r, len(P)).astype(float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; m = max(int(L[-1] / max(r.min() * .4, .8 / s.n)), 2); q = np.linspace(0, L[-1], m); X, Y, Rr = np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1]), np.interp(q, L, r)
        for x, y, a in zip(X, Y, Rr):
            k = int(a * s.n) + 2; cx, cy = int(x * s.n), int(y * s.n); i = np.arange(cx - k, cx + k + 1); j = np.arange(cy - k, cy + k + 1); d = np.hypot(((i + .5) / s.n - x)[None], ((j + .5) / s.n - y)[:, None]) / a; v = (np.sqrt(np.clip(1 - d * d, 0, 1)) * hgt).astype(F); I = np.ix_(j % s.h, i % s.w); O = s.Z[I]; g = v > O; s.Z[I] = np.where(g, v, O); s.id[I] = np.where(g & (d < 1), ident, s.id[I])
    def curl(s, c, R, a0, turns=1.55, d=1, r=.05, tail=None, **k):
        """spiral from the outside in, optional tail leading into it"""
        t = np.linspace(0, 1, 70); a = a0 + d * t * turns * 2 * pi; q = R * (1 - .86 * t ** .85); P = np.c_[c[0] + np.cos(a) * q, c[1] + np.sin(a) * q]; w = r * (1 - .35 * t); s.stroke(P, w, **k); s.stroke([P[-1], P[-1] + 1e-4], r * 1.15, **k)
        if tail is not None: bez(s, P[0], P[0] - d * np.array([-math.sin(a0), math.cos(a0)]) * R * 1.1, tail[0], tail[1], r, .25 * r, **k)
    def cloud(s, c, R, fl=1, r=None, tail=None, **k):
        """scrolling cloud: an S-shaped stem that ends in two curls and throws off smaller ones"""
        r = r or R * .10; x, y = c; at = lambda q, a: q + 0.; f = fl
        A, B = np.array([x - f * R * .62, y + R * .10]), np.array([x + f * R * .58, y - R * .06]); ra, rb = R * .46, R * .36
        def curl(o, q, a, d, t, w): s.curl(o, q, a, t, d, w, **k); return o + q * np.array([math.cos(a), math.sin(a)]), -d * np.array([-math.sin(a), math.cos(a)])
        a1 = -pi / 2 if f > 0 else -pi / 2; p, tp = curl(A, ra, a1, -f, 1.6, r); q, tq = curl(B, rb, pi / 2, -f, 1.5, r * .9); bez(s, p, p + tp * R * .7, q + tq * R * .7, q, r, r * .9, **k)
        for (u, v, w, a, d, l) in ((-.05, .52, .22, pi * .9, f, (-.25, .02)), (.20, -.52, .20, -pi * .1, f, (.15, -.05)), (1.12, .34, .17, -pi * .5, -f, (.62, .10)), (-1.22, -.28, .16, pi * .5, -f, (-.70, -.30))): e, te = curl(np.array([x + f * u * R, y + v * R]), w * R, a if f > 0 else pi - a, d, 1.35, r * .7); g = np.array([x + f * l[0] * R, y + l[1] * R]); bez(s, g, g + (e - g) * .3, e + te * R * .25, e, r * .25, r * .7, **k)
        if tail is not None:
            for h, o in enumerate((0, .16, .30)): bez(s, (x + f * R * .75, y - R * (.40 + o * .3)), (x + f * R * (1.5 + o), y - R * (.75 + o)), (tail[0] - f * R * .9, tail[1] + R * (.35 - o)), (tail[0], tail[1] + o * R * .4), r * .7, r * .12, **k)
def bez(s, a, b, c, d, r0, r1, **k): t = np.linspace(0, 1, 60)[:, None]; a, b, c, d = map(np.asarray, (a, b, c, d)); P = a * (1 - t) ** 3 + 3 * b * t * (1 - t) ** 2 + 3 * c * t * t * (1 - t) + d * t ** 3; s.stroke(P, r0 + (r1 - r0) * t[:, 0], **k)
def rgb(z, g=0., b=0.): return np.stack([z, np.broadcast_to(g, z.shape), np.broadcast_to(b, z.shape)], -1).astype(F)
def scroll():
    """1×1 cell of carved cloud relief: overlapping curls that leave no ground, after the rolling clouds of stone reliefs and carved lacquer"""
    n = 1024; X, Y = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n); r = np.random.default_rng(5); C = []
    for R0, m in ((.17, 5), (.125, 9), (.09, 14), (.065, 20)):
        for _ in range(4000):
            if m == 0: break
            p = r.random(2); d = [np.hypot(*((p - q[:2] + .5) % 1 - .5)) - q[2] for q in C]
            if not C or min(d) > R0 * .42: C.append((*p, R0 * r.uniform(.9, 1.1))); m -= 1
    H = np.zeros((n, n), F) + .02; T = np.zeros((n, n), F) - 9; E = np.zeros((n, n), F)
    for i, (x, y, R) in enumerate(sorted(C, key=lambda c: -c[1])):
        dx, dy = (X - x + .5) % 1 - .5, (Y - y + .5) % 1 - .5; q = np.hypot(dx, dy * 1.12) / R; a = np.arctan2(dy, dx); d = 1 if r.random() < .5 else -1; m = q < 1; sp = q * 2.6 - d * a / (2 * pi) + r.random(); w = np.abs(sp % 1 - .5) * 2; gr = 1 - ss(.10, .42, 1 - w) * 1. ; ring = np.where(q > .80, ss(1., .93, q) * ss(.80, .87, q), 0); h = np.where(q > .80, ring, (1 - gr) * ss(0, .12, q) + (q < .12)) ; h = np.clip(h, 0, 1) ** .6 * (.75 + .25 * np.sqrt(np.clip(1 - q * q, 0, 1))) * .9 + .10; H = np.where(m, h, H); E = np.where(m, ss(.45, .75, h), E)
    save('scroll', rgb(H, E))
def lei():
    """thunder meander: interlocking square spirals, 1×1 = two mirrored keys"""
    n = 512; c = Cv(1, 1, n); r = .030; k = [(.04, .10), (.04, .90), (.44, .90), (.44, .22), (.16, .22), (.16, .74), (.32, .74), (.32, .38), (.25, .38)]
    for q in (0, 1): P = np.array(k); P = P if q == 0 else np.c_[1 - P[:, 0], 1 - P[:, 1]]; c.stroke(P, r)
    X, Y = c.grid(); z = np.minimum(c.Z * 1.6, 1); save('lei', rgb(z, ss(.3, .6, z)))
PAL = dict(az=(.030, .085, .235), az2=(.10, .22, .42), az3=(.34, .47, .60), gr=(.028, .150, .105), gr2=(.10, .30, .21), gr3=(.38, .54, .43), wh=(.72, .67, .56), rd=(.36, .045, .025), gd=(.62, .38, .12), bk=(.030, .025, .024), dk=(.09, .025, .016))
def lay(C, m, col): C += (np.array(PAL[col] if isinstance(col, str) else col, F) - C) * np.clip(m, 0, 1)[..., None]
def band(x, c, w, s=.006): return ss(w / 2 + s, w / 2 - s, np.abs(x - c))
def paint():
    """he-xi beam painting, 12.5 × 2 m: an azure and a green bay, each a cartouche between shaded chevrons; (R,G,B) colour + height/gold plate"""
    n = 240; c = Cv(12.5, 2, n); X, Y = c.grid(); yy = np.abs(Y - 1); C = np.zeros((*X.shape, 3), F); H = np.zeros_like(X); G = np.zeros_like(X)
    for b in range(2):
        x = X - 6.25 * b; m = (x >= 0) & (x < 6.25); A, B = (('az', 'az2', 'az3'), ('gr', 'gr2', 'gr3')) if b == 0 else (('gr', 'gr2', 'gr3'), ('az', 'az2', 'az3')); e = np.minimum(x, 6.25 - x); D = np.zeros_like(C) + np.array(PAL[A[0]], F); g = np.zeros_like(X); d = e - .42 * (1 - yy) ** 1. * 1.1                       # distance inwards from the pointed end of the cartouche
        for k, (lo, hi, col) in enumerate(((-9, -.95, B[0]), (-.95, -.86, 'gd'), (-.86, -.74, B[0]), (-.74, -.62, B[1]), (-.62, -.52, B[2]), (-.52, -.47, 'wh'), (-.47, -.10, 'rd'), (-.10, -.06, 'gd'), (-.06, .04, A[0]), (.04, .16, A[1]), (.16, .28, A[2]), (.28, .33, 'wh'), (.33, .37, 'gd'))): q = ss(lo - .008, lo + .008, d - .75) * ss(hi + .008, hi - .008, d - .75); lay(D, q, col); g = np.maximum(g, q * (col == 'gd'))
        for q0, q1, col in ((.80, .86, 'gd'), (.86, .93, A[2]), (.93, 1.1, 'rd')): q = ss(q0 - .006, q0 + .006, yy) * ss(q1 + .006, q1 - .006, yy); lay(D, q, col); g = np.maximum(g, q * (col == 'gd'))
        r = np.hypot(x - 3.125, Y - 1); C[m] = D[m]; G[m] = g[m]
    for b in range(2):
        s = Cv(12.5, 2, n); x0 = 6.25 * b; s.cloud((x0 + 3.125, 1.), .66, 1, r=.040); [s.cloud((x0 + 3.125 + q * 1.42, 1.), .40, q, r=.028) for q in (-1, 1)]; [s.cloud((x0 + 3.125 + q * .86, 1. + p * .52), .17, q * p, r=.016) for q in (-1, 1) for p in (-1, 1)]; [s.curl((x0 + e, 1 + q * .30), .20, pi / 2 * q, 1.4, q, .022) for e in (.45, 5.80) for q in (-1, 1)]; z = s.Z; lay(C, ss(.25, .5, z), 'gd'); G = np.maximum(G, ss(.25, .5, z)); H = np.maximum(H, z)
    H = np.maximum(H, G * .7); save('paint_c', C ** (1 / 2.2)); save('paint', rgb(H, G))
def bracket():
    """dougong band, 2 × 1 (two clusters): blocks and stepped arms, painted and edged"""
    n = 700; c = Cv(2, 1, n); X, Y = c.grid(); C = np.zeros((*X.shape, 3), F) + np.array((.035, .012, .009), F); H = np.zeros_like(X); G = np.zeros_like(X)
    def box(x0, x1, y0, y1, h, a, cut=0.):
        nonlocal H, G
        for w in (0, 2, -2): xx = X + w; d = np.minimum(np.minimum(xx - x0 - cut * np.maximum(0, (y0 + y1) / 2 - Y), x1 - xx - cut * np.maximum(0, (y0 + y1) / 2 - Y)), np.minimum(Y - y0, y1 - Y)); m = ss(-.002, .002, d) * (H < h); C[...] = C + (np.array(PAL[a], F) - C) * m[..., None]; e = m * ss(.022, .016, d) * ss(.004, .008, d); lay(C, m * ss(.030, .024, d) * .8, a + '3' if a + '3' in PAL else 'wh'); lay(C, e, 'gd'); G = np.maximum(G * (1 - m), e); H = np.where(m > .5, h - .10 * ss(.02, 0, d), H)
    for k in range(2):
        x = .5 + k; A, B = ('az', 'gr') if k == 0 else ('gr', 'az')
        for t in range(3): y = .10 + t * .30; w = .15 + t * .13; box(x - w, x + w, y, y + .13, .45 + .2 * t, A, .55); [box(x + q * w * .86 - .055, x + q * w * .86 + .055, y + .14, y + .25, .52 + .2 * t, B, .35) for q in (-1, 0, 1)]
        box(x - .05, x + .05, .02, .96, .95, B)
    box(-.1, 2.1, .965, 1.05, 1., 'rd'); save('bracket_c', C ** (1 / 2.2)); save('bracket', rgb(H, G))
def colf():
    """one bay (72 × 24 m) of the colonnade floor: dark polished stone, pale aisles under the pillars, brass inlay, lotus medallion; R inlay, G pale stone, B slab id"""
    n = 56; c = Cv(72, 24, n); X, Y = c.grid(); x = X - 36; y = Y - 12; ax = np.abs(x); r, a = np.hypot(x, y), np.arctan2(y, x); ln = lambda d, w: ss(w + .02, w - .02, np.abs(d)); g = np.zeros_like(X)
    for q, w in ((11.4, .11), (18.6, .11), (26.4, .11), (33.6, .11), (10.7, .045), (19.3, .045)): g = np.maximum(g, ln(ax - q, w))
    pt, p2 = 3.0 + 1.55 * np.abs(np.cos(a * 4)) ** .6, 2.0 + 1.2 * np.abs(np.sin(a * 4)) ** .7
    for d, w in ((r - 5.6, .10), (r - 5.15, .04), (r - pt, .06), (r - p2, .05), (r - .9, .08)): g = np.maximum(g, ln(d, w) * (r < 5.8))
    g = np.maximum(g, ss(.42, .38, r)); g = np.maximum(g, ln(ax + np.abs(y) - 8.9, .06) * (r > 5.6) * (ax < 10.7)); s = Cv(72, 24, n); [s.cloud((36 + q * 7.9, 12 + p * 7.6), 1.35, q, r=.10) for q in (-1, 1) for p in (-1, 1)]; g = np.maximum(g, ss(.3, .5, s.Z))
    u = np.abs((X * 1.0) % 1 - .5); L = np.zeros_like(X)
    for x0 in (-11.05, 11.05, -18.95, 18.95): f = ((Y / .62) % 1, (x - x0) / .42 + .5); m = np.abs(x - x0) < .20; fx, fy = np.abs(f[0] - .5), np.abs(f[1] - .5); q = np.maximum(fx, fy); L = np.maximum(L, m * (((q * 5) % 1) > .5))
    pc = np.hypot(np.minimum(np.abs(ax - 15), np.abs(ax - 30)), np.minimum(Y, 24 - Y)); g = np.maximum(g, np.maximum(ln(pc - 4.3, .09), ln(pc - 4.75, .035))); g = np.maximum(g, L * .9); pale = np.maximum(((ax > 11.4) & (ax < 18.6)) | ((ax > 26.4) & (ax < 33.6)), (r < pt) & (r > p2)).astype(F); rnd = np.random.default_rng(3).random((8, 24)).astype(F); sl = rnd[(Y / 3).astype(int) % 8, (X / 3).astype(int) % 24]; save('colf', rgb(g, pale, sl))
def silk():
    """great banner 1 × 3: border of running clouds, three medallions with a coiled cloud-dragon and flames; R height, G gold thread"""
    c = Cv(1, 3, 640); X, Y = c.grid(); x = np.abs(X - .5); g = np.maximum(band(x, .37, .012, .002), band(x, .47, .010, .002)); s = Cv(1, 3, 640); [s.cloud((.5 + q * .42, .10 + k * .20), .040, q * (1 if k % 2 else -1), r=.0055) for q in (-1, 1) for k in range(15)]
    for k in range(3):
        y = .5 + k; r = np.hypot(X - .5, Y - y); g = np.maximum(g, np.maximum(band(r, .285, .010, .002), band(r, .262, .004, .002))); t = np.linspace(0, 1, 200); a = 2.2 + t * 2 * pi * 1.45; q = .20 - .125 * t + .018 * np.sin(t * 40); s.stroke(np.c_[.5 + np.cos(a) * q, y + np.sin(a) * q], .024 * np.sin(np.clip(t * 1.1 + .12, 0, 1) * pi) ** .6 + .004); [s.curl((.5 + math.cos(b) * .225, y + math.sin(b) * .225), .026, b, 1.3, 1, .005) for b in np.arange(9) * 2 * pi / 9]; s.cloud((.5, y - .02), .05, 1, r=.007)
        for q in (-1, 1): s.cloud((.5 + q * .20, y + .5), .075, q, r=.008, tail=(.5 - q * .12, y + .47))
    z = np.maximum(s.Z, g * .8); save('silk', rgb(z, ss(.2, .45, z)))
def general():
    """armour of the heavenly generals, unrolled: x = angle, y = height 0..1; R relief, G gilding, B lamellar mask"""
    W, H = 3072, 3072; X, Y = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H); a = (X - .5) * 2 * pi; y = Y; plate = np.maximum((y > .505) & (y < .735), (y > .285) & (y < .455)).astype(F); k = np.where(y < .48, 60, 50); v = y * 62; u = (X * k + .5 * (np.floor(v) % 2)); f = np.stack([u % 1 - .5, v % 1 - .62]); s = np.hypot(f[0], f[1] * .9); sh = ss(.62, .50, s) * (.55 + .45 * ss(-.4, .6, -f[1])); h = np.full_like(X, .75); h = h + (sh - h) * plate; g = plate * ss(.40, .47, s) * ss(.60, .52, s); fold = .5 + .5 * np.sin(a * 22 + np.sin(y * 14) * 1.5); sk = y < .285; h = np.where(sk, .35 + .6 * fold, h); hem = (y > .03) & (y < .085); c = Cv(12, 1, 256); [c.cloud((q + .5, .42), .30, 1 if q % 2 else -1, r=.045) for q in range(12)]; iy = np.clip(((y - .03) / .055 * 256).astype(int), 0, 255); ix = (X * 3072).astype(int) % 3072; z = c.Z[iy, ix]; h = np.where(hem, .4 + .6 * z, h); g = np.where(hem, ss(.25, .5, z), g)
    for p, w in ((.497, .012), (.283, .006), (.458, .006), (.09, .005), (.738, .007), (.03, .004)): b = ss(w, w * .7, np.abs(y - p)); g = np.maximum(g, b); h = np.maximum(h, b)
    hl = y > .862; g = np.where(hl, 1, g); h = np.where(hl, .55 + .45 * (((a * 2.6) % 1) > .4), h); save('general', rgb(h.astype(F), g.astype(F), plate))
def scale():
    """overlapping dragon scales, 2 rows × 2: R relief, G worn crown of each scale"""
    n = 256; X, Y = np.meshgrid((np.arange(n) + .5) / n * 2, (np.arange(n) + .5) / n * 2); H = np.zeros((n, n), F); K = np.zeros((n, n), F)
    for r in range(-1, 4):
        for q in range(-1, 4): x, y = X - (q + .5 + .5 * (r % 2)), Y - (r + .0); d = np.hypot(x * 1.0, (y - .0) * .82) / .70; ins = d < 1; h = (.35 + .65 * ss(-.7, .75, -(y))) * np.sqrt(np.clip(1 - d ** 6, 0, 1)) + .10 * (np.abs(((np.arctan2(x, y + 1.1) * 14) % 1) - .5)) * ins; top = ins & (y < .62); H = np.where(top, np.maximum(h, 0), H); K = np.where(top, ss(.55, .95, d) * ss(.3, -.4, y), K)
    save('scale', rgb(H, K))
ALL = dict(scroll=scroll, lei=lei, paint=paint, bracket=bracket, colf=colf, silk=silk, general=general, scale=scale)
if __name__ == '__main__':
    for k in (sys.argv[1:] or ALL): ALL[k]()
