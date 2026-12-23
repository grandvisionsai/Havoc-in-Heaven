"""The far ring of clouds behind 4:4 and 4:5, second version:  <blender python> -B blender/realm_ring.py [out=wave_ring2] [vx=16] [jobs=6]
Same wall as realm_gen.wave(999, ...) (same radius, crest line, billows), but
  - every point is looked up at a place pushed about by three sizes of noise that also changes with height: in the old ring the wall was one outline pulled straight up, so light and shade ended in vertical edges
  - round heads on round heads (cauliflower) are laid on the wall, crisp on the heads and soft in the hollows
  - the golden energy ('glow') was cut out by a noise of the compass angle alone: upright stripes with square corners. Now it is a soft field in space, bright on the heads, dying in the creases and towards the base
The mean light of the new gold is matched to the old file, sector by sector. Only numpy and openvdb; about two minutes, no graphics card."""
import os, sys, time, json, glob, numpy as np
from concurrent.futures import ProcessPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/blender'); O = R + '/out/bl/rea_'
from sculpt import F, ss, fbm, noise, _h
import realm_gen as G
RH, CX, CY, H, TT = 11500., -400., 900., 820., 7.; BIG = 6000. / RH; RO = RH + 3.4 * H; Z0, Z1 = -560., H * 1.35 + 520; ROLL = TT * 210.
_T = {}
def tab():
    """what depends on the compass angle only"""
    if not _T:
        a = np.linspace(-np.pi, np.pi, 24001).astype(np.float64); c, s = np.cos(a), np.sin(a); z = np.zeros_like(c); lob = fbm(c * 3.1 + 5, s * 3.1, z + TT * .25, 4, 5) - .5; lob2 = fbm(c * 13 + 3, s * 13, z + TT * .5, 3, 9) - .5
        _T.update(a=a, lob2=lob2, Rl=RH * (1 + .11 * lob + .035 * lob2) + H * .30 * lob2, hl=H * (.62 + .95 * np.clip(fbm(c * 4.2 + 9, s * 4.2, z + TT * .3, 3, 15), 0, 1) ** 1.3 + .5 * lob2))
    return _T
def _hv(k):
    """one slab of the periodic volume of round heads: 8 cells, 16 samples each"""
    n = 128; g = (np.arange(n) / 16.).astype(F); x, y, z = np.meshgrid(g[k:k + 8], g, g, indexing='ij'); X, Y, Z = [np.floor(t).astype(np.int64) for t in (x, y, z)]; m = np.zeros(x.shape, F); s = 561
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for e in (-1, 0, 1):
                i, j, q = X + a, Y + b, Z + e; I, J, Q = i % 8, j % 8, q % 8; w = .35 + .65 * _h(I, J, Q, s + 3); r = .95 * (.72 + .28 * w); d2 = (i + _h(I, J, Q, s) - x) ** 2 + (j + _h(I, J, Q, s + 1) - y) ** 2 + (q + _h(I, J, Q, s + 2) - z) ** 2; m = np.maximum(m, np.sqrt(np.maximum(1 - d2 / (r * r), 0)) * w)
    return m.astype(F)
def tri(A, u, v, w, wrap=True):
    """linear lookup of A (3D, or 3D x channels) at index coordinates"""
    n = A.shape[:3]; V = A.reshape(n[0] * n[1] * n[2], -1); r = 0.; I = []
    for q, m in zip((u, v, w), n): i = np.floor(q); f = (q - i).astype(F); i = i.astype(np.int64); I.append((i % m, (i + 1) % m, f) if wrap else (np.clip(i, 0, m - 2), np.clip(i, 0, m - 2) + 1, f))
    for a in (0, 1):
        for b in (0, 1):
            k = (I[0][a] * n[1] + I[1][b]) * n[2]; g = (I[0][2] if a else 1 - I[0][2]) * (I[1][2] if b else 1 - I[1][2]); r = r + (g * (1 - I[2][2]))[:, None] * V[k + I[2][0]] + (g * I[2][2])[:, None] * V[k + I[2][1]]
    return r if A.ndim == 4 else r[:, 0]
def heads(x, y, z, c, o):
    """union of round heads of size c, 0..1 (o: another part of the pattern)"""
    if 'hv' not in _T: _T['hv'] = np.load(O + 'r2_heads.npy')
    k = 16. / c; return tri(_T['hv'], x * k + o * 37.3, y * k + o * 21.7, z * k + o * 53.1)
