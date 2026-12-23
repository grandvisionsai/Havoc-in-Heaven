"""Plank roads on the karst towers: timber galleries pinned to the real rock, pavilions pulled in to the face on stilts, and the mask that removes the
blueprint's stairs (they followed cliffs that no longer exist).   python palace_road.py  -> out/bl/pal2_road.npz"""
import sys, os, json, glob, math, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import palace_rock as PR
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = ROOT + '/out/bl/pal2_road.npz'; F4 = np.float32
BASE = 471051; PAV = (7778, 3741)                                                                                            # vertex counts of the city base mesh and of the two pavilion types
WOOD, LACQ, GLOW = 17, 1, 10
class Rock:
    def __init__(s, nm, S): a, s.X, s.Z, _ = S[nm]; s.nm, s.a, s.t = nm, a, PR.make(nm, a); c = np.array(a['cols'], float); s.c = c; s.cx, s.cz, s.r, s.h = c[0, 0], c[0, 1], c[0, 2], c[0, 3]; s.R = float((np.hypot(c[:, 0], c[:, 1]) + c[:, 2] * 1.35).max())
    def d(s, P): P = np.asarray(P, float); q = P.reshape(-1, 3); return s.t([q[:, j].astype(F4) for j in range(3)]).reshape(P.shape[:-1])
    def reach(s, a, y, st=2.):
        """distance from the main axis to the outermost rock in direction a (atan2(x, z)) at height y"""
        r = np.arange(s.R + 30, 0, -st); P = np.stack([s.cx + np.sin(a)[:, None] * r, np.broadcast_to(y[:, None], (len(a), len(r))), s.cz + np.cos(a)[:, None] * r], -1); hit = s.d(P) < 0; k = hit.argmax(1); return np.where(hit.any(1), r[k], np.nan)
class Boxes:
    C = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]); Q = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
    def __init__(s): s.P, s.I = [], []
    def add(s, c, size, yaw, mat, pitch=None):
        """n boxes: centres, sizes (along, up, across), yaw about y; along = (cos yaw, 0, -sin yaw)"""
        c = np.atleast_2d(np.asarray(c, float)); n = len(c); size = np.broadcast_to(np.asarray(size, float), (n, 3)); yaw = np.broadcast_to(yaw, n); L = s.C[None] * size[:, None]
        if pitch is not None: L[..., 1] += L[..., 0] * np.tan(np.broadcast_to(pitch, n))[:, None]
        co, si = np.cos(yaw)[:, None], np.sin(yaw)[:, None]; s.P.append(np.stack([L[..., 0] * co + L[..., 2] * si, L[..., 1], -L[..., 0] * si + L[..., 2] * co], -1) + c[:, None]); s.I.append(np.full(n, mat))
    def done(s): P = np.concatenate(s.P); n = len(P); return P.reshape(-1, 3).astype(F4), (np.arange(n)[:, None, None] * 8 + s.Q[None]).reshape(-1, 4).astype(np.int32), np.repeat(np.concatenate(s.I), 6).astype(np.int32)
def road(k, B, a0, y0, y1, n=24):
    """switchback gallery round angle a0 between two heights"""
    nF = max(2, round((y1 - y0) / 40)); w = 120 / max(k.r, 60); dh = (y1 - y0) / nF; O = np.array([k.X + k.cx, 0, k.Z + k.cz])
    for f in range(nF):
        d = -1 if f % 2 else 1; u = np.linspace(0, 1, n + 1); a = a0 + d * w * (u - .5); y = y0 + (f + u) * dh; r = np.nanmax(np.stack([k.reach(a, y + q) for q in (-1., 1., 4.)]), 0)
        if np.isnan(r).any(): continue
        r = np.convolve(np.pad(np.maximum(r, np.convolve(np.pad(r, 1, 'edge'), [1 / 3] * 3, 'valid')), 1, 'edge'), [.25, .5, .25], 'valid') + 1.6; X = O + np.stack([np.sin(a) * r, y, np.cos(a) * r], -1); e = X[1:] - X[:-1]; l = np.hypot(e[:, 0], e[:, 2]); m = l < 15; c = (X[1:] + X[:-1]) / 2; yaw = np.arctan2(-e[:, 2], e[:, 0]); p = np.arctan2(e[:, 1], l); c, l, yaw, p = c[m], l[m], yaw[m], p[m]
        if not len(c): continue
        am = np.arctan2(c[:, 0] - O[0], c[:, 2] - O[2]); out = np.stack([np.sin(am), 0 * am, np.cos(am)], -1); edge = c + out * 2.7
        B.add(c, np.c_[l + .5, np.full(len(l), .45), np.full(len(l), 5.4)], yaw, WOOD, p); B.add(c - [0, .75, 0] - out * 2.2, (.55, .6, 10.5), am, WOOD); B.add(edge + [0, 1.25, 0], (.34, 2.6, .34), am, LACQ); B.add(edge + [0, 2.45, 0], np.c_[l + .4, np.full(len(l), .26), np.full(len(l), .30)], yaw, LACQ, p); B.add(edge + [0, 1.35, 0], np.c_[l + .4, np.full(len(l), .16), np.full(len(l), .18)], yaw, LACQ, p)
        s = np.arange(len(c)) % 2 == 0; B.add(c[s] + out[s] * .2 - [0, 3.2, 0], (.42, 5.2, .42), am[s], WOOD)                                    # struts under every second beam
        q = X[-1]; A = a[-1]; o = np.array([math.sin(A), 0, math.cos(A)]); t = np.array([math.cos(A), 0, -math.sin(A)]); B.add(q + o * 1., (11, .6, 11), A, WOOD)
        for v in (-1, 1): B.add(q + o * 5.6 + t * v * 4.8 + [0, 2., 0], (.5, 4.4, .5), A, LACQ); B.add(q + o * 5.6 + t * v * 4.8 + [0, 4.3, 0], (1.1, 1.5, 1.1), A, GLOW); B.add(q + o * 5.6 + t * v * 4.8 + [0, 5.2, 0], (1.7, .3, 1.7), A, WOOD); B.add(q + o * 4.4 + t * v * 4.2 - [0, 5.5, 0], (.6, 10.5, .6), A, WOOD)
