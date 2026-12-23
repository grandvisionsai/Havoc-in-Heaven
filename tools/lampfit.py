"""4:4 in two layers: how much light do cloud ring and fog take from him?  python tools/lampfit.py <alone> <in the land>   (out/bl/<name>/<name>_44_<frame>.exr) -> prints ratios"""
import sys, glob, json, numpy as np, OpenImageIO as oi
a, b = sys.argv[1:3]; R = {}
for f in sorted(glob.glob(f'out/bl/{a}/{a}_44_*.exr')):
    n = int(f[-8:-4]); g = f'out/bl/{b}/{b}_44_{n:04d}.exr'
    try: A, B = [oi.ImageBuf(x).get_pixels(oi.FLOAT) for x in (f, g)]
    except Exception as e: print(n, e); continue
    if A.shape != B.shape or A.size == 0: print(n, 'missing'); continue
    m = A[..., 3] > .98; q = m.copy()
    for ax in (0, 1):
        for d in (-1, 1): q &= np.roll(m, d, ax)
    if q.sum() < 30: q = m
    la, lb = A[q][:, :3], B[q][:, :3]; r = lb.sum(0) / la.sum(0); R[n] = float(lb.sum() / la.sum()); hi = la.sum(1) > np.percentile(la.sum(1), 70); print(n, 'pixels', int(q.sum()), 'all %.3f' % R[n], 'rgb', r.round(3), 'bright part %.3f' % (lb[hi].sum() / la[hi].sum()), 'dark part %.3f' % (lb[~hi].sum() / la[~hi].sum()))