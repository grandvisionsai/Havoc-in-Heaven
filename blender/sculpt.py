"""Small numpy sculpting kit: smooth SDF primitives, noise, sparse meshing. All fully vectorised."""
import numpy as np
F = np.float32
def L(*a): return np.sqrt(sum(x * x for x in a))
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * h * k / 6
def smax(a, b, k): return -smin(-a, -b, k)
def sph(p, c, r): return L(p[0] - c[0], p[1] - c[1], p[2] - c[2]) - r
def ell(p, c, r):
    x, y, z = (p[0] - c[0]) / r[0], (p[1] - c[1]) / r[1], (p[2] - c[2]) / r[2]; k0 = L(x, y, z); k1 = L(x / r[0], y / r[1], z / r[2]); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def cap(p, a, b, ra, rb=None):
    rb = ra if rb is None else rb; ab = [b[i] - a[i] for i in range(3)]; t = np.clip(sum((p[i] - a[i]) * ab[i] for i in range(3)) / max(sum(v * v for v in ab), 1e-9), 0, 1); return L(*[p[i] - a[i] - ab[i] * t for i in range(3)]) - (ra + (rb - ra) * t)
def chain(p, pts, k=0.):
    """polyline of capsules, pts = [(x,y,z,r),...]"""
    d = None
    for a, b in zip(pts[:-1], pts[1:]): c = cap(p, a, b, a[3], b[3]); d = c if d is None else (np.minimum(d, c) if k == 0 else smin(d, c, k))
    return d
def rot(p, c, ax, ang):
    q = [p[0] - c[0], p[1] - c[1], p[2] - c[2]]; s, o = np.sin(ang), np.cos(ang); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[ax]; q[i], q[j] = q[i] * o + q[j] * s, -q[i] * s + q[j] * o; return q
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * t
def _h(i, j, k, s): n = (i * 73856093 ^ j * 19349663 ^ k * 83492791 ^ (s * 2654435761 & 0x7fffffff)) & 0x7fffffff; n = (n ^ (n >> 13)) * 1274126177 & 0x7fffffff; return ((n ^ (n >> 16)) & 0xffff).astype(F) / 65535
def noise(x, y, z, s=0):
    """value noise 0..1"""
    X, Y, Z = np.floor(x), np.floor(y), np.floor(z); u, v, w = x - X, y - Y, z - Z; i, j, k = X.astype(np.int64), Y.astype(np.int64), Z.astype(np.int64); u, v, w = [t * t * t * (t * (t * 6 - 15) + 10) for t in (u, v, w)]
    c = lambda a, b, d: _h(i + a, j + b, k + d, s); return mix(mix(mix(c(0, 0, 0), c(1, 0, 0), u), mix(c(0, 1, 0), c(1, 1, 0), u), v), mix(mix(c(0, 0, 1), c(1, 0, 1), u), mix(c(0, 1, 1), c(1, 1, 1), u), v), w).astype(F)
def fbm(x, y, z, o=4, s=0, g=.5):
    a, t, n = 1., 0., 0.
    for i in range(o): t = t + a * noise(x, y, z, s + i); n += a; a *= g; x, y, z = x * 2.03 + 7.1, y * 2.03 + 3.7, z * 2.03 + 1.3
    return t / n
def ridge(x, y, z, o=4, s=0): 
    a, t, n = 1., 0., 0.
    for i in range(o): t = t + a * (1 - np.abs(noise(x, y, z, s + i) * 2 - 1)); n += a; a *= .5; x, y, z = x * 2.03 + 7.1, y * 2.03 + 3.7, z * 2.03 + 1.3
    return t / n
def cells(x, y, z, s=0):
    """worley F1, F2 and id"""
    X, Y, Z = [np.floor(t).astype(np.int64) for t in (x, y, z)]; f1 = np.full(x.shape, 9, F); f2 = f1.copy(); idd = np.zeros(x.shape, F)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                i, j, k = X + a, Y + b, Z + c; d = L(i + _h(i, j, k, s) - x, j + _h(i, j, k, s + 1) - y, k + _h(i, j, k, s + 2) - z).astype(F); m = d < f1; f2 = np.where(m, f1, np.minimum(f2, d)); idd = np.where(m, _h(i, j, k, s + 3), idd); f1 = np.where(m, d, f1)
    return f1, f2, idd
def mesh(sdf, lo, hi, h, coarse=5, fix=2):
    """mesh the zero level of sdf(p): only voxels near the surface are evaluated"""
    import openvdb as vdb
    lo = np.array(lo, F); n = np.ceil((np.array(hi) - lo) / h).astype(int) + 1; n = ((n + coarse - 1) // coarse) * coarse; g = [np.arange(m // coarse) * h * coarse + lo[i] + h * (coarse - 1) / 2 for i, m in enumerate(n)]; C = np.meshgrid(*[x.astype(F) for x in g], indexing='ij'); d = sdf([c.ravel() for c in C]).reshape(C[0].shape)
    near = np.abs(d) < h * coarse * 1.9; A = np.repeat(np.repeat(np.repeat(np.where(d > 0, 4 * h, -4 * h).astype(F), coarse, 0), coarse, 1), coarse, 2); I = np.argwhere(near); o = np.stack(np.meshgrid(*[np.arange(coarse)] * 3, indexing='ij'), -1).reshape(-1, 3); J = (I[:, None] * coarse + o[None]).reshape(-1, 3); v = np.concatenate([sdf([(q[:, i] * h + lo[i]).astype(F) for i in range(3)]) for q in np.array_split(J, max(1, len(J) // 3000000))]); A[J[:, 0], J[:, 1], J[:, 2]] = np.clip(v, -4 * h, 4 * h)
    G = vdb.FloatGrid(4 * h); G.copyFromArray(A.astype(np.float64)); P, T, Q = G.convertToPolygons(0., 0.); P = P.astype(F) * h + lo
    for _ in range(fix): N, dd = grad(sdf, P, h * .5); P = P - N * dd[:, None] * .9
    if len(T): Q = np.concatenate([Q, np.c_[T, T[:, 2]]])
    Q = Q[:, ::-1]; c = P[Q[:200]]; fn = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); 
    if (fn * grad(sdf, c.mean(1), h)[0]).sum() < 0: Q = Q[:, ::-1]
    return P, Q.astype(np.int32)
def grad(sdf, P, e):
    out = []
    for q in np.array_split(P, max(1, len(P) // 1500000)):
        f = lambda dx, dy, dz: sdf([q[:, 0] + dx * e, q[:, 1] + dy * e, q[:, 2] + dz * e]); K = ((1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)); v = [f(*k) for k in K]; n = np.stack([sum(k[i] * w for k, w in zip(K, v)) for i in range(3)], 1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); out.append((n, sum(v) / 4))
    return np.concatenate([o[0] for o in out]), np.concatenate([o[1] for o in out])
def vnormals(P, Q):
    a, b, c, d = [P[Q[:, i]] for i in range(4)]; n = np.cross(c - a, d - b); N = np.zeros_like(P); 
    for i in range(3): N[:, i] = sum(np.bincount(Q[:, k], n[:, i], len(P)) for k in range(4))
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
