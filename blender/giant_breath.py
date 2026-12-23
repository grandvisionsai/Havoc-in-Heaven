"""Golden breath. Shot 3: curling sheets and threads of glowing dust that leave the palm sideways towards the lens, never in front of his eyes, nose and mouth.
Shot 4: the burst behind him, billows lit from a hot core, with dark gaps. The upper half is plain numpy in film space (film seconds, metres), so it can be previewed without Blender.
Every grain keeps its own birth time and place on a sheet for the whole shot, so shapes travel instead of boiling."""
import os, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F4 = np.float32
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
_b = [None]
def billow(q, per):
    """periodic billow field, .53 .. .94, median .80"""
    if _b[0] is None: _b[0] = np.load(ROOT + '/out/bl/billow.npy').astype(F4)
    B = _b[0]; N = B.shape[0]; u = q / per * N; i = np.floor(u); f = (u - i).astype(F4); i = i.astype(np.int64); a, b = i & (N - 1), (i + 1) & (N - 1); X, Y, Z = f.T; T = lambda x, y, z: B[x[:, 0], y[:, 1], z[:, 2]]
    return ((T(a, a, a) * (1 - X) + T(b, a, a) * X) * (1 - Y) + (T(a, b, a) * (1 - X) + T(b, b, a) * X) * Y) * (1 - Z) + ((T(a, a, b) * (1 - X) + T(b, a, b) * X) * (1 - Y) + (T(a, b, b) * (1 - X) + T(b, b, b) * X) * Y) * Z
# ---------------------------------------------------------------- shot 3
T0, T1 = 37.50, 38.60                                                      # first and last breath
class Stream:
    """src(t) -> palm centre and mouth at film time t (arrays n x 3)"""
    D = unit((.88, .02, .46))
    def __init__(s, src, nt=520, nv=170, sheets=9, seed=4):
        g = np.random.default_rng(seed); s.src = src; J = np.repeat(np.arange(sheets), nt * nv); n = len(J); i = np.tile(np.repeat(np.arange(nt), nv), sheets); v = np.tile(np.arange(nv), nt * sheets)
        s.tau = (T0 + (T1 - T0) * (i + g.random(n)) / nt).astype(F4); s.v = (((v + g.random(n)) / nv) * 2 - 1).astype(F4); s.J = J; s.h = g.random(n).astype(F4); k = lambda a, b: g.uniform(a, b, sheets)[J].astype(F4)
        s.ph, s.w, s.sp, s.be, s.ka, s.V, s.of, s.wd = k(0, 6.283), k(-1.6, 1.6), k(2., 5.), k(0, 6.283), g.choice((-1, 1), sheets)[J] * k(.9, 2.3), k(.86, 1.16), k(.15, .95), k(.45, .95); s.gain = k(.55, 1.25)
        x = np.linspace(-1, 1, 400); th = np.array([sum(g.uniform(.3, 1.) * np.exp(-((x - g.uniform(-.95, .95)) / g.uniform(.008, .05)) ** 2) for _ in range(15)) for _ in range(sheets)]); s.th = (th[J, np.clip(((s.v + 1) * 199.5).astype(int), 0, 399)]).astype(F4)
        s.K = [(g.normal(size=(3, 3)), g.uniform(0, 6.283, (3, 3)), L, a) for L, a in ((.50, .062), (.24, .036), (.105, .017), (.046, .0065))]; s.K = [(K - np.outer(K @ s.D, s.D) * .72, f, L, a) for K, f, L, a in s.K]; s.pu = g.uniform(0, 6.283, (sheets, 3))
        s.pr = src(np.maximum(s.tau, 37.76))[0]; s.pn, s.mo = src(s.tau)                                            # the waves K above are stretched along the flow: threads, not curtains
    def at(s, t, m=slice(None), wild=1.):
        """positions at film time t and distance travelled; only grains already born make sense"""
        a = np.maximum(t - s.tau[m], 0); v, J = s.v[m], s.J[m]; S = (.50 * (1 - np.exp(-a / .40)) + .21 * a) * s.V[m] * (1 + .10 * v * np.sin(s.ph[m])); d = s.D; up = unit((-.02, 1., .10) - d * np.dot((-.02, 1., .10), d)); e = np.cross(d, up); r = .007 + .190 * S ** 1.15
        an = s.ph[m] + s.w[m] * (s.tau[m] - T0) + s.sp[m] * S; ro = s.be[m] + s.ka[m] * v * np.minimum(S / .22, 1.) * 1.5 + 1.3 * S * s.w[m]; q = r * s.wd[m] * v; o1 = r * s.of[m] * np.sin(an) + q * np.sin(ro); o2 = r * s.of[m] * np.cos(an) + q * np.cos(ro)
        P0 = s.pn[m] + (s.pr[m] - s.pn[m]) * ss(0, .20, a)[:, None] + np.stack([.030 * v, .012 + 0 * v, .018 * np.sin(s.ph[m] + 3 * v)], 1); P = P0 + d * S[:, None] + up * (o1 * .92 + .16 * S ** 2 - .035 * S)[:, None] + e * (o2 * .72)[:, None]; g = (np.minimum(S / .42, 1.5) ** 1.35)[:, None] * wild; C = P - s.pn.mean(0) - d * (.16 * (t - T0))
        for K, f, L, A in s.K: C1 = C / L * 2.2; w = np.stack([np.sin(C1 @ K[c] + f[c, 0] + .7 * np.sin(C1 @ K[(c + 1) % 3] * .6 + f[c, 1])) for c in range(3)], 1); w = w * A * g; P = P + w; C = C + w
        return P.astype(F4), S.astype(F4)
    def weight(s, t, m, S):
        a = t - s.tau[m]; J = s.J[m]; br = 1 + .8 * np.exp(-(s.tau[m] - T0) / .12); pf = .55 + .45 * np.sin(s.tau[m] * 23 + s.pu[J, 0] + 2 * s.v[m]) * np.sin(s.tau[m] * 9 + s.pu[J, 1]); front = ss(0, .10, s.tau[m] - T0 - .09 * (.5 + .5 * np.sin(s.v[m] * 13 + s.ph[m]) * np.sin(s.v[m] * 31 + s.pu[J, 2])) + .02 * s.h[m]); return front * (a > 0) * ss(0, .05, a) * ss(T1, T1 - .16, s.tau[m]) * br * pf * (1 - np.abs(s.v[m]) ** 5) * (.16 + s.th[m]) * s.gain[m] * np.exp(-np.maximum(a - .25, 0) / 1.05)
