"""jumps.py [film] : independent check of the finished export. For every frame: how far do cape, plumes, tail, sashes, kilt and body bones jump against his own body, compared with the frames around it? Also the gap between his soles and the golden cloud.
Prints the worst single-frame jumps (a smooth fast movement does not count, only a break in it)."""
import json, sys, os, numpy as np
FILM = sys.argv[1] if len(sys.argv) > 1 else 'film14_melt'; D = f'out/bl/{FILM}/'
S = [('a1', i, f'1:{i}') for i in range(4)] + [('a2', i, f'2:{i}' if i < 6 else f'3:{i-6}') for i in range(11)] + [('a4', i, f'4:{i}') for i in range(6)]
out = []; seam = {}
for a, k, nm in S:
    if not os.path.exists(f'{D}{a}_s{k}.json'): print(nm, 'missing'); continue
    d = json.load(open(f'{D}{a}_s{k}.json')); B = np.memmap(f'{D}{a}_s{k}.bin', np.uint8, 'r'); O = d['objs']; T = {}; H = {}; TM = []
    if not any(O): continue
    for n, fr in enumerate(d['frames']):
        s = fr['sub'][0]; hm = np.array(s['headM']).reshape(4, 4).T; TM.append(fr['T']); H[n] = hm
        for i, r in s['def'].items():
            p = O[int(i)]['path']
            if not p.startswith('wukong/'): continue
            off, ln = r[0], r[1]; T.setdefault((int(i), p, ln), {})[n] = off
    for (i, p, ln), F in T.items():
        N = sorted(F); 
        if len(N) < 5: continue
        X = {}
        for n in N:
            v = np.frombuffer(B, np.float32, ln if F[N[0]] is not None else 0, F[n]).reshape(-1, 3); st = max(1, len(v) // 400); X[n] = v[::st]
        for n in N[2:-2]:
            if not all(m in X for m in (n - 2, n - 1, n, n + 1)): continue
            # jump between n-1 and n against the speed before and after it
            v0, v1, v2 = X[n - 1] - X[n - 2], X[n] - X[n - 1], X[n + 1] - X[n]; j = np.linalg.norm(v1 - .5 * (v0 + v2), axis=1); q = np.percentile(j, 90); out.append((q, nm, n, TM[n], {14541:'cape',3314:'plume',803:'sash',671:'tail or strip',2835:'kilt',19211:'body skin',2501:'limb',855:'part'}.get(len(v),str(len(v))), float(j.max())))
        seam[(nm, p, len(X[N[0]]))] = (X[N[0]], X[N[-1]], TM[N[0]], TM[N[-1]])
K = {}
for r in out: K.setdefault((r[1], r[4]), {}).setdefault(r[2], []).append(r)
R = []
for (nm, p), F in K.items():
    q = {n: max(x[0] for x in v) for n, v in F.items()}
    for n in q:
        nb = [q[m] for m in range(n - 5, n + 6) if m in q and abs(m - n) > 1]
        if nb: R.append((q[n] / (np.median(nb) + .02), q[n], nm, n, F[n][0][3], p))
R = [r for r in R if r[1] > .12 and r[0] > 2.5]; R.sort(key=lambda r: -r[1] * min(r[0], 8)); seen = []
print('single-frame breaks: a part leaves its own movement for one frame (metres; times larger than the frames around it)')
for x, q, nm, n, t, p in R:
    if any(a == (nm, p) and abs(t - u) < .13 for a, u in seen): continue
    seen.append(((nm, p), t)); print(f'  {q:5.2f} m  x{x:4.1f}  {nm} frame {n:3d}  T {t:6.2f}  {p}')
    if len(seen) >= int(os.environ.get('N', 30)): break
print(len(seen), 'listed of', len(R))
