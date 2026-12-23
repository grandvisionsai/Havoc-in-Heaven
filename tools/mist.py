"""The two mist joins of the long-take film as a flight through real billows, marched through a small cloud field with numpy (no graphics card).
  mist.py [w=480] [only=1015,1020] [out=out/bl/veil_film14]     -> <out>/m_<film frame>.exr   colour x cover and cover, in display values, laid over the graded pictures by tools/finish_film.py"""
import os, sys, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = np.float32; NG, TILE = 144, 16.      # voxels and size of the field, which repeats
FIELD = R + '/out/bl/_mist14_field.npy'
def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def field():
    """billows: round lumps in several sizes on slow swells, repeating in all directions, about 0 to 1"""
    r = np.random.default_rng(14); k = np.fft.fftfreq(NG) * NG; K = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + k[None, None, :] ** 2)
    def swell(lo, hi, p): f = np.fft.fftn(r.normal(size=(NG,) * 3)) * np.where((K >= lo) & (K <= hi), np.maximum(K, 1.) ** -p, 0); q = np.fft.ifftn(f).real; return (q / q.std()).astype(F)
    g = np.stack(np.meshgrid(*[np.arange(NG, dtype=F) / NG] * 3, indexing='ij'), -1); W = np.stack([swell(1, 9, 1.8) for _ in range(3)], -1) * F(.022); g = (g + W) % 1
    def lumps(n):
        P = r.random((n, n, n, 3)).astype(F); c = np.floor(g * n).astype(int); f = g * n - c; d = np.full(g.shape[:3], 9., F)
        for i in range(27):
            o = np.array((i // 9 - 1, i // 3 % 3 - 1, i % 3 - 1)); q = (c + o) % n; v = P[q[..., 0], q[..., 1], q[..., 2]] + o - f; np.minimum(d, (v * v).sum(-1), out=d)
        return np.sqrt(np.maximum(1 - d / .92, 0))
    b = .50 * lumps(4) + .27 * lumps(9) + .15 * lumps(19) + .08 * lumps(37) + .10 * swell(1, 4, 1.2); return ((b - b.min()) / (b.max() - b.min())).astype(F), swell(1, 3, .8)
def look(D, p):
    """value of the field between its voxels, p in voxels"""
    i = np.floor(p).astype(np.int32); f = (p - i).astype(F); i %= NG; j = (i + 1) % NG; n = NG; X = (i[..., 0] * n * n, j[..., 0] * n * n); Y = (i[..., 1] * n, j[..., 1] * n); Z = (i[..., 2], j[..., 2]); D = D.ravel(); u, v, w = f[..., 0], f[..., 1], f[..., 2]
    c = lambda a, b: D[X[a] + Y[b] + Z[0]] * (1 - w) + D[X[a] + Y[b] + Z[1]] * w
    return (c(0, 0) * (1 - v) + c(0, 1) * v) * (1 - u) + (c(1, 0) * (1 - v) + c(1, 1) * v) * u
# join: first frame with mist, shut from, shut to, last frame; the first picture of the new world; colours (shade, sky side, light) on both sides, where the light comes from (right, ahead, up), start in the field, metres per frame
J = [dict(a=1007, b=1017, c=1022, d=1032, at=1019, A=((.115, .135, .20), (.27, .31, .40), (.68, .56, .47)), B=((.045, .065, .105), (.13, .19, .28), (.58, .42, .32)), sun=(.55, .62, .55), o=(3.1, 1.2, 9.4), v=.80),
     dict(a=1485, b=1493, c=1494, d=1503, at=1493, A=((.33, .34, .35), (.52, .53, .53), (.50, .49, .48)), B=((.23, .15, .105), (.46, .33, .235), (.66, .49, .34)), sun=(-.50, .60, .62), o=(11.3, 13.2, .1), v=.80)]
def light(D, th, sun):
    """how much light reaches every voxel: shade of the lumps in front of it"""
    s = np.asarray(sun, float) / np.linalg.norm(sun); q = np.clip((D - th) / .16, 0, 1); t = np.zeros_like(D); x = 0.
    for m in (1.2, 2.6, 4.4, 6.8, 10., 14., 19.): o = np.round(s * m).astype(int); t += np.roll(q, tuple(-o), (0, 1, 2)) * F((m - x) * TILE / NG); x = m
    return t
def one(q):
    n, w, out = q; j = next(j for j in J if j['a'] <= n <= j['d']); D, S = np.load(FIELD); h = w * 9 // 16; x, y = np.meshgrid((np.arange(w) + .5) / w * 2 - 1, 1 - (np.arange(h) + .5) / h * 2); d = np.stack([x * .92, np.ones_like(x), y * .92 * h / w], -1).astype(F); d /= np.linalg.norm(d, axis=-1, keepdims=True); Q = np.zeros((h, w, 4), F); SUB = 3
    for k in range(SUB):
        f = n + (k / SUB) * .5; e = float(ss(j['a'] - 1., j['b'], f) * (1 - ss(j['c'], j['d'] + 1., f))); th = float(np.interp(e, (0, .12, .30, .55, 1.), (.86, .74, .645, .59, .545))); thin = .25 + .75 * float(ss(0, .35, e)); shut = float(ss(.55, 1., e)); m = float(ss(j['at'] - 4.5, j['at'] + 4.5, f)); C = [np.array(a) * (1 - m) + np.array(b) * m for a, b in zip(j['A'], j['B'])]; L = light(D, th, j['sun']); T = np.ones((h, w), F); c = np.zeros((h, w, 3), F); O = np.array(j['o']) + np.array((.10, 1., .03)) * (f - j['a']) * j['v']; r = .35; sun = np.asarray(j['sun']) / np.linalg.norm(j['sun']); mu = (d @ sun.astype(F)); ph = .55 + 1.1 * np.maximum(mu, 0) ** 3
        for i in range(46):
            s = .10 + .052 * r; p = (O.astype(F) + d * F(r + s * .5)) * F(NG / TILE); v = look(D, p); a = np.clip((v - F(th)) / F(.16), 0, 1) * F(ss(.3, 1.6, r)); l = look(L, p); z = look(S, p * F(.5)); a = 1 - np.exp(-a * F(2.6 * thin * s)); g = np.exp(-l * F(1.25)) * ph * (F(.80) + F(.38) * z); sky = np.exp(-l * F(.42)); u = (T * a)[..., None]; c += u * (C[0] + (C[1] - C[0]) * sky[..., None] + C[2] * np.clip(g, 0, 1.4)[..., None] * F(.80)).astype(F); T *= 1 - a; r += s
        b = (C[0] * .55 + C[1] * .45).astype(F); A = 1 - T * F(1 - shut); c += (T * F(shut))[..., None] * b; Q += np.concatenate([c, A[..., None]], -1) / SUB
    import OpenImageIO as oi; b = oi.ImageBuf(oi.ImageSpec(w, h, 4, oi.HALF)); b.set_pixels(oi.ROI(), np.ascontiguousarray(Q)); b.write(f'{out}/m_{n:04d}.exr'); l = Q[..., :3].mean(-1); return n, round(float(Q[..., 3].mean()), 3), round(float(Q[..., 3].min()), 3), round(float(l.mean()), 3), round(float(l.std()), 3)
if __name__ == '__main__':
    o = dict(a.split('=', 1) for a in sys.argv[1:]); w = int(o.get('w', 480)); out = o.get('out', R + '/out/bl/veil_film14'); os.makedirs(out, exist_ok=True); t = time.time()
    if not os.path.exists(FIELD) or 'new' in o: np.save(FIELD, np.stack(field())); print('field', round(time.time() - t, 1), 's', flush=True)
    N = [int(v) for v in o['only'].split(',')] if 'only' in o else [n for j in J for n in range(j['a'], j['d'] + 1)]
    with ProcessPoolExecutor(int(o.get('jobs', 6))) as ex:
        for r in ex.map(one, [(n, w, out) for n in N]): print('frame %d  cover %.3f least %.3f  light %.3f spread %.3f' % r, flush=True)
    print(len(N), 'pictures', round(time.time() - t, 1), 's')
