"""How does he move? Turning speed of every body part per frame, from the film data: stiff stretches and pops.  python tools/motion.py"""
import json, math, os, sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
D = 'out/bl/film14/'; PARTS = {'hips': 'hips/Mesh', 'chest': 'spine/chest/Mesh', 'armL': 'uArmL/fArmL/Mesh', 'armR': 'uArmR/fArmR/Mesh', 'legL': 'thighL/shinL/Mesh', 'legR': 'thighR/shinR/Mesh', 'staff': 'staff/Scene/wukong/Group/Group/Mesh'}
REL = {'chest': 'hips', 'head': 'chest', 'armL': 'chest', 'armR': 'chest', 'legL': 'hips', 'legR': 'hips', 'staff': None, 'hips': None}
def rot(M): R = M[..., :3, :3]; return R / np.linalg.norm(R, axis=-2, keepdims=True)
def ang(A, B): t = np.einsum('...ij,...ij->...', A, B); return np.degrees(np.arccos(np.clip((t - 1) / 2, -1, 1)))
def one(ak):
    a, k = ak; j = json.load(open(f'{D}a{a}_s{k}.json', encoding='utf-8')); b = np.memmap(f'{D}a{a}_s{k}.bin', np.uint8, 'r'); P = [o['path'] for o in j['objs']]; T = {n: [] for n in [*PARTS, 'head']}; size = []; t = []
    for f in j['frames']:
        s = f['sub'][0]; o, n, ty = s['M']; M = np.frombuffer(b[o:o + n * 8].tobytes(), ty).reshape(-1, 4, 4).transpose(0, 2, 1); ix = {}
        for i, q in enumerate(s['ob']):
            for nm, e in PARTS.items():
                if nm not in ix and P[q].endswith(e): ix[nm] = i
        for nm in PARTS: T[nm].append(M[ix[nm]] if nm in ix else np.full((4, 4), np.nan))
        h = np.array(s['headM'], float).reshape(4, 4).T; T['head'].append(h); c = s['cam']; d = np.linalg.norm(h[:3, 3] - np.array(c['pos'])); size.append(1.8 / max(d, .05) / (2 * math.tan(math.radians(c['fov']) / 2))); t.append(f['t'])
    t = np.array(t); fps = 24; W = {}
    for nm in T:
        R = rot(np.array(T[nm])); p = REL[nm]; R = np.einsum('nji,njk->nik', rot(np.array(T[p])), R) if p else R; W[nm] = np.array([ang(R[i], R[i + 1]) for i in range(len(R) - 1)]) * fps
    return a, k, t, np.array(size), W
if __name__ == '__main__':
    S = [(1, k) for k in range(4)] + [(2, k) for k in range(11)] + [(4, k) for k in range(6)]
    with ProcessPoolExecutor(6) as ex: Q = list(ex.map(one, S))
    print('shot  size  | median turning speed, degrees per second: chest head armL armR legL legR staff | stiff stretches | pops')
    for a, k, t, size, W in Q:
        body = ['chest', 'head', 'armL', 'armR', 'legL', 'legR']; X = np.array([W[n] for n in body]); m = np.nanmax(X, 0); n = len(m); w = 8; st = []; i = 0
        slow = m < 9
        while i < n:
            if slow[i]:
                e = i
                while e < n and slow[e]: e += 1
                if e - i >= w: st.append(f'n{i}-{e} ({(e - i) / 24:.1f}s)')
                i = e
            else: i += 1
        pop = []
        for q in body:
            v = W[q]
            for i in range(2, n - 2):
                nb = max(np.nanmedian([v[i - 2], v[i - 1], v[i + 1], v[i + 2]]), 12)
                if v[i] > 4 * nb and v[i] > 160: pop.append(f'{q} n{i} {v[i]:.0f} vs {nb:.0f}')
        print(f'{a}:{k} {np.median(size) * 100:5.0f}% | ' + ' '.join(f'{np.nanmedian(W[q]):5.0f}' for q in body + ['staff']) + ' | ' + (', '.join(st) or '-') + ' | ' + ('; '.join(pop[:7]) or '-') + (f' +{len(pop) - 7}' if len(pop) > 7 else ''))