class Fan(Stream):
    """the same sheets, but blown: they leave his lips, dip over the open palm, sway while he blows and open into a fan. It opens across the picture and not towards the lens, so that the single hairs stay in focus"""
    D = unit((.93, .06, .24)); FA = np.linspace(-.20, .72, 9)[[4, 1, 6, 3, 8, 0, 5, 2, 7]]; jit = 0.      # FA: slope of every sheet in the fan
    def at(s, t, m=slice(None), wild=1.):
        a = np.maximum(t - s.tau[m], 0); v, J = s.v[m], s.J[m]; u0 = s.tau[m] - T0; S = (.50 * (1 - np.exp(-a / .40)) + .21 * a) * s.V[m] * (1 + .10 * v * np.sin(s.ph[m])); d = s.D; up = unit((-.02, 1., .10) - d * np.dot((-.02, 1., .10), d)); e = np.cross(d, up); r = .0035 + .235 * S ** 1.08
        an = s.ph[m] + s.w[m] * u0 + s.sp[m] * S; ro = s.be[m] + s.ka[m] * v * np.minimum(S / .16, 1.) * 1.5 + 1.3 * S * s.w[m]; q = r * s.wd[m] * v; o1 = r * s.of[m] * np.sin(an) + q * np.sin(ro); o2 = r * s.of[m] * np.cos(an) + q * np.cos(ro); s1 = .055 * np.sin(u0 * 7.3 + .4) + .030 * np.sin(u0 * 17 + s.pu[J, 0] * .5 + 2.); s2 = .05 * np.sin(u0 * 8.1 + 2.2) + .025 * np.sin(u0 * 19 + 1.)
        B = s.pn[m] + (s.pr[m] - s.pn[m]) * ss(0, .20, a)[:, None] + (.0, .040, .0); P = B + (s.mo[m] + (0, -.004, .010) - B) * np.exp(-(S / .085) ** 1.4)[:, None] + d * S[:, None] + up * (o1 * .95 + .10 * S ** 2 - .05 * S + s1 * S * 1.3 + (s.FA[J] + s.jit) * S * ss(.02, .30, S))[:, None] + e * (o2 * .75 + s2 * S)[:, None]; g = (np.minimum(S / .24, 1.45) ** 1.15)[:, None] * wild; C = P - s.pn.mean(0) - d * (.16 * (t - T0))
        for K, f, L, A in s.K: C1 = C / L * 2.2; w = np.stack([np.sin(C1 @ K[c] + f[c, 0] + .7 * np.sin(C1 @ K[(c + 1) % 3] * .6 + f[c, 1])) for c in range(3)], 1); w = w * A * g; P = P + w; C = C + w
        return P.astype(F4), S.astype(F4)
    def weight(s, t, m, S):
        a = t - s.tau[m]; J = s.J[m]; u0 = s.tau[m] - T0; pf = .50 + .50 * np.sin(u0 * 23 + s.pu[J, 0] + 2 * s.v[m]) * np.sin(u0 * 9 + s.pu[J, 1]); front = ss(0, .10, u0 - .09 * (.5 + .5 * np.sin(s.v[m] * 13 + s.ph[m]) * np.sin(s.v[m] * 31 + s.pu[J, 2])) + .02 * s.h[m]); return front * (a > 0) * ss(.012, .20, S) * ss(T1, T1 - .50, s.tau[m]) * (1 + .5 * np.exp(-u0 / .12)) * pf * (1 - np.abs(s.v[m]) ** 5) * (.10 + s.th[m]) * s.gain[m] * np.exp(-np.maximum(a - .25, 0) / 1.05)
