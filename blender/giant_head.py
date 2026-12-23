"""The Celestial Giant's head: a Tang temple guardian king. Head units (x = his left, y up, z forward), about 2.3 tall from chin to crown."""
import numpy as np, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/blender')
from sculpt import *
E = (.378, .085, .700); ER = .250              # eyeball
TI, TO = -.98, 1.02                            # eye corners (azimuth)
MW = .515                                      # mouth half width
ym = lambda x: -.655 + .05 * ss(.0, .30, x) - .13 * ss(.30, .52, x) - .012 * np.exp(-(x / .07) ** 2)      # mouth centre line: corners dragged down
gapU = lambda u: (.112 + .070 * np.exp(-((u - .56) / .22) ** 2)) * np.maximum(1 - np.abs(u) ** 3.2, 0) ** .5       # the upper lip is pulled off the canines
gapD = lambda u: (.105 + .040 * np.exp(-((u - .72) / .22) ** 2)) * np.maximum(1 - np.abs(u) ** 3.2, 0) ** .5
canth = lambda t: mix(-.22, .27, t)
bmp = lambda t: np.maximum(np.sin(np.pi * np.clip(t, 1e-6, 1) ** .80), 0) ** .62
lidU = lambda t: canth(t) + bmp(t) * (.40 + .18 * t); lidD = lambda t: canth(t) - bmp(t) * (.56 - .12 * t)
def eyeang(p): qx, qy, qz = np.abs(p[0]) - E[0], p[1] - E[1], p[2] - E[2]; r = L(qx, qy, qz) + 1e-6; return np.arctan2(qx, qz), np.arcsin(np.clip(qy / r, -1, 1)), r, qz
def curl(c, r0, r1, a0, turns, n, z0, z1, w0, w1, sg=1):
    """spiral volute as chain points"""
    t = np.linspace(0, 1, n); a = a0 + sg * turns * 6.2832 * t; r = r0 + (r1 - r0) * t; return [(c[0] + r_ * np.cos(a_), c[1] + r_ * np.sin(a_), z0 + (z1 - z0) * t_, w0 + (w1 - w0) * t_) for r_, a_, t_ in zip(r, a, t)]
def ears(p):
    """long-lobed ears of an enlightened being, pointed like a beast's"""
    x, y, z = np.abs(p[0]), p[1], p[2]; u, v, w = rot([x, y, z], (1.00, -.02, -.10), 'y', -.42); vv = v - .10 * w
    d = ell([u, vv, w], (.03, .06, -.06), (.085, .40, .25)); d = smin(d, chain([u, v, w], [(.03, .36, -.10, .05), (.05, .56, -.22, .018)]), .08); d = smax(d, -ell([u, vv, w], (.13, .07, -.03), (.11, .30, .175)), .04)
    d = smin(d, chain([u, v, w], [(.06, -.20, .16, .035), (.075, .0, .15, .040), (.07, .20, .08, .030), (.055, .28, -.08, .024)], .03), .05); d = smin(d, chain([u, v, w], [(.05, -.12, -.02, .03), (.06, .08, -.06, .03), (.05, .22, -.14, .02)], .03), .04)
    d = smin(d, chain([u, v, w], [(.02, -.30, .02, .075), (.03, -.55, .05, .085), (.03, -.72, .06, .070)], .05), .08); return smax(d, -cap([u, v, w], (-.2, -.66, .06), (.3, -.66, .06), .030), .02)
