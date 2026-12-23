"""Sun Wukong's head, sculpted from anatomy: a macaque skull, muscle and skin. Units of 10 cm, x = his left, y up, z forward."""
import numpy as np, os, sys
from sculpt import *
E = (.318, .130, .720); ER = .200          # eyeball
MW, MY = .52, -.800                        # mouth half width, height of the lip line
TI, TO = -.92, .98                         # eye corners (azimuth)
ym = lambda x: MY + .05 * x * x - .30 * x ** 4 - .030 * np.exp(-(x / .10) ** 2)
canth = lambda t: mix(-.27, .24, t); bmp = lambda t: np.maximum(np.sin(np.pi * np.clip(t, 1e-6, 1) ** .86), 0) ** .70
lidU = lambda t: canth(t) + bmp(t) * .40; lidD = lambda t: canth(t) - bmp(t) * .36
def eyeang(p):
    qx, qy, qz = np.abs(p[0]) - E[0], p[1] - E[1], p[2] - E[2]; r = L(qx, qy, qz) + 1e-6; return np.arctan2(qx, qz), np.arcsin(np.clip(qy / r, -1, 1)), r, qz
def ears(p):
    x, y, z = np.abs(p[0]), p[1], p[2]; q = rot([x, y, z], (1.02, .16, -.22), 'y', -.62); u, v, w = q    # u outwards, v up, w forward
    vv = v * np.where(v > 0, 1., 1.10); d = ell([u, vv, w], (.03, 0, -.03), (.075, .37, .30)); d = smax(d, -ell([u, vv, w], (.115, .02, -.02), (.10, .295, .225)), .04); d = smin(d, chain([u, v, w], [(.045, -.20, .17, .030), (.055, .02, .13, .034), (.05, .16, .06, .022), (.045, .12, -.08, .018)], .03), .04)
    return smin(d, ell([u, v, w], (.03, -.30, .05), (.05, .10, .09)), .06)