class Hairs:
    """single golden hairs that fly in the fan: each a short piece of its stream line that tumbles more and more"""
    def __init__(s, F, n=1100, K=9, seed=11):
        g = np.random.default_rng(seed); s.n, s.K = n, K; s.f = f = Fan.__new__(Fan); I = g.choice(len(F.tau), n, replace=False, p=(lambda w: w / w.sum())((.15 + F.th) * F.gain * (1 - .6 * (F.tau - T0) / (T1 - T0)))); s.t0 = F.tau[I].astype(float); R = np.repeat(I, K)
        for q in 'v J h ph w sp be ka V of wd gain th pr pn mo'.split(): setattr(f, q, getattr(F, q)[R])
        lay = np.repeat(g.random(n) < .38, K); f.mo = np.where(lay[:, None], f.pn + (.012, .018, -.004), f.mo)      # these lie on his palm and are swept up, the others come from his lips
        f.jit = np.repeat(g.normal(0, .09, n), K); f.K, f.pu = [(K_, q, L, A * .55) for K_, q, L, A in F.K[:3]], F.pu; s.L = np.where(g.random(n) < .22, g.uniform(.07, .115, n), g.uniform(.022, .065, n)); s.ax = g.normal(size=(n, 3)); s.ax /= np.linalg.norm(s.ax, axis=1)[:, None]; s.om, s.p0, s.am = g.uniform(3, 9, n), g.uniform(0, 6.283, n), g.uniform(.05, .35, n); s.cu = g.normal(size=(n, 3)) * .06; s.b = g.uniform(.25, 1., n) ** 2.6; s.r = g.uniform(.00009, .00022, n)
    def at(s, t, dt):
        """curves (n, K, 3) at both ends of the shutter, distance and brightness of each"""
        a = np.maximum(t - s.t0, 1e-3); u = np.linspace(-.5, .5, s.K); v = (1.25 * np.exp(-a / .40) + .21) * s.f.V[::s.K]; du = np.minimum(s.L[:, None] / v[:, None], 1.6 * a[:, None]) * u; s.f.tau = (s.t0[:, None] - du).ravel(); o = []
        for q in (t, t + dt):
            P, S = s.f.at(q); P = P.reshape(s.n, s.K, 3).astype(float); S = S.reshape(s.n, s.K)[:, s.K // 2]; c = P.mean(1, keepdims=True); k = ss(.04, .42, S); th = s.am * k * np.sin(s.om * (q - s.t0) + s.p0) + k * .15 * np.sin(s.p0 * 3); X = P - c; A = s.ax[:, None]; X = X * np.cos(th)[:, None, None] + np.cross(np.broadcast_to(A, X.shape), X) * np.sin(th)[:, None, None] + A * (X * A).sum(-1, keepdims=True) * (1 - np.cos(th))[:, None, None]; X = X + (s.cu * s.L[:, None])[:, None] * np.cos(np.pi * u)[None, :, None] * 1.6 * k[:, None, None]; o.append(c + X)
            if q == t: S0 = S
        w = (t > s.t0) * ss(.03, .17, S0) * ss(T1 + .04, T1 - .25, s.t0) * np.exp(-np.maximum(a - .30, 0) / .55) * s.b; return o[0], o[0] + (o[1] - o[0]) * .35, S0, w      # less blur than real, or every hair becomes a ribbon
def screen(P, C):
    """C: position, right, up, back, tan(half height) -> x, y in frame heights from the centre, depth"""
    p, x, y, z, f = C; v = P - p; d = np.maximum(-(v @ z), 1e-3); return (v @ x) / d / f / 2, (v @ y) / d / f / 2, d
def clearface(P, H, C, lo=1.02, hi=1.42):
    """0 where a grain would stand between the lens and his eyes, nose or mouth"""
    c = (H @ np.array([0, -.020, .105, 1.]))[:3]; k = np.linalg.norm(H[:3, 0]); x, y, d = screen(P, C); X, Y, Z = screen(c[None], C); u = np.hypot((x - X) * Z * C[4] * 2 / (.074 * k), (y - Y) * Z * C[4] * 2 / (.088 * k)); return np.maximum(ss(lo, hi, u), ss(Z + .10, Z + .22, d))
def clearlips(P, H, C, lo=1.0, hi=1.28):
    """like clearface, but the breath may be seen where it leaves his lips"""
    c = (H @ np.array([0, .014, .105, 1.]))[:3]; k = np.linalg.norm(H[:3, 0]); x, y, d = screen(P, C); X, Y, Z = screen(c[None], C); u = np.hypot((x - X) * Z * C[4] * 2 / (.074 * k), (y - Y) * Z * C[4] * 2 / (.070 * k)); return np.maximum(ss(lo, hi, u), ss(Z + .10, Z + .22, d))
def heat(S): return np.exp(-S / .15)
def splat(P, w, lo, h, n):
    q = (P - lo) / h - .5; i = np.floor(q).astype(np.int32); f = (q - i).astype(F4); ok = ((i >= 0) & (i < np.array(n) - 1)).all(1); i, f, w = i[ok], f[ok], w[ok]; G = np.zeros(int(np.prod(n)), F4); b = (i[:, 0] * n[1] + i[:, 1]) * n[2] + i[:, 2]
    for c in np.ndindex(2, 2, 2): G += np.bincount(b + (c[0] * n[1] + c[1]) * n[2] + c[2], w * np.prod([f[:, a] if c[a] else 1 - f[:, a] for a in range(3)], 0), len(G)).astype(F4)
    return G.reshape(n)
def soften(G):
    for a in range(3): G = np.apply_along_axis(lambda x: x, a, G) if 0 else (np.roll(G, 1, a) + 2 * G + np.roll(G, -1, a)) / 4
    return G
# ---------------------------------------------------------------- shot 4
HOV, HIT, CY, CM, CZ = np.array((0., 420., -2700.)), 39.40, 1.75, .375, -3.      # the blow of the glaive: the same line as CUT in src/v3/swarm.js
def reach(t): return .55 + 1.25 * (1 - np.exp(-max(t - 39.0, 0) / .10)) + 2.5 * (1 - np.exp(-max(t - 39.30, 0) / .35))      # a tight ball until the blade comes, then it is thrown open
def gap(t, x):
    """half width of the tear in the mist at time t, x metres to the right of him; the blade goes from right to left"""
    a = t - (39.19 + .20 * np.clip((3.3 - x) / 6.6, 0, 1)); return np.where(a <= 0, 0., (.55 * (1 - np.exp(-np.maximum(a, 0) / .06)) + 1.9 * ss(.05, .75, a)) * (1 - .45 * np.minimum(1., (x / 4.2) ** 2)))
def tear(P, t, cam):
    """film points -> (where that mist was before the cut, 0 inside the tear .. 1 outside, glow along the torn lips). The cut is the plane through the lens and the path of the blade"""
    o = HOV + (0, CY, CZ); d = unit((1., CM, 0)); n = unit(np.cross(d, o - cam[0])); n = n * np.sign(n[1] or 1.); v = P - cam[0]; D = max(-(o - cam[0]) @ cam[3], .1); k = np.maximum(-(v @ cam[3]), .05) / D; x = (v / k[:, None] + cam[0] - o) @ d; s = v @ n; g = gap(t, x) * k; a = np.abs(s) - g * (1 + .22 * np.sin(x * 5.3 + 1.) * np.sin(x * 2.1)); sg = np.where(s < 0, -1., 1.)
    return P - n * (sg * g * np.exp(-np.maximum(a, 0) / 1.6))[:, None], np.where(g > 1e-3, ss(0, .16 + .22 * g, a), 1.), np.where(g > 1e-3, np.exp(-np.maximum(a, 0) / .22) * np.minimum(g / .3, 1.), 0.)
def burst(t, H, cam, h=None, maxn=6.0e6):
    """density, light and colour heat of the burst behind him on a grid; returns (O, G, h, lo) in film space. Its noise expands with it, so the billows grow and drift but keep their shapes"""
    R = reach(t); c = (H @ np.array([0, -.05, 0, 1.]))[:3]; b = -cam[3]; A = c + unit(b * (1, .15, 1)) * .95 + np.array((0, -.10, 0)); lo, hi = A - R * np.array((1.20, .95, .80)), A + R * np.array((1.20, 1.15, 1.25)); h = max(.022, float(np.prod(hi - lo) / maxn) ** (1 / 3)); n = np.ceil((hi - lo) / h).astype(int); ax = [((np.arange(n[a]) + .5) * h + lo[a] - A[a]).astype(F4) for a in range(3)]
    x, y, z = np.meshgrid(*ax, indexing='ij', sparse=True); r = np.sqrt((x / 1.12) ** 2 + (y / 1.) ** 2 + (z / 1.12) ** 2) / R; X = np.argwhere(r < 1.12); P = X * h + lo + h / 2; q, op, lip = tear(P, t, cam); q = q - A; rr = np.sqrt((q[:, 0] / 1.12) ** 2 + q[:, 1] ** 2 + (q[:, 2] / 1.12) ** 2) / R; dv = q / R; L = np.linalg.norm(dv, axis=1, keepdims=True) + 1e-6; u = dv / L * L ** .72                       # stretched outwards: jets, not balls
    big = billow(u + 3.1, 2.3); q1 = u + (big[:, None] - .8) * np.array((.5, -.4, .45)); m = .50 * big + .28 * billow(q1 * 1. + 7.7, .92) + .15 * billow(q1 + 1.3, .36) + .07 * billow(u + 5.9, .15); e = (m - .800) * 13. - .10 - 1.9 * ss(.45, 1.10, rr) - .9 * ss(.34, .05, rr)
    v = np.clip(e, 0, 1); v = v * v * (3 - 2 * v); back = -(P - c) @ cam[3]; v = v * ss(.12, .75, back) * op; O = np.zeros(n, F4); O[tuple(X.T)] = v; sig = 7.5 / R; f = max(1, int(round(.10 / h))); k = [-(-a // f) for a in n]; Cc = np.pad(O, [(0, a * f - b_) for a, b_ in zip(k, n)]).reshape(k[0], f, k[1], f, k[2], f).mean((1, 3, 5)); Hc = h * f     # coarse copy for the light
    I = np.argwhere(Cc > -1); p = (I + .5) * Hc + lo; core = A + np.array((0, .10, 0)); vv = core - p; dist = np.linalg.norm(vv, axis=1); tau = np.zeros(len(p), F4)
    for i in range(18): w = p + vv * ((i + .5) / 18)[..., None] if 0 else p + vv * ((i + .5) / 18); j = np.clip(((w - lo) / Hc).astype(int), 0, np.array(k) - 1); tau += Cc[tuple(j.T)] * dist / 18
    tau *= sig; fall = 1 / (1 + (dist / (.25 * R)) ** 3.); g = (.90 * np.exp(-1.15 * tau) + .10 * np.exp(-.22 * tau)) * fall; Gc = g.reshape(k).astype(F4); u3 = [np.clip((np.arange(n[a]) + .5) / f - .5, 0, k[a] - 1.001) for a in range(3)]; G = Gc
    for a in range(3): i0 = u3[a].astype(int); ff = (u3[a] - i0).astype(F4).reshape([-1 if b_ == a else 1 for b_ in range(3)]); G = np.take(G, i0, a) * (1 - ff) + np.take(G, i0 + 1, a) * ff
    B = np.zeros(n, F4); B[tuple(X.T)] = lip * ss(39.9, 39.42, t)                # the torn lips glow for a moment
    return O, np.where(O > 0, G * (.35 + .65 * v_edge(O)) + .30 * B, 0).astype(F4), h, lo, sig, core
def v_edge(O): return np.clip(1.25 - .55 * O, 0, 1)                         # thin edges catch more light than thick hearts
def fade(t): return float(np.interp(t, (39.0, 39.05, 39.14, 39.55, 40.0, 40.34), (0, .55, 1., .85, .42, 0)))

# ---------------------------------------------------------------- Blender side
def filmcam(c):
    p, t = np.array(c['pos'], float), np.array(c['target'], float); z = unit(p - t); x = unit(np.cross((0, 1., 0), z)); y = np.cross(z, x); r = c['roll']; return p, x * np.cos(r) + y * np.sin(r), y * np.cos(r) - x * np.sin(r), z, np.tan(np.radians(c['fov']) / 2)
class Breath:
    def __init__(s, sh):
        import fx, giant_mats as GM; s.sh, s.fx, s.GM = sh, fx, GM; s.st = None; NT = fx.NT; P = sh.parts; em, mi = P.embers, P.mist; own = sh.k in (3, 4)
        P.embers = lambda k, gain=1., **q: None if own and k == 'breath' else s.sparks(gain * s.dust(sh.fr['t'])) if k == 'burE' and sh.k == 4 else em(k, gain, **q); P.mist = lambda k, gain=1.: None if own and k in ('breathM', 'burM') else mi(k, gain)
        def vol(nm, hot, warm, col, an):
            n = NT(nm); d = n.n('Attribute', attribute_name='density').outputs['Fac']; g = n.n('Attribute', attribute_name='heat').outputs['Fac']; e = n.math('MULTIPLY', d, GM.uni(n, 'rho', 1.)); v = n.n('VolumePrincipled', {'Color': (*col, 1.), 'Density': n.math('MULTIPLY', e, GM.uni(n, 'body', 1.)), 'Anisotropy': an, 'Density Attribute': '', 'Emission Color': n.mix(n.ramp(g, .05, .75), (*warm, 1.), (*hot, 1.)), 'Emission Strength': n.math('MULTIPLY', n.math('MULTIPLY', e, n.math('ADD', g, .012)), GM.uni(n, 'emit', 1.))}); n.t.links.new(v.outputs[0], n.out.inputs['Volume']); n.m.cycles.volume_interpolation = 'LINEAR'; return n.m
        s.m3 = vol('gia_dust', (1., .43, .085), (1., .21, .016), (.80, .36, .08), .6); s.m4 = vol('gia_burst', (1., .74, .36), (1., .33, .055), (.42, .25, .12), .5); n = NT('gia_hairglow'); s.mh = n.done(n.n('Emission', {'Color': (1., .56, .17, 1.), 'Strength': GM.uni(n, 'glow', 10.)}).outputs[0])
    def sparks(s, gain):
        """the film's burst embers; none between the lens and his face, and cold ones shrink away instead of turning into black specks"""
        sh = s.sh; r = sh.parts.pair('burE')
        if r is None: return
        a, P, V = r; M = sh.camM; z = (P - M[:3, 3]) @ -M[:3, 2]; A = sh.fr['sub'][0]; w = ss(.05, .30, a[:, 7] * a[:, 4])
        if A['face']: w = w * clearface((P - sh.W[:3, 3]) @ sh.W[:3, :3], np.array(A['headM'], float).reshape(4, 4).T, filmcam(A['cam']), 1.1, 1.9)
        m = (z > .25) & (w > .05); a, P, V, z, w = a[m], P[m], V[m], z[m], w[m]
        if not len(P): return
        ps = z / (sh.cam.data.lens / 12 * 540); r0 = a[:, 3] * .30 * w; r = np.minimum(np.maximum(r0, ps * .55), .25 * z); en = np.minimum((r0 / r) ** 2, 1) * a[:, 7]; m = en * a[:, 4] > .02; return s.fx.points(sh, P[m], r[m], sh.parts.em, vel=V[m], col=np.c_[a[m, 4:7], np.ones(m.sum())], en=en[m] * gain)
    def dust(s, t): return float(np.interp(t, (39.0, 39.3, 40.3, 40.8), (1.25, 1.5, 1.25, 1.)))
    def src(s):
        """palm centre and mouth over the shot, read once from the motion export"""
        sh = s.sh; i = sh.H.inv[35]; T, P, M = [], [], []
        for f in sh.frames:
            if f['t'] < 37.2: continue
            q = f['sub'][0]; H = np.array(q['headM'], float).reshape(4, 4).T; W = sh.sa(q['M']).reshape(-1, 4, 4)[q['ob'].index(i)].T; V = sh.sa(q['def'][str(i)]).reshape(-1, 3); T.append(f['t']); P.append((V @ W[:3, :3].T + W[:3, 3]).mean(0)); M.append((H @ np.array([0, -.082, .130, 1.]))[:3])
        T, P, M = map(np.array, (T, P, M)); return lambda t: tuple(np.stack([np.interp(t, T, Q[:, c]) for c in range(3)], 1) for Q in (P, M))
    def grains(s, P, P2, r0, en, col, px=.55):
        sh = s.sh; A, V = sh.pts(P, P2); M = sh.camM; z = (A - M[:3, 3]) @ -M[:3, 2]; ps = z / (sh.cam.data.lens / 12 * 540); r = np.maximum(r0, ps * px); en = en * np.minimum((r0 / r) ** 2, 1); m = (z > .16) & (en > .015); return s.fx.points(sh, A[m], np.minimum(r[m], .02 * z[m]), sh.parts.em, vel=V[m], col=np.c_[col[m], np.ones(m.sum())], en=en[m]) if m.any() else None
    def grid(s, nm, O, G, h, lo, mat):
        """film-space grid -> Blender volume (x, -z, y)"""
        o = s.sh.org; n = O.shape; t = lambda A: np.ascontiguousarray(A.transpose(0, 2, 1)[:, ::-1]); l = (lo[0] + h / 2 - o[0], -(lo[2] + (n[2] - .5) * h) + o[2], lo[1] + h / 2 - o[1]); return s.sh.add(s.fx.volume(nm, t(O), h, l, mat, extra=[('heat', t(G), h, 0.)]))
    def hair(s, q, t, dt, H, C):
        """the plucked hair: ONE thin golden strand from thumb and forefinger to its tip (points and order from act3.js); q = the film's sprite batch"""
        sh = s.sh; ty, sz = np.asarray(q[4]), np.asarray(q[1]); j = np.nonzero((ty == 1) & (sz < .012))[0]
        if len(j) < 5: return
        P = np.asarray(q[0])[j]; k = min(float(np.asarray(q[3])[j].max()) / .6, 1.) * float(ss(37.66, 37.54, t)) * (1 + 1.8 * float(ss(37.32, 37.50, t))); n = sh.frames.index(sh.fr); V = np.zeros(3)
        if n + 1 < len(sh.frames) and 'sp' in sh.frames[n + 1]: x = sh.sa(sh.frames[n + 1]['sp'][0]).reshape(-1, 12); x = x[(x[:, 10] == 1) & (x[:, 3] < .012)]; V = (sh.W[:3, :3] @ (x[:, :3].astype(float).mean(0) - (np.linalg.inv(sh.W) @ np.c_[P, np.ones(len(P))].T).T[:, :3].mean(0))) * dt * 24 if len(x) == len(P) else V
        if k < .02: return
        if s.hairlim > 0 and s.hairwin[0] < t < s.hairwin[1]:             # while the hand drops fast (frames 46-53) its full way smears the hair into a flat bar like a strip of tape: at most a few pixels of blur, and less glow, as the light is spread over less width
            M = sh.camM; z = float(((P - M[:3, 3]) @ -M[:3, 2]).mean()); way = np.linalg.norm(V - M[:3, 2] * (V @ M[:3, 2])) / z * sh.cam.data.lens / 24; f = min(1., s.hairlim / max(float(way), 1e-9)); V = V * f; k *= 1 - .45 * (1 - f)
        N = 48; u = np.linspace(0, len(P) - 1, N); X = np.stack([np.interp(u, np.arange(len(P)), P[:, a]) for a in range(3)], 1); w = np.linspace(0, 1, N)
        for _ in range(3): X[1:-1] = (X[:-2] + 2 * X[1:-1] + X[2:]) / 4
        cu = s.fx.bpy.data.hair_curves.new('gialock'); cu.add_curves([N]); cu.attributes['position'].data.foreach_set('vector', X.astype(F4).ravel()); (cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', (.00054 * (1 - .68 * w)).astype(F4)); a = cu.attributes.new('vel', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.tile(V, (N, 1)).astype(F4).ravel()); cu.materials.append(s.mh); o = s.fx.link(s.fx.bpy.data.objects.new('gialock', cu)); s.fx.mod(o, s.fx.velgroup()); sh.add(o); s.GM.setv(s.mh, 'glow', s.hairglow * k)
    def fly(s, t, dt, H, C, O):
        """the golden hairs in the breath: thin glowing curves without shadows; they add light, so faint ones do not turn into dark threads"""
        sh, fx = s.sh, s.fx
        if not hasattr(s, 'hs'):
            s.hs = Hairs(s.st, n=int(O('p_hn', 1500))); n = fx.NT('gia_hairs'); g = n.n('Attribute', attribute_name='gl').outputs['Fac']; s.mg = n.done(n.n('AddShader', {0: n.n('Emission', {'Color': n.mix(n.ramp(g, 0., .8), (1., .34, .050), (1., .50, .130)), 'Strength': n.math('MULTIPLY', g, s.GM.uni(n, 'glow', 4.5))}).outputs[0], 1: n.n('BsdfTransparent').outputs[0]}).outputs[0])
        X, Y, S, w = s.hs.at(t, dt); w = w * clearlips(X.mean(1), H, C) * float(ss(38.98, 38.72, t)); A, V = sh.pts(X.reshape(-1, 3), Y.reshape(-1, 3)); K = s.hs.K; z = ((A - sh.camM[:3, 3]) @ -sh.camM[:3, 2]).reshape(-1, K).min(1); w = w * ss(.24, .40, z); j = w > .012; n = int(j.sum())
        if not n: return
        J = np.repeat(j, K); u = np.linspace(0, 1, K); cu = fx.bpy.data.hair_curves.new('giahairs'); cu.add_curves([K] * n); cu.attributes['position'].data.foreach_set('vector', A[J].astype(F4).ravel()); (cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', (s.hs.r[j][:, None] * O('p_hr', 1.) * (1 - .75 * np.abs(2 * u - 1) ** 2.5)).astype(F4).ravel()); a = cu.attributes.new('vel', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', V[J].astype(F4).ravel()); a = cu.attributes.new('gl', 'FLOAT', 'CURVE'); a.data.foreach_set('value', w[j].astype(F4)); cu.materials.append(s.mg); o = fx.link(fx.bpy.data.objects.new('giahairs', cu)); fx.nothing(o, cam=True); fx.mod(o, fx.velgroup()); sh.add(o); s.GM.setv(s.mg, 'glow', O('p_hg', 4.5)); print('note breath: %d hairs' % n, flush=True)
    def frame(s, t, dt, O):
        sh, fx, GM = s.sh, s.fx, s.GM; A = sh.fr['sub'][0]; H = np.array(A['headM'], float).reshape(4, 4).T if A['face'] else None; C = filmcam(A['cam']); inv = np.linalg.inv(sh.W)
        if H is None: return
        if sh.k == 3:
            s.hairglow = O('p_hair', 6.5); s.hairlim = O('p_hlim', .0083); s.hairwin = (0., 99.) if O('p_hall', 0) > 0 else (37.21, 37.516)      # p_hlim: longest blur of the plucked hair in picture heights, 0 = off; p_hall=1: in every frame
            for q in sh.cards.q: q[1] = np.array(q[1], float); ty, sz, al = np.asarray(q[4]), q[1].copy(), np.array(q[3], float); (ty == 1).any() and t < 37.8 and s.hair(q, t, dt, H, C); small = (ty == 1) & (sz < .012); tiny = (ty == 2) & (sz < .03); al = np.where(tiny, al * O('p_tip', .16), np.where(ty == 2, al * O('p_core', .05), np.where(small, al * O('p_rim', .0035), np.where(ty == 1, al * O('p_glow', .04), al)))); q[1] = np.where(small, sz * 2.6, np.where(tiny, sz * .8, np.where(ty == 2, sz * .45, sz))); q[3] = al      # small: the faint rim of glow along the hair; tiny: the sparkle at its tip
            if t < 37.2: return
            fan = O('fan', 1) > 0; s.st = s.st or (Fan(s.src(), nv=130, seed=8) if fan else Stream(s.src())); st = s.st; pn, mo = [x[0] for x in st.src(np.array([t]))]; on = float(ss(37.38, 37.60, t) * ss(38.78, 38.50, t)); p = sh.pts((pn + np.array((.035, .055, .02)))[None])[0]; sh.rig.point('gia_palm', p, O('p_lamp', 1.1) * on * (1 + .12 * np.sin(t * 31) * np.sin(t * 13)), (1., .55, .20), .05, hero=True)
            m = np.nonzero(st.tau < t)[0]; g = np.random.default_rng(8)
            # dust waiting on the palm, then lifted by a thin breath from his lips: hardly visible, or it looks like a cigar in his mouth
            n = 2600; k0 = float(ss(37.40, 37.62, t) * ss(38.62, 38.30, t)); e = g.normal(size=(n, 3)) * (.016, .0045, .012); a, b = pn + (.012, .020, .004) + e, st.src(np.array([t + dt]))[0][0] + (.012, .020, .004) + e; k0 > .01 and s.grains(a, b, .00026 * g.uniform(.6, 1.7, n), O('p_dust', 3.0) * k0 * g.uniform(.3, 1.6, n), np.tile((1., .48, .11), (n, 1)))
            n = 1500; w = g.random(n); u = lambda t: ((w + t / .17) % 1)[:, None]; tr = lambda t: mo + (0, -.010, .008) + (pn + (.015, .018, .0) - mo) * (.22 + .78 * u(t)) + g0 * (.0022 + .013 * u(t)); g0 = g.normal(size=(n, 3)); k1 = float(ss(T0 - .02, T0 + .06, t) * ss(T1 + .02, T1 - .10, t)); ok = (u(t + dt) > u(t))[:, 0]; k1 > .01 and s.grains(tr(t)[ok], tr(t + dt)[ok], np.full(ok.sum(), .00026), O('p_lip', 1.6) * k1 * g.uniform(.2, 1.4, ok.sum()) * np.sin(np.pi * np.clip(.12 + .88 * u(t)[ok, 0], 0, 1)), np.tile((1., .50, .13), (ok.sum(), 1)))
            fan and t > T0 and s.fly(t, dt, H, C, O)
            if not len(m): return
            P, S = st.at(t, m); w = st.weight(t, m, S) * (clearlips(P, H, C) * float(ss(38.98, 38.72, t)) if fan else clearface(P, H, C)); j = w > .004; m, P, S, w = m[j], P[j], S[j], w[j]
            if len(m) < 50: return
            B = sh.pts(P); lo, hi = B.min(0) - .02, B.max(0) + .02; z = (B - sh.camM[:3, 3]) @ -sh.camM[:3, 2]; near = z > .22; lo, hi = np.maximum(lo, B[near].min(0) - .02), np.minimum(hi, B[near].max(0) + .02); h = max(.0034, float(np.prod(hi - lo) / 7.5e6) ** (1 / 3)); n = [int(x) for x in np.ceil((hi - lo) / h).astype(int) + 2]; ht = heat(S); wv = w * ss(.20, .34, z); D = soften(splat(B, wv, lo, h, n)); E = soften(splat(B, wv * ht, lo, h, n)); k_ = 3e-8 * (170 / 130 if fan else 1.) / h ** 3; D *= k_; E *= k_; G = np.where(D > 1e-4, E / np.maximum(D, 1e-4), 0); GM.setv(s.m3, 'rho', O('p_rho', .9 if fan else 1.5)); GM.setv(s.m3, 'body', O('p_body', .12)); GM.setv(s.m3, 'emit', O('p_em', .32 if fan else .66)); sh.add(fx.volume('giadust', np.minimum(D, 6.), h, lo + h / 2, s.m3, extra=[('heat', .10 + .90 * G, h, 0.)]))
            j = s.st.h[m] < np.minimum(w * O('p_n', 1.2), 1.); m, w, S = m[j], w[j], S[j]; P1, P2 = P[j], st.at(t + dt, m)[0]; h2 = (st.h[m] * 7919.31) % 1; big = h2 > .985; r = np.where(big, .0010, .00020 + .00034 * h2 ** 3); tw = .55 + .9 * np.sin(t * (9 + 16 * h2) + h2 * 99) ** 2; ht = heat(S)[:, None]; col = np.array((1., .30, .035)) * (1 - ht) + np.array((1., .50, .12)) * ht; s.grains(P1, P2, r, O('p_grain', 2.7) * tw * (1 + O('p_gh', 1.2 if fan else 3.5) * ht[:, 0]) * np.where(big, 1.4, 1.), col); print('note breath: %d grains in %s grid, h %.4f' % (len(m), n, h), flush=True)
        elif sh.k == 4 and fade(t) > .01:
            f = fade(t)
            D, G, h, lo, sig, core = burst(t, H, C, maxn=O('b_n', 4.5e6)); GM.setv(s.m4, 'rho', sig * f * O('b_rho', 1.) * (1 + .7 * float(ss(39.05, 39.15, t) * ss(39.75, 39.5, t))));      # thick enough to show the cut
            GM.setv(s.m4, 'body', 1.); GM.setv(s.m4, 'emit', O('b_em', 7.5)); s.grid('giaburst', D, G, h, lo, s.m4); p = sh.pts(core[None])[0]; sh.rig.point('gia_core', p, O('b_lamp', 90.) * f ** .8, (1., .56, .20), .25, hero=True); hc = H[:3, 3]; [sh.rig.point('gia_rim%d' % i, sh.pts((hc - C[3] * .75 + C[1] * q + C[2] * .55)[None])[0], O('b_rim', 130.) * f ** .8, (1., .50, .16), .18, hero=True) for i, q in enumerate((-.85, .85))]; print('note burst: grid %s h %.3f' % (D.shape, h), flush=True)
        if sh.k == 4: ff = float(np.interp(t, (39.0, 40.0, 40.6), (1., .8, 0))); sh.rig.point('gia_fill', sh.pts((H[:3, 3] + C[3] * 1.35 + C[2] * .45 - C[1] * .55)[None])[0], O('b_fill', 26.) * ff, (1., .80, .58), .30, hero=True)
        for nm in ('gia_core', 'gia_rim0', 'gia_rim1', 'gia_palm'):
            o = sh.rig.l.get(nm)
            if o and ((nm != 'gia_palm' and (sh.k != 4 or fade(t) <= .01)) or (nm == 'gia_palm' and t > 38.8)): o.hide_render = True