"""The golden Somersault cloud: its form and its wake (fx.Jin draws it). Shape after the Chinese auspicious cloud, xiangyun; no two lobes alike."""
import math, numpy as np
from film import YZ
F4 = np.float32
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): v = np.asarray(v, np.float64); return v / max(np.linalg.norm(v), 1e-12)
rad = math.radians
KNEE = None      # off: (.38, .14, .17) = pad under the kneeling leg in 2:2 (radius, towards the lens, down)
# his cloud after the Chinese auspicious cloud (xiangyun): one curl leads, the shoulders are of different height and size, everything is drawn out backwards. (along the flight, up, side, radius); his feet are at 0 0 0
_t = rad(30); CURL = [(1.24 + math.cos(rad(a)) * q, -.36 + math.sin(rad(a)) * q * math.cos(_t), .34 + math.sin(rad(a)) * q * math.sin(_t), r) for a, q, r in zip((-122, -72, -24, 24, 72, 120, 172, 236), (.50, .57, .60, .59, .55, .47, .34, .16), (.42, .37, .33, .30, .27, .24, .21, .18))]
FORM = np.array([(.70, -.54, .02, .62), (.02, -.56, -.30, .60), (-.04, -.56, .34, .56), (-.68, -.55, .04, .68), (-1.34, -.55, -.12, .54), (-1.98, -.55, .04, .38), *CURL, (-.40, -.30, -.60, .44), (-.94, -.38, -.68, .35), (-1.46, -.52, -.62, .27), (.44, -.66, .50, .40), (-.38, -.74, .66, .23), (-1.04, -.60, .46, .37)])
_o = [(.75, -.52, .02, .62), (.1, -.55, -.30, .66), (.05, -.55, .34, .64), (-.65, -.56, .05, .74), (-1.35, -.55, -.32, .70), (-1.4, -.52, .38, .68), *[(1.12 + math.cos(2.75 - i * .74) * (.60 - i * .062), -.36 + math.sin(2.75 - i * .74) * (.60 - i * .062) * .86, 0, .36 - i * .017) for i in range(8)], *[(-.25 - i * .14, -.44 + math.sin(-.2 + i) * (.38 - i * .08), sg * (.74 + math.cos(-.2 + i) * (.38 - i * .08)), .38 - i * .05) for sg in (-1, 1) for i in range(3)]]
OLD = np.array(_o)
def form(P):
    """older exports hold the first cloud with its two ears: put the new form where it lies (same lag, lean and squash)"""
    size = P[0, 3] / .62
    if abs(P[6, 3] / size - .36) > .02: return np.c_[P[:20, :3], FORM[:, 3] * size]      # places from the export, thickness from here: film.js draws the curl with fewer, thicker balls
    A = np.c_[OLD[:, :3], np.ones(20)]; M = np.linalg.lstsq(A, P[:20, :3], rcond=None)[0]; return np.c_[np.c_[FORM[:, :3], np.ones(20)] @ M, FORM[:, 3] * size]
def hides(X, r, fr, p):
    """for soft balls X (n x 3) with radius r: does one lie between the lens and his hips, chest or head?"""
    A = fr['sub'][0]; o = np.array(A['cam']['pos'], float); h = np.array(A['headM'], float).reshape(4, 4).T[:3, 3]; v = X - o; out = np.zeros(len(X), bool)
    for a in (.40, .55, .7, .85, 1.02): d = p + (h - p) * a - o; D = np.linalg.norm(d); d = d / D; t = v @ d; out |= (np.linalg.norm(v - t[:, None] * d, axis=1) < r + .20) & (t < D + .1)
    return out
