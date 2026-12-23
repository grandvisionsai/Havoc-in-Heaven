"""Re-sculpts Wukong's armour: base = the film piece as a smoothed level set (so it still fits the rig), relief = carved here. armor.py builds out/bl/arm_<b>.npz"""
import sys, os, json, time, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/blender')
from sculpt import *
_d = {}
def part(b):
    if not _d: _d['j'] = json.load(open(R + '/out/bl/hs.json')); _d['b'] = open(R + '/out/bl/hs.bin', 'rb').read()
    m = _d['j']['meshes'][b]; a = lambda r, t: np.frombuffer(_d['b'], t, r[1], r[0]); P = a(m['rest'], np.float32).reshape(-1, 3); T = a(m['idx'], np.uint32).reshape(-1, 3); e = P[T]; k = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1) > 1e-14; return P, T[k]
import ornament as O
def lerpt(x, X, Y):
    """smooth interpolation of a small table"""
    X, Y = np.array(X, float), np.array(Y, float); q = np.linspace(X[0], X[-1], 400); y = np.interp(q, X, Y); k = np.exp(-.5 * (np.arange(-40, 41) / 14.) ** 2); k /= k.sum(); y = np.convolve(np.pad(y, 40, mode='reflect', reflect_type='odd'), k, 'valid'); return np.interp(x, q, y)
def quads(nv, nu, close): i = np.arange(nv * nu).reshape(nv, nu); j = np.roll(i, -1, 1) if close else i[:, 1:]; i = i if close else i[:, :-1]; return np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)
def lift(P, h, close):
    """displace grid P (nv,nu,3) by h along its outward normal"""
    du = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) if close else np.gradient(P, axis=1); dv = np.gradient(P, axis=0); n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12); return P + n * h[..., None], n
def cavity(P, Q, it=14, sc=900.):
    """+ on ridges, - in recesses: mean offset from the smoothed surface"""
    N = vnormals(P, Q); c = np.zeros(len(P)); deg = np.maximum(np.bincount(Q.ravel(), minlength=len(P)), 1).astype(F) * 4; X = P.astype(np.float64).copy()
    for _ in range(it): s = X[Q].sum(1); X = np.stack([np.bincount(Q.ravel(), np.repeat(s[:, i], 4), len(P)) for i in range(3)], 1) / deg[:, None]
    return np.clip(((P - X) * N).sum(1) * sc, -1, 1).astype(F)
class Piece:
    def __init__(s, b, sc=900.): s.b = b; s.sc = sc; s.V, s.Q, s.K, s.C = [], [], [], []; s.n = 0; s.t = time.time()
    def add(s, P, Q, k): P = np.asarray(P, F).reshape(-1, 3); Q = np.asarray(Q, np.int32); k = np.broadcast_to(np.asarray(k, F), (len(P),)) if np.ndim(k) < 1 else np.asarray(k, F).ravel(); s.V.append(P); s.Q.append(Q + s.n); s.K.append(k); s.C.append(cavity(P, Q, sc=s.sc)); s.n += len(P); return s
    def grid(s, P, h, k, close=False): D, n = lift(P, h, close); return s.add(D, quads(P.shape[0], P.shape[1], close), np.broadcast_to(k, h.shape))
    def save(s): P, Q, K, C = [np.concatenate(v) for v in (s.V, s.Q, s.K, s.C)]; np.savez(f'{R}/out/bl/arm_{s.b}.npz', P=P, Q=Q, k=K, cav=C); print(s.b, len(P), 'verts', P.min(0).round(3), P.max(0).round(3), '%.1f s' % (time.time() - s.t), flush=True)
class Lay:
    """height + material layers on a grid, metres"""
    def __init__(s, sh): s.h = np.zeros(sh, F); s.k = np.zeros(sh, F)
    def put(s, m, h, k=None, soft=0): m = np.asarray(m, F); s.h = s.h * (1 - m) + (h) * m; s.k = np.where(m > .5, k, s.k) if k is not None else s.k; return s
    def over(s, h, k=None): m = h > s.h; s.h = np.maximum(s.h, h); s.k = np.where(m, k, s.k) if k is not None else s.k; return s
def band(x, a, b, e=.0008): return ss(a - e, a, x) * ss(b + e, b, x)
def roll(x, c, r, h): return h * np.sqrt(np.maximum(1 - ((x - c) / r) ** 2, 0))
def beads(u, x, c, r, h, pitch=None): p = pitch or r * 2.15; a = (u / p + .5) % 1 - .5; return h * np.sqrt(np.maximum(1 - ((x - c) / r) ** 2 - (a * p / r) ** 2, 0))
def roundel(L, x, y, R0, dome=.007, orn='dragon', rot=0., ground=1, hgt=.0042, flip=False):
    """domed mirror plate with rolled rim, bead ring and relief at local coordinates x,y (metres)"""
    r = np.hypot(x, y); a = np.arctan2(y, x); m = ss(R0 + .0006, R0 - .0002, r); c, s_ = np.cos(rot), np.sin(rot); u, v = (x * c + y * s_) * (-1 if flip else 1), -x * s_ + y * c; q = R0 * .80; o = O.sample(orn, u / q / 2 / .98 + .5, v / q / 2 / .98 + .5, False) * (r < q); H = .003 + dome * np.sqrt(np.maximum(1 - (r / R0) ** 2, 0)) + o * hgt; H = H + roll(r, R0 - .0030, .0032, .0032); K = np.where((o < .10) & (r < q), ground, 0); bd = beads(a * (R0 - .0085), r, R0 - .0085, .0019, .0019); H = np.maximum(H, .003 + dome * .55 + bd * 1.0 * (bd > 0) + .0001); K = np.where(bd > 0, 0, K); return L.put(m, H, K)
