"""The head and rings of the mile-long Ruyi staff as a chased, worn artefact: relief sculpted in numpy on the blueprint's profile (y up, unit = shaft radius)"""
import numpy as np, os
from sculpt import fbm, noise, ss, cells
F = np.float32
HEAD = [(-.6, 1.0), (-.55, 1.16), (-.3, 1.28), (-.05, 1.16), (.1, 1.10), (.35, 1.34), (.7, 1.48), (1.1, 1.40), (1.3, 1.24), (5.6, 1.24), (5.8, 1.40), (6.2, 1.50), (6.6, 1.40), (6.8, 1.26), (7.2, 1.30), (7.7, 1.62), (8.4, 1.78), (9.1, 1.66), (9.7, 1.20), (10., .62), (10.2, .43), (10.40, .48), (10.60, .60), (10.72, .625), (10.775, .60), (10.79, .54), (10.795, .30), (10.80, .02)]
RING = [(-2.34, .98), (-2.3, 1.10), (-2.12, 1.13), (-2.02, 1.27), (-1.72, 1.33), (-1.42, 1.27), (-1.3, 1.15), (-1.12, 1.10), (-.95, 1.15), (-.8, 1.17), (.8, 1.17), (.95, 1.15), (1.12, 1.10), (1.3, 1.15), (1.42, 1.27), (1.72, 1.33), (2.02, 1.27), (2.12, 1.13), (2.3, 1.10), (2.34, .98)]
def profile(P, n):
    P = np.array(P, float); t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.linspace(0, t[-1], n); m = np.gradient(P, t, axis=0); i = np.clip(np.searchsorted(t, q, 'right') - 1, 0, len(t) - 2); h = (t[i + 1] - t[i])[:, None]; u = ((q - t[i])[:, None] / h); a, b = P[i], P[i + 1]; return (2 * u ** 3 - 3 * u ** 2 + 1) * a + (u ** 3 - 2 * u ** 2 + u) * h * m[i] * .8 + (3 * u ** 2 - 2 * u ** 3) * b + (u ** 3 - u ** 2) * h * m[i + 1] * .8, q
def scroll(x, y, s, sd=0):
    """staggered ruyi clouds: spirals with trailing stems. x, y in cells -> ridge height 0..1"""
    out = np.zeros(x.shape, F)
    for k, (ox, oy, sg, sc) in enumerate(((0, 0, 1, 1.), (.5, .5, -1, 1.), (.27, .30, -1, .62), (.77, .80, 1, .62), (.74, .22, 1, .50), (.24, .74, -1, .50))):
        u, v = x - ox, y - oy; u = (u - np.round(u)) / (.36 * sc); v = (v - np.round(v)) / (.36 * sc); r = np.hypot(u, v); a = np.arctan2(v, u * sg) / 6.2832; f = (r * 2.1 - a) % 1; h = ss(.02, .24, f) * ss(.98, .66, f) * ss(1.06, .92, r) * (.65 + .35 * ss(1., .2, r)); eye = ss(.16, .06, r); tail = ss(.17, .05, np.abs(v + .92 - .32 * u * sg + .25 * u * u)) * ss(1.5, .7, np.abs(u - .55 * sg)) * .8; out = np.maximum(out, np.maximum(np.maximum(h, eye), tail))
    return out
def petals(a, y, n, y0, y1, up=1):
    """band of lotus petals between arc heights y0 and y1"""
    t = np.clip((y - y0) / (y1 - y0), 0, 1); t = t if up > 0 else 1 - t; o = np.zeros(a.shape, F)
    for k, sh, sc in ((0, 0., 1.), (1, .5, .86)):
        u = (a * n / 6.2832 + sh) % 1 - .5; w = .52 * np.sqrt(np.clip(1 - (t / sc) ** 2.6, 0, 1)); d = w - np.abs(u); h = ss(0, .10, d) * (.55 + .45 * np.sqrt(np.clip(1 - (u / np.maximum(w, .02)) ** 2, 0, 1))) + .35 * ss(.05, .0, np.abs(d - .10)) * (d > 0) + .25 * ss(.03, 0, np.abs(u)) * (d > .1); o = np.where(o > 0.02, o, h * (1 if k == 0 else .72))
    return o * ((y > y0) & (y < y1))