def body(s, fr, c, raw=None):
    """he stands on a cloud that keeps its shape; behind it one long wisp follows the way he came, thinner and thinner, and a shorter one leaves its high shoulder"""
    J = fr['jin']; sh = s.sh; u = J['u']; P = np.array(J['p'], np.float64)[:J['n']]; p, f = np.array(u['uHead'], float), unit(u['uHF']); size = P[0, 3] / .62; sd = P[2, :3] - P[1, :3]; sd = unit(sd - f * (sd @ f)); up = np.cross(f, sd); up = up if up @ (P[1, :3] + P[2, :3] - 2 * p) < 0 else -up
    n = next(i for i, q in enumerate(sh.take) if q is fr) if any(q is fr for q in sh.take) else int(np.argmin([abs(q['t'] - fr['t']) for q in sh.take])); hp, st, on, ph = s.path(); PH = ph[n]; a = -(P[:, :3] - p) @ f; far = P[20:][np.abs(a[20:]) < 90]; Lm = max(float((-(far[:, :3] - p) @ f).max()) if len(far) else 0., 1.7 * size); Lm = max(Lm, float(c.get('jin_len', 0)) * size)
    Lm = min(Lm, float(c.get('jin_max', 99.)) * size); way = unit(u.get('uWay', f)); th = float(np.arccos(np.clip(way @ f, -1, 1)))
    # the line of the wake: out of the cloud against his heading, then bending into the way he has really flown. The last .7 seconds of his path are drawn small enough to fit into its length, so every bank shows
    Q, S = [hp[n]], [0.]; k = n - 1
    while k >= 0 and on[k] and S[-1] < 400 and np.linalg.norm(hp[k] - Q[-1]) < 60: S.append(S[-1] + max(float(np.linalg.norm(hp[k] - Q[-1])), 1e-5)); Q.append(hp[k]); k -= 1
    Q, S = np.array(Q), np.array(S); v = S[min(6, len(S) - 1)] / max(min(6, len(S) - 1), 1) * 24; K = float(np.clip(v * .7 / max(Lm, 3.), 1., 14.)) * float(c['jin_bend']) / .8; own = float(ss(3., 14., v)) if len(S) > 3 else 0.
    def G(x):
        if x <= S[-1] or len(S) < 4: return np.array([np.interp(x, S, Q[:, i_]) for i_ in range(3)])
        a = Q[-1] - Q[-3]; return Q[-1] + a / max(np.linalg.norm(a), 1e-6) * (x - S[-1])
    def turn(a, b, k):
        w = math.acos(max(-1., min(1., float(a @ b)))); return a if w < 1e-4 or w > 3.1 else (a * math.sin((1 - k) * w) + b * math.sin(k * w)) / math.sin(w)
    h_ = .2 * size; BB = np.arange(0, Lm + 9 * size, h_); b0, b1 = (.3, 1.8) if th > .1 else (1.2, 3.2); T_ = []
    for b in BB:
        d = -way
        if own > 0: g_ = G(max(K * (b - .5 * size), 0.)) - G(K * (b + .7 * size)); l_ = np.linalg.norm(g_); d = turn(-way, -g_ / l_, own) if l_ > 1e-4 else d
        d = turn(-f, d, float(np.clip((b / size - b0) / (b1 - b0), 0, 1)))
        if T_: w_ = math.acos(max(-1., min(1., float(unit(T_[-1]) @ unit(d))))); l_ = .12 - .075 * float(ss(2.5, 6., b / size)); d = turn(T_[-1], d, l_ / w_) if w_ > l_ else d      # a soft arc, never a corner
        T_.append(d)
    T_ = np.array(T_); C_ = np.r_[np.zeros((1, 3)), np.cumsum((T_[1:] + T_[:-1]) * .5 * h_, 0)]; SD, UP_ = [sd], [up]
    for a_, b_ in zip(T_, T_[1:]): q_ = unit(b_); w_ = unit(SD[-1] - q_ * (SD[-1] @ q_)); SD.append(w_); UP_.append(unit(np.cross(q_, w_)) * (1. if np.cross(q_, w_) @ UP_[-1] > 0 else -1.))
    SD, UP_ = np.array(SD), np.array(UP_); at = lambda M_, b: np.array([np.interp(b, BB, M_[:, i_]) for i_ in range(3)]); spot = lambda b, o0, o1: p + at(C_, b) + at(SD, b) * o0 + at(UP_, b) * o1
    one = 1 - float(ss(.35, .95, np.linalg.norm(at(T_, 5. * size) - T_[0])))      # where the wake bends down steeply both wisps would hang side by side like two legs: only one then
    eye = np.array(fr['sub'][0]['cam']['pos'], float) if 'cam' in fr['sub'][0] else None; De = np.linalg.norm(eye - (p + up * .9 * size)) if eye is not None else 0.
    head = form(P); m_ = np.arange(6, 13.01, 1 / 3); curl = np.stack([np.interp(m_, np.arange(20), head[:, i]) for i in range(4)], 1)
    if 'cam' in fr['sub'][0]: v = unit(np.array(fr['sub'][0]['cam']['pos'], float) - p); w = max(float(ss(-.12, .34, v @ f)), 1 - float(u.get('uCurl', 1.)), .24); lf = sd * (1. if sd @ (curl[:, :3].mean(0) - head[0, :3]) > 0 else -1.); c0 = head[0, :3] - up * .10 * size; curl[:, :3] = c0 + (curl[:, :3] - c0) * (1 - .58 * w) + (lf * .30 - up * .26) * size * w; curl[:, 3] *= 1 - .34 * w      # flying straight at the lens the curl would stand in front of his legs like a finger: smaller and lower; it never stands higher than his shin
    cc = curl[:19, :3].mean(0); v = unit(np.array(fr['sub'][0]['cam']['pos'], float) - cc) if 'cam' in fr['sub'][0] else sd; plug = np.r_[cc - v * .26 * size, .34 * size]      # closes the eye of the curl from behind: no hole beside his foot
    def wake(Lm, g=0.):
        """one long wisp that follows his way and one shorter from the high shoulder; it grows out of the cloud and sinks back into it, it never switches on"""
        X = []; grow = float(ss(2.2, 4.5, Lm / size)); sag = lambda b: g * max(b - .9 * size, 0.) ** 2 / (max(b - .9 * size, 0.) + 1.2 * size); big = max(1., (Lm / 30) ** .5)
        for q, L, i0, gap in ((0, Lm, 0, .30 * size * big), (1, Lm * .58 * float(1 - .75 * ss(.0, .45, g)) * one, 7919, .15 * size * big)) if Lm > 2.2 * size else ():
            S = []
            for i in range(int(math.floor((PH - L) / gap)), int(math.floor((PH - 1.1 * size) / gap)) + 1):
                b = PH - i * gap; w = min(b / L, 1.); z = np.random.default_rng(((i + i0) & 0xffff) * 131 + 7).normal(size=5).clip(-1.6, 1.6); y = i * gap / size
                r = size * ((.52 + .10 * ss(2., 6., b / size)) if q == 0 else .30) * big ** ss(3., 14., b / size) * (1 - w) ** (1.0 if q == 0 else .80) * (1 + .13 * z[0]) * (.45 + .55 * grow) * (1. if q == 0 else float(ss(1.3, 2.4, L / size))); r = max(r, (.13 * float(ss(1.3, 2.4, L / size)) if q else .11) * size) * float(ss(0., .16, 1 - w))
                if r < .02 * size: continue
                m = np.array([math.sin(y * .43) + .5 * math.sin(y * .97 + 1.3), math.sin(y * .37 + 2.) + .5 * math.sin(y * .83)]) * size * .36 * ss(1.5, 7., b / size) * (1 + .6 * w)      # the wisp waves slowly
                o = m + size * np.array([z[1] * .06, -.60 + .20 * w + z[2] * .05]) + (size * np.array([-.62 - .5 * w, .22 + .30 * w]) if q else 0.) ; x = spot(b + z[3] * .04 * size, o[0], o[1]) - up * sag(b)
                if eye is not None: r *= 1 - float(ss(1.3, 2.6, b / size)) * (1 - float(ss(.66, .98, np.linalg.norm(x - eye) / De)))      # nothing of it comes nearer to the lens than he is
                if r < .02 * size: continue
                S.append(np.r_[x, r, b * Lm / L])
            if S and q == 0 and raw is None: b = 1.1 * size; S.append(np.r_[spot(b, 0., -.60 * size) - up * sag(b), max(S[-1][3], .45 * size), b])      # always joined to the cloud: after a steep climb the first ball lay a metre lower in every second frame and the wake blinked
            for u_, v_ in zip(S, S[1:]): m = 0 if u_[4] - v_[4] > 1.7 * gap * Lm / L and v_[4] > 1.3 * size * Lm / L else min(int(np.linalg.norm(u_[:3] - v_[:3]) / max(.55 * min(u_[3], v_[3]), .02)), 40); X += [u_ + (v_ - u_) * k_ / (m + 1) for k_ in range(m + 1)]      # no gaps where his way was steep
            X += S[-1:]
        return np.array(X).reshape(-1, 5), grow
    if raw is not None:      # raw = -1: how far must the wake sink in this frame so that it does not cover his hips, chest or head? raw >= 0: and how long may it then be?
        if 'headM' not in fr['sub'][0]: return 0. if raw < 0 else Lm
        def blocked(g): W, _ = wake(Lm, g); m = hides(W[:, :3], W[:, 3] * c['jin_r'], fr, p) if len(W) else np.zeros(0, bool); return float(W[m, 4].min()) if m.any() else 1e9
        if raw < 0: B = [(g, blocked(g)) for g in np.arange(0, 1.45, .12)]; return next((g for g, b in B if b >= Lm), max(B, key=lambda q: q[1])[0])
        return min(Lm, max(blocked(raw) - .4, 1.7 * size))
    g = 0.
    if c.get('jin_free', 0) and 'headM' in fr['sub'][0]: g, Lm = s.free(n, c, Lm)
    W, grow = wake(Lm, g); tip = [np.r_[head[5, :3] + (head[5, :3] - head[4, :3]) * a + up * a * .10 * size, head[5, 3] * r] for a, r in ((.32, .80), (.60, .58), (.84, .40), (1.05, .26))]; PU = [np.r_[p - up * (.62 * c['jin_r'] - .02) * size, .62 * size]] if 'uPadL' in u else []; un = unit(u.get('uPadN', up))      # the crown between his feet, and under each sole a soft pad that closes round it
    for q in ('uPadL', 'uPadR'):
        if u.get(q) and u[q][3] > .05: a = float(u[q][3]); r = .46 * size * (.6 + .4 * a); c0 = p - up * .56 * size; PU.append(np.r_[c0 + (np.array(u[q][:3], float) - un * (r * c['jin_r'] - c.get('jin_sink', .06) * size) - c0) * (1 - (1 - a) ** 2), r])      # a foot that lifts off lets its pad sink back into the cloud
    if KNEE and (getattr(sh, 'act', 0), getattr(sh, 'k', 0)) == (2, 2) and fr is getattr(sh, 'fr', None) and eye is not None:      # he kneels towards the lens and the shin lies hidden behind the thigh: the cloud closes over the open end of the trouser leg, or it looks like a stump
        A_ = fr['sub'][0]; i_ = next((j for j, o in enumerate(A_.get('ob', ())) if sh.objs[o]['path'].endswith('shinR/Mesh')), None); a = float(ss(18.6, 18.95, fr['t']) * (1 - ss(19.6, 19.9, fr['t'])))
        if i_ is not None and a > .02: q = np.array(sh.sa(A_['M']).reshape(-1, 4, 4)[i_][3, :3], float); c0 = p - up * .56 * size; PU.append(np.r_[c0 + (q + (unit(eye - q) * KNEE[1] - un * KNEE[2]) * size - c0) * (1 - (1 - a) ** 2), KNEE[0] * size * (.6 + .4 * a)])
    X = np.array([*head[:6], *head[14:], *curl, plug, *tip]); b = np.maximum(-(X[:, :3] - p) @ f - .55 * size, 0); X[:, :3] -= up * (g * 1.5 * b * b / (b + .6 * size))[:, None]; X = [*X, *PU, *W[:, :4]]
    X = np.array(X); org = p.copy(); B = np.stack([-f, sd, up], 1)      # film space: along the wake, side, up
    Bw = (np.asarray(YZ[:3, :3], float) @ B).astype(F4) if not hasattr(YZ, 'mock_calls') else None; pw = sh.pts(org[None])[0].astype(F4)
    N_ = np.arange(0, len(BB), 2); Nw = ((C_[N_] @ B).astype(F4), (T_[N_] @ B).astype(F4), (SD[N_] @ B).astype(F4), (UP_[N_] @ B).astype(F4), BB[N_].astype(F4)); nn_ = (Nw[0] ** 2).sum(1)
    def nmap(x):
        y = (np.asarray(x, F4) - pw) @ Bw; i_ = np.argmin(nn_[None] - 2 * (y @ Nw[0].T), 1); d = y - Nw[0][i_]; b = Nw[4][i_] + (d * Nw[1][i_]).sum(1); w = (ss(1.0 * size, 3.0 * size, b) * grow).astype(F4) if Lm > 2.2 * size else np.zeros(len(y), F4); h = y.copy(); h[:, 0] -= F4((st[n] * .30) % 977.); t = y.copy(); q = 1 / (1 + .45 * np.clip(b / Lm, 0, 1)); t[:, 0] = (b - F4(PH)) * F4(1 / c['jin_streak']); t[:, 1] = (d * Nw[2][i_]).sum(1) * q + F4(31.); t[:, 2] = (d * Nw[3][i_]).sum(1) * q + F4(17.); return h, t, w      # the pattern of the wake belongs to its line and bends with it
    return np.c_[sh.pts(X[:, :3]), X[:, 3] * c['jin_r']], nmap