def rope(L, d, s_, r=.0042, k=2., base=.0035): """cord at signed distance d along arc s_"""; q = np.abs(d) < r; h = np.where(q, base + O.sample('rope', s_ / (r * 5.), np.clip(d / r / 2 + .5, 0, .999)) * r * 1.5, 0); return L.over(h, k)
def ell_shell(y, th, F_, S_, B_, p=2.25, x0=0., z0=0.):
    """superellipse cross-section: front, side, back radii tables per row"""
    c, s_ = np.cos(th), np.sin(th); rz = np.where(c > 0, F_, B_); r = (np.abs(c / rz) ** p + np.abs(s_ / S_) ** p) ** (-1 / p); return np.stack([x0 + r * s_, y, z0 + r * c], -1)
def arc(P): d = np.linalg.norm(np.diff(P, axis=1), axis=-1); s = np.c_[np.zeros(len(P)), np.cumsum(d, 1)]; return s
def torso():
    e = .00072; ys = np.linspace(-.168, .287, int(.455 / e)); nu = int(.93 / e); th = np.linspace(-np.pi, np.pi, nu, endpoint=False); Y, T = np.meshgrid(ys, th, indexing='ij')
    yy = [-.17, -.143, -.098, -.053, -.008, .037, .082, .127, .172, .217, .262, .29]; Fr = lerpt(Y, yy, [.094, .091, .094, .100, .108, .116, .124, .127, .118, .100, .088, .084]); Si = lerpt(Y, yy, [.118, .115, .116, .122, .136, .148, .158, .161, .154, .140, .124, .120]); Ba = lerpt(Y, yy, [.095, .092, .092, .097, .105, .112, .118, .120, .113, .097, .088, .085]); P = ell_shell(Y, T, Fr, Si, Ba)
    a = arc(P); s_ = a - a[:, [nu // 2]]; half = a[:, [-1]] / 2; bk = np.where(s_ > 0, s_ - half, s_ + half); X = np.abs(s_); L = Lay(Y.shape); w = .0205; o = O.sample('shan', s_ / w, Y / (w * np.sqrt(3))); L.h = o * .0042; L.k = np.where(o < .06, 1, 0)
    for v in (-.106, -.066): rope(L, Y - v - .004 * np.cos(T * 2), s_)
    for sg in (1, -1): d = (Y - .075) + sg * -.0 - .62 * (X - .0) + .0; rope(L, (Y - (.070 - .55 * X)) * .876, X * 1.14) if sg > 0 else rope(L, (Y - (.080 + .95 * X)) * .725, X * 1.38)
    m = np.minimum(ss(.0225, .0219, X), ss(.060, .061, Y)); g = O.sample('meander', s_ / .0145, Y / .0145); L.put(m, .0042 + g * .0016 * (X < .0145) + roll(X, .0188, .003, .0022), np.where((g < .2) & (X < .0145), 1, 0))
    for sg in (1, -1): roundel(L, s_ - sg * .067, Y - .138, .0535, flip=sg < 0, rot=.35)
    roundel(L, s_, Y + .012, .0600, dome=.010, orn='scroll', hgt=.0030); r = np.hypot(s_, Y + .012); L.over(np.where(r < .024, .0125 + np.sqrt(np.maximum(1 - (r / .024) ** 2, 0)) * .010, 0), 5); L.over(np.where(np.abs(r - .0255) < .0032, .0155 + roll(r, .0255, .0032, .0030), 0), 0); L.over(beads(np.arctan2(Y + .012, s_) * .031, r, .031, .0022, .0165, .0052) * (np.abs(r - .031) < .0022), 0)
    roundel(L, bk, Y - .10, .080, dome=.008, rot=1.2)
    r = np.hypot(s_, (Y - .076) * 1.0); kn = np.abs(((np.arctan2(Y - .076, s_) / np.pi * 4) % 1) - .5); L.over(np.where(r < .0125, .0085 + .0075 * np.sqrt(np.maximum(1 - (r / .0125) ** 2, 0)) * (.75 + .5 * kn), 0), 2)
    for c0, c1, f in ((.247, .287, 1), (-.168, -.128, -1)):
        m = band(Y, c0, c1); u = (Y - c0) / (c1 - c0); u = u if f > 0 else 1 - u; lo = O.sample('lotus', s_ / .0135, np.clip((u - .22) / .62, 0, .999)) * ((u > .22) & (u < .84)); H = .0040 + lo * .0030 + roll(u, .11, .11, .0032) + roll(u, .92, .08, .0036); L.put(m, H, np.where((lo < .08) & (u > .22) & (u < .84), 1, 0))
    p = Piece(16); p.grid(P, L.h, L.k, True); return p
def tube(b, y0, y1, yy, Fr, Si, Ba, main, e=.0007, p=2.08, cut=None, per=.40):
    """arm or leg plate around the y axis; main(L,s,Y,T,X,half) draws the relief"""
    ys = np.linspace(y0, y1, int((y1 - y0) / e)); nu = int(per / e); th = np.linspace(-np.pi, np.pi, nu, endpoint=False); Y, T = np.meshgrid(ys, th, indexing='ij'); Y = cut(Y, T) if cut else Y; P = ell_shell(Y, T, lerpt(Y, yy, Fr), lerpt(Y, yy, Si), lerpt(Y, yy, Ba), p); a = arc(P); s_ = a - a[:, [nu // 2]]; L = Lay(Y.shape); main(L, s_, Y, T, a[:, [-1]] / 2); pc = Piece(b); pc.grid(P, L.h, L.k, True); return pc
def plates(L, s_, Y, edges, orn, hgt, bev=.0045, thick=.0045, sc=.075, rim=.0050):
    """overlapping lames: edges = lower rims (top one lies on top); each carries relief, rolled rim and beads"""
    for i, (e0, e1, amp, n) in enumerate(edges):
        lo = e0 - amp * np.abs(np.sin(s_ * n)) ** .7 if n else e0; m = ss(lo - .0004, lo + .0004, Y) * ss(e1 + .0004, e1 - .0004, Y); d = Y - lo; f = np.clip((d - .012) / .004, 0, 1); o = O.sample(orn, s_ / sc + i * .37, Y / sc + i * .21) * f; H = thick * (1 - .55 * ss(0, e1 - e0, d)) + o * hgt + roll(d, rim * .55, rim * .55, .0022) + beads(s_, d, rim + .0032, .0016, .0016, .0040); L.put(m, H, np.where((o < .07) & (d > .013), 1, 0))
def bracer():
    def main(L, s_, Y, T, hf):
        bk = np.where(s_ > 0, s_ - hf, s_ + hf); plates(L, s_, Y, [(-.243, -.150, 0, 0)], 'scroll', .0026, sc=.082); plates(L, bk, Y, [(-.160, -.075, .010, 45), (-.090, -.010, .010, 45), (-.030, .080, .012, 45)], 'scroll', .0026, sc=.082)
        for v in (-.214, -.205, -.170): rope(L, Y - v, s_, .0040, 2., .0040)
        m = np.minimum(ss(.0190, .0184, np.abs(bk)), band(Y, -.150, .020)); u = np.abs(bk) / .0184; w = np.abs(((Y / .017) % 1) - .5); L.put(m, .0085 + .010 * (1 - u) ** 1.0 + .0020 * ss(.18, .10, w) * (1 - u) + roll(np.abs(bk), .0165, .0022, .0016), 0)
        m = np.minimum(ss(.0125, .0119, np.abs(s_)), band(Y, -.200, .030)); L.put(m, .0030 + .0006 * np.cos(s_ * 900) * 0, 3); 
        for v in (-.145, -.085, -.025): b_ = np.maximum(np.abs(s_) - .015, np.abs(Y - v) - .0075); L.over(np.where((b_ < 0) & (b_ > -.0038), .0068, 0), 0); L.over(np.where((np.abs(Y - v) < .0052) & (np.abs(s_) < .017), .0050, 0), 3)
        roundel(L, bk, Y - .012, .0215, dome=.006, orn='scroll', hgt=.0016)
    pk = lambda Y, T: Y + np.clip((Y + .10) / .15, 0, 1) ** 2 * (.030 * ss(.9, 0., np.abs(np.abs(T) - np.pi)) - .020 * ss(1.2, .2, np.abs(T)))
    return tube(11, -.243, .050, [-.25, -.225, -.196, -.167, -.137, -.108, -.079, -.049, -.020, .009, .05, .09], [.0415, .0375, .0375, .039, .041, .0435, .047, .050, .052, .054, .058, .062], [.0415, .0375, .0375, .039, .041, .0435, .047, .050, .052, .053, .056, .060], [.0415, .0375, .0375, .039, .041, .0435, .047, .050, .052, .055, .060, .064], main, cut=pk, per=.35)
def greave():
    def main(L, s_, Y, T, hf):
        bk = np.where(s_ > 0, s_ - hf, s_ + hf); plates(L, s_, Y, [(-.372, -.250, .0, 0), (-.262, -.155, .012, 26), (-.175, -.055, .012, 26)], 'scroll', .0028, sc=.088)
        for v in (-.345, -.336): rope(L, Y - v, s_, .0042, 2., .0040)
        m = np.minimum(ss(.0230, .0224, np.abs(s_)), band(Y, -.318, -.050)); u = np.abs(s_) / .0224; L.put(m, .0090 + .0115 * (1 - u) + .0018 * O.sample('fish', s_ / .0112 + .5, Y / .020) * (1 - u ** 4) + roll(np.abs(s_), .0205, .0024, .0018), 0)
        m = np.minimum(ss(.0150, .0144, np.abs(bk)), band(Y, -.330, -.060)); L.put(m, .0030, 3)
        for v in (-.29, -.21, -.13): b_ = np.maximum(np.abs(bk) - .018, np.abs(Y - v) - .009); L.over(np.where((b_ < 0) & (b_ > -.0044), .0074, 0), 0); L.over(np.where((np.abs(Y - v) < .0062) & (np.abs(bk) < .020), .0052, 0), 3)
        q = ((s_ / .058) ** 2 + ((Y - .010) / .062) ** 2) ** .5; o = O.sample('dragon', s_ / .095 + .5, (Y - .010) / .095 + .5, False) * (q < .78); L.put(ss(1.01, .995, q), .006 + .016 * np.sqrt(np.maximum(1 - q * q, 0)) + o * .0038 + roll(q, .945, .055, .0028), np.where((o < .1) & (q < .78), 1, 0))
        L.put(band(Y, .038, .070) * (q > 1.0), .0035 + .0035 * O.sample('lotus', s_ / .014, np.clip((Y - .038) / .030, 0, .999)), 0)
    return tube(20, -.372, .070, [-.38, -.347, -.303, -.26, -.217, -.173, -.13, -.087, -.043, 0., .044, .08], [.042, .038, .041, .050, .058, .063, .067, .068, .070, .070, .068, .068], [.045, .042, .044, .048, .053, .058, .061, .062, .063, .062, .062, .062], [.048, .045, .048, .053, .058, .062, .065, .066, .067, .067, .066, .066], main, per=.43, e=.0008)
def belt():
    p = Piece(27); e = .0007; ys = np.linspace(.006, .096, int(.09 / e)); nu = int(.80 / e); th = np.linspace(-np.pi, np.pi, nu, endpoint=False); Y, T = np.meshgrid(ys, th, indexing='ij'); P = ell_shell(Y, T, .121 + Y * 0, .133 + Y * 0, .106 + Y * 0, 2.2); a = arc(P); s_ = a - a[:, [nu // 2]]; L = Lay(Y.shape); u = (Y - .006) / .09; L.h[:] = .0025; L.k[:] = 3; L.h += .0005 * O.sample('meander', s_ / .010, Y / .010); L.over(.0030 + roll(u, .055, .055, .0046), 0); L.over(.0030 + roll(u, .945, .055, .0046), 0); L.over(beads(s_, Y, .0205, .0022, .0052, .0049) * (np.abs(Y - .0205) < .0022), 0); L.over(beads(s_, Y, .0815, .0022, .0052, .0049) * (np.abs(Y - .0815) < .0022), 0)
    pit = a[0, -1] / 12; c = (s_ / pit) % 1 - .5; dx = c * pit; b_ = np.maximum(np.abs(dx) - .0225, np.abs(Y - .051) - .0235); r = np.hypot(np.maximum(np.abs(dx) - .0165, 0), np.maximum(np.abs(Y - .051) - .0175, 0)) - .006; o = O.sample('scroll', dx / .05 + np.floor(s_ / pit) * .31, Y / .05); L.put(ss(.0004, -.0002, r), .0062 + np.where(r < -.0050, .0010 + o * .0022, roll(r, -.0026, .0027, .0022)), np.where(r < -.0050, 4, 0)); p.grid(P, L.h, L.k, True); g = beast(.0010, sc=.52); X = g[0] * .60; X = np.stack([X[:, 2], X[:, 1], X[:, 0]], 1) + (0, .044, .072); p.add(X, g[1][:, ::-1], g[2]); return p
def flap(b, y0, w0, w1, z0, z1):
    e = .0006; W = w1; ys = np.linspace(y0, 0, int(-y0 / e)); q = np.linspace(-1, 1, int(2.05 * W / e)); Y, U = np.meshgrid(ys, q, indexing='ij'); f = Y / y0; hw = mix(w0, w1, f ** .8); tip = .030 * (1 - np.abs(U) ** 2.2); Y2 = Y * 1. - tip * f ** 6; bend = mix(z0, z1, f) * np.abs(U) ** 2; P = np.stack([U * hw, Y2, -.004 + bend + .004 * f], -1); s_ = U * hw; L = Lay(Y.shape); ed = (1 - np.abs(U)) * hw; bt = (Y - y0); rows = [(y0 + .016 + i * .058, y0 + .016 + (i + 1) * .058 + .010) for i in range(int(-y0 / .058) + 1)]
    for lo, hi in rows: d = Y - lo; pw = .0148; c = (s_ / pw) % 1 - .5; dx = c * pw; r = np.hypot(np.maximum(np.abs(dx) - .0040, 0), np.maximum(.0040 - d, 0)) - .0030; inn = (r < 0) & (d > .0008) & (Y < hi); H = .0048 * (1 - .60 * np.clip(d / .066, 0, 1)) + .0010 * ss(0, -.0016, r) + .0012 * np.sqrt(np.maximum(1 - (dx / .0062) ** 2, 0)); H = H + np.where(np.abs(np.hypot(dx, d - .030) - .0026) < .0009, .0007, 0); L.put(inn, H, 0); cd = np.abs(d - .042) < .0032; L.over(np.where(cd & (Y < hi), .0036 + O.sample('rope', s_ / .016, np.clip((d - .042) / .0064 + .5, 0, .999)) * .0030, 0), 2)
    L.k = np.where(L.h < .0002, 3, L.k); m = np.maximum(ss(.0130, .0124, ed), ss(.0150, .0144, bt)); mm = O.sample('meander', np.where(ed < bt, Y, s_) / .0078, np.minimum(ed, bt) / .0078 - .27); inn = (np.minimum(ed, bt) > .0030) & (np.minimum(ed, bt) < .0106); L.put(m, .0052 + roll(np.minimum(ed, bt), .0014, .0016, .0020) + roll(np.minimum(ed, bt), .0118, .0013, .0016) + mm * inn * .0012, np.where(inn & (mm < .2), 1, 0)); L.put(band(Y, -.020, .001), .0060 + roll(Y, -.010, .010, .003), 0); L.h *= 1.; p = Piece(b); p.grid(P, L.h, L.k); B = P.copy(); B[..., 2] -= .0030; p.add(B, quads(*Y.shape, False)[:, ::-1], 3); return p
NZ = (.8, -.6)
def _buns():
    out = []
    for ring, (n, x0, r0, rad) in enumerate(((7, .062, .100, .0168), (7, .034, .112, .0150))):
        for i in range(n): a = np.radians(82 - (i + .5 * ring) * 19); y, z = .030 + r0 * .80 * np.sin(a), r0 * np.cos(a); m = np.array((.55, .80 * np.sin(a), np.cos(a))); m /= np.linalg.norm(m); z > .012 and out.append(((x0 - .0015 * i, y, z, *m), rad - .0006 * i))
    return out
BUNS = _buns()
def beast(h=.0011, sc=1., horns=True):
    """guardian lion-dragon mask facing +x, y up, origin inside the skull; returns P, Q, material"""
    def sdf(p):
        x, y, z0 = p; z = np.sqrt(z0 * z0 + 1e-8); q = (x, y, z); d = ell(q, (.018, .032, 0), (.094, .076, .104)); d = smin(d, ell(q, (.105, .006, 0), (.042, .030, .036)), .022); d = smin(d, ell(q, (.086, .000, .046), (.034, .026, .030)), .018); d = smin(d, ell(q, (.137, .017, 0), (.018, .015, .023)), .010); d = smin(d, sph(q, (.139, .012, .017), .0115), .007); d = smax(d, -sph(q, (.152, .010, .016), .0062), .003)
        br = chain(q, [(.126, .036, .004, .010), (.121, .054, .026, .0135), (.104, .068, .052, .0125), (.080, .092, .074, .006)]); d = smin(d, br, .008); d = smax(d, -sph(q, (.128, .037, .036), .0165), .006); d = np.minimum(d, sph(q, (.1115, .0385, .0345), .0155)); lid = np.abs(sph(q, (.1115, .0385, .0345), .0165)) - .0016; d = smin(d, smax(lid, -(y - .0505 + (x - .11) * .3), .002), .002); d = smin(d, smax(lid, y - .0275, .002), .002)
        lip = chain(q, [(.140, -.010, .000, .0075), (.130, -.018, .026, .0085), (.108, -.020, .050, .0085), (.070, -.012, .078, .0075), (.030, .004, .100, .0050)]); d = smin(d, lip, .007); d = smax(d, -(.5 * (np.abs(y + .050) - .024) + .5 * (L(x - .05, z) - .092)), .006) if False else d; d = smax(d, -(y + .034 - .35 * np.clip(.09 - x, 0, .1)), .004)
        for a, b, r in (((.128, -.018, .023), (.139, -.058, .026), .0072), ((.112, -.020, .044), (.120, -.044, .049), .0048), ((.094, -.017, .060), (.100, -.038, .067), .0044), ((.076, -.012, .074), (.080, -.031, .082), .0040), ((.135, -.014, .007), (.139, -.031, .007), .0040)): d = smin(d, cap(q, a, b, r, .0008), .002)
        for c0, r in BUNS: k_ = sph(q, c0, r); m = k_ < .012; a = np.arctan2(y - c0[1], (z - c0[2]) * NZ[0] + (x - c0[0]) * NZ[1]); rr = np.sqrt(np.maximum((x - c0[0]) ** 2 + (y - c0[1]) ** 2 + (z - c0[2]) ** 2, 1e-12)); lat = np.arccos(np.clip(((x - c0[0]) * c0[3] + (y - c0[1]) * c0[4] + (z - c0[2]) * c0[5]) / rr, -1, 1)); k_ = k_ + np.where(m, .0026 * (.5 - .5 * np.cos(lat * 8.2 - a)) * ss(1.75, 1.2, lat), 0); d = smin(d, k_, .0022)
        for i in range(3): d = smin(d, chain(q, [(.114 - .012 * i, -.002 + .001 * i, .052 + .011 * i, .0045), (.092 - .012 * i, .014 + .004 * i, .070 + .010 * i, .0056), (.070 - .012 * i, .020 + .004 * i, .084 + .007 * i, .0040), (.052 - .012 * i, .012 + .004 * i, .094 + .005 * i, .0008)]), .003)
        for i, (yy, zz) in enumerate(((.072, .006), (.076, .020), (.070, .036))): d = smin(d, chain(q, [(.108 - .010 * i, yy, zz, .0052), (.096 - .010 * i, yy + .016, zz + .004, .0060), (.072 - .010 * i, yy + .030, zz + .003, .0044), (.050 - .010 * i, yy + .032, zz + .008, .0008)]), .003)
        th = np.arctan2(z0, x - .018); ph = np.arctan2(y - .032, np.hypot(x - .018, z0)); fz = ss(.075, .045, x) * ss(-.02, .03, y); d = d - fz * .0034 * O.sample('fish', th / .26, -ph / .30)
        w = .0011 * np.sin((x * 1.0 + y * .75) * 560) * ss(.075, .100, x) * ss(.036, .012, z) * ss(.0, .014, y); d = d - w; er = ell(rot(q, (.030, .074, .098), 'x', .5), (0, 0, 0), (.014, .030, .010)); d = smin(d, er, .006)
        if horns: hn = chain(q, [(.050, .096, .046, .0165), (.058, .124, .062, .0140), (.080, .150, .066, .0112), (.110, .166, .060, .0082), (.146, .174, .048, .0050), (.176, .182, .036, .0010)]); hn = hn - .0010 * np.sin(L(x - .05, y - .09, z - .046) * 620); d = smin(d, hn, .006); d = smin(d, chain(q, [(.092, .078, 0, .0105), (.098, .098, 0, .0075), (.112, .118, 0, .0010)]), .005)
        return d
    P, Q = mesh(sdf, (-.09, -.066, -.125), (.185, .195, .125), h * (1 / sc if sc < 1 else 1) * .9); z = np.abs(P[:, 2]); eye = np.linalg.norm(np.c_[P[:, 0] - .1115, P[:, 1] - .0385, z - .0345], axis=1) < .01585; k = np.where(eye, 5, 0); return P, Q, k.astype(F)
def pauldron():
    p = Piece(12); P, Q, k = beast(.0010); c, s_ = np.cos(-.28), np.sin(-.28); X = P * (.93, .93, .98); X = np.stack([X[:, 0] * c - X[:, 1] * s_, X[:, 0] * s_ + X[:, 1] * c, X[:, 2]], 1) + (.010, .012, 0); p.add(X, Q, k); lames(p); return p
def lames(p):
    e = .0008
    for i, (y0, y1, rx, rz) in enumerate(((-.188, -.128, .090, .088), (-.150, -.090, .096, .094), (-.112, -.034, .101, .100))):
        W = (2.15, 2.15, 1.95)[i]; th = np.linspace(-W, W, int(.44 / e)); yq = np.linspace(0, 1, int((y1 - y0) / e)); V, T = np.meshgrid(yq, th, indexing='ij'); dd = (W - np.abs(T)) * rx; Rr = .045 if i == 2 else .030; dr = Rr - np.sqrt(np.maximum(Rr ** 2 - np.maximum(Rr - dd, 0) ** 2, 0)); y0c, y1c = y0 + .30 * dr, y1 - dr; Y = mix(y0c, y1c, V) + .016 * np.minimum(1 - np.cos(T), .75 if i == 2 else 9.); fl = .010 * (1 - V) ** 2; G = np.stack([.018 + (rx + fl) * np.cos(T), Y, -(rz + fl) * np.sin(T)], -1); a = arc(G); s0 = a - a[:, [len(th) // 2]]; L = Lay(Y.shape); d = V * (y1c - y0c); pw = .0165; o = O.sample('fish', s0 / pw / 2 + i * .25, d / (pw * 1.35) / 2 * 1.2); L.h = .0008 + o * .0036; L.k = np.where(o < .05, 1, 0); m = ss(.0210, .0204, d); lo = O.sample('scroll', s0 / .062 + i * .3, d / .062 + .2) * band(d, .0065, .0172, .0004); L.put(m, .0042 + roll(d, .0026, .0028, .0030) + roll(d, .0194, .0018, .0018) + lo * .0022, np.where((d > .0065) & (d < .0172) & (lo < .08), 2, 0)); ed = np.where(dd < Rr * 1.2, np.minimum(dd, (1 - V) * (y1c - y0c)), dd); L.put(ss(.0068, .0062, ed), .0045 + roll(ed, .0032, .0034, .0024), 0); p.grid(G, L.h, L.k)
def lames_only():
    """new arm plates under the sculpted mask that is already there"""
    q = np.load(f'{R}/out/bl/arm_12.npz'); nu = int(.44 / .0008); nr = [int((b - a) / .0008) for a, b in ((-.188, -.128), (-.150, -.090), (-.112, -.034))]; nv = len(q['P']) - nu * sum(nr); nq = len(q['Q']) - (nu - 1) * sum(v - 1 for v in nr); assert q['Q'][:nq].max() == nv - 1, (nv, nq, q['Q'][:nq].max())
    p = Piece(12); p.V, p.Q, p.K, p.C, p.n = [q['P'][:nv]], [q['Q'][:nq]], [q['k'][:nv]], [q['cav'][:nv]], nv; lames(p); return p
def scarf():
    """crimson neck scarf: two crossed rolls of cloth and a gathered front, soft folds"""
    from sculpt import fbm
    p = Piece(18, 260.); e = .0011
    def roll_(cy, tilt, R, tube_, squash, ph, drop, seed):
        th = np.linspace(-np.pi, np.pi, int(.70 / e), endpoint=False); fi = np.linspace(-np.pi, np.pi, int(2 * np.pi * tube_ * 1.25 / e), endpoint=False); T, A = np.meshgrid(th, fi, indexing='ij'); fr = np.exp(-(T / .75) ** 2); rx, rz = R; tb = tube_ * (1 + .28 * fr + .10 * np.sin(T * 3 + ph)); cx, cz = np.sin(T) * rx, np.cos(T) * (rz + .012 * fr); y = cy + tilt * np.sin(T + ph) - drop * fr; er = np.stack([np.sin(T), 0 * T, np.cos(T)], -1); a2 = A + .55 * np.sin(T * 1.0 + ph); G = np.stack([cx, y, cz], -1) + er * (np.cos(A) * tb)[..., None] * .85 + np.stack([0 * T, np.sin(A) * tb * squash, 0 * T], -1)
        w = fbm(T * 2.2 + seed, a2 * 1.4, a2 * 0 + seed, 3); w = w - .5; f1 = 1 - np.abs(np.sin(a2 * 2.0 + T * 1.0 * np.sin(ph + 1) + w * 2.6)) ** .7; f2 = 1 - np.abs(np.sin(a2 * 3.5 - T * 1.5 + w * 4. + 1.)) ** .7; h = f1 * .0120 + f2 * .0042 - .006 + (fbm(T * 5, a2 * 2.5, T * 0 + seed, 3) - .5) * .0050; G = np.swapaxes(G, 0, 1)[:, ::-1]; h = np.swapaxes(h, 0, 1)[:, ::-1]; Q = np.concatenate([quads(*h.shape, True)]); n1 = h.shape[1]; last = np.arange(n1) + (h.shape[0] - 1) * n1; Q = np.concatenate([Q, np.stack([last, np.roll(last, -1), np.roll(np.arange(n1), -1), np.arange(n1)], -1)]); D, n = lift(np.concatenate([G[-1:], G, G[:1]]), np.concatenate([h[-1:], h, h[:1]]), True); D = D[1:-1]; c0 = G.mean((0, 1)); D2, m_ = D, n[1:-1]; s0 = np.einsum('ijk,ijk->ij', m_, D - np.stack([np.swapaxes(cx, 0, 1)[:, ::-1], np.swapaxes(y, 0, 1)[:, ::-1], np.swapaxes(cz, 0, 1)[:, ::-1]], -1)).mean(); Q = Q if s0 > 0 else Q[:, ::-1]; D = G + m_ * np.sign(s0) * h[..., None]; p.add(D, Q, 6)
    roll_(.292, .008, (.086, .083), .0290, 1.05, .4, .010, 1.); roll_(.262, -.010, (.097, .093), .0300, 1.0, 2.0, .016, 5.)
    yy = np.linspace(.130, .262, int(.15 / e)); q = np.linspace(-1, 1, int(.19 / e)); Y, U = np.meshgrid(yy, q, indexing='ij'); f = (.262 - Y) / .132; hw = .078 * (1 - f) ** .75 + .003; X = U * hw; zz = .118 + .030 * np.sin(np.clip(f * 1.3 + .1, 0, 1) * np.pi) * (1 - U * U * .55) - .030 * U * U; w = fbm(X * 22 + 4, Y * 16, Y * 0, 3); w = w - .5; h = (1 - np.abs(np.sin(U * 4.2 + w * 2.0)) ** .7) * .0120 * (1 - .5 * f) + (1 - np.abs(np.sin(Y * 34 + np.abs(U) * 2.2 + w * 2.5)) ** .7) * .0055 * (1 - f * .7) - .006; ed_ = (1 - np.abs(U)) * hw; h = h - .006 * ss(.006, 0, ed_); p.grid(np.stack([X, Y, zz], -1), h, np.full(h.shape, 6.)); return p
def crown():
    """phoenix-winged crown in head units (0.11 m): band, flame diadem with two dragons and a ruby, layered wings, feather cups"""
    p = Piece(7, 95.); U = .11; e = .0085; TH = [0, .39, .79, 1.18, 1.57, 1.96, 2.36, 2.75, 3.1416]; Rb = lambda t: lerpt(np.abs(t), TH, [1.055, 1.10, 1.165, 1.10, 1.045, 1.09, 1.16, 1.235, 1.265]); Yb = lambda t: lerpt(np.abs(t), TH, [.825, .775, .715, .712, .718, .726, .733, .738, .740])
    th = np.linspace(-np.pi, np.pi, int(7.2 / e), endpoint=False); v = np.linspace(-1, 1, int(.23 / e * 1.4)); V, T = np.meshgrid(v, th, indexing='ij'); r = Rb(T); G = np.stack([r * np.sin(T), Yb(T) + V * .108, r * np.cos(T)], -1); a = arc(G); s_ = a - a[:, [len(th) // 2]]; L = Lay(T.shape); m = O.sample('meander', s_ / .125, V * .5 * 1.0 + .5); L.h = .030 + m * .014 * (np.abs(V) < .52); L.k = np.where((m < .2) & (np.abs(V) < .52), 1, 0); L.over(.030 + roll(np.abs(V), .84, .16, .034), 0); L.over(.030 + beads(s_, V * .108, .066, .013, .020, .031) + beads(s_, V * .108, -.066, .013, .020, .031) - 1e-4, 0); p.grid(G, L.h, L.k, True); I = G * (.97, 1, .97); p.add(I, quads(*T.shape, True)[:, ::-1], 3)
    W = 1.42; th = np.linspace(-W, W, int(2 * W * 1.05 / e)); v = np.linspace(0, 1, 150); V, T = np.meshgrid(v, th, indexing='ij'); aT = np.abs(T); top = .985 + .60 * np.exp(-(T / .47) ** 2) + .16 * np.exp(-((aT - .78) / .22) ** 2) + .05 * np.exp(-((aT - 1.18) / .12) ** 2) - .06 * np.exp(-((aT - .47) / .09) ** 2) * 0; y0 = Yb(T) + .085; Y = mix(y0, top, V); rr = (Rb(T) + .012) * mix(1., .93, np.clip((Y - .9) / .6, 0, 1.2)) - .02 * V; G = np.stack([rr * np.sin(T), Y, rr * np.cos(T)], -1); s_ = T * 1.02; L = Lay(T.shape); ed_ = np.minimum((1 - V) * (top - y0), (W - aT) * 1.05); o = O.sample('scroll', s_ / .92 + .1, Y / .92 + .23); L.h = .020 + o * .026; L.k = np.where(o < .08, 1, 0)
    for sg in (1, -1):
        X_, Y_ = s_ - sg * .345, Y - 1.165; q = np.hypot(X_, Y_); R0 = .235; oo = O.sample('dragon', -sg * X_ / (R0 * 1.72) + .5, Y_ / (R0 * 1.72) + .5, False) * (q < R0 * .84); H = .030 + .035 * np.sqrt(np.maximum(1 - (q / R0) ** 2, 0)) + oo * .046 + roll(q, R0 - .018, .020, .024); L.put(ss(R0 + .004, R0 - .002, q), H, np.where((oo < .10) & (q < R0 * .84), 1, 0)); aa = np.arctan2(Y_, X_); bd = beads(aa * (R0 - .048), q, R0 - .048, .011, .014); L.over(np.where(bd > 0, .046 + bd, 0), 0)
    q = np.hypot(s_, Y - 1.375); aa = np.arctan2(Y - 1.375, s_); fl = .155 + .035 * np.cos(aa * 9 + np.sin(q * 40)); L.put(ss(fl + .004, fl - .004, q), .045 + .030 * ss(fl, .10, q) + .010 * np.cos(aa * 27) * (q > .10), 0); L.over(np.where(np.abs(q - .098) < .017, .080 + roll(q, .098, .017, .022), 0), 0); L.over(np.where(q < .088, .060 + .085 * np.sqrt(np.maximum(1 - (q / .088) ** 2, 0)), 0), 5)
    for tx in (.72, .98, 1.2): q = np.hypot(aT * 1.02 - tx, Y - (1.035 - (tx - .72) * .10)); L.over(np.where(np.abs(q - .044) < .012, .042 + roll(q, .044, .012, .014), 0), 0); L.over(np.where(q < .037, .036 + .040 * np.sqrt(np.maximum(1 - (q / .037) ** 2, 0)), 0), 4 if tx != .98 else 5)
    L.put(ss(.036, .033, ed_), .036 + roll(ed_, .017, .018, .022), 0); p.grid(G, L.h, L.k); p.add(G * (.985, 1, .985), quads(*T.shape, False)[:, ::-1], 1)
    def flames(P):
        x, y, z = P; t = np.arctan2(x, z); rr = np.hypot(x, z); q = (np.abs(t) * 1.02, y, (rr - 1.01 + .12 * np.clip(y - .95, 0, 2)) * 1.55); d = np.full(x.shape, 9., F)
        for t0, y0, hh, r, bend in ((0., 1.50, .62, .088, 0.), (.21, 1.42, .46, .070, .13), (.42, 1.24, .42, .066, .16), (.64, 1.13, .40, .064, .17), (.88, 1.08, .30, .054, .15), (1.10, .99, .24, .046, .13)):
            pts = [(t0 + bend * (1.2 * u * u - .9 * np.sin(u * 3.14) * .45), y0 + hh * u, -.02 + .10 * u * u, r * (1 - u) ** .8 * (.65 + 1.1 * u * (1 - u) * 2) + .004) for u in np.linspace(0, 1, 11)]; k = chain(q, pts); d = np.minimum(d, k)
        return d + .0055 * np.cos((q[0] * 1.2 + np.sin(y * 9) * .03) * 120) * ss(.02, -.02, d) * 0 + .004 * np.cos(q[0] * 150 + y * 20)
    P, Q = mesh(flames, (-1.25, .88, .1), (1.25, 2.2, 1.22), .0105, coarse=4); p.add(P, Q, 0)
    def blade(root, d, sd, n, Ln, Wd, curl, off, k=0):
        t = np.linspace(0, 1, int(Ln / .010) + 12); u = np.linspace(-1, 1, 41); T_, U_ = np.meshgrid(t, u, indexing='ij'); w = Wd * np.clip(T_ + .03, 0, 1) ** .42 * np.clip(1 - T_ ** 3.2, 0, 1) ** .75 + .002; c = root + d * (Ln * T_)[..., None] + curl * (Ln * T_ ** 2)[..., None] + n * off; G = c + sd * (U_ * w * np.where(U_ > 0, 1.15, .85))[..., None] - n * (.35 * w * U_ ** 2)[..., None]; au = np.abs(U_); barb = np.cos((T_ * Ln * 1. - au * w * .9) * 210); H = .010 + .020 * np.exp(-(U_ / .11) ** 2) * (1 - T_ * .6) + .0045 * barb * ss(.12, .25, au) * ss(1., .9, au) + .008 * ss(.80, .92, au); s = np.sign(np.einsum('i,i', np.cross(sd, d), n)); Q = quads(*T_.shape, False); Q = Q if s > 0 else Q[:, ::-1]; p.add(G + n * H[..., None], Q, k); p.add(G - n * .006, Q[:, ::-1], 0)
    for sg in (1, -1):
        S = np.array((sg, 1, 1.)); A = np.array((.50, .86, -.02)) * S; A /= np.linalg.norm(A); B = np.array((.42, .16, -.89)) * S; B -= A * (A @ B); B /= np.linalg.norm(B); N = np.cross(A, B); N = N * np.sign(N[0]) * sg; root = np.array((1.075, .86, .20)) * S
        for nf, L0, L1, W0, a0, a1, o0, back in ((9, 1.52, .78, .098, -.10, 1.18, .00, .0), (8, 1.02, .52, .090, -.12, 1.12, .035, .0), (7, .62, .34, .078, -.14, 1.06, .070, .0), (6, .34, .22, .066, -.16, 1.0, .100, .0)):
            for i in range(nf): f = i / (nf - 1); a = mix(a0, a1, f); D = A * np.cos(a) + B * np.sin(a); Sd = -A * np.sin(a) + B * np.cos(a); blade(root + D * .05 + B * .10 * f, D, Sd, N, mix(L0, L1, f ** 1.2), W0 * (1 - .15 * f), (A * .10 + N * .10 - B * .02) * (1.2 - .5 * f), o0 - i * .0035)
        def boss(P): q = [P[i] - (root + N * .10 + A * .02 + B * .04)[i] for i in range(3)]; h = sum(q[i] * N[i] for i in range(3)); u = sum(q[i] * A[i] for i in range(3)); w = sum(q[i] * B[i] for i in range(3)); rr = np.hypot(u, w); a = np.arctan2(w, u); d = np.maximum(rr - .165 - .018 * np.cos(a * 8), np.abs(h) - .035) - .012; d = np.minimum(d, L_tor(rr, h - .045, .105, .022)); d = np.minimum(d, L_tor(rr, h - .04, .150, .014)); return np.minimum(d, sph((u, w, h), (0, 0, .035), .085))
        c = root + N * .10 + A * .02 + B * .04; P, Q = mesh(boss, c - .24, c + .24, .008, coarse=4); q = P - c; h = q @ N; rr = np.hypot(q @ A, q @ B); p.add(P, Q, np.where((rr < .084) & (h > .045), 5, 0))
    def cups(P):
        x = np.sqrt(P[0] ** 2 + 1e-6); y, z = P[1], P[2]; q = (x, y, z); c0, c1 = np.array((.535, 1.30, -.10)), np.array((.562, 1.62, -.135)); ax = (c1 - c0) / np.linalg.norm(c1 - c0); h = sum((q[i] - c0[i]) * ax[i] for i in range(3)); rr = np.sqrt(np.maximum(sum((q[i] - c0[i] - ax[i] * h) ** 2 for i in range(3)), 0)); a = np.arctan2(z - c0[2], x - c0[0]); hh = h / .32; prof = .055 + .05 * ss(.3, .75, hh) - .035 * ss(.75, 1., hh) + .045 * np.exp(-((hh - .12) / .10) ** 2) + .010 * np.cos(a * 8) * ss(.3, .8, hh); d = np.maximum(rr - prof, np.abs(h - .16) - .17) * .8
        d = smin(d, chain(q, [(.535, 1.32, -.10, .050), (.66, 1.24, .06, .045), (.80, 1.12, .28, .042), (.90, .98, .46, .045), (.86, .84, .72, .040)]), .03); d = smin(d, chain(q, [(.535, 1.32, -.10, .045), (.70, 1.20, -.22, .040), (.92, 1.00, -.42, .038), (1.02, .80, -.58, .040)]), .03); d = smin(d, chain(q, [(.535, 1.34, -.10, .042), (.36, 1.47, -.07, .038), (.18, 1.53, -.05, .036), (0, 1.55, -.05, .050)]), .03); return d - .004 * np.cos(h * 90) * (hh < .3)
    P, Q = mesh(cups, (-1.15, .70, -.75), (1.15, 1.76, .85), .0105, coarse=4); p.add(P, Q, 0); return p
def L_tor(rr, h, R0, r): return np.hypot(rr - R0, h) - r
def mirror(a, b, ax=0): q = np.load(f'{R}/out/bl/arm_{a}.npz'); P = q['P'].copy(); P[:, ax] *= -1; np.savez(f'{R}/out/bl/arm_{b}.npz', P=P, Q=q['Q'][:, ::-1], k=q['k'], cav=q['cav']); print(b, 'mirrored', a)
JOBS = {'18': lambda: scarf().save(), '7': lambda: crown().save(), '16': lambda: torso().save(), '11': lambda: (bracer().save(), mirror(11, 14)), '20': lambda: (greave().save(), mirror(20, 24)), '27': lambda: belt().save(), '12': lambda: (pauldron().save(), mirror(12, 15)), 'lames': lambda: (lames_only().save(), mirror(12, 15)), '21': lambda: (flap(21, -.381, .070, .094, -.029, -.041).save(), mirror(21, 25), flap(22, -.281, .056, .071, -.025, -.030).save(), mirror(22, 26))}
if __name__ == '__main__': [JOBS[a]() for a in sys.argv[1:] or [j for j in JOBS if j != 'lames']]
