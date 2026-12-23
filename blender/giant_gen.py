"""The Celestial Giant's armour, hands and arms. Units: 1 = 100 m of film space; every part lives in the space of the exported group it follows.
giant_gen.py part part ... -> out/bl/gia_<part>.npz (P, Q, k material index, cav cavity). Ornament heights are written in 'armour metres' (A units each)"""
from giant_kit import *
A = 22.; PI = np.pi
# k: 0 gilded bronze 1 blackened recess 2 crimson cord/lacquer 3 leather 4 jade 5 ember gem 6 dark steel 7 indigo cloth 8 pale gold embroidery 9 crimson silk
class Pc(Piece):
    def __init__(s, b, sc=34.): Piece.__init__(s, b, sc)
    def lay(s, P, L, close=False, back=None, bk=1):
        s.grid(P, L.h * A, L.k, close)
        if back is not None: D, n = lift(P, np.full(P.shape[:2], -back, F), close); s.add(D, quads(*P.shape[:2], close)[:, ::-1], bk)
        return s
    def save(s): P, Q, K, C = [np.concatenate(v) for v in (s.V, s.Q, s.K, s.C)]; np.savez(f'{R}/out/bl/gia_{s.b}.npz', P=P, Q=Q, k=K, cav=C); print(s.b, len(P), 'verts', P.min(0).round(2), P.max(0).round(2), '%.1f s' % (time.time() - s.t), flush=True)
def scrollband(L, s_, d, w, k=2, hg=.0030, t=.0050, sc=.050):
    """trim of width w starting at d=0: rolls on both sides, scroll relief on coloured ground"""
    m = ss(-.0006, .0004, d) * ss(w + .0006, w - .0004, d); o = O.sample('scroll', s_ / sc, d / sc + .13) * ss(.006, .009, d) * ss(w - .006, w - .009, d); L.put(m, t + o * hg + roll(d, .0030, .0032, .0034) + roll(d, w - .0030, .0032, .0034), np.where((o < .08) & (d > .006) & (d < w - .006), k, 0)); return L
def lames(L, s_, d, pw, ph, k=0, cord=2, n=99):
    """lamellar rows: small upright plates with laced cord; d grows upwards from the free edge"""
    row = np.floor(d / ph); e = d - row * ph; c = ((s_ / pw + .5 * (row % 2)) % 1 - .5) * pw; r = np.hypot(np.maximum(np.abs(c) - pw * .27, 0), np.maximum(pw * .27 - e, 0)) - pw * .20; on = (r < 0) & (row >= 0) & (row < n); H = .0052 * (1 - .62 * e / ph) + .0012 * ss(0, -pw * .10, r) + .0012 * np.sqrt(np.maximum(1 - (c / (pw * .40)) ** 2, 0)); L.put(on, H, k); cd = np.abs(e - ph * .74) < ph * .085; L.over(np.where(cd & (row >= 0) & (row < n), .0034 + .0030 * O.sample('rope', s_ / (ph * .5), np.clip((e - ph * .74) / (ph * .17) + .5, 0, .999)), 0), cord); return L
def mask(h=.0011, sc=17., horns=True, yaw=0., pitch=0., at=(0, 0, 0), flat=1.):
    """beast face looking along +z, then turned; returns P, Q, k in giant units"""
    P, Q, k = beast(h, horns=horns); X = np.stack([-P[:, 2], P[:, 1], P[:, 0] * flat], 1) * sc; c, s_ = np.cos(pitch), np.sin(pitch); X = np.stack([X[:, 0], X[:, 1] * c - X[:, 2] * s_, X[:, 1] * s_ + X[:, 2] * c], 1); c, s_ = np.cos(yaw), np.sin(yaw); X = np.stack([X[:, 0] * c + X[:, 2] * s_, X[:, 1], -X[:, 0] * s_ + X[:, 2] * c], 1); return (X + np.array(at)).astype(F), Q, k
