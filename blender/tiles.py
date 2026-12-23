"""billow.npy: periodic 3-D billow field used to break up the Somersault cloud, smoke and spray (256^3, 0..1)"""
import sys, os, subprocess, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/blender'); import sculpt as SC
N = 256; h0 = SC._h; P = [0]; SC._h = lambda i, j, k, s: h0(i % P[0], j % P[0], k % P[0], s)
def slab(a, n):
    I = np.array_split(np.arange(N), n)[a]; X, Y, Z = np.meshgrid(I / N, np.arange(N) / N, np.arange(N) / N, indexing='ij'); q = [v.ravel().astype(np.float32) for v in (X, Y, Z)]; o = np.zeros(q[0].size, np.float32)
    for f, w in ((4, .50), (9, .27), (20, .15), (43, .08)): P[0] = f; f1, _, _ = SC.cells(*[v * f for v in q], 5 + f); o += w * np.sqrt(np.maximum(1 - (f1 / .92) ** 2, 0))
    np.save(f'{R}/out/bl/_bil{a}.npy', o.reshape(X.shape).astype(np.float16))
if __name__ == '__main__':
    if len(sys.argv) > 1: slab(int(sys.argv[1]), int(sys.argv[2]))
    else:
        n = 12; J = [subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), str(a), str(n)], env=dict(os.environ, OMP_NUM_THREADS='1')) for a in range(n)]; [j.wait() for j in J]; D = np.concatenate([np.load(f'{R}/out/bl/_bil{a}.npy') for a in range(n)]); [os.remove(f'{R}/out/bl/_bil{a}.npy') for a in range(n)]; np.save(f'{R}/out/bl/billow.npy', D); print('billow', D.shape, float(D.mean()), float(D.std()))
