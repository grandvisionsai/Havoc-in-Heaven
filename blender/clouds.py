"""Cumulus built like real ones: billow on billow on billow, meshed into OpenVDB. clouds.py -- <name> ; workers split the volume into slabs"""
import sys, os, time, subprocess, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/blender')
from sculpt import *
import sculpt as SC
T = 7200.; _h0 = SC._h; PXY = [0, 0]
def _hp(i, j, k, s): return _h0(i % PXY[0] if PXY[0] else i, j % PXY[0] if PXY[0] else j, k, s)
SC._h = _hp
def pc(x, y, z, c, s): n = round(T / c); PXY[0] = n; r = cells(x * n / T, y * n / T, z * n / T, s); PXY[0] = 0; return r
def pf(x, y, z, c, o, s):
    n = round(T / c); a, t, m = 1., 0., 0.
    for i in range(o): PXY[0] = n; t = t + a * noise(x * n / T, y * n / T, z * n / T + i * 5.3, s + i); m += a; a *= .5; n *= 2
    PXY[0] = 0; return t / m
DEF = {  # name: lo, hi (m, z up), voxel, seed, options
  'sea': ((-3600, -5200, -330), (3600, 3200, 1180), 13.5, 3, dict(deck=0., tower=1.)),
  'sea2': ((-3600, -3600, -300), (3600, 3600, 1080), 12., 3, dict(per=1, tower=1.)),
  'deck': ((-3600, -3600, -300), (3600, 3600, 520), 12., 17, dict(per=1, tower=.16)),
  'sea3': ((-3600, -3600, -300), (3600, 3600, 1150), 10., 5, dict(towers=(9, 1100, (330, 980), (250, 430)))),
  'near': ((-420, -420, -170), (420, 420, 150), 3.2, 9, dict(deck=0., tower=0., scale=.22)),
}
def height(x, y, o, s):
    k = o.get('scale', 1.); x, y = x / k, y / k; z0 = np.zeros_like(x); f1, _, i = cells(x / 900, y / 900, z0, s); h = np.sqrt(np.maximum(1 - (f1 / .95) ** 2, 0)) * 150 * (.5 + i); f1, _, i = cells(x / 330 + 3, y / 330, z0, s + 7); h += np.sqrt(np.maximum(1 - (f1 / .9) ** 2, 0)) * 85 * (.4 + i); h += (fbm(x / 1500, y / 1500, z0, 3, s + 11) - .5) * 260
    if o.get('tower'):
        f1, _, i = cells(x / 1900 + 1.7, y / 1900 + .4, z0, s + 23); t = ss(.62, .10, f1) * ss(.45, .75, i) * ss(700, 1700, L(x, y)); h += t * 560 * (.55 + .7 * fbm(x / 420, y / 420, z0, 3, s + 31))
    return h * k
def heightp(x, y, o, s):
    z0 = np.zeros_like(x); f1, _, i = pc(x, y, z0, 900, s); h = np.sqrt(np.maximum(1 - (f1 / .95) ** 2, 0)) * 150 * (.5 + i); f1, _, i = pc(x + 800, y, z0, 327.3, s + 7); h += np.sqrt(np.maximum(1 - (f1 / .9) ** 2, 0)) * 85 * (.4 + i); h += (pf(x, y, z0, 1440, 3, s + 11) - .5) * 260
    f1, _, i = pc(x + 2100, y + 400, z0, 1800, s + 23); t = ss(.62, .10, f1) * ss(.45, .75, i) * ss(300, 900, np.abs(x)); return h + t * 560 * o['tower'] * (.55 + .7 * pf(x, y, z0, 400, 3, s + 31))
def densp(p, o, s):
    x, y, z = p; d = z - heightp(x, y, o, s); d = np.where(d > 0, d * .72, d); out = np.zeros_like(d); i = np.nonzero((d < 190) & (d > -260))[0]; q = (x[i], y[i], z[i]); e = d[i]
    for c, a in ((211.8, 88), (92.3, 42), (40.9, 20)): f1, _, _ = pc(*q, c, s + int(c)); e -= (np.sqrt(np.maximum(1 - (f1 / .92) ** 2, 0)) - .45) * a
    e += (pf(*q, 60, 3, s + 5) - .5) * 26; out[i] = np.clip(-e / 26, 0, 1) ** .8; out[d <= -260] = 1.; return out * ss(-300, -170, z)
# ---- sea3: domes grow into each other (no cliffs where two billows meet) and cauliflower towers built from stacked spheres; tiles without seams
def domes(x, y, z, c, s, k=.95, lo=.4, flat=False):
    """union of round heads: highest of all neighbouring domes, each with its own size"""
    n = round(T / c); x, y, z = x * n / T, y * n / T, z * n / T; X, Y, Z = [np.floor(t).astype(np.int64) for t in (x, y, z)]; m = np.zeros(x.shape, F)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for e in ((0,) if flat else (-1, 0, 1)):
                i, j, q = X + a, Y + b, Z + e; i0, j0 = i % n, j % n; d2 = (i + _h0(i0, j0, q, s) - x) ** 2 + (j + _h0(i0, j0, q, s + 1) - y) ** 2 + (0. if flat else (q + _h0(i0, j0, q, s + 2) - z) ** 2); w = lo + (1 - lo) * _h0(i0, j0, q, s + 3); r = k * (.72 + .28 * w); m = np.maximum(m, np.sqrt(np.maximum(1 - d2 / (r * r), 0)) * w)
    return m.astype(F)