WARP = ((1900., 380., 200., 501), (760., 230., 150., 511), (310., 70., 60., 521)); KB = .22      # wavelength, push sideways, push in height (value noise: the usual push is about a third); KB: share of the push for the billows, more would smear them
LAT = 64.
def lattice(x0, x1):
    """push and slow noises on a coarse lattice (64 m, the same one for all strips, else their joints would show); looked up linearly"""
    X, Y, Z = np.meshgrid(np.arange(np.floor(x0 / LAT) - 1, np.ceil(x1 / LAT) + 2) * LAT, np.arange(-RO - 2 * LAT, RO + 3 * LAT, LAT), np.arange(Z0 - LAT, Z1 + 2 * LAT, LAT), indexing='ij'); p = [X, Y, Z]
    for l, a, az, s in WARP:
        q = (p[0] / l, p[1] / l, p[2] / (l * .62)); n = [noise(q[0] + 17.3 * k, q[1] + 5.1 * k, q[2] + 3.7 * k, s + k) * 2 - 1 for k in range(3)]; p = [p[0] + a * n[0], p[1] + a * n[1], p[2] + az * n[2]]
    return np.stack([p[0] - X, p[1] - Y, p[2] - Z, fbm(X / 640, Y / 640, Z / 900., 3, 541)] + [(noise(X / 150 + 9 * i, Y / 150, Z / 150, 551 + i) - .5) * 60 for i in range(3)], -1).astype(F), np.array([X[0, 0, 0], Y[0, 0, 0], Z[0, 0, 0]])
def deckh(x, y):
    if 'deck' not in _T: g = np.arange(-15600., 15601., 60.); X, Y = np.meshgrid(g, g, indexing='ij'); _T['deck'] = np.repeat((150 + 240 * (fbm(X / 1400, Y / 1400, np.zeros_like(X), 3, 27) - .5)).astype(F)[..., None], 2, 2)
    return tri(_T['deck'], (x + 15600.) / 60, (y + 15600.) / 60, np.zeros_like(x), False)