def geodata(act=2): g = json.load(open(f'{ROOT}/out/bl/film/a{act}_geo.json')); return g, b''.join(open(f'{ROOT}/out/bl/film/a{act}_geo.bin.{i}', 'rb').read() for i in range(len(glob.glob(f'{ROOT}/out/bl/film/a{act}_geo.bin.*'))))
def cutmask(K):
    """vertices of the city base that belong to the old stairs: small loose boxes and lamp caps with the stairs' own heights, on a tower's flank"""
    g, gb = geodata(); q = [x for x in g['geos'] if x['nv'] == BASE][0]; a = q['a']['position']; P = np.frombuffer(gb, F4, a[1], a[0]).reshape(-1, 3).astype(float); i = q['idx']; T = np.frombuffer(gb, np.uint32, i[1], i[0]).reshape(-1, 3).astype(np.int64)
    _, u, v = np.unique(np.round(P / 2e-3).astype(np.int64), axis=0, return_index=True, return_inverse=True); v = v.ravel(); Q = v[T]; L = np.arange(len(u))
    for _ in range(14): m = L[Q].min(1); N = L.copy(); [np.minimum.at(N, Q[:, j], m) for j in range(3)]; L = N
    bad = np.zeros(len(u), bool); m = L[Q]; bad[L[Q[(m.min(1) != m.max(1))].ravel()]] = True; X = P[u]; n = len(u); lo, hi = np.full((n, 3), 1e9), np.full((n, 3), -1e9); np.minimum.at(lo, L, X); np.maximum.at(hi, L, X); ext = hi - lo; root = (L == np.arange(n)) & ~bad; dy = ext[:, 1]; ok = root & (np.hypot(ext[:, 0], ext[:, 2]) < 30) & np.any(np.abs(dy[:, None] - np.array([5.6, .8, 1.9, 12., .9, 4.4, 4.2])) < .03, 1); c = (lo + hi) / 2; near = np.zeros(n, bool)
    for k in K: near |= (np.hypot(c[:, 0] - k.X, c[:, 2] - k.Z) < k.R * 1.5 + 40) & (c[:, 1] > 90) & (c[:, 1] < k.h * .92)
    ok &= near; print('stair pieces', int(ok.sum())); return ok[L][v]
