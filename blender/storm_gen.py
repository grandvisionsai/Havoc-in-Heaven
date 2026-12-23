"""The throat of the storm he climbs through (film 43 - 45 s): storm_gen.py -> out/bl/sto_shaft.vdb, film axes (y up, metres). Workers split the height."""
import sys, os, time, subprocess, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/blender')
from sculpt import *
import sculpt as SC
LO, HI, H = (-430., -760., -430.), (430., 560., 430.), 4.6
def dome(f, k): return np.sqrt(np.maximum(1 - (f / k) ** 2, 0))
def heads(x, y, z, c, s, k=.98, lo=.45):
    """union of round billow heads of different size"""
    x, y, z = x / c, y / c, z / c; X, Y, Z = [np.floor(t).astype(np.int64) for t in (x, y, z)]; m = np.zeros(x.shape, F)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for e in (-1, 0, 1): i, j, q = X + a, Y + b, Z + e; w = lo + (1 - lo) * SC._h(i, j, q, s + 3); r = k * (.72 + .28 * w); m = np.maximum(m, np.sqrt(np.maximum(1 - ((i + SC._h(i, j, q, s) - x) ** 2 + (j + SC._h(i, j, q, s + 1) - y) ** 2 + (q + SC._h(i, j, q, s + 2) - z) ** 2) / (r * r), 0)) * w)
    return m.astype(F)
def dens(x, y, z):
    a = np.arctan2(z, x); w = [(fbm(x / 210 + s, y / 210, z / 210, 3, 40) - .5) * 95 for s in (0, 9, 17)]; X, Y, Z = x + w[0], y + w[1], z + w[2]; r = L(X - 22 * np.sin(y / 260.), Z - 22 * np.cos(y / 190.)); r0 = 128 + 26 * np.sin(y / 118. + 2 * np.sin(y / 300.)) + 20 * np.sin(a * 2 + y / 95.) + 14 * np.sin(a * 3 - y / 70. + 1.) + 330 * ss(120, 440, y) ** 1.5
    top = 330 + 210 * (fbm(x / 260, z / 260, x * 0, 3, 77) - .5) + 60 * ss(150, 420, L(x, z)); d = np.maximum(r0 - r, (y - top) * .8); out = np.zeros_like(x); i = np.flatnonzero(d < 105); q = (X[i], Y[i], Z[i]); e = d[i]
    for c, amp, s in ((150., 74., 3), (68., 36., 5), (31., 17., 8), (14.5, 8., 13)): e -= (heads(q[0], q[1], q[2], c, s) - .42) * amp
    e += (fbm(q[0] / 22, q[1] / 22, q[2] / 22, 3, 21) - .5) * 12; out[i] = np.clip(-e / 11, 0, 1) ** .8
    r1 = L(x, z); return out * ss(430, 385, r1) * ss(-760, -700, y) * ss(38, 58, r1 + 90 * ss(-430, -620, y))
def slab(k, n):
    N = [int((HI[i] - LO[i]) / H) for i in range(3)]; ys = np.array_split(np.arange(N[1]), n)[k]; X, Y, Z = np.meshgrid(np.arange(N[0]) * H + LO[0], ys * H + LO[1], np.arange(N[2]) * H + LO[2], indexing='ij'); np.save(f'{R}/out/bl/_sto_{k}.npy', dens(*[q.astype(F).ravel() for q in (X, Y, Z)]).reshape(X.shape).astype(np.float16))
# ---- ring of thunderheads around the leap, open towards the sun (film -z)
B2, H2 = ((-16000., -900., -17500.), (16000., 6200., 10000.)), 36.
def ring():
    """every thunderhead is a cluster of turrets: many short ones round a few tall ones, each a stack of shrinking heads that leans with the wind"""
    g = np.random.default_rng(12); S = []
    for az, dist, h, r0 in ((-.36, 12800, 3900, 1500), (-.58, 10600, 4900, 1900), (-.90, 12000, 5400, 2300), (-1.28, 9800, 3900, 1700), (-1.78, 9400, 4600, 1900), (.40, 13600, 3000, 1300), (.66, 11400, 5200, 2100), (1.0, 11000, 4000, 1800), (1.38, 11400, 5000, 2000), (1.92, 9000, 3900, 1700), (-.17, 15200, 1500, 900), (.15, 15600, 1200, 900), (-.47, 7600, 1250, 700), (.52, 8200, 1500, 800), (2.6, 7900, 3300, 1500), (-2.5, 7800, 3700, 1600)):
        x0, z0 = np.sin(az) * dist, -np.cos(az) * dist; nt = int(9 + r0 / 160)
        for i in range(nt):
            q = (i / nt) ** .7; a = i * 2.399 + g.uniform(0, .8); X, Z = x0 + np.cos(a) * r0 * 1.15 * q, z0 + np.sin(a) * r0 * 1.15 * q; hh = h * (1 - .72 * q ** .8) * g.uniform(.78, 1.12); r1 = r0 * g.uniform(.30, .50) * (1.15 - .4 * q); y = -700.; lx, lz = g.normal(.10, .07), g.normal(0, .06)
            while y < hh:
                f = (y + 700) / (hh + 700); r = r1 * (1.12 - .55 * f + .22 * f ** 5) * g.uniform(.82, 1.15); cx, cz = X + lx * (y + 700) + g.normal(0, .26) * r, Z + lz * (y + 700) + g.normal(0, .26) * r; S.append((cx, y, cz, r))
                for _ in range(3): b, e = g.uniform(0, 6.28), g.uniform(-.2, .9); S.append((cx + np.cos(b) * np.cos(e) * r * .9, y + np.sin(e) * r * .75, cz + np.sin(b) * np.cos(e) * r * .9, r * g.uniform(.30, .55)))
                y += r * .66
    return np.array(S, F)