TY = [7.6, 9., 10.5, 12., 13.5, 15., 16.5, 18., 19., 19.8, 20.8]
def torso():
    p = Pc('torso'); e = .0255; ys = np.linspace(7.7, 20.5, int(12.8 / e)); nu = int(29. / e); th = np.linspace(-PI, PI, nu, endpoint=False); Y, T = np.meshgrid(ys, th, indexing='ij')
    Fr = lerpt(Y, TY, [3.35, 3.35, 3.85, 3.75, 3.65, 4.05, 3.85, 3.1, 2.55, 2.15, 1.95]); Si = lerpt(Y, TY, [4.35, 4.15, 4.35, 4.65, 5.05, 5.45, 5.65, 5.5, 4.5, 3.1, 2.35]); Ba = lerpt(Y, TY, [2.95, 2.9, 3.0, 3.2, 3.5, 3.8, 3.85, 3.3, 2.8, 2.3, 2.1])
    P = ell_shell(Y, T, Fr, Si, Ba, 2.3); a = arc(P) / A; s_ = a - a[:, [nu // 2]]; half = a[:, [-1]] / 2; bk = np.where(s_ > 0, s_ - half, s_ + half); X = np.abs(s_); y = Y / A; L = Lay(Y.shape); w = .0170; o = O.sample('shan', s_ / w, y / (w * np.sqrt(3))); L.h = o * .0044; L.k = np.where(o < .06, 1, 0)
    ln = .592 + .10 * np.clip(X / .2, 0, 2) ** 2; m = y < ln; L.h = np.where(m, 0, L.h); q = Lay(Y.shape); q.k[:] = 3; lames(q, s_, y - .345, .0150, .0330); L.h = np.where(m, q.h, L.h); L.k = np.where(m, q.k, L.k); scrollband(L, s_, (y - ln) * .98, .034)
    for sg in (1, -1): roundel(L, s_ - sg * .1180, y - .700, .0950, dome=.026, flip=sg < 0, rot=.3, hgt=.0075)
    roundel(L, bk, y - .70, .135, dome=.014, rot=1.2, hgt=.007)
    mm = np.minimum(ss(.0230, .0224, X), ss(.640, .642, y)); g = O.sample('meander', s_ / .0165, y / .0165); L.put(mm * (np.hypot(X - .1180, y - .70) > .097), .0070 + g * .0026 * (X < .0165) + roll(X, .0197, .0034, .0030), np.where((g < .2) & (X < .0165), 1, 0))
    for sg in (1, -1): rope(L, (y - (.612 - .30 * X)) * .95, X * 1.05, .0072); rope(L, (y - (.785 + .62 * (X - .10))) * .85 + 9 * (X < .10), X * 1.18, .0072)
    rope(L, y - .425 - .006 * np.cos(T * 2), s_, .0066); rope(L, y - .409 - .006 * np.cos(T * 2), s_, .0066)
    r = np.hypot(s_, y - .625); aa = np.arctan2(y - .625, s_); L.over(np.where(r < .036, .016 + .006 * np.cos(aa * 12) * ss(.024, .034, r), 0), 0); L.over(beads(aa * .031, r, .031, .0030, .024, .0072) * (np.abs(r - .031) < .003), 0); L.over(np.where(r < .0235, .016 + .020 * np.sqrt(np.maximum(1 - (r / .0235) ** 2, 0)), 0), 5)
    v = (y - .868) / .055; lo = O.sample('lotus', s_ / .0190, np.clip((v - .2) / .66, 0, .999)) * ((v > .2) & (v < .86)); L.put(ss(-.02, .02, v), .0075 + lo * .0050 + roll(v, .10, .11, .0070) + roll(v, .94, .08, .0070), np.where((lo < .08) & (v > .2) & (v < .86), 1, 0))
    p.lay(P, L, True); X_, Q, k = mask(.00125, 15.5, False, at=(0, 10.35, 2.55), pitch=.12, flat=.95); p.add(X_, Q, k); return p.save()
def ring(p, y0, y1, Fr, Si, Ba, main, e=.03, pw=2.2, back=None, per=None, z0=0.):
    """closed band around the y axis; tables given at 4+ heights as (ys, radii)"""
    yy, f = Fr; ys = np.linspace(y0, y1, int(abs(y1 - y0) / e)); per = per or 6.4 * max(Si[1]); nu = int(per / e); th = np.linspace(-PI, PI, nu, endpoint=False); Y, T = np.meshgrid(ys, th, indexing='ij'); P = ell_shell(Y, T, lerpt(Y, yy, f), lerpt(Y, *Si), lerpt(Y, *Ba), pw, z0=z0); a = arc(P) / A; s_ = a - a[:, [nu // 2]]; L = Lay(Y.shape); L.k[:] = 3; r = main(L, s_, (Y - y0) / A, Y, T, a[:, [-1]] / 2, P); P = P if r is None else r; p.lay(P, L, True, back); return p
def belt():
    """leather belt with bronze plaques, sash and hanging cords, in torso space"""
    p = Pc('belt'); yy = [7., 8., 9.2, 10.4]
    def main(L, s_, d, Y, T, hf, P):
        w = 2.0 / A; u = d / w; L.h[:] = .004 + .0012 * O.sample('meander', s_ / .014, d / .014); L.over(.004 + roll(u, .07, .07, .0085), 0); L.over(.004 + roll(u, .93, .07, .0085), 0); L.over(beads(s_, u * w, .16 * w, .0034, .0095, .0078) * (np.abs(u - .16) < .04), 0); L.over(beads(s_, u * w, .84 * w, .0034, .0095, .0078) * (np.abs(u - .84) < .04), 0); pit = 2 * hf[0, 0] / 14; c = ((s_ / pit) % 1 - .5) * pit; r = np.hypot(np.maximum(np.abs(c) - .026, 0), np.maximum(np.abs(d - w / 2) - .018, 0)) - .009; o = O.sample('dragon', c / .085 + .5, (d - w / 2) / .085 + .5, False); L.put(ss(.0008, -.0004, r), .0120 + np.where(r < -.007, .002 + o * .0085, roll(r, -.0035, .0040, .0045)), np.where((r < -.007) & (o < .1), 1, 0))
    ring(p, 7.55, 9.55, (yy, [3.72, 3.72, 3.72, 3.72]), (yy, [4.62, 4.62, 4.55, 4.5]), (yy, [3.25] * 4), main); g = np.random.default_rng(4)
    def sash(L, s_, d, Y, T, hf, P):
        L.k[:] = 9; f = .030 * np.abs(np.sin((d * 60 + 1.4 * fbm(P[..., 0], P[..., 1], P[..., 2], 3, 5)) * 3.1)) ** .8; L.h[:] = .006 + f * .6
    ring(p, 9.45, 10.35, (yy, [3.7] * 4), (yy, [4.4] * 4), (yy, [3.15] * 4), sash); X, Q, k = mask(.0013, 10.5, True, at=(0, 8.15, 3.55)); p.add(X, Q, k); return p.save()
def sheet(p, G, L, thick=.10, bk=1): return p.lay(G, L, False, thick, bk)
def panel(p, t0, w0, w1, y0, y1, R0, R1, main, e=.030, curve=.35, tip=.0, sag=1.0, lean=0.):
    """hanging panel centred at azimuth t0 that follows the skirt cone; main(L,s,d,ed,U,V): d from the lower edge, ed from the side edge (armour metres)"""
    H = y1 - y0; n, m = int(H / e), int(2 * max(w0, w1) / e); V, U = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m), indexing='ij'); hw = mix(w1, w0, V); Y = mix(y0, y1, V) - tip * (1 - np.abs(U) ** 2.2) * (1 - V) ** 5; rr = mix(R1, R0, V ** sag); az = t0 + U * hw / rr * mix(1., .9, 1 - V); wob = .10 * np.sin(U * 2.4 + V * 3 + t0 * 5) * (1 - V); r = rr + wob; ell_ = mix(1., .80, np.abs(np.cos(az)) ** 2); G = np.stack([r * np.sin(az), Y, r * np.cos(az) * ell_ + lean * (1 - V)], -1); s_ = U * hw / A; d = V * H / A; ed = (1 - np.abs(U)) * hw / A; L = Lay(Y.shape); L.k[:] = 3; main(L, s_, d, ed, U, V); return sheet(p, G, L)
def trim(L, s_, d, ed, w=.026, top=None):
    q = np.minimum(d, ed); scrollband(L, np.where(ed < d, d, s_), q, w, sc=.045); return L
def skirt():
    """pelvis space (waist at 8.7): pleated cloth, lamellar tassets, apron"""
    p = Pc('skirt'); e = .05; ys = np.linspace(-9.5, 8.9, int(18.4 / e)); th = np.linspace(-PI, PI, 1100, endpoint=False); Y, T = np.meshgrid(ys, th, indexing='ij'); f = np.clip((8.9 - Y) / 18.4, 0, 1); ph = T * 15 + 2.2 * np.sin(T * 3 + 1) + 1.1 * np.sin(T * 7 + f * 2) + 1.3 * (fbm(np.cos(T) * 3, f * 2.2, np.sin(T) * 3, 3, 9) - .5) * 2; fold = np.abs(np.sin(ph)) ** .75; r = 3.6 + 5.2 * f ** .85 + (fold - .5) * (.12 + 1.35 * f) + .5 * np.sin(T * 2 + 1.1 + f * 3) * f; P = np.stack([r * np.sin(T) * 1.12, Y + .35 * np.sin(T * 5) * f, r * np.cos(T) * .92], -1); L = Lay(Y.shape); d = f; L.k[:] = 7; L.h = .0010 * O.sample('meander', T * 24, Y * 1.2); hem = ss(.900, .905, f); o = O.sample('scroll', T * 5.5, Y / 1.9); L.k = np.where(hem > .5, np.where(o > .22, 8, 7), L.k); L.k = np.where((f > .893) & (f < .905), 8, L.k); L.k = np.where(f > .985, 8, L.k); p.lay(P, L, True)
    def tas(L, s_, d, ed, U, V): lames(L, s_, d - .028, .0170, .0370); trim(L, s_, d, ed, .030)
    for sg in (1, -1): panel(p, sg * 1.62, 3.1, 3.7, .6, 8.3, 4.75, 7.1, tas, tip=.9); panel(p, sg * .80, 1.45, 1.75, -.6, 8.2, 4.55, 6.75, tas, tip=1.1); panel(p, sg * 2.62, 1.7, 2.1, -.2, 8.2, 4.4, 6.9, tas, tip=.8)
    def pep(L, s_, d, ed, U, V): w = .0170; o = O.sample('shan', s_ / w, d / (w * np.sqrt(3))); L.h = o * .0046; L.k = np.where(o < .06, 1, 0); trim(L, s_, d, ed, .030)
    for sg in (1, -1): panel(p, sg * 1.45, 2.55, 2.9, 4.6, 8.6, 4.95, 6.55, pep, tip=.9)
    def apr(L, s_, d, ed, U, V):
        o = O.sample('scroll', s_ / .16 + .3, d / .16); L.h = .0020 + .0036 * ss(.05, .5, o); L.k = np.where(o > .10, 8, 9); q = np.hypot(s_, d - .30); roundel(L, s_, d - .30, .066, dome=.010, hgt=.006); trim(L, s_, d, ed, .028)
    panel(p, 0., 1.35, 1.75, -5.4, 8.1, 4.75, 9.0, apr, curve=.1, tip=.7); return p.save()
def pauldron():
    """left (+x) shoulder: horned beast swallowing the arm, scaled lames below"""
    p = Pc('pauldron'); yaw = 1.02; X, Q, k = mask(.00105, 18.5, True, yaw=yaw, pitch=-.10, at=(.25, .15, .10)); p.add(X, Q, k); fx, fz = np.sin(yaw), np.cos(yaw)
    for i, (y0, y1, rr) in enumerate(((-3.75, -2.35, 1.92), (-2.95, -1.50, 2.06), (-2.1, -.55, 2.18))):
        e = .026; th = np.linspace(-2.25, 2.25, int(4.5 * rr / e)); V, T = np.meshgrid(np.linspace(0, 1, int((y1 - y0) / e)), th, indexing='ij'); Y = mix(y0, y1, V) + .42 * (1 - np.cos(T)); r = rr + .42 * (1 - V) ** 2; az = yaw + T; G = np.stack([.20 + r * np.sin(az), Y, r * np.cos(az)], -1); a = arc(G) / A; s0 = a - a[:, [len(th) // 2]]; d = V * (y1 - y0) / A; L = Lay(Y.shape); o = O.sample('fish', s0 / .036 + i * .25, d / .046); L.h = .0010 + o * .0056; L.k = np.where(o < .05, 1, 0); scrollband(L, s0 + i * .02, d, .026); ed = (2.25 - np.abs(T)) * r / A; L.put(ss(.010, .009, ed), .0065 + roll(ed, .0045, .0048, .0042), 0); sheet(p, G, L)
    p.save(); mirrorx('pauldron', 'pauldronR')
def mirrorx(a, b): q = np.load(f'{R}/out/bl/gia_{a}.npz'); P = q['P'].copy(); P[:, 0] *= -1; np.savez(f'{R}/out/bl/gia_{b}.npz', P=P, Q=q['Q'][:, ::-1], k=q['k'], cav=q['cav']); print(b, 'mirrored', a)
def tubeg(p, y0, y1, yy, Fr, Si, Ba, main, e=.024, pw=2.08, cut=None, face=PI / 2):
    """limb plate: s=0 looks towards azimuth 'face' (outer side of the left arm)"""
    ys = np.linspace(y0, y1, int((y1 - y0) / e)); nu = int(6.6 * max(Si) / e); th = np.linspace(-PI, PI, nu, endpoint=False); Y, T = np.meshgrid(ys, th, indexing='ij'); Y = cut(Y, T) if cut else Y; P = ell_shell(Y, T, lerpt(Y, yy, Fr), lerpt(Y, yy, Si), lerpt(Y, yy, Ba), pw); c, s = np.cos(face), np.sin(face); P = np.stack([P[..., 0] * c + P[..., 2] * s, P[..., 1], -P[..., 0] * s + P[..., 2] * c], -1); a = arc(P) / A; s_ = a - a[:, [nu // 2]]; L = Lay(Y.shape); L.k[:] = 3; main(L, s_, Y / A, T, a[:, [-1]] / 2); p.lay(P, L, True); return p
def plateset(L, s_, y, edges, orn='scroll', hg=.0040, sc=.095, thick=.0085):
    for i, (e0, e1, amp, n) in enumerate(edges):
        e0, e1 = e0 / A, e1 / A; lo = e0 - amp / A * np.abs(np.sin(s_ * n)) ** .7 if n else e0; m = ss(lo - .0005, lo + .0005, y) * ss(e1 + .0005, e1 - .0005, y); d = y - lo; f = np.clip((d - .016) / .004, 0, 1); o = O.sample(orn, s_ / sc + i * .37, y / sc + i * .21) * f; L.put(m, thick * (1 - .6 * ss(0, e1 - e0, d)) + o * hg + roll(d, .0040, .0042, .0040) + beads(s_, d, .0110, .0024, .0024, .0058), np.where((o < .07) & (d > .016), 1, 0))
def upperarm():
    """shoulder pivot at 0, elbow at -4.7"""
    p = Pc('upperarm'); yy = [-5.6, -4.8, -3.6, -2.4, -1., .4, 1.2]
    def main(L, s_, y, T, hf):
        lames(L, s_, y + 5.6 / A, .0165, .0330); plateset(L, s_, y, [(-5.1, -3.9, .30, 26), (-4.3, -2.9, .30, 26)]); w = np.abs(s_) / .034; L.put((np.abs(s_) < .034) * band(y, -4.9 / A, -2.6 / A), .012 + .016 * (1 - w) + .003 * O.sample('fish', s_ / .017 + .5, y / .030) * (1 - w ** 4) + roll(np.abs(s_), .031, .0036, .003), 0)
    tubeg(p, -5.5, .9, yy, [1.42, 1.42, 1.56, 1.66, 1.64, 1.45, 1.1], [1.42, 1.42, 1.60, 1.72, 1.68, 1.45, 1.1], [1.42, 1.42, 1.56, 1.66, 1.64, 1.45, 1.1], main); p.save(); mirrorx('upperarm', 'upperarmR')
def forearm():
    """elbow pivot at 0, wrist at -4.35: bracer with keel, straps, roundel and a flame-cut sleeve above the elbow"""
    p = Pc('forearm'); yy = [-5., -4.5, -3.9, -3.2, -2.4, -1.5, -.6, .3, 1.]
    def main(L, s_, y, T, hf):
        bk = np.where(s_ > 0, s_ - hf, s_ + hf); L.h[:] = .003; plateset(L, s_, y, [(-4.4, -2.5, 0, 0), (-2.9, -1.3, .28, 24), (-1.7, .55, .30, 24)])
        for v in (-4.05, -3.86, -2.62): rope(L, y - v / A, s_, .0060, 2., .0060)
        w = np.abs(s_) / .030; L.put((np.abs(s_) < .030) * band(y, -2.9 / A, .2 / A), .014 + .020 * (1 - w) + .003 * ss(.18, .10, np.abs((y / .026) % 1 - .5)) * (1 - w) + roll(np.abs(s_), .0270, .0036, .0030), 0); roundel(L, s_, y + .75 / A, .040, dome=.014, orn='dragon', hgt=.0040)
        L.put((np.abs(bk) < .020) * band(y, -3.9 / A, .2 / A), .0050, 3)
        for v in (-3.3, -2.0, -.7): b_ = np.maximum(np.abs(bk) - .025, np.abs(y - v / A) - .012); L.over(np.where((b_ < 0) & (b_ > -.006), .0115, 0), 0); L.over(np.where((np.abs(y - v / A) < .008) & (np.abs(bk) < .028), .0080, 0), 3)
    pk = lambda Y, T: Y + np.clip((Y + 1.6) / 2.2, 0, 1) ** 2 * (.75 * ss(1., 0., np.abs(T)) - .35 * ss(2.1, 3.1, np.abs(T)))
    tubeg(p, -4.45, .55, yy, [.98, .98, 1.0, 1.10, 1.22, 1.34, 1.42, 1.52, 1.6], [.98, .98, 1.02, 1.12, 1.26, 1.38, 1.46, 1.55, 1.65], [.98, .98, 1.0, 1.10, 1.22, 1.34, 1.42, 1.52, 1.6], main, cut=pk)
    e = .035; V, T = np.meshgrid(np.linspace(0, 1, 70), np.linspace(-PI, PI, 620, endpoint=False), indexing='ij'); ph = T * 13 + 1.2 * np.sin(T * 2) + V * 1.1 * np.sin(T * 5); fo = np.sin(ph); r = 1.40 + 1.75 * V ** 1.3 + fo * (.05 + .42 * V); Y = -.15 + 1.9 * V ** .8 - .75 * V ** 3 + .30 * np.sin(T * 6.5 + 1) * V ** 3; G = np.stack([r * np.sin(T), Y, r * np.cos(T)], -1); L = Lay(V.shape); L.k[:] = 9; em = V > .86; o = O.sample('scroll', T * 1.8, V * 1.2); L.k = np.where(em & ((o > .2) | (V > .97) | (V < .875)), 8, L.k); L.h = .0006 * O.sample('meander', T * 9, V * 5); p.lay(G, L, True, .05, 9); p.save(); mirrorx('forearm', 'forearmR')
# ---------------------------------------------------------------- hands, skinned to the exported finger bones
FL = [[.76, .56, .46], [.82, .60, .48], [.78, .57, .46], [.62, .46, .40]]; FR = [.205, .200, .190, .160]
def hand_bones(side=1):
    """rest joints: list of (parent-chain start point, end point, radius) in palm space; order palm, f0a,f0b,f0c,...,thumb a,b,c"""
    J = [((0, .4, 0), (0, -1.2, 0), .5)]
    for i in range(4):
        x, y = side * (.57 - i * .375), (-1.56, -1.60, -1.60, -1.48)[i]
        for s in range(3): J.append(((x, y, .04), (x, y - FL[i][s], .04), FR[i] * (1 - .09 * s))); y -= FL[i][s]
    x, y, z = side * .60, -.42, .14
    for l, r in zip((.72, .62, .50), (.235, .215, .190)): J.append(((x, y, z), (x, y - l, z), r)); y -= l
    return J
def hand():
    """straight rest pose (fingers and thumb along -y); back of the hand towards -z, palm +z. +x = thumb side for side=1"""
    J = hand_bones(1); W0 = []
    def finger(p, i):
        d = None; js = J[1 + 3 * i:4 + 3 * i]; fr = (1, .94, .86); x0 = js[0][0]
        for s, (a, b, r) in enumerate(js):
            m = [(a[k] + b[k]) / 2 for k in range(3)]; c = chain(p, [(a[0], a[1], a[2], r * 1.10), (m[0], m[1], m[2] + .015, r * .93), (b[0], b[1], b[2], r * 1.05 if s < 2 else r * .80)], .04); c = smin(c, ell(p, (m[0], m[1], m[2] + r * .55), (r * .80, (a[1] - b[1]) * .42, r * .62)), .06); c = smin(c, ell(p, (a[0], a[1], a[2] - r * .62), (r * .78, r * .72, r * .50)), .06)
            for o in (-.05, .0, .05): c = smax(c, -chain(p, [(a[0] - r * .7, a[1] + o, a[2] - r * 1.12, .006), (a[0] + r * .7, a[1] + o, a[2] - r * 1.12, .006)]), .03) if s else c
            d = c if d is None else smin(d, c, .06)
        a, b, r = js[2]; nail = ell(p, (b[0], b[1] + .02, b[2] - r * .55), (r * .72, .24, r * .34)); d = smax(d, -(np.abs(nail) - .010) if False else d, .01); d = smin(d, chain(p, [(b[0], b[1] + .16, b[2] - r * .55, r * .52), (b[0], b[1] - .10, b[2] - r * .52, r * .42), (b[0], b[1] - .30, b[2] - r * .20, .035)], .05), .035); return d
    def sdf(p):
        x, y, z = p; d = smax(ell(p, (.0, -.80, .0), (.86, 1.05, .36)), -ell(p, (0, -.85, .62), (.46, .62, .42)), .16); d = smin(d, ell(p, (.50, -.62, .20), (.32, .60, .28)), .16); d = smin(d, ell(p, (-.52, -.70, .14), (.25, .72, .26)), .15); d = smin(d, chain(p, [(0, .75, 0, .62), (0, .1, 0, .60), (0, -.4, 0, .52)], .1), .22)
        for i in range(4): a = J[1 + 3 * i][0]; d = smin(d, sph(p, (a[0], a[1] + .04, a[2] - .06), FR[i] * 1.18), .12); d = smin(d, chain(p, [(a[0], a[1], -.20, .055), (a[0] * .55, -.75, -.33, .060), (a[0] * .3, .1, -.42, .05)], .02), .10)
        d = smin(d, sph(p, J[13][0], J[13][2] * 1.12), .12); d = smin(d, chain(p, [(-.35, -.9, -.33, .03), (-.12, -.55, -.37, .036), (-.22, -.1, -.40, .04), (.05, .5, -.50, .03)], .02), .06); return d
    # palm, fingers and thumb are separate pieces that overlap at the joints: in the straight rest pose they touch, one skin over all of them would tear open when the hand closes
    PP, QQ, WW, A1, A2, E1, o = [], [], [], [], [], [], 0
    for part in range(6):
        own = sdf if part == 0 else (lambda p, i=part - 1: finger(p, i)); both = own if part == 0 else (lambda p, i=part - 1: np.minimum(sdf(p) + .02, finger(p, i)))
        P, Q = mesh(own, (-1.1, -3.9, -.95), (1.1, 1.35, .95), .0155); N, _ = grad(own, P, .01); x, y, z = P.T; f1, f2, _ = cells(x * 5, y * 5, z * 5, 3); P = P + N * ((fbm(x * 6, y * 6, z * 6, 4, 2) - .5) * .030 + (np.minimum(f2 - f1, .3) - .15) * .02 - .008 * np.maximum(np.sin(y * 26 + 3 * fbm(x * 4, y * 4, z * 4, 2, 8)), 0) ** 3 * ss(.0, .25, z))[:, None]
        W = np.zeros((len(P), 16))
        if part == 0: W[:, 0] = 1
        else: k = 3 * part - 2; B = np.stack([cap([x, y, z], a, b, r) for a, b, r in J[k:k + 3]], 1); w = np.exp(-np.maximum(B - B.min(1, keepdims=True), 0) / .055); W[:, k:k + 3] = w / w.sum(1, keepdims=True)
        q = lambda g, s: [x + N[:, 0] * s, y + N[:, 1] * s, z + N[:, 2] * s]; A1.append(np.clip(both(q(0, .06)) / .06, 0, 1)); A2.append(np.clip(both(q(0, .3)) / .3, 0, 1)); E1.append(1 - np.clip(-own(q(0, -.06)) / .06, 0, 1)); PP.append(P); QQ.append(Q + o); WW.append(W); o += len(P)
    P, Q, W, a, b, e = [np.concatenate(q) for q in (PP, QQ, WW, A1, A2, E1)]
    np.savez(f'{R}/out/bl/gia_hand.npz', P=P, Q=Q, W=W.astype(F), ao=a.astype(F), ao2=b.astype(F), edge=e.astype(F)); print('hand', len(P))
# ---------------------------------------------------------------- helm, halo, weapon
def bladeg(p, root, d, sd, n, Ln, Wd, curl, off=0., k=0, mid=.10, m=41, asym=(1.1, .9), barb_=1., st=1., e=.05):
    """feather / flame blade: midrib, barbs, closed back"""
    root, d, sd, n, curl = [np.asarray(v, float) for v in (root, d, sd, n, curl)]; T_, U_ = np.meshgrid(np.linspace(0, 1, int(Ln / e) + 14), np.linspace(-1, 1, m), indexing='ij'); w = Wd * np.clip(T_ + .03, 0, 1) ** .42 * np.clip(1 - T_ ** 3.0, 0, 1) ** .75 + .004; c = root + d * (Ln * T_)[..., None] + curl * (Ln * T_ ** 2)[..., None] + n * off; G = c + sd * (U_ * w * np.where(U_ > 0, *asym))[..., None] - n * (.35 * w * U_ ** 2)[..., None]; au = np.abs(U_); q = Wd; H = q * (.10 + .20 * np.exp(-(U_ / .11) ** 2) * (1 - T_ * .6) + .045 * barb_ * np.cos((T_ * Ln - au * w * .9) * 21 / q) * ss(.12, .25, au) * ss(1., .9, au) + .08 * ss(.80, .92, au)); s = np.sign(np.dot(np.cross(sd, d), n)); Q = quads(*T_.shape, False); Q = Q if s > 0 else Q[:, ::-1]; p.add(G + n * H[..., None], Q, k); p.add(G - n * q * .06, Q[:, ::-1], k); return p
def helm():
    """head units: bronze war helm of a gate guardian: beast brow, ridge, phoenix wings, flaming pearl, scaled neck guard"""
    global A; A0 = A; A = 9.2; p = Pc('helm', 80.); e = .0095
    Rx = lambda f: .985 + .13 * f; yb = lambda t: lerpt(np.abs(t), [0, .45, .9, 1.35, 1.9, 2.5, PI], [.84, .80, .66, .40, .22, .12, .10]); th = np.linspace(-PI, PI, int(6.9 / e), endpoint=False); V, T = np.meshgrid(np.linspace(0, 1, 210), th, indexing='ij'); el = V * PI / 2; y0 = yb(T); top = 1.70; Y = y0 + (top - y0) * np.sin(el * .985); rr = np.cos(el * .985) ** .78 * lerpt(np.abs(T), [0, .8, 1.6, 2.4, PI], [1.10, 1.09, 1.05, 1.10, 1.16]) + .02; G = np.stack([rr * np.sin(T), Y, rr * np.cos(T) - .06], -1); s_ = T * np.maximum(rr, .25) / A; d = (V * 1.55) / A; L = Lay(V.shape); seg = (T / (PI / 5) + .5) % 1 - .5; o = O.sample('scroll', T * .62 + .2, V * 1.0) * ss(.42, .36, np.abs(seg)); L.h = .0030 + .0052 * o; L.k = np.where(o < .08, 1, 0); L.over(np.where(np.abs(seg) < .055, .010 + roll(seg, 0, .055, .009), 0) * ss(1., .9, V), 0); L.over(np.where(np.abs(T) < .09, .016 + .020 * (1 - np.abs(T) / .09) + .004 * (np.sin(V * 90) > 0), 0), 0)
    scrollband(L, T * 1.05 / A, d, .030, sc=.045); b = d - .036; L.over(beads(T * 1.05 / A, b, 0, .0042, .013, .0098) * (np.abs(b) < .0042), 0); p.lay(G, L, True); p.add(G * (.97, 1, .97), quads(*T.shape, True)[:, ::-1], 1)
    X, Q, k = mask(.0014, 2.9, True, at=(0, 1.26, .80), pitch=-.10); p.add(X, Q, k)
    e = .012; th = np.linspace(1.02, 2 * PI - 1.02, int(4.3 * 1.5 / e)); V, T = np.meshgrid(np.linspace(0, 1, int(1.65 / e)), th, indexing='ij'); f = 1 - V; r = 1.16 + .62 * f ** 1.5 + .05 * f * np.sin(T * 9); Y = mix(-1.05, .55, V) + .20 * np.abs(np.cos(T / 2)) ** 1.; G = np.stack([r * np.sin(T), Y, r * np.cos(T) * 1.02 - .06], -1); s_ = T * 1.4 / A; d = V * 1.6 / A; ed = np.minimum(T - 1.02, 2 * PI - 1.02 - T) * r / A; L = Lay(V.shape); L.k[:] = 3; lames(L, s_, d - .026, .0125, .0270); trim(L, s_, d, ed, .026); p.lay(G, L, False, .03, 3)
    for sg in (1, -1):                                                                                                    # wings
        S = np.array((sg, 1, 1.)); Ax = np.array((.42, .90, -.10)) * S; Ax /= np.linalg.norm(Ax); B = np.array((.50, .10, -.86)) * S; B -= Ax * (Ax @ B); B /= np.linalg.norm(B); N = np.cross(Ax, B); N = N * np.sign(N[0]) * sg; root = np.array((1.10, .52, .12)) * S
        for nf, L0, L1, W0, a0, a1, o0 in ((11, 2.05, .95, .118, -.12, 1.30, .00), (9, 1.36, .66, .110, -.14, 1.24, .045), (8, .84, .44, .096, -.16, 1.18, .090), (6, .46, .30, .08, -.18, 1.1, .125)):
            for i in range(nf): f = i / (nf - 1); a = mix(a0, a1, f); D = Ax * np.cos(a) + B * np.sin(a); Sd = -Ax * np.sin(a) + B * np.cos(a); bladeg(p, root + D * .06 + B * .12 * f, D, Sd, N, mix(L0, L1, f ** 1.2), W0 * (1 - .15 * f), (Ax * .10 + N * .16 - B * .02) * (1.2 - .5 * f), o0 - i * .0045, m=27, e=.018)
        V, T = np.meshgrid(np.linspace(0, 1, 60), np.linspace(-PI, PI, 200, endpoint=False), indexing='ij'); q = V * .30; H = .05 * np.sqrt(np.maximum(1 - (V * .95) ** 2, 0)) + .035 * np.sqrt(np.maximum(1 - ((q - .21) / .035) ** 2, 0)) + .02 * np.cos(T * 10) * ss(.22, .28, q) + np.where(q < .13, .12 * np.sqrt(np.maximum(1 - (q / .13) ** 2, 0)), 0); c = root + N * .15 + Ax * .06 + B * .06; G = c + Ax * (q * np.cos(T))[..., None] + B * (q * np.sin(T))[..., None] + N * H[..., None]; Q = quads(*V.shape, True); Q = Q if np.dot(np.cross(Ax, B), N) < 0 else Q[:, ::-1]; p.add(G, Q, np.where(q < .13, 5, 0))
    t = np.linspace(0, 1, 90); prof = lerpt(t, [0, .12, .22, .34, .45, .58, .7, .8, .92, 1.], [.30, .20, .09, .13, .07, .055, .16, .21, .15, .02]); V, T = np.meshgrid(t, np.linspace(-PI, PI, 140, endpoint=False), indexing='ij'); r = prof[:, None] * (1 + .10 * np.cos(T * 8) * ((V < .25) | ((V > .3) & (V < .4)))); G = np.stack([r * np.sin(T), 1.62 + V * .78, r * np.cos(T) - .06], -1); p.add(G, quads(*V.shape, True), np.where(V > .64, 5, 0))
    for i in range(9): a = i / 9 * 2 * PI; D = np.array((np.sin(a) * .35, .94, np.cos(a) * .35)); Sd = np.array((np.cos(a), 0, -np.sin(a))); N = np.cross(Sd, D); bladeg(p, (np.sin(a) * .15, 2.06, np.cos(a) * .15 - .06), D, Sd, N * np.sign(N @ (np.sin(a), 0, np.cos(a))), .62 if i % 2 else .46, .075, np.array((-np.sin(a) * .5 + .15, .2, -np.cos(a) * .5)), m=17, e=.02)
    p.save(); A = A0
def halo():
    """sun disc of worn gold, facing +z; radii in units (group scale 1.22 follows)"""
    p = Pc('halo', 40.); e = .036; r0, r1 = 3.9, 7.55; V, T = np.meshgrid(np.linspace(r0, r1, int((r1 - r0) / e)), np.linspace(-PI, PI, int(2 * PI * 7 / e), endpoint=False), indexing='ij'); r = V / A; s_ = T * r; L = Lay(V.shape); q = lambda a, b: ss(a - .012, a + .012, V) * ss(b + .012, b - .012, V)
    L.h[:] = .004; L.over(roll(V, 4.02, .13, .016) + .001, 0); lo = O.sample('lotus', T * 44 / (2 * PI), np.clip((4.86 - V) / .68, 0, .999)); L.put(q(4.17, 4.86), .004 + .010 * lo, np.where(lo < .08, 1, 0)); L.over(beads(T * 4.96, V, 4.96, .065, .013, .155) * (np.abs(V - 4.96) < .065), 0); L.over(roll(V, 5.10, .055, .012), 0)
    sc = 60 / (2 * PI); o = O.sample('scroll', T * 14 / (2 * PI), V / 2.8); L.put(q(5.18, 6.52), .004 + .0125 * o, np.where(o < .08, 1, 0)); a = (T / (2 * PI) * 12) % 1 - .5; x = a * 2 * PI / 12 * 5.85; y = V - 5.85; roundel(L, x / A, y / A, .60 / A, dome=.010, hgt=.0085); L.over(roll(V, 6.60, .055, .012), 0); m = O.sample('meander', T * 132 / (2 * PI), (V - 6.70) / .335); L.put(q(6.70, 7.04), .005 + .008 * m, np.where(m < .2, 1, 0)); L.over(roll(V, 7.12, .055, .012), 0); L.over(beads(T * 7.24, V, 7.24, .062, .013, .150) * (np.abs(V - 7.24) < .062), 0); L.over(roll(V, 7.43, .12, .018), 0)
    G = np.stack([V * np.sin(T), V * np.cos(T), 0 * V], -1); p.lay(G, L, True, .16, 1); z = np.array((0, 0, 1.))
    for i in range(48):                                                                                                    # flame rays, long and short, all leaning clockwise
        a = i / 48 * 2 * PI; D = np.array((np.sin(a), np.cos(a), 0)); S = np.array((np.cos(a), -np.sin(a), 0)); k = i % 4; Ln, W = ((4.1, .40), (1.7, .24), (2.7, .32), (1.7, .24))[k]; bend = .32 if k in (0, 2) else -.22; bladeg(p, D * 7.40 + z * (-.04 * k), (D - S * .25 * np.sign(bend)) / 1.03, S, z, Ln, W, S * bend, 0., m=31, e=.05, barb_=.5)
    p.save()
def shaft(p, y0, y1, r, main, nu=170, e=.035):
    V, T = np.meshgrid(np.linspace(y0, y1, int((y1 - y0) / e)), np.linspace(-PI, PI, nu, endpoint=False), indexing='ij'); rr = r(V) if callable(r) else r + 0 * V; G = np.stack([rr * np.sin(T), V, rr * np.cos(T)], -1); L = Lay(V.shape); L.k[:] = 6; main(L, T * rr / A, V, T); p.lay(G, L, True)
def halberd():
    """crescent-moon blade spat out by a dragon; blade edge towards +x"""
    p = Pc('halberd', 40.);
    def wood(L, s_, Y, T): u = (Y * .62 + T / (2 * PI)) % 1; c = np.where(np.abs(u - .5) < .10, .004 + .006 * O.sample('rope', Y * 2.2, np.clip((u - .4) / .2, 0, .999)), 0); L.over(c, 2); o = O.sample('scroll', T / (2 * PI) * 2, Y / 2.6); L.h = np.where(c > 0, L.h, o * .0045); L.k = np.where(c > 0, L.k, np.where(o > .12, 0, 6))
    shaft(p, -13.4, 12.6, .36, wood)
    for y in (-12.6, -8.4, -4.2, 4.4, 8.6, 11.6):
        def col(L, s_, Y, T, y=y): v = (Y - y) / .55; lo = O.sample('lotus', T / (2 * PI) * 8, np.clip(np.abs(v) * 1.1, 0, .999)); L.k[:] = 0; L.h = .003 + .008 * lo * (np.abs(v) < .85) + roll(np.abs(v), .9, .1, .010) + roll(v, 0, .12, .014); L.k = np.where((lo < .1) & (np.abs(v) < .85), 1, 0)
        shaft(p, y - .55, y + .55, .44, col)
    X, Q, k = mask(.0011, 14., True); X = np.stack([X[:, 2], X[:, 1], -X[:, 0]], 1); X = np.stack([-X[:, 1], X[:, 0], X[:, 2]], 1) + (.15, 13.0, 0); p.add(X, Q, k)       # face up the shaft
    t = np.linspace(0, 1, 640); y = 14.4 + 14. * t; fr = lerpt(t, [0, .06, .14, .25, .4, .55, .7, .82, .92, 1.], [.55, .80, 1.35, 2.05, 2.75, 3.05, 2.75, 1.95, .55, -1.35]); bk = lerpt(t, [0, .06, .14, .25, .32, .36, .42, .55, .7, .85, 1.], [-.55, -.70, -.95, -1.25, -1.75, -2.25, -1.20, -1.05, -1.0, -1.05, -1.45])
    fr = np.maximum(fr, bk + .02); U = np.linspace(0, 1, 230); T_, U_ = np.meshgrid(t, U, indexing='ij'); Xb = mix(bk[:, None], fr[:, None], U_); wd = (fr - bk)[:, None]; de, db = (1 - U_) * wd, U_ * wd; ti = (1 - T_) * 14.; body = .30 * (1 - .55 * T_); H = body * np.minimum(ss(0, .95, de) * .8 + .2 * np.clip(de / .95, 0, 1), 1) * ss(0, .30, db) ** .5 * ss(0, 1.2, ti) + .004; Yb_ = np.broadcast_to(y[:, None], T_.shape); fuller = ss(.05, .0, np.abs(de - 1.12)) * .05; o = O.sample('dragon', (Xb - .55) / 3.2 + .5, (Yb_ - 20.8) / 3.2 + .5, False) * (np.hypot(Xb - .55, Yb_ - 20.8) < 1.5) * 1.1; o2 = O.sample('scroll', Xb / 2.4 + .2, Yb_ / 2.4) * ss(1.30, 1.40, de) * ss(.22, .32, db) * (np.hypot(Xb - .55, Yb_ - 20.8) > 1.55) * ss(.86, .80, T_); q = np.maximum(o, o2 * .8); nick = .05 * ss(.76, .9, fbm(Yb_ * 5, Yb_ * 0, Yb_ * 0, 2, 3)) * ss(.12, 0, de); K = np.where(q > .16, 0, 6)
    for sg in (1, -1): Z = sg * (H - fuller * (H > .06) + q * .055 * (H > .06)); G = np.stack([Xb - nick, Yb_, Z], -1); Q = quads(*T_.shape, False); p.add(G, Q if sg < 0 else Q[:, ::-1], K)
    p.save()
def cloak():
    """hangs from the shoulders behind the torso (torso space); torn hem"""
    p = Pc('cloak', 20.); V, U = np.meshgrid(np.linspace(0, 1, 420), np.linspace(-1, 1, 560), indexing='ij'); f = 1 - V; w = 5.4 + 6.8 * f ** .9; ph = U * 13 + 1.6 * np.sin(U * 4 + 1) + 1.4 * (fbm(U * 2, f * 1.5, U * 0, 3, 7) - .5) * (1 + 2 * f); fo = np.abs(np.sin(ph)) ** .8 - .5; X = U * w; Y = 19.0 - 25. * f - 1.1 * np.abs(U) ** 2.5 * (1 - f); Z = -3.2 - 3.4 * f ** .9 + 2.6 * np.abs(U) ** 2 * (1 - f * .6) + fo * (.18 + 1.25 * f); X = X + .5 * np.sin(f * 5 + U * 3) * f; G = np.stack([X, Y, Z], -1); L = Lay(V.shape); ed = (1 - np.abs(U)) * w; o = O.sample('scroll', X / 2.6, Y / 2.6); L.k[:] = 7; b = ed < 1.15; L.k = np.where(b & (o > .2), 8, L.k); L.k = np.where((np.abs(ed - 1.15) < .09) | (ed < .12), 8, L.k); L.h = .0008 * O.sample('meander', U * 30, f * 40); hem = f * 25 + 2.6 * (fbm(U * 7, U * 0, U * 0, 4, 21) - .5) * 2 + 1.2 * (fbm(U * 40, U * 0, U * 0, 3, 5) - .5); keep = hem < 23.6; D, n = lift(G, L.h * A, False); Q = quads(*V.shape, False); Q = Q[keep.ravel()[Q].all(1)]; u, inv = np.unique(Q, return_inverse=True); p.add(D.reshape(-1, 3)[u], inv.reshape(-1, 4), L.k.ravel()[u]); p.save()
def pagoda(h=.62, tiers=3):
    """small gate tower: stone terrace, lacquered storeys with lit windows, swept roofs; returns P, Q, k; base at y=0"""
    V, Q, K = [], [], []; n = [0]
    def box(x0, x1, y0, y1, z0, z1, k): P = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], F); q = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); V.append(P); Q.append(q + n[0]); K.append(np.full(8, k, F)); n[0] += 8
    def roof(w, y0, hh, k):
        m = 13; u = np.linspace(-1, 1, m); X, Z = np.meshgrid(u, u, indexing='ij'); r = np.maximum(np.abs(X), np.abs(Z)); c = np.minimum(np.abs(X), np.abs(Z)); y = y0 + hh * (1 - r) ** 1.7 + hh * .34 * r ** 6 * (.35 + .65 * c ** 4); i = np.arange(m * m).reshape(m, m)
        for sg in (1, -1): P = np.stack([X * w, y - (0 if sg > 0 else .02), Z * w], -1).reshape(-1, 3); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); V.append(P.astype(F)); Q.append((q if sg > 0 else q[:, ::-1]) + n[0]); K.append(np.full(m * m, k, F)); n[0] += m * m
    box(-.27, .27, -.30, .05, -.27, .27, 3); y, w = .05, .165
    for i in range(tiers):
        th = h / tiers * .56; box(-w, w, y, y + th, -w, w, 2)
        for a in (-.55, 0, .55):
            for s_ in (1, -1): b = w * .17; box(a * w - b, a * w + b, y + th * .22, y + th * .78, s_ * w * 1.01 - .004, s_ * w * 1.01 + .004, 5); box(s_ * w * 1.01 - .004, s_ * w * 1.01 + .004, y + th * .22, y + th * .78, a * w - b, a * w + b, 5)
        roof(w * 1.75, y + th * .98, h / tiers * .50, 0); y += h / tiers; w *= .80
    box(-.012, .012, y - .02, y + .16, -.012, .012, 0); return np.concatenate(V), np.concatenate(Q), np.concatenate(K)
def temples():
    """gate towers grown into the crown of the shoulder beast (pauldron space)"""
    q = np.load(f'{R}/out/bl/gia_pauldron.npz'); P = q['P']; N = vnormals(P, q['Q']); g = np.random.default_rng(3); I = np.nonzero((N[:, 1] > .72) & (P[:, 1] > .9) & (P[:, 1] < 2.65) & (np.hypot(P[:, 0] - .1, P[:, 2]) < 1.7))[0]; I = g.permutation(I); J = []; [J.append(i) for i in I if len(J) < 9 and (not J or ((P[J] - P[i]) ** 2).sum(1).min() > .55)]; p = Pc('temples', 60.)
    for j, i in enumerate(J): X, Qq, k = pagoda(g.uniform(.42, .85), 3 if j % 3 else 4); s = g.uniform(.75, 1.15); a = g.uniform(0, 6.28); c_, s_ = np.cos(a), np.sin(a); X = np.stack([X[:, 0] * c_ + X[:, 2] * s_, X[:, 1], -X[:, 0] * s_ + X[:, 2] * c_], 1) * s; p.add(X + P[i], Qq, k)
    print('sites', np.round(P[J], 2).tolist()); p.save()
JOBS = dict(temples=temples, torso=torso, belt=belt, skirt=skirt, pauldron=pauldron, upperarm=upperarm, forearm=forearm, hand=hand, helm=helm, halo=halo, halberd=halberd, cloak=cloak)
if __name__ == '__main__': [JOBS[a]() for a in sys.argv[1:] or JOBS]
