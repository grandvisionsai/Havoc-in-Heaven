"""Wind through fur: strands bend segment by segment and keep their length. In a light breeze slow waves wander through the fur; at speed it streams back steadily and only the tips flutter.
Fur that faces the wind is pressed flat along the skin, fur in the lee stands off and is stirred more. Everything runs on story time, so it slows down with him."""
import numpy as np
def ramp(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def gust(p, w, t, scale, S=1.):
    """travelling pressure waves: p roots (n x 3), w unit wind, t seconds, scale metres-per-unit size of one lock, S wind strength. Two sets of waves with fixed speeds are blended by strength, so a change of wind never makes them jump"""
    s = p @ w / scale; q = p / scale; m = float(ramp(.50, 1.20, S))
    calm = .62 + .40 * np.sin(s * .62 - t * 3.4 + 1.5 * np.sin(q[:, 1] * .5 + t * .7)) + .19 * np.sin(s * 1.5 - t * 6.6 + 1.8 * np.sin(q[:, 0] * .9 - t * 1.1))
    fast = .82 + .19 * np.sin(s * 1.1 - t * 9.0 + 1.7 * np.sin(q[:, 1] * .9 + t * 1.3)) + .15 * np.sin(s * 2.7 - t * 17.0 + 2.1 * np.sin(q[:, 0] * 1.3 - t * 2.2)) + .08 * np.sin(s * 5.9 - t * 31.0 + q[:, 1] * 2.)
    return calm * (1 - m) + fast * m
def bend(C, w, t, ln, scale, out=None, stiff=1., power=1.15):
    """C: strands n x K x 3, w: wind vector in the same axes, length = strength (1 = a gale), ln: strand lengths, out: outward skin normals"""
    S = float(np.linalg.norm(w))
    if S < 1e-4: return C
    n, K = C.shape[:2]; w = np.asarray(w, np.float64); u = w / S; root = C[:, 0].astype(np.float64); sg = np.diff(C, axis=1).astype(np.float64); L = np.linalg.norm(sg, axis=2, keepdims=True); d = sg / np.maximum(L, 1e-9); T = (np.arange(K - 1) + .5) / (K - 1); g = np.maximum(gust(root, u, t, scale, S), .10); W = np.repeat(u[None], n, 0); lee = np.zeros(n); m = float(ramp(.50, 1.20, S))
    if out is not None:
        k = (W * out).sum(1); W = W - out * (np.minimum(k, 0) * .92)[:, None]; lee = np.clip(k, 0, 1)      # the wind runs along the skin, not into it
        lay = (np.clip(-k * 1.25, 0, 1) * min(S, 1.2) * .62 * np.clip(g, .5, 1.1))[:, None] * T[None] ** .6; up = (d * out[:, None]).sum(2); d = d - out[:, None] * (np.maximum(up - .06, 0) * np.minimum(lay, .85))[..., None]      # facing the wind: pressed flat
    x = np.cross(u, [0, 1., .13]); x /= max(np.linalg.norm(x), 1e-6); y = np.cross(u, x); ph = root @ np.array([7.1, 5.3, 6.2]) / scale; soft = np.clip(ln / (scale * 1.0), .12, 1.6) / stiff; e = (soft * g)[:, None] * T[None] ** power
    fl = np.sin(ph[:, None] - T[None] * 4.2 + t * 26.)[..., None] * x + np.cos(ph[:, None] * 1.7 - T[None] * 3.6 + t * 21.)[..., None] * y; slow = np.sin(ph[:, None] * .6 - T[None] * 2.0 + t * 5.3)[..., None] * x + np.cos(ph[:, None] * .8 - T[None] * 1.7 + t * 4.1)[..., None] * y
    storm = float(ramp(1.45, 1.80, S)); fa = (.06 + .24 * m) * min(S, 1.1) * (.85 + .45 * lee)[:, None]; sa = .50 * (1 - m) * min(S * 2, 1.); wa = 1.05 * storm      # storm: long hair cracks like a whip
    d = d + W[:, None] * (e * S * 1.65)[..., None] + fl * (e * T[None] * fa)[..., None] + slow * (e * T[None] * sa)[..., None] + (np.sin(ph[:, None] * .45 - T[None] * 3.1 + t * 15.)[..., None] * x + .6 * np.cos(ph[:, None] * .7 - T[None] * 2.6 + t * 12.)[..., None] * y) * (e * T[None] * wa)[..., None]; d /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-9); return np.concatenate([C[:, :1], C[:, :1] + np.cumsum(d * L, 1)], 1).astype(np.float32)
