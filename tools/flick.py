"""Looks for single bad frames in finished shots: a block of the picture that differs from the mean of its neighbours far more than in the frames around it.
  flick.py <dir>:<ak> ...      dir = fin | fin9     prints missing frames, dark/odd frames and the strongest outliers"""
import sys, os, re, glob, numpy as np, OpenImageIO as oi
from concurrent.futures import ThreadPoolExecutor
def rd(p):
    b = oi.ImageBuf(p); s = b.spec()
    if not s.width: return None
    a = b.get_pixels(oi.FLOAT)[..., :3]; h, w = a.shape[:2]; k = 8; return a[:h // k * k, :w // k * k].reshape(h // k, k, w // k, k, 3).mean((1, 3)), s.width, os.path.getsize(p)
for A in sys.argv[1:]:
    d, ak = A.split(':'); F = sorted(glob.glob(f'out/bl/{d}/{d}_{ak}_*.png')); N = [int(f[-8:-4]) for f in F]
    with ThreadPoolExecutor(12) as ex: R = list(ex.map(rd, F))
    bad = [n for n, r in zip(N, R) if r is None or r[1] != 1920]; I = {n: r[0] for n, r in zip(N, R) if r}; gaps = sorted(set(range(max(N) + 1)) - set(N)); print(f'== {ak}: {len(N)} frames, up to {max(N)}, gaps {gaps[:12]}{"..." if len(gaps) > 12 else ""}, unreadable or wrong size {bad}')
    S = {}
    for n in I:
        if n - 1 in I and n + 1 in I: D = np.abs(I[n] - (I[n - 1] + I[n + 1]) / 2).mean(2); h, w = D.shape; S[n] = D[:h // 9 * 9, :w // 12 * 12].reshape(9, h // 9, 12, w // 12).mean((1, 3))
    out = []
    for n in S:
        nb = [S[m] for m in range(n - 4, n + 5) if m in S and abs(m - n) > 1]
        if len(nb) < 3: continue
        q = S[n] / (np.max(nb, 0) + .006); j = np.unravel_index(q.argmax(), q.shape); out.append((q[j], n, j, S[n][j]))
    print('   ', '  '.join(f'f{n} x{(j[1] + .5) / 12:.2f} y{(j[0] + .5) / 9:.2f} {q:.1f}x ({v:.3f})' for q, n, j, v in sorted(out, reverse=True)[:8]))
