"""Large forms of the cumulus world as soft distance fields; the fine billows are added by the shader in cumulus_bake.py, so their detail is unlimited.
cumulus_gen.py ring|sea  -> out/bl/cu_<name>.vdb   value v = .5 + depth / (2 W) clipped to 0..1 (surface at .5), W metres
ring: same thunderheads as storm_gen.ring (film axes, y up)   sea: same deck as clouds.sea3 (z up, tiles of 7200 m)"""
import sys, os, time, subprocess, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/blender')
import storm_gen as G, clouds as C
from sculpt import *
F = np.float32
WR, HR = 260., 30.           # ring: half band, voxel
WS, HS = 90., 11.25          # sea (7200 / 11.25 = 640: tiles fit)
SLO, SHI = (-3600., -3600., -300.), (3600., 3600., 1200.)
BLO, BHI = G.B2
_S = [None]
def ring_layer(yy, X, Z, nx, nz):
    if _S[0] is None: _S[0] = G.ring()
    D = np.full((nx, nz), 9e3, F); ax = np.arange(nx) * HR + BLO[0]; az = np.arange(nz) * HR + BLO[2]
    for cx, cy, cz, r in _S[0]:
        q = r + 620
        if abs(yy - cy) > q: continue
        i0, i1 = np.searchsorted(ax, (cx - q, cx + q)); j0, j1 = np.searchsorted(az, (cz - q, cz + q))
        if i1 > i0 and j1 > j0: D[i0:i1, j0:j1] = smin(D[i0:i1, j0:j1], (np.sqrt((ax[i0:i1, None] - cx) ** 2 + (yy - cy) ** 2 + (az[None, j0:j1] - cz) ** 2) - r).astype(F), 110.)
    d = D.ravel(); k = np.nonzero(d < 620)[0]; o = np.zeros(len(d), F)
    if len(k):
        q = [X[k], np.full(len(k), yy, F), Z[k]]; w = [(fbm(q[0] / 900 + a, q[1] / 900, q[2] / 900, 3, 40) - .5) * 300 for a in (0, 9, 17)]; q = [a + b for a, b in zip(q, w)]; e = d[k]; deep = e < -900; m = ~deep; q = [a[m] for a in q]; f = e[m]
        for c, a in ((760, 340), (350, 185), (165, 92)): f -= (G.heads(q[0], q[1], q[2], c, int(c)) - .42) * a
        e[m] = f; o[k] = np.clip(.5 - e / (2 * WR), 0, 1)
    return (o * ss(-900, -500, yy) * ss(16000, 14600, np.abs(X)) * ss(10000, 8800, Z) * ss(-17500, -16600, Z)).reshape(nx, nz)
def ring_slab(k, n):
    N = [int((BHI[i] - BLO[i]) / HR) for i in range(3)]; ys = np.arange(N[1])[k::n]; X, Z = [q.ravel().astype(F) for q in np.meshgrid(np.arange(N[0]) * HR + BLO[0], np.arange(N[2]) * HR + BLO[2], indexing='ij')]
    for j in ys: np.save(f'{R}/out/bl/_cu_{j}.npy', ring_layer(float(j * HR + BLO[1]), X, Z, N[0], N[2]).astype(np.float16))
def sea_layer(z0, X, Y):
    o_ = dict(towers=(9, 1100, (330, 980), (250, 430))); s = 5; z = np.full_like(X, z0); O = np.zeros_like(X); h = C.domes(X, Y, X * 0, 1200, s, lo=.25, flat=True) * 230 + C.domes(X + 77, Y, X * 0, 480, s + 7, lo=.3, flat=True) * 150 + C.domes(X, Y + 31, X * 0, 211.8, s + 9, lo=.3, flat=True) * 62 + (C.pf(X, Y, X * 0, 1440, 3, s + 11) - .5) * 300 - 150; d = (z - h) * .74
    if s not in C._S3: C._S3[s] = C.stacks(s + 40, *o_['towers'])
    for cx, cy, cz, r in C._S3[s]:
        if abs(z0 - cz) > r + 260: continue
        dx = np.abs(X - cx); dx = np.minimum(dx, C.T - dx); dy = np.abs(Y - cy); dy = np.minimum(dy, C.T - dy); m = np.nonzero(np.maximum(dx, dy) < r + 260)[0]; d[m] = smin(d[m], L(dx[m], dy[m], z0 - cz) - r, 70.)
    i = np.nonzero((d < 230) & (d > -330))[0]; q = [X[i], Y[i], z[i]]; w = [(C.pf(*q, 360, 2, s + 60 + k) - .5) * 90 for k in range(3)]; q = [a + b for a, b in zip(q, w)]; e = d[i]
    for c, a in ((205.7, 96), (94.7, 50)): e -= (C.domes(*q, c, s + int(c), .98, .55) - .42) * a
    O[i] = np.clip(.5 - e / (2 * WS), 0, 1); O[d <= -330] = 1.; return O * ss(-300, -190, z0)
def sea_slab(k, n):
    m = int(round((SHI[0] - SLO[0]) / HS)); X, Y = [q.ravel().astype(F) for q in np.meshgrid(np.arange(m) * HS + SLO[0], np.arange(m) * HS + SLO[1], indexing='ij')]
    for j in np.arange(int((SHI[2] - SLO[2]) / HS))[k::n]: np.save(f'{R}/out/bl/_cu_{j}.npy', sea_layer(float(j * HS + SLO[2]), X, Y).reshape(m, m).astype(np.float16))
def run(job, n):
    import openvdb as vdb; t = time.time(); env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1'); P = [subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), job, str(k), str(n)], env=env) for k in range(n)]; e = [p.wait() for p in P]; assert not any(e), e
    ring = job == 'ring'; h, lo = (HR, BLO) if ring else (HS, SLO); nl = int((BHI[1] - BLO[1]) / HR) if ring else int((SHI[2] - SLO[2]) / HS); g = vdb.FloatGrid(0.); g.name = 'density'; B = 8
    for a in range(0, nl, B):          # block by block: the full array would not fit next to a render
        A = np.stack([np.load(f'{R}/out/bl/_cu_{j}.npy') for j in range(a, min(a + B, nl))], 1 if ring else 2).astype(F); g.copyFromArray(A, ijk=(0, a, 0) if ring else (0, 0, a), tolerance=.002)
    [os.remove(f'{R}/out/bl/_cu_{j}.npy') for j in range(nl)]; g.gridClass = vdb.GridClass.FOG_VOLUME; g.saveFloatAsHalf = True; g.transform = vdb.createLinearTransform([[h, 0, 0, 0], [0, h, 0, 0], [0, 0, h, 0], [*lo, 1]]); f = f'{R}/out/bl/cu_{job}.vdb'; vdb.write(f, grids=[g]); print(job, nl, 'layers', '%.0f MB' % (os.path.getsize(f) / 1e6), round(time.time() - t), 's')
if __name__ == '__main__':
    if len(sys.argv) > 2: (ring_slab if sys.argv[1] == 'ring' else sea_slab)(int(sys.argv[2]), int(sys.argv[3]))
    else: run(sys.argv[1], 9)