def field(x, y, z, la):
    """density and gold at points (m, ring centre = 0, z up)"""
    t = tab(); A, o = la; W = tri(A, (x - o[0]) / LAT, (y - o[1]) / LAT, (z - o[2]) / LAT, False); xs, ys, zw = x + W[:, 0], y + W[:, 1], z + W[:, 2]; r = np.hypot(xs, ys); th = np.arctan2(ys, xs); c, s = np.cos(th), np.sin(th); Rl, hl, lob2 = [np.interp(th, t['a'], t[k]).astype(F) for k in ('Rl', 'hl', 'lob2')]; e0 = (r - Rl) / H
    deck = deckh(xs, ys); top = deck + hl * ss(-.34, .40, e0) * np.where(e0 > .5, np.exp(-np.maximum(e0 - .5, 0) / 1.05), 1.); fade = 1 - ss(1.8, 3.05, e0); lean = np.clip((zw - deck) / np.maximum(hl, 60), -1.5, 1.4); curl = e0 + .34 * lean - .30 * np.maximum(lean - .45, 0) ** 1.5; D, E = np.zeros_like(xs, F), np.zeros_like(xs, F); base = z + 130 * lob2 - 270 * (W[:, 3] - .33)
    d = np.maximum(zw - top, (-.30 - curl) * H * .55) * BIG; d = np.where(d > 0, d * .8, d); q = np.nonzero((zw < top + 460) & (curl > -.75) & (z > -520) & (fade > 0) & (d < 900))[0]
    if len(q):
        d = d[q]; ln = np.maximum(zw[q] - deck[q], 0) / H; dl = ROLL * 1.4 * ln; u, v, w = (x[q] + KB * W[q, 0] + c[q] * dl) * BIG, (y[q] + KB * W[q, 1] + s[q] * dl) * BIG, (z[q] + KB * W[q, 2] - ROLL * np.exp(-np.maximum(e0[q], 0) / .8)) * BIG
        d = d + (.80 - G.bil((u, v, w), 5200.)) * 2500 + (.80 - G.bil((u + 900, v, w * 1.05), 1900.)) * 1150; k = np.nonzero(d < 330)[0]; q, d, u, v, w = q[k], d[k], u[k], v[k], w[k]; h1 = np.full(len(q), .5, F); k = np.nonzero(d > -900)[0]; j = q[k]; u, v, w = [(e + KB * W[j, i]) * BIG for i, e in enumerate((x[j], y[j], z[j]))]; d[k] += (.80 - G.bil((u, v + 700, w), 760.)) * 430 + (.80 - G.bil((u + 90, v + 40, w), 330.)) * 170      # the small billows are not sheared by the roll: they stay round; k = np.nonzero((d < 190) & ((d > -330) | (z[q] > 1200)))[0]
        if len(k):      # heads only near the surface; the tallest towers are rounded off below the lid of the grid (they were cut flat)
            j = q[k]; X, Y, Z = x[j] + W[j, 4], y[j] + W[j, 5], z[j] + W[j, 6]; a, b, e = heads(X, Y, Z, 460., 0), heads(Y, X, Z, 205., 1), heads(X, Y, Z, 96., 2); h1[k] = .52 * a + .32 * b + .16 * e; d[k] += np.maximum(z[j] - 1330 - 260 * (W[j, 3] - .5), 0) * .75; d[k] -= (a - .42) * 130 + (b - .42) * 96 + (e - .42) * 42
        soft = 34 + 46 * ss(.62, .30, h1); a = np.clip(-d / soft, 0, 1) ** .9 * fade[q] * ss(-520, -330, base[q]); D[q] = a
        gl = np.exp(-((curl[q] + .11) / .31) ** 2) * np.exp(-np.maximum(zw[q] - deck[q] + 60, 0) / (H * .50)) * ss(-480, 60, base[q]) * (.30 + 1.45 * ss(.22, .78, h1)); k = np.nonzero(a * gl > .004)[0]; j = q[k]; g3 = fbm(xs[j] / 1250 + 3, ys[j] / 1250, zw[j] / 900, 4, 591, .55); n4 = fbm(x[j] / 270, y[j] / 270 + 5, z[j] / 210, 3, 601); E[j] = a[k] * gl[k] * (.28 + 1.05 * ss(.33, .64, g3)) * (.42 + 1.1 * ss(.30, .66, n4))
    q = np.nonzero((e0 < .05) & (e0 > -3.55) & (np.abs(zw + 150) < 480))[0]   # the torn wisps inside the ring stay
    if len(q):
        wz = -150 + 420 * (fbm(c[q] * 5, s[q] * 5 + 3, r[q] / 1900., 2, 39) - .5) * 2; pp = np.abs(zw[q] - wz) / 240; k = pp < 1; q, pp = q[k], pp[k]; age = np.clip(-e0[q] / 3.6, 0, 1); z0 = np.zeros(len(q)); C, S_, r_ = c[q], s[q], r[q]; th2 = th[q] + .22 * (fbm(C * 2.6 + 1, S_ * 2.6, r_ / 2600., 3, 31) - .5); f1 = fbm(np.cos(th2) * 6.5 + 3, np.sin(th2) * 6.5, r_ / 3600. + .5 - TT * .25, 5, 33, .56); f2 = fbm(xs[q] / 420, ys[q] / 420 + 7, z0 + TT * .4, 4, 37); a = ss(.545, .80, f1 * .70 + f2 * .36 - .13 * age - .12 * pp) * (1 - pp) ** .7 * (1 - ss(.55, .98, age)) * .34 * ss(-.02, -.5, e0[q]) * ss(-555, -470, z[q]); D[q] = np.maximum(D[q], a); E[q] = np.maximum(E[q], a * .30 * np.exp(-age * 3.))
    return D, E
def grid(vx): hw = int(np.ceil(RO / vx)) + 1; return (np.arange(-hw, hw + 1) * vx).astype(np.float64), np.arange(Z0, Z1, vx)
def strip(a):
    vx, i0, i1, tag = a; g, zz = grid(vx); X, Y = np.meshgrid(g[i0:i1], g, indexing='ij'); r = np.hypot(X, Y); I, J = np.nonzero((r > RH - 3.2 * H - 900) & (r < RO)); n = len(zz); D, E = [np.zeros((*X.shape, n), np.float16) for _ in 'de']
    if not len(I): return None
    la = lattice(X[0, 0], X[-1, 0]); X, Y, zz = X.astype(F), Y.astype(F), zz.astype(F)
    for k in range(0, len(I), 5000): i, j = I[k:k + 5000], J[k:k + 5000]; d, e = field(np.repeat(X[i, j], n), np.repeat(Y[i, j], n), np.tile(zz, len(i)), la); D[i, j], E[i, j] = d.reshape(-1, n), e.reshape(-1, n)
    if D.max() <= .004: return None
    f = f'{O}{tag}_{i0:05d}.npz'; np.savez(f, D=D, E=E, i0=i0); return f
