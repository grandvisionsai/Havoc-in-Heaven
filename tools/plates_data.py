"""Data for the cloud plates: cu_ring.vdb / cu_sea.vdb -> signed depth in metres for the whole volume (inside +, outside -, far outside the distance to the nearest cloud), 16 bit; skies as raw floats."""
import sys, os, numpy as np, openvdb as vdb
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/blender'); F = np.float32
from cumulus_gen import *
def far(v, W, h, wrap):
    """extend the band outwards: chebyshev distance in blocks of 4 voxels, minus a safety block"""
    q = 4; n = [-(-m // q) * q for m in v.shape]; p = np.pad(v, [(0, a - b) for a, b in zip(n, v.shape)], mode='edge'); o = p.reshape(n[0] // q, q, n[1] // q, q, n[2] // q, q).max((1, 3, 5)) > 0; d = np.where(o, 0, 255).astype(np.uint8)
    for i in range(1, 60):
        g = o.copy()
        for ax in range(3):
            for s in (1, -1):
                w = np.roll(g if ax == 0 else g, s, ax)
                if not wrap[ax]: sl = [slice(None)] * 3; sl[ax] = 0 if s == 1 else -1; w[tuple(sl)] = False
                o = o | w
            g = o.copy()
        d[(d == 255) & o] = i
        if o.all(): break
    d[d == 255] = 60; D = np.repeat(np.repeat(np.repeat(d, q, 0), q, 1), q, 2)[:v.shape[0], :v.shape[1], :v.shape[2]]; return np.where(v > 0, (v - .5) * 2 * W, -W - np.maximum(D.astype(F) - 1.5, 0) * q * h).astype(np.float16)
def load(nm, n): g = vdb.read(f'{R}/out/bl/cu_{nm}.vdb', 'density'); A = np.zeros(n, F); g.copyToArray(A); return A
if 'ring' in sys.argv: n = [int((BHI[i] - BLO[i]) / HR) for i in range(3)]; v = far(load('ring', n), WR, HR, (0, 0, 0)); print('ring', v.shape, v.min(), v.max()); v.transpose(2, 1, 0).tofile(R + '/out/bl/pl_ring.bin')      # texture x, y, z = film x, y, z
if 'sea' in sys.argv: m = 640; k = int((SHI[2] - SLO[2]) / HS); v = far(load('sea', (m, m, k)), WS, HS, (1, 1, 0)); print('sea', v.shape, v.min(), v.max()); v.transpose(2, 1, 0).tofile(R + '/out/bl/pl_sea.bin')
if 'sky' in sys.argv:
    import OpenImageIO as oi
    for nm in ('d0', 'd1', 'd2', 'd3', 'dusk'): b = oi.ImageBuf(f'{R}/out/bl/pl_sky_{nm}.exr'); p = b.get_pixels(oi.FLOAT)[..., :3]; print(nm, p.shape, p[:256].mean((0, 1)), p.max()); np.concatenate([np.minimum(p, 60.), np.ones_like(p[..., :1])], -1).astype(np.float16).tofile(f'{R}/out/bl/pl_sky_{nm}.bin')
    for nm in ('d0', 'd2', 'd3', 'dusk'): b = oi.ImageBuf(f'{R}/out/bl/pl_skyh_{nm}.exr'); p = b.get_pixels(oi.FLOAT)[..., :3]; print('hi', nm, p.shape); np.concatenate([np.minimum(p, 60.), np.ones_like(p[..., :1])], -1).astype(np.float16).tofile(f'{R}/out/bl/pl_skyh_{nm}.bin')