def base(p, ear=True):
    x, y, z = np.abs(p[0]), p[1], p[2]; q = [x, y, z]
    d = ell(q, (0, .42, -.14), (.94, 1.0, 1.06)); d = smin(d, ell(q, (0, -.14, .26), (.74, .92, .70)), .28)                       # skull, face block
    d = smin(d, chain(q, [(.82, -.05, -.10, .19), (.80, -.62, .03, .23), (.50, -.95, .44, .22), (.17, -1.10, .76, .20)], .06), .22)   # mandible
    d = smin(d, ell(q, (.74, -.42, .24), (.17, .40, .30)), .14)                                                                 # masseter, clenched
    d = smax(d, -ell(q, (.82, -.30, .66), (.17, .34, .20)), .16)                                                               # hollow under the cheekbone
    d = smin(d, chain(q, [(.36, -.235, .905, .125), (.58, -.165, .765, .150), (.80, -.05, .42, .130)], .12), .22)              # cheekbone
    d = smin(d, ell(q, (.43, -.250, .955), (.180, .135, .14)), .15)                                                            # snarl balls the cheek
    d = smax(d, -ell(q, (E[0] + .02, E[1] - .01, E[2] + .33), (.275, .215, .26)), .09)                                           # orbit
    # brow: two flame-shaped masses knotted over the nose, sweeping up and out
    d = smin(d, chain(q, [(.085, .230, 1.050, .115), (.21, .270, 1.055, .155), (.40, .395, .975, .170), (.60, .525, .800, .150), (.78, .640, .54, .110)], .14), .16)
    d = smin(d, chain(q, [(.13, .53, 1.00, .055), (.32, .655, .920, .065), (.56, .78, .70, .055), (.74, .84, .46, .03)], .10), .22)
    d = smin(d, ell(rot(q, (.085, .37, 1.075), 'z', .30), (0, 0, 0), (.060, .150, .070)), .08); d = smax(d, -chain(q, [(0, .15, 1.21, .012), (0, .32, 1.19, .022), (0, .56, 1.12, .008)]), .065); d = smax(d, -chain(q, [(.175, .23, 1.235, .008), (.180, .38, 1.175, .014), (.12, .56, 1.105, .005)]), .050)
    d = smin(d, chain(q, [(.0, .72, .99, .045), (.0, .56, 1.06, .055)]), .10)
    for i, (Y, w) in enumerate(((.63, .016), (.76, .013), (.885, .010))): d = smax(d, -chain(q, [(.02, Y - .015, 1.045 - i * .075, w), (.26, Y + .045, .995 - i * .08, w), (.52, Y + .105, .80 - i * .08, w * .6)]), .050)
    d = smin(d, chain(q, [(.835, .30, .42, .030), (.875, .42, .28, .028), (.850, .58, .26, .024), (.86, .72, .10, .02)], .02), .05)                    # vein at the temple
    # nose: short and broad, wings flared
    d = smin(d, chain(q, [(0, .20, 1.040, .110), (0, .03, 1.115, .125), (0, -.13, 1.230, .150)], .08), .10); d = smin(d, chain(q, [(.075, .085, 1.055, .055), (.12, -.06, 1.08, .06)]), .08)
    d = smin(d, ell(q, (0, -.235, 1.300), (.195, .145, .150)), .08); d = smin(d, ell(rot(q, (.255, -.275, 1.140), 'z', .35), (0, 0, 0), (.140, .115, .165)), .06); d = smax(d, -chain(q, [(.180, -.155, 1.330, .010), (.330, -.140, 1.180, .016), (.405, -.290, 1.080, .012)]), .050)
    n = rot(rot(q, (.158, -.372, 1.225), 'z', .50), (0, 0, 0), 'x', .45); d = smax(d, -ell(n, (0, 0, 0), (.070, .062, .105)), .028); d = smin(d, chain(q, [(0, -.30, 1.395, .045), (0, -.40, 1.310, .055)]), .04)
    # folds
    d = smin(d, chain(q, [(.300, -.140, 1.080, .058), (.455, -.350, 1.035, .092), (.600, -.600, .860, .098), (.600, -.860, .660, .060)], .05), .080)
    d = smax(d, -chain(q, [(.265, -.215, 1.215, .010), (.375, -.420, 1.150, .028), (.505, -.640, .985, .034), (.530, -.880, .820, .016)]), .065)
    d = smin(d, chain(q, [(.52, -.05, .900, .026), (.70, -.06, .72, .020)]), .08); d = smax(d, -chain(q, [(.62, -.62, .80, .010), (.70, -.40, .74, .014), (.72, -.22, .72, .006)]), .05)
    # muzzle, chin
    d = smin(d, ell(q, (0, -.620, .800), (.585, .40, .44)), .14); d = smin(d, chain(q, [(.28, -.49, 1.115, .080), (.31, -.62, 1.09, .07)]), .10); d = smin(d, chain(q, [(0, -.880, 1.040, .125), (.20, -.880, 1.000, .120), (.40, -.850, .850, .10)], .05), .10); d = smin(d, ell(q, (0, -1.165, .985), (.275, .175, .215)), .13); d = smax(d, -chain(q, [(0, -1.015, 1.225, .022), (.24, -1.015, 1.13, .010)]), .070); d = smax(d, -chain(q, [(0, -1.13, 1.200, .010), (0, -1.26, 1.12, .012)]), .05)
    d = smax(d, -chain(q, [(0, -.44, 1.290, .012), (0, -.53, 1.285, .020)]), .05)
    # lids wrapped tight round a bulging ball
    d = smin(d, sph(q, E, ER * 1.150), .045)
    d = smin(d, chain(q, [(.150, -.080, .955, .024), (.245, -.175, .985, .036), (.385, -.195, .965, .042), (.530, -.130, .865, .036), (.625, .005, .745, .020)], .03), .045)                              # bag
    d = smin(d, chain(q, [(.150, .100, .985, .026), (.255, .205, 1.005, .040), (.420, .305, .935, .046), (.570, .305, .800, .036), (.665, .22, .66, .02)], .03), .040)                                # heavy upper fold
    th, ph, r, qz = eyeang(p); t = (th - TI) / (TO - TI); tc = np.clip(t, 0, 1); a1 = np.maximum(ph - lidU(tc), lidD(tc) - ph); a = np.where((t > 0) & (t < 1), a1, L((t - tc) * (TO - TI), np.maximum(a1, 0))); rim = np.exp(-(np.abs(a) / .075) ** 2) * (qz > -.02) * .016; d = np.where((r < .42) & (qz > -.05), smin(d, r - ER * 1.10 - rim, .02), d)
    m = (qz > -.05) & (r < .6); d = np.where(m, smax(d, -np.maximum((a - .010) * r, r - .40), .014), d); d = smax(d, -(r - ER * 1.018), .008); d = smin(d, ell(q, (.170, -.005, .845), (.042, .026, .040)), .022)
    # neck
    d = smin(d, chain(q, [(0, -.50, -.18, .64), (0, -1.40, -.24, .66), (0, -2.0, -.34, .80), (0, -2.6, -.42, 1.10)], .1), .18); d = smin(d, chain(q, [(.66, -.60, -.10, .13), (.46, -1.25, .18, .135), (.17, -1.98, .40, .12)], .05), .10); d = smin(d, ell(q, (0, -1.42, .38), (.12, .17, .11)), .12); d = smin(d, chain(q, [(.60, -.95, .12, .032), (.57, -1.30, .16, .03), (.63, -1.62, .10, .03), (.66, -2.1, .16, .03)], .02), .05)
    for Y in (-1.36, -1.66, -1.93): d = smax(d, -(L(y - Y - .10 * (z - .2) - .03 * np.sin(x * 5), np.maximum(-(z - .15), 0) * .35) - .016), .060)
    if ear: m = x > .72; e = np.full(x.shape, 9, F); e[m] = ears([x[m], y[m], z[m]]); d = smin(d, e, .05)
    return d