def seen(D, E, o, vx):
    """gold that reaches the middle of the ring, by angle (720) and height: what the eye gets"""
    a = (np.arange(1440) + .5) / 1440 * 2 * np.pi - np.pi; r = np.arange(8200, 14000, 20.); i, j = np.round((np.cos(a)[:, None] * r + CX - o[0]) / vx).astype(int), np.round((np.sin(a)[:, None] * r + CY - o[1]) / vx).astype(int); T = 0.; S = np.zeros((1440, D.shape[2]))
    for k in range(len(r)): d = D[i[:, k], j[:, k]] * (.011 * 20.); S += np.exp(-T) * d * E[i[:, k], j[:, k]] / np.maximum(D[i[:, k], j[:, k]], .02); T = T + d
    return S.sum(1) * vx
def load(f):
    import openvdb as vdb; r = {}
    for q in vdb.readAll(f)[0]: hi = q.evalActiveVoxelBoundingBox()[1]; r[q.name] = (q, hi)
    hi = np.max([v[1] for v in r.values()], 0) + 2; o = {}
    for k, (q, _) in r.items(): A = np.zeros(hi, F); q.copyToArray(A); o[k] = A; org = q.transform.indexToWorld((0, 0, 0)); vx = q.transform.voxelSize()[0]
    return o['density'], o['glow'], org, vx
def main():
    import openvdb as vdb
    op = dict(q.split('=') for q in sys.argv[1:] if '=' in q); out, vx, jobs = op.get('out', 'wave_ring2'), float(op.get('vx', 16)), int(op.get('jobs', 6)); t0 = time.time(); g, zz = grid(vx); N = len(g); tag = 'r2_' + out
    with ProcessPoolExecutor(jobs) as p:
        np.save(O + 'r2_heads.npy', np.concatenate(list(p.map(_hv, range(0, 128, 8))))); print('heads', round(time.time() - t0, 1), flush=True); fs = [f for f in p.map(strip, [(vx, i, min(i + 24, N), tag) for i in range(0, N, 24)]) if f]
    D, E = np.zeros((N, N, len(zz)), F), np.zeros((N, N, len(zz)), F)
    for f in fs: z = np.load(f); i = int(z['i0']); d = z['D']; D[i:i + len(d)] = d; E[i:i + len(d)] = z['E']; z.close(); os.remove(f)
    org = (float(g[0] + CX), float(g[0] + CY), float(zz[0])); os.remove(O + 'r2_heads.npy'); print('field', D.shape, round(time.time() - t0, 1), flush=True); D0, E0, o0, v0 = load(O + 'wave_ring.vdb'); a, b = seen(D0, E0, o0, v0), seen(D, E, org, vx); print('density mean m3', float(D0.sum() * v0 ** 3 / 1e9), float(D.sum() * vx ** 3 / 1e9), 'gold seen', a.mean(), b.mean()); del D0, E0
    w = np.hanning(243)[1:-1]; w /= w.sum(); lp = lambda v: np.convolve(np.concatenate([v[-120:], v, v[:120]]), w, 'valid'); k = np.clip(lp(a) / np.maximum(lp(b), 1e-6), .3, 3.); x, y = np.meshgrid(g, g, indexing='ij'); K = np.interp(np.arctan2(y, x), (np.arange(1440) + .5) / 1440 * 2 * np.pi - np.pi, k, period=2 * np.pi).astype(F); E *= K[..., None]; print('gold gain', k.min(), k.max(), 'seen now', seen(D, E, org, vx).mean(), 'glow max', E.max())
    L = []
    for nm, A in (('density', D), ('glow', np.clip(E - .012, 0, 1.5))): q = vdb.FloatGrid(0.); q.name = nm; q.copyFromArray(A, tolerance=.004); q.gridClass = vdb.GridClass.FOG_VOLUME; q.saveFloatAsHalf = True; q.transform = vdb.createLinearTransform([[vx, 0, 0, 0], [0, vx, 0, 0], [0, 0, vx, 0], [*org, 1]]); L.append(q); print(nm, 'cells', q.activeVoxelCount())
    f = f'{O}{out}.vdb'; vdb.write(f + '.tmp.vdb', grids=L); os.replace(f + '.tmp.vdb', f); print('saved', f, '%.1f MB' % (os.path.getsize(f) / 1e6), round(time.time() - t0, 1), flush=True)
if __name__ == '__main__': main()
