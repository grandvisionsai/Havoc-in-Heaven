"""Finds single odd frames: flat ones, ones that differ much more from both neighbours than those from each other, and brightness pops."""
import sys, os; sys.path.insert(0, 'tools')
import numpy as np, OpenImageIO as oi, finish as F
from concurrent.futures import ProcessPoolExecutor
def small(p):
    if not os.path.exists(p): return None
    return F.resize(F.load(p), 96, 54)
if __name__ == '__main__':
    P = [F.path('out/bl/fin/fin', i) for i in range(1440)]
    with ProcessPoolExecutor(8) as ex: X = list(ex.map(small, P, chunksize=8))
    for i, x in enumerate(X):
        if x is None: continue
        a, k, n = F.ALL[i]; m = x.mean(); s = x.std(axis=(0, 1)).mean(); t = []
        if s < .035: t.append(f'flat {s:.3f}')
        p = X[i - 1] if i and F.ALL[i - 1][:2] == (a, k) else None; q = X[i + 1] if i < 1439 and F.ALL[i + 1][:2] == (a, k) else None
        if p is not None and q is not None:
            d = min(np.abs(x - p).mean(), np.abs(x - q).mean()); e = np.abs(p - q).mean()
            if d > .02 and d > 1.5 * e: t.append(f'odd {d:.3f} vs {e:.3f}')
            if abs(m - (p.mean() + q.mean()) / 2) > .05: t.append(f'pop {m:.2f} between {p.mean():.2f} {q.mean():.2f}')
        if t: print(a, k, n, ' | '.join(t))
    print(sum(x is not None for x in X), 'frames looked at')