def base(p, ear=True):
    x, y, z = np.abs(p[0]), p[1], p[2]; q = [x, y, z]
    d = ell(q, (0, .42, -.18), (.99, 1.02, 1.10)); d = smin(d, ell(q, (0, .42, .32), (.70, .50, .58)), .28)
    d = smin(d, chain(q, [(0, -.55, -.35, .50), (0, -2.4, -.55, .50)]), .32)
    d = smin(d, ell(q, (0, -.16, .40), (.68, .74, .53)), .22); d = smin(d, chain(q, [(.17, .02, .800, .12), (.20, -.18, .890, .145), (.25, -.38, .930, .17)], .05), .14)                                           # face mass
    d = smin(d, chain(q, [(.70, -.12, -.10, .20), (.60, -.62, .08, .20), (.27, -1.04, .78, .18)]), .24)   # mandible
    d = smin(d, chain(q, [(.0, .370, .930, .125), (.18, .385, .950, .138), (.40, .425, .880, .135), (.63, .395, .650, .115), (.72, .20, .45, .09)], .06), .13)   # brow ridge
    d = smin(d, chain(q, [(.36, -.205, .800, .100), (.58, -.135, .650, .125), (.80, -.01, .30, .110)], .06), .15)      # cheek bone
    d = smin(d, chain(q, [(.52, -.40, .62, .16), (.62, -.55, .36, .17)], .05), .16)                       # masseter
    d = smax(d, -sph(q, (E[0] + .02, E[1] + .005, E[2] + .185), .200), .12)                                # orbit
    d = smin(d, ell(q, (0, -.70, .76), (.545, .44, .56)), .17); d = smin(d, ell(q, (0, -.63, .94), (.42, .33, .42)), .14)       # muzzle
    d = smin(d, chain(q, [(.27, -.52, 1.08, .10), (.30, -.72, 1.08, .13)]), .12)                       # canine roots push the lip
    d = smin(d, chain(q, [(0, .24, .865, .115), (0, .02, .935, .118), (0, -.18, 1.055, .125), (0, -.33, 1.165, .112)], .05), .14)   # nose bridge
    d = smin(d, ell(q, (0, -.345, 1.215), (.125, .085, .090)), .07); d = smin(d, ell(rot(q, (.150, -.360, 1.165), 'z', .35), (0, 0, 0), (.078, .082, .100)), .05)
    n = rot(rot(q, (.082, -.400, 1.262), 'z', .62), (0, 0, 0), 'x', .55); d = smax(d, -ell(n, (0, 0, 0), (.030, .062, .090)), .022); d = smin(d, chain(q, [(.0, -.345, 1.275, .022), (0, -.43, 1.262, .026)]), .03)   # nostrils, septum
    d = smax(d, -chain(q, [(.21, -.27, 1.110, .012), (.34, -.36, 1.060, .018), (.49, -.52, .980, .016), (.60, -.74, .82, .012)]), .080)       # fold beside the nose
    d = smin(d, ell(q, (0, -1.085, .90), (.29, .19, .27)), .15)
    d = smax(d, -chain(q, [(0, -.47, 1.325, .010), (0, -.70, 1.375, .016)]), .05)                           # philtrum
    # lids: skin hugging the eyeball
    d = smin(d, sph(q, E, ER * 1.165), .050); th, ph, r, qz = eyeang(p); t = (th - TI) / (TO - TI); tc = np.clip(t, 0, 1)
    for off, rad, k in ((-.15, .030, .035), (.175, .040, .045)): pass
    d = smin(d, chain(q, [(.150, -.010, .880, .020), (.225, -.105, .905, .034), (.345, -.130, .905, .040), (.470, -.085, .835, .034), (.545, .02, .735, .02)], .03), .045)   # bag
    d = smin(d, chain(q, [(.150, .225, .890, .020), (.27, .290, .905, .034), (.42, .295, .860, .038), (.545, .215, .750, .030)], .03), .045)      # upper fold
    a1 = np.maximum(ph - lidU(tc), lidD(tc) - ph); a = np.where((t > 0) & (t < 1), a1, L((t - tc) * (TO - TI), np.maximum(a1, 0))); m = (qz > -.05) & (r < .6); d = np.where(m, smax(d, -np.maximum((a - .015) * r, r - .36), .016), d); d = smax(d, -(r - ER * 1.022), .010)
    d = smin(d, ell(q, (.156, .085, .822), (.036, .024, .036)), .022)                                       # caruncle
    if ear: m = x > .72; e = np.full(x.shape, 9, F); e[m] = ears([x[m], y[m], z[m]]); d = smin(d, e, .06)
    return d
def head(p):
    d = base(p); x, y, z = np.abs(p[0]), p[1], p[2]; m = (z > .25) & (y < -.35) & (y > -1.25) & (d < .3); X, Y, Z, D = x[m], y[m], z[m], d[m]; u = X / MW; g = .050 * np.maximum(1 - u * u, 0) ** .8; c = ym(np.minimum(X, MW)); dl = np.where(X < MW, np.abs(Y - c) - g, L(X - MW, Y - c)); up = Y > c
    th = np.where(up, .040, .052) * mix(1., .45, ss(.35, 1., u)); D = smin(D, L(np.maximum(D, -.03) * .95, dl - th * .80) - th, .050); D = smax(D, -np.maximum(dl, .30 - Z), .022); d = d.copy(); d[m] = D; return d