def bridges():
    """the blueprint's foot bridges stop short of the new cliffs: two that natural bridges replace go, the two from the grand stair are drawn out until they land. Returns vertex numbers to drop, numbers and new places of the others"""
    g, gb = geodata(); q = [x for x in g['geos'] if x['nv'] == BASE][0]; a = q['a']['position']; P = np.frombuffer(gb, F4, a[1], a[0]).reshape(-1, 3).astype(float); drop = np.zeros(len(P), bool); I, N = [], []
    for A, B, more in (((-560, 280, 900), (-830, 455, 830), None), ((1160, 645, 1640), (780, 424, 1580), None), ((-42, 282, 1880), (-500, 357, 2030), 80.), ((42, 282, 1420), (520, 377, 1540), 95.)):
        A, B = np.array(A, float), np.array(B, float); v = B - A; L = np.hypot(v[0], v[2]); t = ((P[:, 0] - A[0]) * v[0] + (P[:, 2] - A[2]) * v[2]) / L; w = np.abs((P[:, 0] - A[0]) * v[2] - (P[:, 2] - A[2]) * v[0]) / L; s = t / L; y = A[1] + (B[1] - A[1]) * s; near = (t > -9) & (t < L + 9) & (w < 13.5) & (np.abs(P[:, 1] - y) < 75); T = np.frombuffer(gb, np.uint32, q['idx'][1], q['idx'][0]).reshape(-1, 3).astype(np.int64); _, u, k = np.unique(np.round(P / 2e-3).astype(np.int64), axis=0, return_index=True, return_inverse=True); k = k.ravel(); Q = k[T]; C = np.arange(len(u))
        for _ in range(400):
            m = C[Q].min(1); M = C.copy(); [np.minimum.at(M, Q[:, j], m) for j in range(3)]; M = M[M]
            if (M == C).all(): break
            C = M
        c = C[k]; n = np.bincount(c, minlength=len(u)); ok = np.bincount(c, near, len(u)) == n; lo, hi = np.full(len(u), 1e9), np.full(len(u), -1e9); np.minimum.at(lo, c, t); np.maximum.at(hi, c, t); part = ok & (n > 0); keep = part[c]; long = (part & (hi - lo > .8 * L)).sum(); print('bridge', np.round(A).tolist(), 'pieces', int(part.sum()), 'long', int(long), 'verts', int(keep.sum()))
        if more is None: drop |= keep
        else: i = np.nonzero(keep)[0]; p = P[i].copy(); e = t[i] * more / L; p[:, 0] += v[0] / L * e; p[:, 2] += v[2] / L * e; I.append(i); N.append(p)
    return drop, np.concatenate(I), np.concatenate(N).astype(F4)
def perched(K, B):
    """pavilions on the flanks: slide each along its radius until it bites into the rock, then prop the free side; returns {nv: n x 4 x 4 in the export's layout}"""
    d = json.load(open(ROOT + '/out/bl/film/a2_s0.json')); b = np.memmap(ROOT + '/out/bl/film/a2_s0.bin', np.uint8, 'r'); g = d and json.load(open(ROOT + '/out/bl/film/a2_geo.json')); R = {}; moved = 0
    for nv in PAV:
        M = {}
        for f in d['frames'][::6] + d['frames'][-1:]:
            for i, q in f['sub'][0]['inst'].items():
                o = d['objs'][int(i)]
                if o['path'].startswith('palace') and g['geos'][o['geo']]['nv'] == nv:
                    for m in b[q['m'][0]:q['m'][0] + q['m'][1] * 4].view('f4').reshape(-1, 4, 4): M[tuple(np.round(m[3, :3], 1))] = m.astype(float).copy()
        for m in M.values():
            p = m[3, :3]; best = None
            for k in K:
                if np.hypot(p[0] - k.X, p[2] - k.Z) < k.R * 1.4 + 60 and p[1] < k.h - 70:
                    v = float(k.d(p - [k.X, 0, k.Z]))
                    if best is None or v < best[0]: best = (v, k)
            if best is None or abs(best[0]) > 260: continue
            v, k = best; s = np.linalg.norm(m[1, :3]); half = (24 if nv == 7778 else 15) * s; ax = np.array([k.X + k.cx, 0, k.Z + k.cz]); a = math.atan2(p[0] - ax[0], p[2] - ax[2]); r = k.reach(np.array([a]), np.array([p[1]]))[0]
            if np.isnan(r): continue
            o = np.array([math.sin(a), 0, math.cos(a)]); t = np.array([math.cos(a), 0, -math.sin(a)]); q = ax + o * (r + half * .18) + [0, p[1], 0]; m[3, :3] = q; moved += 1
            for x in (-.62, 0, .62):
                for z, h in ((.62, 26), (.15, 18)): B.add(q + (t * x + o * z) * half - [0, h * s / 2 + 1.2, 0], (.9 * s, h * s, .9 * s), a, LACQ)
            B.add(q + o * half * .1 - [0, 1.4 * s, 0], (half * 1.6, 1.6 * s, half * 1.6), a, WOOD)
        R[nv] = np.array(list(M.values()), F4)
    print('pavilions moved', moved); return R
if __name__ == '__main__':
    S = PR.spec(); K = [Rock(k, S) for k in S if k[0] == 'c' and k != 'cit']; B = Boxes()
    for j, k in enumerate(K):
        H = k.h; toward = math.atan2(-k.X, 1900 - (k.Z - 1500) * .2)
        if H > 340:
            road(k, B, toward + (.42 if j % 2 else -.42), max(130, H * .24), H * .62)
            if k.r > 120: road(k, B, toward + (-.75 if j % 2 else .75), H * .45, H * .80)
    R = perched(K, B); cut = cutmask(K); drop, bi, bp = bridges(); cut = cut | drop; P, Q, I = B.done(); print('road', len(P), 'verts', dict(zip(*np.unique(I, return_counts=True)))); np.savez(OUT, P=P, Q=Q, I=I, cut=cut, bi=bi, bp=bp, **{f'pav{k}': v for k, v in R.items()})