def free(s, n, c, Lm):
    """(how far the wake sinks, how long it is) so that it never covers him; both change softly from frame to frame"""
    if not hasattr(s, 'fl'): s.fl, s.fg, s.fs = {}, {}, {}
    T = s.sh.take; ok = lambda i: 0 <= i < len(T) and T[i]['jin']['n'] > 0; G = lambda x, i, w: (lambda k: float((x * k).sum() / k.sum()))(np.exp(-.5 * ((np.array(i) - n) / w) ** 2))
    def sink(i):
        i = min(max(i, 0), len(T) - 1)
        if i not in s.fg: s.fg[i] = s.body(T[i], c, -1.) if ok(i) else 0.
        return s.fg[i]
    def soft(i):
        if i not in s.fs: I = np.arange(i - 14, i + 15); v = np.array([max(sink(k) for k in range(j - 5, j + 6)) for j in I]); k = np.exp(-.5 * ((I - i) / 4.5) ** 2); s.fs[i] = float((v * k).sum() / k.sum())
        return s.fs[i]
    def free_(i):
        if i not in s.fl: s.fl[i] = s.body(T[i], c, soft(i)) if ok(i) else Lm
        return s.fl[i]
    I = np.arange(n - 9, n + 10); v = np.array([min(free_(k) for k in range(j - 5, j + 6)) for j in I]); k = np.exp(-.5 * ((I - n) / 3.) ** 2); return soft(n), float((v * k).sum() / k.sum())