# ------------------------------------------------ facial animation: one displacement field shared by skin, fur and teeth
def jaw(P, a): y, z = P[:, 1] + .22, P[:, 2] + .02; c, s = np.cos(a), np.sin(a); return np.stack([P[:, 0], y * c - z * s - .22, y * s + z * c - .02], 1)
def pose(P, f):
    """muscles, 0..1 each (L = his left, +x):
    mouth  grin (open smile) · smile (closed) · smirk / smirkR (one corner) · sneerL sneerR (lip off the canine) · frown · press · lowlip · pucker · blow (small round mouth) · puff (cheeks full of air) · jaw · jawX
    eyes   lidL lidR (closed) · wideL wideR · squint squintL squintR · cheekL cheekR cheek
    brow   browUpL browUpR · browIn (inner ends up) · angry (down and together) · nose (wrinkle)   ears  earL earR"""
    G = lambda k, d=0.: float(f.get(k, d)); x, y, z = P[:, 0], P[:, 1], P[:, 2]; ax = np.abs(x); sd = np.where(x >= 0, 1., -1.).astype(F); D = np.zeros_like(P); g, sm, sr, blow, smile, frown, puck, puff, press = [G(k) for k in ('grin', 'smirk', 'smirkR', 'blow', 'smile', 'frown', 'pucker', 'puff', 'press')]
    sL = ss(-.28, .40, x); sR = 1 - sL; side = x >= 0; LR = lambda k: np.where(side, G(k + 'L'), G(k + 'R')); LRs = lambda k: G(k + 'L') * sL + G(k + 'R') * sR; q = np.clip(g + .55 * smile + sm * sL + sr * sR, 0, 1.35); front = ss(.10, .55, z); sn = LRs('sneer'); nose = np.clip(G('nose') + .55 * sn, 0, 1.2)
    gs = lambda c, r: np.exp(-(((ax - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2))
    u = np.clip(x / MW, -1.3, 1.3); u2 = np.minimum(u * u, 1.); arc = np.maximum(1 - u2, 0) ** .6; c = ym(np.minimum(ax, MW)); gg = .050 * np.maximum(1 - u * u, 0) ** .8; ey = np.maximum(np.abs(y - c) - gg, 0); ex = np.maximum(ax - MW, 0); w = np.exp(-(ey ** 2 + (ex * 1.1) ** 2) / .052) * front; s = np.clip((y - c) / np.maximum(gg * .6, .008), -1, 1)
    su = .016 * (sm * np.exp(-((u - .58) / .30) ** 2) + sr * np.exp(-((u + .58) / .30) ** 2)) + .120 * (G('sneerL') * np.exp(-((u - .54) / .30) ** 2) + G('sneerR') * np.exp(-((u + .54) / .30) ** 2)); op = 1 - .9 * press
    joy = np.clip(.8 * g + 1.1 * smile, 0, 1.2) * (1 - np.clip(G('angry') + nose, 0, 1) * .7); O = np.clip(blow + .6 * puck, 0, 1); ho = np.sqrt(np.maximum(1 - (u / (.66 - .32 * float(ss(.60, .92, np.float64(puck))))) ** 2, 0)); arcU = mix(arc ** (1 + .9 * joy), ho, O); arcD = mix(arc ** (1 + .7 * joy), ho, O); openU = (arcU * (.002 + .098 * g + .13 * blow + .060 * puck + .035 * G('jaw')) + su) * op; openD = (arcD * (.001 + (.040 * (1 - .55 * np.clip(joy, 0, 1)) + .035 * G('angry')) * g + .11 * blow + .060 * puck + .085 * G('lowlip') + .012 * joy * G('jaw')) + .15 * su) * op
    lift = globals()['smile'](x, f) - .018 * u2 + .030 * (sm * ss(-.2, .9, u) + sr * ss(-.2, .9, -u)) - .015 * q * (1 - u2) + .035 * nose * arc; dy = lift + np.where(s > 0, s * (openU - gg * (1 + .5 * press)), s * (openD - gg * (1 + .5 * press))); k = mix(mix(1 + .20 * g + .13 * smile + .17 * (sm * sL + sr * sR) + .05 * press, .52, puck), .36, blow)
    up_ = np.maximum(lift, 0); wy = np.where(y > c, np.exp(-ey ** 2 / np.sqrt(.052 ** 2 + (1.45 * up_ ** 2) ** 2) - (ex * 1.1) ** 2 / (.07 + .22 * up_)) * front, w)      # a high corner carries the cheek above it along instead of folding under it
    wd = np.where(up_ > 0, wy, w); kw = np.where(k > 1, (k - 1) * (1 - .45 * ss(.12, .38, up_)), k - 1); D[:, 0] += x * kw * wd; D[:, 1] += dy * wy; D[:, 2] += -kw * ax * .55 * u2 * wd + (- .035 * q - .030 * press) * w + (blow * .13 + puck * .10) * np.exp(-(ey ** 2 + ex ** 2) / .04) * front
    pf = gs((.52, -.60, .72), (.33, .30, .46)); D += (pf * puff)[:, None] * np.stack([sd * (.125 + .15 * O), np.full_like(x, .012), np.full_like(x, .085)], 1); D[:, 2] += puff * .045 * np.exp(-((ey - .10) / .10) ** 2) * front * (ax < .6)
    ck = gs((.50, -.26, .82), (.27, .24, .30)) * front; ch = q * .120 + (G('cheek') + LR('cheek')) * .088; ch = np.where(ch > .15, .15 + .075 * (1 - np.exp(-np.maximum(ch - .15, 0) / .075)), ch); cb = ck * ch; ca = np.maximum(dy * wy, 0); D += np.stack([cb * sd * .28, np.sqrt(ca ** 2 + cb ** 2) - ca, cb * .60], 1)      # corner and cheek push the same skin: together less than the sum
    al = gs((.12, -.35, 1.16), (.10, .10, .12)); D[:, 0] += al * sd * (q * .028 + nose * .022 + G('flare') * .030); D[:, 1] += al * (q * .030 + nose * .055)                 # nostrils
    fold = gs((.34, -.42, 1.03), (.10, .16, .16)); D[:, 2] -= fold * (q * .030 + nose * .022); nb = gs((.12, -.02, .97), (.15, .20, .22)); D[:, 1] += nb * nose * .040; D[:, 2] += nb * nose * .012
    bu, an = LR('browUp'), G('angry') + .35 * nose; bi = G('browIn') + .52 * (1 - np.clip(an * 1.6, 0, 1)); b = gs((.38, .47, .88), (.32, .19, .40)); D[:, 1] += b * (bu * .165 + .018 * (1 - np.clip(an * 1.6, 0, 1))); D[:, 2] -= b * bu * .02
    b = gs((.13, .40, .98), (.16, .15, .28)); D[:, 1] += b * (bi * .105 - an * .085); D[:, 0] -= b * sd * (an * .035 + bi * .012); D[:, 2] += b * an * .030; b = gs((.60, .46, .66), (.18, .15, .3)); D[:, 1] += b * (an * .035 - bi * .040)
    Q = P + D
    # lids slide round the eyeball and travel with it when he looks up or down
    qx, qy, qz = np.abs(Q[:, 0]) - E[0], Q[:, 1] - E[1], Q[:, 2] - E[2]; r = L(qx, qy, qz); m = (r < ER * 2.6) & (qz > -.04) & (z > .3); p0 = np.arcsin(np.clip((y - E[1]) / np.maximum(L(ax - E[0], y - E[1], z - E[2]), 1e-6), -1, 1))
    if m.any():
        px, py, pz = qx[m], qy[m], qz[m]; rr = r[m]; th = np.arctan2(px, pz); ph = np.arcsin(np.clip(py / rr, -1, 1)); t = np.clip((th - TI) / (TO - TI), 0, 1); e = lambda k: np.where(side[m], G(k + 'L'), G(k + 'R')); kl = e('lid'); qm = q[m]; sq = G('squint') + e('squint') + .30 * qm + .30 * e('cheek') + .22 * G('cheek'); U, Dn = lidU(t), lidD(t); p0 = p0[m]; ph = mix(ph, p0, np.where(p0 > canth(t), 1 - ss(.02, .30, p0 - U), 1 - ss(.02, .30, Dn - p0)) * (1 - ss(ER * 1.15, ER * 1.7, rr))); jy = np.clip(.45 * G('cheek') + .55 * e('cheek') + .35 * np.clip(joy[m], 0, 1) - .9 * G('angry'), 0, 1); shut = mix(U, Dn, .74 - .60 * jy); near = mix(1 - ss(ER * 1.25, ER * 2.3, rr), 1 - ss(ER * 1.10, ER * 1.50, rr), 1 - ss(.10, .50, th - TI)); ed = ss(-.35, .02, th - TI) * (1 - ss(.0, .45, th - TO))
        kU = np.clip(kl + .40 * (t - .42) * G('browIn') + .13 + .22 * sq + .20 * G('angry') - .16 * e('browUp') - .06 * bi[m] - .42 * e('wide'), -.42, 1); kD = np.clip(kl + .54 * sq - .16 * e('wide'), -.2, 1); full = ss(.72, .97, kl); kU = mix(kU, 1.03, full); kD = mix(kD, 1., full); up = ph > canth(t); fu = np.where(ph > U, 1 - ss(0, .62, ph - U), 1.); fd = np.where(ph < Dn, 1 - ss(0, .60, Dn - ph), 1.); gy = G('gazeY') * (1 - np.clip(kl, 0, 1)); dph = np.where(up, ((shut - U) * kU + gy * .60) * fu, ((shut - Dn) * kD + gy * (.62 if gy.min() < 0 else .20)) * fd) * near * ed; ph2 = ph + dph; rr2 = np.maximum(rr, ER * 1.012); cp = np.cos(ph2)
        Q[m] = np.stack([sd[m] * (E[0] + np.sin(th) * cp * rr2), E[1] + np.sin(ph2) * rr2, E[2] + np.cos(th) * cp * rr2], 1)
    a = G('jaw') * .34 + .05 * g; jx = G('jawX')
    if a > 0 or jx: xm = 1 - ss(.80, 1.15, np.abs(u)); wj = ss(0, 1, np.clip((mix(-.0, .30, 1 - xm) - (y - c) + mix(.008, .15, 1 - xm)) / mix(.016, .60, 1 - xm), 0, 1)) * ss(-.40, .35, z) * ss(-1.75, -1.30, y); Q += (jaw(Q, a) - Q) * wj[:, None]; Q[:, 0] += jx * .085 * wj
    we = ss(.98, 1.12, ax) * ss(.62, .40, np.abs(y - .15)) * ss(-.8, -.6, z); ea = np.where(x >= 0, G('earL'), G('earR')) * we; Q[:, 2] -= (ax - 1.0) * ea; Q[:, 0] += sd * (z + .2) * ea * .6
    return Q.astype(F)
def wrinkles(P):
    """skin folds that only appear with the expression: heights along the normal for full muscle use"""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; ax = np.abs(x); fr = ss(.25, .55, z); wv = lambda s, f=3.: (fbm(x * f + s, y * f, z * f, 3, 11) - .5); o = {}; cr = lambda a, p=4: np.maximum(np.sin(a), 0) ** p; r = L((ax - E[0]) * .92, (y - E[1] + .02) * 1.1); ang = np.arctan2(y - E[1], ax - E[0])
    m = ss(.46, .56, y) * ss(1.10, .85, y) * fr * ss(.80, .45, ax); o['fore'] = m * (.5 - cr((y + wv(9, 3) * .15 - .12 * ax) * 46, 3)) * .020
    m = np.exp(-((ax - .10 - .10 * (y - .40)) / .10) ** 2) * ss(.16, .28, y) * ss(.66, .50, y) * fr; o['frown'] = m * (.4 - cr((ax + wv(4, 4) * .05) * 62 + .6, 3)) * .022
    m = ss(.21, .05, ax + wv(16, 5) * .08) * ss(-.30, -.12, y) * ss(.34, .16, y) * fr; o['nose'] = m * (.30 - cr((y + ax * .62 + wv(2, 4) * .13) * 52, 4) * ss(-.20, .14, wv(17, 6))) * .019
    m = ss(.24, .32, r) * ss(.66, .44, r) * ss(.40, .54, ax) * fr * ss(.45, .2, np.abs(y - .05)); o['crow'] = m * (.4 - cr((ang + wv(5, 4) * .35) * 21, 3)) * .015
    m = np.exp(-((r - .335 - wv(6, 3) * .05) / .035) ** 2) * ss(.10, -.05, y - E[1]) * fr; inn = ss(.08, .22, ax); dp = .35 + .75 * ss(-.16, .16, wv(18, 3.5)); o['bag'] = inn * (m * .010 - np.exp(-((r - .388 - wv(6, 3) * .10) / (.022 + .012 * dp)) ** 2) * ss(.06, -.08, y - E[1]) * fr * .0085 * dp)
    d = np.abs(ax - .40 - .30 * (-.45 - y) - wv(7, 3) * .05); m = ss(-.22, -.36, y) * ss(-.98, -.80, y) * fr; o['fold'] = m * (np.exp(-((d - .09) / .10) ** 2) * .006 - np.exp(-(d / .072) ** 2) * .0060 * (.75 + .35 * ss(-.15, .15, wv(19, 4)))); return {k: v.astype(F) for k, v in o.items()}
def wrinkle(W, f, P):
    G = lambda k: float(f.get(k, 0)); l = P[:, 0] >= 0; e = lambda k: np.where(l, G(k + 'L'), G(k + 'R')); q = np.clip(G('grin') + .6 * G('smile') + np.where(P[:, 0] > 0, G('smirk'), G('smirkR')), 0, 1.2); n = np.clip(G('nose') + .55 * e('sneer'), 0, 1.2); sq = np.clip(G('squint') + e('squint') + .4 * q + .6 * G('cheek') + .6 * e('cheek') + .5 * e('lid'), 0, 1.3)
    return W['fore'] * np.clip(e('browUp') + .6 * G('browIn') + .5 * e('wide'), 0, 1.3) + W['frown'] * np.clip(G('angry') + .5 * n + .3 * G('browIn'), 0, 1.4) + W['nose'] * n + W['crow'] * sq + W['bag'] * sq + W['fold'] * np.clip(q + .7 * n, 0, 1.4)
# ------------------------------------------------ fine sculpting along the normal
def detail(P, N):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; ax = np.abs(x); h = np.zeros(len(P), F); fr = ss(.25, .55, z)
    wv = lambda s, f=3.: (fbm(x * f + s, y * f, z * f, 3, 11) - .5)
    r = L((ax - E[0]) * .92, (y - E[1] + .02) * 1.1); under = ss(.02, -.10, y - E[1]) * ss(.44, .33, r) * ss(.225, .26, r) * fr; ang = np.arctan2(y - E[1], ax - E[0]); inn = ss(.07, .19, ax + wv(12, 5) * .10); brk = ss(-.10, .12, wv(13, 6)); a = (r + wv(3, 3.2) * .13) * 104 + ang * 1.6; h += under * inn * (-np.maximum(np.sin(a), 0) ** 5 * (.25 + .75 * brk) * .0062 - np.maximum(np.sin(a * 1.73 + wv(8, 9) * 9), 0) ** 4 * (1 - .7 * brk) * .0026)
    cr = ss(.30, .42, r) * ss(.72, .5, r) * ss(.42, .56, ax) * fr * ss(.35, .15, np.abs(y - .05)); h += cr * np.sin((ang + wv(5, 4) * .5) * 30) * .0036                           # crow's feet
    f = ss(.50, .60, y) * ss(1.05, .85, y) * fr * ss(.75, .45, ax); h += f * -np.maximum(np.sin((y + wv(9, 3) * .16 - .10 * ax) * 58), 0) ** 3 * .008                         # forehead
    gl = np.exp(-((ax - .055) / .018) ** 2) * ss(.27, .36, y) * ss(.60, .48, y) * fr; h -= gl * .016                                                       # frown lines
    nb = ss(.15, .02, ax) * ss(-.24, -.10, y) * ss(.30, .14, y) * fr; h -= nb * np.maximum(np.sin((y + wv(2, 4) * .16 + ax * .55) * 66), 0) ** 4 * ss(-.14, .10, wv(15, 7)) * .0062                                         # nose wrinkles
    c = ym(np.minimum(ax, MW)); dl = np.abs(y - c); lip = np.exp(-(dl / .075) ** 2) * ss(.62, .48, ax) * fr * ss(.6, .9, z); h += lip * (np.maximum(np.abs(np.sin((x + wv(4, 8) * .03) * 95)), .25) - .8) * .0075                    # lip creases
    mz = ss(.62, .40, ax) * ss(-.42, -.50, y) * ss(-1.05, -.92, y) * ss(.85, 1.0, z) * (1 - lip); f1, f2, i = cells(x * 15, y * 15, z * 15, 5); h += mz * (np.exp(-(f1 / .22) ** 2) * .011 + (f1 - .5) * -.004)                             # whisker pads
    skin = fr; f1, f2, _ = cells(x * 34 + wv(1, 9) * 2, y * 34 * 1.2, z * 34, 21); h += skin * (np.minimum(f2 - f1, .35) - .2) * .0075; h += (fbm(x * 9, y * 9, z * 9, 5, 31) - .5) * .030 * fr + (fbm(x * 3.1, y * 3.1, z * 3.1, 3, 41) - .5) * .040
    sc = np.exp(-(((x + .43) * .86 + (y - .28) * -.34) / .010) ** 2) * ss(-.42, -.30, y) * ss(.80, .66, y) * ss(0, -.2, x) * fr; h -= sc * .016                                      # an old scar through the right brow
    return h
def furmask(P):
    """>0 is fur: the bare face is a heart, the hair line wavers"""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; ax = np.abs(x); ys = [-1.6, -1.22, -1.05, -.85, -.5, -.1, .2, .42, .60, .72, 1.]; hw = np.interp(y, ys, [.0, .10, .30, .50, .60, .66, .74, .74, .62, .40, .15]); top = .66 + .12 * ss(.02, .40, ax); d = np.maximum(ax - hw, y - top); d = np.maximum(d, -1.06 - y); d = np.maximum(d, (.30 - z) * .8); return (d + (noise(x * 8, y * 8, z * 8, 61) - .5) * .13 + (noise(x * 27, y * 27, z * 27, 62) - .5) * .07).astype(F)
# one closed row on a parabolic arch: teeth are laid out by their width along the arch, so neighbours touch all the way round into the cheeks
ARCH = lambda x: 1.215 - .10 * x - 1.70 * x * x
UPW, UPH = [.057, .048, .050, .047, .047, .054, .054], [.106, .094, .172, .092, .084, .076, .070]      # half widths, heights: incisors, eye tooth, cheek teeth
LOW, LOH = [.041, .043, .046, .046, .047, .053, .053], [.084, .082, .112, .086, .080, .074, .070]
def row(low):
    x = np.linspace(0, .75, 3000); sl = .10 + 3.4 * x; s = np.concatenate([[0], np.cumsum(np.sqrt(1 + sl[1:] ** 2) * (x[1] - x[0]))]); W = np.array(LOW if low else UPW); c = np.cumsum(2 * W) - W; X = np.interp(c, s, x); return X, W, np.array(LOH if low else UPH), np.arctan(.10 + 3.4 * X)
def teeth(p, low):
    x, y, z = p[0], p[1], p[2]; ax = np.abs(x); d = np.full(x.shape, 9, F); y0 = -.760 if not low else -.825; sg = 1 if not low else -1; dz = 0 if not low else -.055
    for i, (a, w, h, an) in enumerate(zip(*row(low))):
        q = rot([ax, y, z], (a, y0, ARCH(a) + dz), 'y', -an); v = -q[1] * sg; t = np.clip((v + .10) / (h + .10), 0, 1.2)       # v = distance from the gum towards the tip
        ww = w * 1.01 * mix(.86, 1., ss(.05, .55, t)); dd = mix(.052, .022 if i < 2 else .036, ss(.15, 1., t)); bend = .010 * (1 - (t - .55) ** 2 * 3)
        if i == 2: ww = ww * (1 - .74 * ss(.50, 1.10, t)); dd = dd * (1 - .30 * ss(.55, 1.05, t)); bend = .020 * np.sin(np.clip(t, 0, 1) * 2.6)
        edge = h - (.012 * np.cos(q[0] / w * 3.1416 * 2) if i > 2 else 0) - .010 * (np.abs(q[0]) / w) ** 4
        e = (np.abs(q[0] / ww) ** 3.4 + np.abs((q[2] - bend) / dd) ** 2.6) ** (1 / 3.); D = np.maximum(smax((e - 1) * np.minimum(ww, dd), v - edge, .012), -v - .12); d = np.minimum(d, D)
    return d
def gums(p, low):
    x, y, z = p[0], p[1], p[2]; ax = np.abs(x); y0 = -.760 if not low else -.825; sg = 1 if not low else -1; dz = 0 if not low else -.055; X, W, _, an = row(low); hw = W * np.cos(an)
    k = np.min(np.abs(ax[None] - X[:, None]) / hw[:, None], 0); scal = np.clip(k, 0, 1); zc = ARCH(ax) - .040 + dz; e = L((z - zc) * np.cos(np.arctan(.10 + 3.4 * ax)), y - y0 - sg * (.115)) - .086 - .008 * np.cos(scal * 3.1416); edge = (y - y0) * sg - .010 + .035 * scal ** 2; return np.maximum(smax(e, -edge, .02), ax - .60)
def smile(x, f):
    """how far the corners carry the lip line up (minus = down) at x; lips and both rows of teeth follow the same curve"""
    G = lambda k: float(f.get(k, 0.)); u = np.clip(x / MW, -1.3, 1.3); u2 = np.minimum(u * u, 1.); sL = ss(-.28, .40, x); sR = 1 - sL; joy = np.clip(.8 * G('grin') + 1.1 * G('smile'), 0, 1.2)
    v = G('lift') + .225 * G('grin') + .215 * G('smile') + .110 * joy * G('jaw') + .265 * (G('smirk') * sL + G('smirkR') * sR) - .085 * (G('smirk') * sR + G('smirkR') * sL) - .200 * G('frown'); return u2 * np.where(v > .29, .29 + .16 * (1 - np.exp(-np.maximum(v - .29, 0) / .16)), v)      # skin gets tighter the further the corner is pulled
def tongue(p): return smin(ell(p, (0, -.93, .82), (.24, .055, .36)), ell(p, (0, -.96, .45), (.26, .10, .30)), .1)
def build(path, h=.0125):
    lo, hi = (-1.45, -1.95, -1.42), (1.45, 1.56, 1.62); P, Q = mesh(head, lo, hi, h); N, _ = grad(head, P, h * .6); out = dict(P=P, Q=Q, N=N, dt=detail(P, N), fur=furmask(P)); T = []
    for nm, f, l, u, hh in (('teethU', lambda p: teeth(p, False), (-.56, -1.16, .75), (.56, -.55, 1.36), .0055), ('teethL', lambda p: teeth(p, True), (-.56, -1.0, .70), (.56, -.52, 1.30), .0055), ('gumU', lambda p: gums(p, False), (-.6, -.80, .6), (.6, -.4, 1.4), .010), ('gumL', lambda p: gums(p, True), (-.6, -1.10, .5), (.6, -.72, 1.3), .010), ('tongue', tongue, (-.4, -1.15, .1), (.4, -.8, 1.3), .012)): p_, q_ = mesh(f, l, u, hh); out[nm + 'P'] = p_; out[nm + 'Q'] = q_
    np.savez(path, **out); return out
if __name__ == '__main__':
    import time; t = time.time(); R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); o = build(R + '/out/bl/head_new.npz'); os.replace(R + '/out/bl/head_new.npz', R + '/out/bl/head.npz'); print('head', {k: v.shape for k, v in o.items()}, round(time.time() - t, 1), 's')