_R = [None]
def rdens(p):
    if _R[0] is None: _R[0] = ring()
    x, y, z = p; n = x.shape; d = np.full(n, 9e3, F); out = np.zeros_like(x); yy = float(y.flat[0]); X = x.reshape(-1); Z = z.reshape(-1)
    nx, nz = [int((B2[1][i] - B2[0][i]) / H2) for i in (0, 2)]; D = d.reshape(nx, nz); ax = np.arange(nx) * H2 + B2[0][0]; az = np.arange(nz) * H2 + B2[0][2]
    for cx, cy, cz, r in _R[0]:
        R_ = r + 520
        if abs(yy - cy) > R_: continue
        i0, i1 = np.searchsorted(ax, (cx - R_, cx + R_)); j0, j1 = np.searchsorted(az, (cz - R_, cz + R_))
        if i1 > i0 and j1 > j0: D[i0:i1, j0:j1] = smin(D[i0:i1, j0:j1], (np.sqrt((ax[i0:i1, None] - cx) ** 2 + (yy - cy) ** 2 + (az[None, j0:j1] - cz) ** 2) - r).astype(F), 130.)
    d = D.reshape(-1); k = np.nonzero(d < 480)[0]; o = np.zeros(len(d), F)
    if len(k):
        q = [X[k], np.full(len(k), yy, F), Z[k]]; w = [(fbm(q[0] / 900 + a, q[1] / 900, q[2] / 900, 3, 40) - .5) * 300 for a in (0, 9, 17)]; q = [a + b for a, b in zip(q, w)]; e = d[k]
        for c, a in ((760, 330), (350, 175), (165, 88), (82, 44)): e -= (heads(q[0], q[1], q[2], c, int(c)) - .42) * a
        e += (fbm(q[0] / 170, q[1] / 170, q[2] / 170, 3, 15) - .5) * 70; o[k] = np.clip(-e / 60, 0, 1) ** .8
    return (o * ss(-900, -500, yy) * ss(16000, 14600, np.abs(X)) * ss(10000, 8800, Z) * ss(-17500, -16600, Z)).reshape(n)
def slab2(k, n):
    (lo, hi) = B2; N = [int((hi[i] - lo[i]) / H2) for i in range(3)]; ys = np.array_split(np.arange(N[1]), n)[k]; X, Z = np.meshgrid(np.arange(N[0]) * H2 + lo[0], np.arange(N[2]) * H2 + lo[2], indexing='ij'); np.save(f'{R}/out/bl/_sto_{k}.npy', np.stack([rdens([q.astype(F).ravel() for q in (X, np.full_like(X, j * H2 + lo[1]), Z)]).reshape(X.shape) for j in ys], 1).astype(np.float16))
def run(job, n, lo, h, f):
    import openvdb as vdb; t = time.time(); env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1'); P = [subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), job, str(k), str(n)], env=env) for k in range(n)]; [p.wait() for p in P]; D = np.concatenate([np.load(f'{R}/out/bl/_sto_{k}.npy') for k in range(n)], 1).astype(np.float32); [os.remove(f'{R}/out/bl/_sto_{k}.npy') for k in range(n)]
    G = vdb.FloatGrid(0.); G.name = 'density'; G.copyFromArray(D, tolerance=.004); G.gridClass = vdb.GridClass.FOG_VOLUME; G.transform = vdb.createLinearTransform([[h, 0, 0, 0], [0, h, 0, 0], [0, 0, h, 0], [*lo, 1]]); vdb.write(f'{R}/out/bl/{f}.vdb', grids=[G]); print(f, D.shape, 'filled %.2f' % (D > .01).mean(), '%.0f MB' % (os.path.getsize(f'{R}/out/bl/{f}.vdb') / 1e6), round(time.time() - t, 1), 's')
if __name__ == '__main__':
    if len(sys.argv) > 2: (slab if sys.argv[1] == 'shaft' else slab2)(int(sys.argv[2]), int(sys.argv[3])); sys.exit()
    run('shaft', 16, LO, H, 'sto_shaft') if sys.argv[1] == 'shaft' else run('ring', 18, B2[0], H2, 'sto_ring')