def lipline(X, Y): u = X / MW; c = ym(np.minimum(X, MW)); up = Y > c; g = np.where(up, gapU(u), gapD(u)); return np.where(X < MW, np.abs(Y - c) - g, L(X - MW, Y - c)), up, c
def head(p):
    d = base(p); x, y, z = np.abs(p[0]), p[1], p[2]; m = (z > .20) & (y < -.30) & (y > -1.2) & (d < .3); X, Y, Z, D = x[m], y[m], z[m], d[m]; dl, up, c = lipline(X, Y); u = X / MW
    th = np.where(up, .050, .062) * mix(1., .55, ss(.55, 1., u)); D = smin(D, L(np.maximum(D, -.03) * .9, dl - th * .75) - th, .045); D = smax(D, -np.maximum(dl, .22 - Z), .020); d = d.copy(); d[m] = D
    k = np.abs(X_crack(p)); return d
def X_crack(p): return p[0] * 0
# ------------------------------------------------ facial animation shared by skin, hair roots and teeth
HY, HZ = -.36, .02
def jaw(P, a): y, z = P[:, 1] - HY, P[:, 2] - HZ; c, s = np.cos(a), np.sin(a); return np.stack([P[:, 0], y * c - z * s + HY, y * s + z * c + HZ], 1)
def pose(P, f):
    """f: jaw (rad) snarl browIn browOut (per side L,R: tuples) wide squint blinkL blinkR cheek"""
    G = lambda k, d=0.: f.get(k, d); two = lambda v: (np.where(P[:, 0] >= 0, v[0], v[1]) if np.ndim(v) else v); x, y, z = P[:, 0], P[:, 1], P[:, 2]; ax = np.abs(x); sd = np.where(x >= 0, 1., -1.).astype(F); D = np.zeros_like(P); front = ss(.10, .55, z); mid = ss(0., .10, ax)
    gs = lambda c, r: np.exp(-(((ax - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2))
    bi, bo, sn, ck = two(G('browIn')), two(G('browOut')), two(G('snarl')), two(G('cheek')); b = gs((.18, .32, 1.04), (.22, .24, .34)) * front; D[:, 1] += b * bi; D[:, 2] += b * np.maximum(-np.asarray(bi), 0) * .4; D[:, 0] -= sd * b * np.maximum(-np.asarray(bi), 0) * .35 * mid
    b = gs((.56, .56, .86), (.30, .24, .42)) * front; D[:, 1] += b * bo; b = gs((.24, -.31, 1.12), (.20, .17, .30)); D[:, 1] += b * sn * .10; D[:, 2] += b * sn * .02; D[:, 0] += sd * b * sn * .02; b = gs((.46, -.24, .94), (.22, .20, .28)); D[:, 1] += b * (ck * .06 + sn * .03); D[:, 2] += b * ck * .04
    dl, up, c = lipline(np.minimum(ax, .8), y); w = np.exp(-(np.maximum(dl, 0) / .13) ** 2) * front * ss(.10, .5, z); u = np.clip(ax / MW, 0, 1.2); D[:, 1] += w * up * sn * .055 * np.exp(-((u - .5) / .4) ** 2); D[:, 1] -= w * (~up) * sn * .03; D[:, 1] -= w * two(G('corner')) * .10 * ss(.55, 1., u); D[:, 0] += sd * w * two(G('wideM')) * .06 * ss(.4, 1., u)
    Q = P + D; qx, qy, qz = np.abs(Q[:, 0]) - E[0], Q[:, 1] - E[1], Q[:, 2] - E[2]; r = L(qx, qy, qz); m = (r < ER * 2.4) & (qz > -.04) & (z > .3)
    if m.any():                                                                                                               # lids slide round the ball
        px, py, pz, rr = qx[m], qy[m], qz[m], r[m]; th = np.arctan2(px, pz); ph = np.arcsin(np.clip(py / rr, -1, 1)); t = np.clip((th - TI) / (TO - TI), 0, 1); s0 = x[m] >= 0; pick = lambda a, b_: np.where(s0, a, b_); kl = pick(G('blinkL'), G('blinkR')); wd = two(G('wide')); wd = wd[m] if np.ndim(wd) else wd; sq = G('squint'); U, Dn = lidU(t), lidD(t); shut = mix(U, Dn, .72); near = 1 - ss(ER * 1.22, ER * 2.0, rr); ed = ss(-.35, .02, th - TI) * (1 - ss(0., .45, th - TO))
        kU = np.clip(kl + .30 * sq - .42 * wd, -.45, 1); kD = np.clip(kl + .45 * sq - .30 * wd, -.35, 1); upp = ph > canth(t); fu = np.where(ph > U, 1 - ss(0, .62, ph - U), 1.); fd = np.where(ph < Dn, 1 - ss(0, .60, Dn - ph), 1.); ph2 = ph + np.where(upp, (shut - U) * kU * fu, (shut - Dn) * kD * fd) * near * ed; rr2 = np.maximum(rr, ER * 1.010); cp = np.cos(ph2); Q[m] = np.stack([sd[m] * (E[0] + np.sin(th) * cp * rr2), E[1] + np.sin(ph2) * rr2, E[2] + np.cos(th) * cp * rr2], 1)
    a = float(G('jaw'))
    if abs(a) > 1e-4: u = ax / MW; xm = 1 - ss(.85, 1.30, u); wj = ss(0, 1, np.clip((mix(.0, .32, 1 - xm) - (y - c) + mix(.006, .16, 1 - xm)) / mix(.012, .64, 1 - xm), 0, 1)) * ss(-.45, .30, z) * ss(-1.95, -1.35, y); Q += (jaw(Q, a) - Q) * wj[:, None]
    return Q.astype(F)
# ------------------------------------------------ fine carving along the normal
def detail(P, N):
    x, y, z = P.T; ax = np.abs(x); h = np.zeros(len(P), F); fr = ss(.15, .5, z); wv = lambda s, f=3.: fbm(x * f + s, y * f, z * f, 3, 11) - .5; r = L(ax - E[0], y - E[1] - .02); ang = np.arctan2(y - E[1], ax - E[0])
    under = ss(.02, -.12, y - E[1]) * ss(.50, .36, r) * ss(.27, .30, r) * fr; h -= under * np.maximum(np.sin((r + wv(3, 5) * .05) * 92 + ang), 0) ** 2 * .010; cr = ss(.32, .42, r) * ss(.72, .5, r) * ss(.52, .64, ax) * fr * ss(.42, .2, np.abs(y - .12)); h -= cr * np.maximum(np.sin((ang + wv(5, 3) * .5) * 24), 0) ** 2 * .011
    nb = ss(.17, .05, ax) * ss(-.12, .0, y) * ss(.22, .10, y) * fr; h -= nb * np.maximum(np.sin((y + ax * .5 + wv(2, 5) * .05) * 62), 0) ** 2 * .013; bn = ss(.16, .22, ax) * ss(.46, .36, ax) * ss(-.02, -.10, y) * ss(-.34, -.22, y) * fr
    dl, up, c = lipline(np.minimum(ax, .8), y); lip = np.exp(-((dl - .04) / .06) ** 2) * ss(.62, .50, ax) * ss(.5, .8, z); h -= lip * np.maximum(np.sin((x + wv(4, 6) * .04) * 75), 0) ** 2 * .007
    # chisel facets, weather pits, big undulation, one long repaired crack
    f1, f2, _ = cells(x * 8.5 + wv(1, 5), y * 6.5, z * 8.5, 21); h += (np.minimum(f2 - f1, .30) - .15) * .009; h += (fbm(x * 3.3, y * 3.3, z * 3.3, 3, 41) - .5) * .022; pit = fbm(x * 19, y * 19, z * 19, 3, 51); h -= ss(.70, .82, pit) * .006; h += (fbm(x * 30, y * 9, z * 30, 2, 61) - .5) * .004
    return h
def teeth(p, low):
    """square carved teeth with tusks"""
    x, y, z = p[0], p[1], p[2]; ax = np.abs(x); d = np.full(x.shape, 9, F); arch = lambda X: 1.115 - .06 * X - 1.45 * X * X; X = [.062, .182, .318, .425] if not low else [.052, .156, .262, .375]; W = [.062, .058, .064, .05] if not low else [.052, .050, .052, .052]; Hh = [.155, .145, .290, .12] if not low else [.140, .135, .13, .13]; y0 = -.500 if not low else -.840; sg = 1 if not low else -1; dz = 0 if not low else -.135
    for i, (a, w, h) in enumerate(zip(X, W, Hh)):
        q = rot([ax, y, z], (a, y0, arch(a) + dz), 'y', -np.arctan(.06 + 3.1 * a) * .92); v = -q[1] * sg; t = np.clip((v + .10) / (h + .10), 0, 1.2)
        if i == 2 and not low: ww = w * np.maximum(1 - t ** 1.8 * .90, .05); dd = .062 * np.maximum(1 - t ** 1.8 * .86, .06); bend = -(t ** 2) * .03
        else: ww = w * mix(.82, 1., ss(0, .7, t)); dd = mix(.055, .032, ss(.1, 1., t)); bend = 0
        e = (np.abs(q[0] / ww) ** 3.4 + np.abs((q[2] - bend) / dd) ** 2.6) ** (1 / 3.); k = np.minimum(ww, dd); d = np.minimum(d, np.maximum((e - 1) * k, np.maximum(v - h, -v - .12)))
    if low: d = np.minimum(d, chain([ax, y, z], [(.375, -.92, .860, .070), (.415, -.74, .985, .068), (.452, -.57, 1.075, .050), (.466, -.41, 1.110, .027), (.452, -.30, 1.100, .006)]))        # tusks, up over the lip
    return d
def gums(p, low):
    x, y, z = p; ax = np.abs(x); y0 = -.500 if not low else -.840; sg = 1 if not low else -1; zc = 1.050 - .06 * ax - 1.45 * ax * ax - (0 if not low else .55) * ax * ax + (0 if not low else -.150); X = np.array([.062, .182, .318, .425] if not low else [.052, .156, .262, .375]); sc = np.min(np.abs(ax[None] - X[:, None]), 0) / .06; e = L((z - zc) * .85, y - y0 - sg * .085) - .080; edge = (y - y0) * sg - .004 + .04 * np.clip(sc, 0, 1) ** 2; return np.maximum(smax(e, -edge, .02), ax - .50)
def tongue(p): x, y, z = p; d = smin(ell(p, (0, -.865, .74), (.27, .070, .40)), ell(p, (0, -.86, .35), (.30, .14, .32)), .1); return smax(d, -cap(p, (0, -.79, .5), (0, -.80, 1.12), .012), .04)
def throat(p): return smax(ell(p, (0, -.66, .42), (.46, .42, .34)), -ell(p, (0, -.66, .62), (.42, .36, .38)), .04)
def occl(sdf, P, N, ds=(.05, .22)):
    """1 open .. 0 deep, at two scales; and convexity (edges > .5)"""
    f = lambda d: np.concatenate([sdf([q[:, i] + n[:, i] * d for i in range(3)]) for q, n in zip(np.array_split(P, max(1, len(P) // 1500000)), np.array_split(N, max(1, len(P) // 1500000)))])
    a = np.clip(f(ds[0]) / ds[0], 0, 1); b = np.clip(f(ds[1]) / ds[1], 0, 1); e = np.clip(-f(-ds[0]) / ds[0], 0, 1); return a.astype(F), b.astype(F), (1 - e).astype(F)
def build(path, h=.0098):
    lo, hi = (-1.32, -2.42, -1.30), (1.32, 1.52, 1.62); P, Q = mesh(head, lo, hi, h); N, _ = grad(head, P, h * .6); dt = detail(P, N); a, b, e = occl(head, P, N); out = dict(P=P, Q=Q, N=N, dt=dt, ao=a, ao2=b, edge=e)
    for nm, f, l, u, hh in (('teethU', lambda p: teeth(p, False), (-.6, -.92, .60), (.6, -.36, 1.36), .0075), ('teethL', lambda p: teeth(p, True), (-.66, -1.05, .55), (.66, -.12, 1.36), .0075), ('gumU', lambda p: gums(p, False), (-.6, -.62, .5), (.6, -.24, 1.4), .013), ('gumL', lambda p: gums(p, True), (-.6, -1.12, .4), (.6, -.76, 1.3), .013), ('tongue', tongue, (-.4, -1.1, .0), (.4, -.7, 1.3), .013), ('throat', throat, (-.6, -1.2, -.1), (.6, -.1, 1.), .02)): p_, q_ = mesh(f, l, u, hh); out[nm + 'P'] = p_; out[nm + 'Q'] = q_
    np.savez(path, **out); return out
if __name__ == '__main__':
    import time; t = time.time(); o = build(R + '/out/bl/gia_head.npz', float(sys.argv[1]) if len(sys.argv) > 1 else .0098); print('head', {k: v.shape for k, v in o.items() if k.endswith('P')}, round(time.time() - t, 1), 's')
