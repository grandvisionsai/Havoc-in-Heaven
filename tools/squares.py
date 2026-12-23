"""Looks for straight screen-aligned edges (sides of glow cards) in the finished frames: long runs with the same small step between two neighbouring rows or columns."""
import sys, os, glob; sys.path.insert(0, 'tools')
import numpy as np, finish as F
from concurrent.futures import ProcessPoolExecutor
def runs(L, W=61):          # L: luma; steps between neighbouring rows, averaged along the row
    d = L[1:] - L[:-1]; c = np.cumsum(np.pad(d, ((0, 0), (W, 0))), 1); m = (c[:, W:] - c[:, :-W]) / W; c2 = np.cumsum(np.pad(d * d, ((0, 0), (W, 0))), 1); v = np.maximum((c2[:, W:] - c2[:, :-W]) / W - m * m, 0); s = np.sqrt(v)
    nb = np.maximum.reduce([np.abs(np.roll(m, k, 0)) for k in (-4, -3, 3, 4)]); h = (np.abs(m) > .007) & (np.abs(m) > 1.1 * s) & (np.abs(m) > 3.5 * nb); h[:6] = h[-6:] = False; h[:, :W] = False
    return h, m
def look(p):
    L = F.load(p) @ np.array((.2126, .7152, .0722), np.float32); r = []
    for nm, X in (('row', L), ('col', L.T)):
        h, m = runs(X); q = h.sum(1); y = np.nonzero(q > 12)[0]
        for i in y: x = np.nonzero(h[i])[0]; r.append((nm, int(i), int(x[0] - 61), int(x[-1]), int(q[i]), round(float(np.abs(m[i][h[i]]).mean()), 3)))
    return os.path.basename(p)[4:-4], r
if __name__ == '__main__':
    P = sorted(glob.glob('out/bl/fin/' + (sys.argv[1] if len(sys.argv) > 1 else 'fin_*.png')))
    with ProcessPoolExecutor(8) as ex:
        for n, r in ex.map(look, P, chunksize=4):
            if r: print(n, len(r), r[:4])
