"""One cloth across the two dissolves 4:3 -> 4:4 and 4:4 -> 4:5.  Both shots hold the same 12 frames of film (same camera, same body) but their cape, plumes, belts and tail come from two runs of the cloth.
Here the cloth glides from the first run to the second over these frames and both shots get the very same result, so that nothing is doubled while the pictures dissolve.
  melt.py measure                  how far the runs are apart, how fast the cloth moves of itself, what the melt adds, how much edges change
  melt.py write                    -> out/bl/film14_melt: a4_s3/4/5.bin as changed copies, everything else as links to film14   (film14 is only read)"""
import os, sys, json, shutil, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(R); OLD, NEW = 'out/bl/film14', 'out/bl/film14_melt'; S = {'f4': 4, 'f8': 8}
GEO = {32: 'cape', 34: 'belt', 35: 'belt', 36: 'belt', 37: 'belt', 38: 'plume', 39: 'plume', 40: 'tail', 33: 'collar'}; N = 12; ROWS = {34: 73, 35: 73, 36: 73, 37: 73, 40: 61}
load = lambda k: json.load(open(f'{OLD}/a4_s{k}.json'))
def rd(f, r): f.seek(r[0]); return np.frombuffer(f.read(r[1] * S[r[2]]), r[2]).copy()
def ids(J): return {o['geo']: str(i) for i, o in enumerate(J['objs']) if o['path'].startswith('wukong') and o['geo'] in GEO}
def share(n, s): x = min(max((n + .5 * s + 1) / (N + 1), 0.), 1.); return x * x * (3 - 2 * x)          # n: frame of the dissolve, s: 0 shutter opens, 1 shutter closes
def turn(u, v, w, rows):
    """between two positions of a rope (tail, plume): the directions of its pieces are mixed, not its points, so that it keeps its length"""
    n = len(u) // rows; U, V = u.reshape(rows, n, 3), v.reshape(rows, n, 3); a, b = U.mean(1), V.mean(1); da, db = np.diff(a, axis=0), np.diff(b, axis=0); la, lb = np.linalg.norm(da, axis=1), np.linalg.norm(db, axis=1); d = da / np.maximum(la, 1e-9)[:, None] * (1 - w) + db / np.maximum(lb, 1e-9)[:, None] * w; d *= ((la * (1 - w) + lb * w) / np.maximum(np.linalg.norm(d, axis=1), 1e-9))[:, None]
    c = np.concatenate([(a[:1] * (1 - w) + b[:1] * w), d]).cumsum(0); r = (U - a[:, None]) * (1 - w) + (V - b[:, None]) * w; q = lambda X, m: np.linalg.norm(X - m[:, None], axis=-1, keepdims=True); r *= (q(U, a) * (1 - w) + q(V, b) * w) / np.maximum(np.linalg.norm(r, axis=-1, keepdims=True), 1e-9); return (r + c[:, None]).reshape(-1, 3)
def sheet(u, v, w, rows, turns=60):
    """between two positions of the cape: the points are mixed, then the threads are pulled back to their length (a plain mix flattens the folds and the cape shrinks)"""
    U, V = u.reshape(rows, -1, 3), v.reshape(rows, -1, 3); X = U * (1 - w) + V * w; free = np.clip((np.linalg.norm(U - V, axis=-1) - .004) / .03, 0, 1)[..., None]; ln = lambda Y, a: np.linalg.norm(np.diff(Y, axis=a), axis=-1, keepdims=True); L = [ln(U, a) * (1 - w) + ln(V, a) * w for a in (0, 1)]
    for _ in range(turns if 0 < w < 1 else 0):
        for a in (0, 1):
            Y, f, l = (np.swapaxes(q, 0, a) for q in (X, free, L[a]))          # views: Y writes into X
            for o in (0, 1):
                i = np.arange(o, len(Y) - 1, 2); d = Y[i + 1] - Y[i]; m = np.linalg.norm(d, axis=-1, keepdims=True); k = d * ((m - l[i]) / np.maximum(m, 1e-6)) / np.maximum(f[i] + f[i + 1], 1e-3) * np.minimum(f[i] + f[i + 1], 1.); Y[i] += k * f[i]; Y[i + 1] -= k * f[i + 1]
    return X.reshape(-1, 3)