def stacks(seed, n, keep, H, R):
    g = np.random.default_rng(seed); S = []
    for _ in range(n):
        while 1:
            x0, y0 = g.uniform(-T / 2, T / 2, 2)
            if np.hypot(x0, y0) > keep: break
        h, r0 = g.uniform(*H), g.uniform(*R); y = -120.; lx, ly = g.normal(0, .16, 2)
        while y < h:
            f = (y + 120) / (h + 120); r = r0 * (1.02 - .50 * f + .26 * f ** 5) * g.uniform(.85, 1.1); cx, cy = x0 + lx * y + g.normal(0, .2) * r, y0 + ly * y + g.normal(0, .2) * r; S.append((cx, cy, y, r * .80))
            for _ in range(7): a, e = g.uniform(0, 6.28), g.uniform(-.3, .8); S.append((cx + np.cos(a) * np.cos(e) * r * .86, cy + np.sin(a) * np.cos(e) * r * .86, y + np.sin(e) * r * .7, r * g.uniform(.28, .58)))
            y += r * .60
    return np.array(S, F)
_S3 = {}
def dens3(p, o, s):
    x, y, z = p; z0 = np.zeros_like(x); h = domes(x, y, z0, 1200, s, lo=.25, flat=True) * 230 + domes(x + 77, y, z0, 480, s + 7, lo=.3, flat=True) * 150 + domes(x, y + 31, z0, 211.8, s + 9, lo=.3, flat=True) * 62 + (pf(x, y, z0, 1440, 3, s + 11) - .5) * 300 - 150; d = (z - h) * .74
    if s not in _S3: _S3[s] = stacks(s + 40, *o['towers'])
    for cx, cy, cz, r in _S3[s]:
        dx = np.abs(x - cx); dx = np.minimum(dx, T - dx)
        if dx.min() > r + 220: continue
        dy = np.abs(y - cy); dy = np.minimum(dy, T - dy); d = smin(d, L(dx, dy, z - cz) - r, 90.)
    out = np.zeros_like(d); i = np.nonzero((d < 150) & (d > -260))[0]; q = [x[i], y[i], z[i]]; w = [(pf(*q, 360, 2, s + 60 + k) - .5) * 90 for k in range(3)]; q = [a + b for a, b in zip(q, w)]; e = d[i]
    for c, a in ((205.7, 92), (94.7, 46), (42.4, 23), (22., 11)): e -= (domes(*q, c, s + int(c), .98, .55) - .42) * a
    e += (pf(*q, 45, 3, s + 5) - .5) * 16; out[i] = np.clip(-e / 20, 0, 1) ** .8; out[d <= -260] = 1.; return out * ss(-300, -190, z)
def dens(p, o, s):
    if o.get('towers'): return dens3(p, o, s)
    if o.get('per'): return densp(p, o, s)
    x, y, z = p; k = o.get('scale', 1.); d = z - height(x, y, o, s); d = np.where(d > 0, d * .72, d); u, v, w = x / k, y / k, z / k; near = d < 190 * k; out = np.zeros_like(d)
    i = np.nonzero(near & (d > -260 * k))[0]; q = (u[i], v[i], w[i]); e = d[i] / k; amp = 1.
    for c, a in ((210, 88), (92, 42), (41, 20), (19, 9.5)):
        f1, _, _ = cells(q[0] / c, q[1] / c, q[2] / c, s + int(c)); e -= (np.sqrt(np.maximum(1 - (f1 / .92) ** 2, 0)) - .45) * a
        if c / 1. < o['h'] / k * 1.3: break
    e += (fbm(q[0] / 60, q[1] / 60, q[2] / 60, 3, s + 5) - .5) * 26; out[i] = np.clip(-e / 26, 0, 1) ** .8; out[d <= -260 * k] = 1.; return out * ss(-330 * k, -200 * k, z)
def slab(nm, a, n):
    lo, hi, h, s, o = DEF[nm]; o = dict(o, h=h); N = [int((hi[i] - lo[i]) / h) for i in range(3)]; xs = np.array_split(np.arange(N[0]), n)[a]; X, Y, Z = np.meshgrid(xs * h + lo[0], np.arange(N[1]) * h + lo[1], np.arange(N[2]) * h + lo[2], indexing='ij'); D = np.concatenate([dens([q.astype(F) for q in (x.ravel(), y.ravel(), z.ravel())], o, s) for x, y, z in zip(X, Y, Z)]).reshape(X.shape); np.save(f'{R}/out/bl/_{nm}_{a}.npy', D.astype(np.float16))
def make(nm, n=20):
    import openvdb as vdb; f = f'{R}/out/bl/{nm}.vdb'; t = time.time(); lo, hi, h, *_ = DEF[nm]; env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1'); exe = os.path.join(sys.prefix, 'bin', 'python.exe') if os.path.exists(os.path.join(sys.prefix, 'bin', 'python.exe')) else sys.executable
    P = [subprocess.Popen([exe, '-B', os.path.abspath(__file__), 'slab', nm, str(a), str(n)], env=env) for a in range(n)]; [p.wait() for p in P]; D = np.concatenate([np.load(f'{R}/out/bl/_{nm}_{a}.npy') for a in range(n)]).astype(np.float32); [os.remove(f'{R}/out/bl/_{nm}_{a}.npy') for a in range(n)]
    G = vdb.FloatGrid(0.); G.name = 'density'; G.copyFromArray(D, tolerance=.004); G.gridClass = vdb.GridClass.FOG_VOLUME; G.transform = vdb.createLinearTransform([[h, 0, 0, 0], [0, h, 0, 0], [0, 0, h, 0], [*lo, 1]]); vdb.write(f, grids=[G]); print('cloud', nm, D.shape, 'filled %.2f' % (D > .01).mean(), '%.0f MB' % (os.path.getsize(f) / 1e6), round(time.time() - t, 1), 's')
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'slab': slab(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    else: make(sys.argv[-1])
