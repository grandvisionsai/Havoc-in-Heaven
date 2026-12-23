"""Light for the clouds round the Celestial Giant, traced through the cloud itself: gia_bank.vdb -> gia_bank2.vdb (same density, new grid 'form')
form: r = sunlight that reaches the point (low sun behind the giant, several orders of scattering), g = light of the open sky, b = 1 on billows .. 0 in creases
python -B blender/giant_light.py"""
import os, sys, time, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SUN = np.array((.62, .62, .34)); H = 14.; T0, SOFT, RHO = .56, .14, .030
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def shift(A, dx, dz):
    """A sampled at (i + dx, k + dz), nothing outside"""
    i, k = int(np.floor(dx)), int(np.floor(dz)); fx, fz = dx - i, dz - k; P = np.pad(A, 8); g = lambda a, b: P[8 + a:8 + a + A.shape[0], 8 + b:8 + b + A.shape[1]]
    return (g(i, k) * (1 - fx) + g(i + 1, k) * fx) * (1 - fz) + (g(i, k + 1) * (1 - fx) + g(i + 1, k + 1) * fx) * fz
def tau(K, d):
    """optical depth from every voxel towards direction d (d[1] > 0: away from the camera), slice by slice"""
    O = np.zeros_like(K); dx, dz = d[0] / d[1], d[2] / d[1]; ds = H * np.linalg.norm(d) / d[1]; t = np.zeros((K.shape[0], K.shape[2]), np.float32)
    for j in range(K.shape[1] - 1, -1, -1):
        if j < K.shape[1] - 1: t = shift(t + K[:, j + 1] * ds * .5, dx, dz)
        O[:, j] = t + K[:, j] * ds * .25; t = t + K[:, j] * ds * .5
    return O
def blur(D, r):
    for a in range(3): q = np.moveaxis(D, a, 0); p = np.concatenate([np.repeat(q[:1], r + 1, 0), q, np.repeat(q[-1:], r, 0)]); c = np.cumsum(p, 0, dtype=np.float64); D = np.moveaxis(((c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)).astype(np.float32), 0, a)
    return D
if __name__ == '__main__':
    import openvdb as vdb; t0 = time.time(); f = f'{R}/out/bl/gia_bank.vdb'; G = vdb.read(f, 'density'); (lo, hi) = G.evalActiveVoxelBoundingBox(); D = np.zeros([hi[i] - lo[i] + 1 for i in range(3)], np.float32); G.copyToArray(D, ijk=lo); print('cloud', D.shape, 'max', D.max(), round(time.time() - t0, 1), flush=True)
    K = RHO * ss(T0, T0 + SOFT, D); a = np.zeros_like(K)
    # a few directions round the sun and the sky give soft shadows; the dome is sampled away from the lens only, the near side gets the crease term
    sun = 0
    for o, w in (((0, 0, 0), .4), ((.10, 0, .05), .2), ((-.10, 0, .05), .2), ((0, 0, .14), .2)): sun = sun + w * tau(K, SUN + o)
    L = sum(c * np.exp(-b * sun) for c, b in ((.42, 1.), (.30, .30), (.18, .09), (.10, .027)))
    up = np.minimum(tau(K, np.array((-.35, .5, .9))), tau(K, np.array((.25, .5, 1.1)))); A = .30 * np.exp(-.30 * up) + .45 * np.exp(-.08 * up) + .25 * np.exp(-.02 * up)
    s = blur(D, 1); cre = np.clip(.5 + (s - blur(D, 7)) * 5.5 + (s - blur(D, 3)) * 5., 0, 1); m = ss(.015, .05, D); F = np.stack([L * m, A * (.35 + .65 * cre) * m, cre * m], -1).astype(np.float32); sh = (D > .52) & (D < .66); print('surface: sun %.2f / %.2f / %.2f  sky %.2f / %.2f / %.2f' % (*np.percentile(L[sh], (10, 50, 90)), *np.percentile(A[sh], (10, 50, 90))))
    N = vdb.Vec3SGrid((0., 0., 0.)); N.name = 'form'; N.copyFromArray(F, ijk=lo, tolerance=(.004, .004, .004)); N.gridClass = vdb.GridClass.FOG_VOLUME; N.transform = G.transform.deepCopy(); vdb.write(f.replace('bank', 'bank2'), grids=[G, N]); print('done', round(time.time() - t0, 1), 's', round(os.path.getsize(f.replace('bank', 'bank2')) / 1e6), 'MB')