def blend(g, u, v, w): return sheet(u, v, w, 131) if g == 32 else turn(u, v, w, ROWS[g]) if g in ROWS else u * (1 - w) + v * w
def pairs(A, B):
    n0 = len(A['frames']) - N
    for n in range(N):
        x, y = A['frames'][n0 + n], B['frames'][n]; assert abs(x['T'] - y['T']) < 1e-6
        for s in range(2): yield n, s, x['sub'][s], y['sub'][s]
def measure(a, b):
    A, B = load(a), load(b); fa, fb = open(f'{OLD}/a4_s{a}.bin', 'rb'), open(f'{OLD}/a4_s{b}.bin', 'rb'); ia, ib = ids(A), ids(B); G = json.load(open(f'{OLD}/a4_geo.json'))['geos']; print(f'== 4:{a} -> 4:{b}'); g0 = G[32] if isinstance(G, list) else G['32']; print('   geo keys', {k: (v if not isinstance(v, (list, dict)) or len(str(v)) < 60 else '..') for k, v in g0.items()})
    for g, nm in GEO.items():
        if nm == 'collar': continue
        P, Q, M, C = [], [], [], []
        for n, s, x, y in pairs(A, B):
            if s: continue
            u, v = rd(fa, x['def'][ia[g]]).reshape(-1, 3), rd(fb, y['def'][ib[g]]).reshape(-1, 3); c = rd(fa, x['def'][ia[33]]).reshape(-1, 3).mean(0); w = share(n, 0); P.append(u - c); Q.append(v - c); M.append(blend(g, (u - c).astype(float), (v - c).astype(float), w))
        P, Q, M = map(np.array, (P, Q, M)); sp = lambda X: np.linalg.norm(np.diff(X, axis=0), axis=-1); nr = 131 if g == 32 else ROWS.get(g, 1); W = np.array([share(n, 0) for n in range(N)]); L = lambda X, a: np.linalg.norm(np.diff(X.reshape(N, nr, -1, 3), axis=a), axis=-1).sum((1, 2)); r = np.array([L(M, a) / (L(P, a) * (1 - W) + L(Q, a) * W) for a in ((1, 2) if nr > 1 else (2,))])
        print(f'   {nm:6} apart mean {np.linalg.norm(P - Q, axis=-1).mean():.2f} max {np.linalg.norm(P - Q, axis=-1).max():.2f} m | own speed cm/frame run 1 {sp(P).mean() * 100:.1f} (99% {np.percentile(sp(P), 99) * 100:.0f}), run 2 {sp(Q).mean() * 100:.1f} ({np.percentile(sp(Q), 99) * 100:.0f}), melted {sp(M).mean() * 100:.1f} ({np.percentile(sp(M), 99) * 100:.0f}) | edges against the runs: least {r.min():.3f} most {r.max():.3f}')
def write():
    os.makedirs(NEW, exist_ok=True)
    for f in os.listdir(OLD):
        if f in ('a4_s3.bin', 'a4_s4.bin', 'a4_s5.bin'): shutil.copyfile(f'{OLD}/{f}', f'{NEW}/{f}')          # a copy, never a link: only these are written to
        elif not os.path.exists(f'{NEW}/{f}'): os.link(f'{OLD}/{f}', f'{NEW}/{f}')
    for a, b in ((3, 4), (4, 5)):
        A, B = load(a), load(b); fa, fb = open(f'{OLD}/a4_s{a}.bin', 'rb'), open(f'{OLD}/a4_s{b}.bin', 'rb'); ga, gb = open(f'{NEW}/a4_s{a}.bin', 'r+b'), open(f'{NEW}/a4_s{b}.bin', 'r+b'); ia, ib = ids(A), ids(B); m = 0
        for n, s, x, y in pairs(A, B):
            w = share(n, s)
            for g, nm in GEO.items():
                p, q = x['def'][ia[g]], y['def'][ib[g]]; assert p[1:] == q[1:]; u, v = rd(fa, p).astype(float).reshape(-1, 3), rd(fb, q).astype(float).reshape(-1, 3); c = blend(g, u, v, w).astype(p[2]).tobytes(); assert len(c) == p[1] * S[p[2]]; ga.seek(p[0]); ga.write(c); gb.seek(q[0]); gb.write(c); m += 1
        ga.close(); gb.close(); print(f'4:{a} -> 4:{b}: {m} pieces written to both')
if __name__ == '__main__': write() if sys.argv[1:] == ['write'] else [measure(3, 4), measure(4, 5)]
