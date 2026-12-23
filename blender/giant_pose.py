"""Pose layer on top of the exported giant: small turns and shifts so his face stays readable. Works on any function id -> 4x4 film matrix (rig and previews share it)"""
import numpy as np
R_, L_, HEAD, HALB = set(range(47, 79)), set(range(79, 111)), set(range(24, 47)), set(range(111, 124))
def ease(t, *p):
    """smooth keys: (time, value) ..."""
    for (a, x), (b, y) in zip(p, p[1:]):
        if t < b: u = min(max((t - a) / (b - a), 0.), 1.); return x + (y - x) * u * u * (3 - 2 * u)
    return p[-1][1]
def rot(ax, a, c):
    ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); M = np.eye(4); M[:3, :3] = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K; M[:3, 3] = c - M[:3, :3] @ c; return M
def shift(v): M = np.eye(4); M[:3, 3] = v; return M
def keys(k, t):
    """Nothing to add: the turn, the crane of the neck and the lowered shoulder of shot 4 are now keys of the giant's own acting (src/giant/acting.js), with weight and follow-through. A dict(turn, crane, pr, pl, arm) here still works for a quick test:
    turn: whole body about the vertical (degrees, + towards his right); crane: head in torso units (x, y, z); pr / pl: right / left shoulder with its arm; arm: right arm and halberd about the shoulder (degrees outwards)"""
    return None
def edit(B, t, k):
    q = keys(k, t)
    if q is None: return B
    T = B(5); c = T[:3, 3]; Y = rot((0, 1, 0), -np.radians(q['turn']), c); ax = T[:3, :3]; H = shift(ax @ np.asarray(q['crane'], float)); P = shift(ax @ np.asarray(q['pr'], float)); Q = shift(ax @ np.asarray(q['pl'], float))
    if q['arm']: P = P @ rot(ax[:, 1], -np.radians(q['arm']), B(47)[:3, 3])
    def f(i): D = H if i in HEAD else P if (i in R_ or i in HALB) else Q if i in L_ else None; return Y @ (B(i) if D is None else D @ B(i))
    return f

def trail(T, H, t, w=2.6, z=.55):
    """where a heavy hem is at time t when its hinge carries it through the points H at the times T: a slow damped spring, so it lags, overshoots a little and settles"""
    u = np.arange(0, 6., .02) + .01; wd = w * np.sqrt(1 - z * z); k = np.exp(-z * w * u) * np.sin(wd * u); k /= k.sum(); return np.array([np.interp(t - u, T, H[:, i]) @ k for i in range(3)])
def drape(P, R, lag, wind, t):
    """His cloak: the sculpt is stiff, this lets it hang, trail and ripple. Pinned at the shoulders, free at the hem, and it only ever swings away from his back.
    P sculpted points in torso units (y up, z front), R torso -> film rotation, lag how far the hem hangs behind his movement (torso units and axes), wind in torso axes, t seconds"""
    y = P[:, 1]; u = np.clip((16.5 - y) / 22.5, 0., 1.); g = u * u * (3 - 2 * u); dn = R.T @ np.array((0, -1., 0)); lim = lambda q, m: m * np.tanh(q / m); pos = lambda q: .5 * (q + np.sqrt(q * q + .25)) - .25; side = lim(lag[0], 3.4)
    a = lim(.62 * np.arctan2(dn[0], -dn[1]), .55) * (.35 + .65 * u) * np.minimum(1., u * 4); b = lim(.55 * max(0., np.arctan2(-dn[2], -dn[1])), .40) * g      # sideways and backwards towards the plumb line
    q = P - (0, 16.5, -1.2); c, s = np.cos(a), np.sin(a); x = c * q[:, 0] - s * q[:, 1]; h = s * q[:, 0] + c * q[:, 1]; c, s = np.cos(b), np.sin(b); z = c * q[:, 2] + s * h; h = c * h - s * q[:, 2]
    k = u ** 1.5; x = x + k * (side + 1.5 * wind[0]); out = k * (lim(pos(-lag[2]), 2.6) + 1.2 * pos(-wind[2]) + .5 * (np.sqrt(side * side + .25) - .5))
    p1 = .50 * y + .16 * P[:, 0] + 1.55 * t; p2 = .83 * y - .27 * P[:, 0] + 2.35 * t + 1.3; w = np.sin(p1) + .45 * np.sin(p2); x = x + .62 * u * np.sin(p1 + 1.1) + .22 * u * np.sin(p2 + .4); out = out + .62 * u * (w + 1.45)
    return np.stack([x, h + 16.5, z - 1.2 - out], 1)
def aside(P, size, face, C, rf=235.):
    """shift for things between the lens and his face: they slide round it on the screen instead of crossing it. P film positions, size their radius in metres, face its centre, C = position, right, up, back, tan(half height)"""
    p, x, y, z, f = C; v = np.asarray(P, float) - p; d = -(v @ z); q = np.asarray(face, float) - p; D = -(q @ z); s = np.maximum(d, 1e-3) * f * 2; dx = v @ x / s - q @ x / (D * f * 2); dy = v @ y / s - q @ y / (D * f * 2); R0 = rf / (D * f * 2) + .6 * np.minimum(size / s, .12); r = np.hypot(dx, dy) + 1e-5; u = np.clip((D * 1.02 - d) / (D * .17), 0, 1); k = ((r ** 4 + (R0 * u * u * (3 - 2 * u)) ** 4) ** .25 - r) / r * (d > .3); return ((dx * k)[:, None] * x + (dy * k)[:, None] * y) * s[:, None], r, R0
class Swarm:
    """The clones' paths leave the line from the lens to his face free by themselves now (solver in src/v3/swarm.js), with even spacing and the ones who land on him in place. Bending them again here would undo both, so nothing is moved."""
    def __init__(s, *a, **k): pass
    def shift(s, n, i, P): return np.zeros((len(P), 3))
