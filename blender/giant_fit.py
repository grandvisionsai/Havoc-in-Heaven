"""Fit the gorget under the jaw: the lowest path of chin and jaw over all frames of shots 1-4 (torso space) pushes the collar down. Rerun after a change of head size, head sculpt, torso or acting:  python blender/giant_fit.py"""
import json, os, re, sys, numpy as np
R_ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R_ + '/blender'); import giant_head as GH
C = .12; MARGIN = .18
T4 = lambda v: np.array([[1, 0, 0, v[0]], [0, 1, 0, v[1]], [0, 0, 1, v[2]], [0, 0, 0, 1.]]); S4 = lambda s: np.diag([s, s, s, 1.]); inv = np.linalg.inv
def rig():
    """head scale, pivot and mood function straight from giant_rig.py (which itself needs Blender)"""
    s = open(R_ + '/blender/giant_rig.py', encoding='utf-8-sig').read(); g = lambda p: re.search(p, s); HS, SH = float(g(r'HS = ([\d.]+)')[1]), float(g(r'SH = ([\d.]+)')[1]); PIV = np.array(eval(g(r'PIV = np\.array\((\([^)]*\))\)')[1])); i = s.index('    def face(s, t, k):'); j = s.index('    def frame(s, t', i)
    ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1)); ns = dict(np=np, ss=ss); exec('class X:\n' + s[i:j], ns); return T4(PIV) @ S4(SH) @ T4(-PIV) @ S4(HS), ns['X']().face
def sweep(step=1, sub=9):
    """chin and jaw points in torso space, frame by frame"""
    HL, face = rig(); hd = np.load(R_ + '/out/bl/gia_head.npz'); P = hd['P'] + hd['N'] * hd['dt'][:, None]; P = P[np.nonzero((P[:, 1] < -.35) & (P[:, 1] > -1.75) & (P[:, 2] > -.15))[0][::sub]].astype(np.float32); D = R_ + ('/out/bl/film2/' if os.path.exists(R_ + '/out/bl/film2/a3.ok') else '/out/bl/film/')
    for k in (1, 2, 3, 4):
        s = json.load(open(f'{D}a3_s{k}.json')); b = np.memmap(f'{D}a3_s{k}.bin', np.uint8, 'r')
        for f in s['frames'][::step]:
            if f['t'] >= 43: break
            q = f['sub'][0]; ia = {o: c for c, o in enumerate(q['ob'])}
            if not {5, 29, 32} <= ia.keys(): continue
            M = b[q['M'][0]:q['M'][0] + q['M'][1] * 8].view(np.float64).reshape(-1, 4, 4).transpose(0, 2, 1); X = M[ia[32]]; r = (inv(X) @ M[ia[29]])[:3, :3]; r = r / np.linalg.norm(r, axis=0); ja = float(np.arctan2(r[2, 1], r[1, 1])); T = inv(M[ia[5]]) @ X @ HL; yield k, f['t'], GH.pose(P, face(f['t'], np.clip(abs(ja) / .42, 0, 1.2))) @ T[:3, :3].T + T[:3, 3]
def cell(P): return np.clip(((P[:, 0] + 9) / C).astype(int), 0, 149), np.clip(((P[:, 2] + 9) / C).astype(int), 0, 149)
def fit():
    H = np.full((150, 150), 99.); n = 0
    for _, _, W in sweep(): np.minimum.at(H, cell(W), W[:, 1]); n += 1
    p = np.pad(H, 3, constant_values=99.); H = np.min([p[3 + a:153 + a, 3 + b:153 + b] for a in range(-3, 4) for b in range(-3, 4) if a * a + b * b < 11], 0); E = np.minimum(H, 21.5)       # reach of the moving jaw, a little wider
    for _ in range(3): p = np.pad(E, 1, mode='edge'); E = np.minimum(E, sum(p[1 + a:151 + a, 1 + b:151 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)) / 9)
    f = R_ + '/out/bl/gia_torso.npz'; d = dict(np.load(f)); P0 = d.get('P0', d['P']); P = P0.copy(); u, v = (P[:, 0] + 9) / C - .5, (P[:, 2] + 9) / C - .5; i, j = np.clip(u.astype(int), 0, 148), np.clip(v.astype(int), 0, 148); a, b = u - i, v - j; e = (E[i, j] * (1 - a) + E[i + 1, j] * a) * (1 - b) + (E[i, j + 1] * (1 - a) + E[i + 1, j + 1] * a) * b - MARGIN; k = .25; w = np.maximum(k - np.abs(P[:, 1] - e), 0) / k; P[:, 1] = np.minimum(P[:, 1], e) - w * w * k / 4; d.update(P=P.astype(np.float32), P0=P0); np.savez(f, **d); print('gorget fitted over', n, 'frames; moved', int((P0[:, 1] - P[:, 1] > .01).sum()), 'verts, at most %.2f' % (P0[:, 1] - P[:, 1]).max())
def check():
    """independent test: densest frames, does any torso vertex of the same column still lie above the jaw?"""
    P = np.load(R_ + '/out/bl/gia_torso.npz')['P']; t = cell(P); worst = {}
    for k, tm, W in sweep(3, 4): H = np.full((150, 150), 99.); np.minimum.at(H, cell(W), W[:, 1]); q = P[:, 1] - H[t]; worst[k] = max(worst.get(k, (-9, 0, 0)), (float(q.max()), round(tm, 2), int((q > 0).sum())))
    print('worst overlap per shot (height, time, verts):', {k: (round(v[0], 3), *v[1:]) for k, v in worst.items()})
if __name__ == '__main__': 'check' in sys.argv or fit(); check()