def beads(a, y, n, y0, r): u = ((a * n / 6.2832) % 1 - .5) * 2; v = (y - y0) / r; return np.sqrt(np.clip(1 - u * u * 1.15 - v * v, 0, 1))
def lathe(kind='head', nu=1280, nv=1500):
    P, q = profile(HEAD if kind == 'head' else RING, nv); a = np.arange(nu) / nu * 6.2832; y, r = P[:, 1 - 1], P[:, 1]; yy, aa = np.meshgrid(y, a, indexing='ij'); yy, aa = yy.astype(F), aa.astype(F); rr = np.repeat(r[:, None], nu, 1).astype(F); qq = np.repeat(q[:, None], nu, 1).astype(F); h = np.zeros(yy.shape, F); fire = np.zeros_like(h); iron = np.zeros_like(h); band = lambda lo, hi, w=.03: ss(lo, lo + w, yy) * ss(hi, hi - w, yy)
    if kind == 'head':
        m = band(7.28, 9.35, .05); s = scroll(aa * 5 / 6.2832 * 1.0, (qq - q[np.argmin(np.abs(y - 7.3))]) / 1.55 + .12, 1); h += s * .085 * m; fire = np.maximum(fire, m * ss(.35, .05, s) * .8); h += petals(aa, yy, 14, 9.30, 9.95, 1) * .075 + petals(aa, yy, 18, 6.86, 7.36, 1) * .07 + petals(aa, yy, 16, .40, 1.22, 1) * .085 + petals(aa, yy, 16, -.52, .06, -1) * .07
        for y0, n, k in ((9.32, 84, .045), (7.30, 72, .045), (6.2, 40, .085), (1.27, 64, .045), (5.63, 64, .045), (.10, 60, .04)): b = beads(aa, yy, n, y0, k); h += b * k * 1.1; h -= .5 * k * ss(1.7, 1.2, np.abs(yy - y0) / k) * (b <= 0)
        h += petals(aa, yy, 12, 10.20, 10.70, 1) * .050; b = beads(aa, yy, 30, 10.12, .035); h += b * .035; tp = ss(10.77, 10.785, yy); h += tp * (.012 * ss(.03, .015, np.abs(rr - .50)) + .012 * ss(.02, .01, np.abs(rr - .42)) + .014 * scroll(aa * 6 / 6.2832, rr / .42, 1) * ss(.40, .37, rr) * ss(.05, .12, rr))   # a lotus dais: he crouches on it
        c = band(1.42, 5.48, .04); iron = c; s = scroll(aa * 4 / 6.2832, (yy - 1.42) / 1.92, 1); fr = np.maximum(ss(.06, .03, np.abs(yy - 1.56)), ss(.06, .03, np.abs(yy - 5.34))); pn = ss(.10, .06, np.abs((aa * 4 / 6.2832 + .5) % 1 - .5) * 6.2832 / 4 * 1.24); g = np.maximum(np.maximum(s, fr), pn * 0); h += c * g * .040; iron = c * (1 - ss(.25, .5, g)); fire = np.maximum(fire, c * ss(.40, .12, np.abs(g - .22) * 2.2) * .9)
    else:
        c = band(-.78, .78, .04); s = scroll(aa * 6 / 6.2832, yy / 1.5 + .5, 1); h += c * s * .055; fire = c * ss(.35, .05, s) * .8; h += petals(aa, yy, 18, 1.18, 1.98, 1) * .06 + petals(aa, yy, 18, -1.98, -1.18, -1) * .06
        for y0 in (-.88, .88, -2.2, 2.2): b = beads(aa, yy, 64, y0, .05); h += b * .05
    x, z = np.cos(aa), np.sin(aa); w = [x * rr * 9, yy * 9, z * rr * 9]; n1 = fbm(w[0] * .35, w[1] * .35, w[2] * .35, 4, 3) - .5; n2 = fbm(w[0] * 2.4, w[1] * 2.4, w[2] * 2.4, 4, 9) - .5; f1, _, i = cells(w[0] * .55, w[1] * .55, w[2] * .55, 5); dent = -ss(.30, .0, f1) * (i > .72) * .035; hw = h * (.80 + .5 * ss(-.2, .15, n1)); d = hw + n1 * .030 + n2 * .008 + dent
    ny = np.gradient(r, q)[:, None]; dy = np.gradient(y, q)[:, None]; V = np.stack([x * (rr + d * dy), yy - d * ny, z * (rr + d * dy)], -1).reshape(-1, 3); i = (np.arange(nv - 1)[:, None] * nu + np.arange(nu)[None]).ravel(); j = (np.arange(nv - 1)[:, None] * nu + (np.arange(nu)[None] + 1) % nu).ravel(); return dict(V=V.astype(F), Q=np.stack([i, i + nu, j + nu, j], 1).astype(np.int32), rel=np.clip(h / .085, 0, 1).ravel(), fire=fire.ravel().astype(F), iron=iron.ravel().astype(F))
def build(root):
    f = root + '/out/bl/rea_staff.npz'
    if not os.path.exists(f): D = {}; [D.update({f'{k}_{q}': v for q, v in lathe(k, *n).items()}) for k, n in (('head', (1536, 1700)), ('ring', (512, 420)))]; np.savez(f, **D)
    return np.load(f)
if __name__ == '__main__': r = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); f = r + '/out/bl/rea_staff.npz'; os.path.exists(f) and os.remove(f); build(r); print('staff ok')
