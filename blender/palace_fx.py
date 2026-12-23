"""Smoke, fire-light and mist of the palace shots: few small volumes rebuilt per frame (together under 1.3e7 voxels), lit from inside by point lights"""
from fx import *
import palace_mats as PM, palace_set as PS, v3
T_KICK, T_BLAST = 23.50, 24.52
GATEL = next((tuple(float(v) for v in q[6:].split(',')) for q in __import__('sys').argv if q.startswith('gatel=')), (1.2e6, .9, 50.))          # fire-light of the burst through the gate (3:0): power, decay per second, metres it flies out with the fire towards the lens
def firemat(name):
    """burning gas: emission follows the density of the grid (the shared cloud material emits in its whole box), deep orange at the torn edges, pale gold in the core"""
    t = NT(name); d = t.n('Attribute', attribute_name='density').outputs['Fac']; k, e = t.n('Value'), t.n('Value'); r = t.n('ValToRGB', {0: d}); q = r.color_ramp.elements; q[0].position, q[0].color = .10, (1., .13, .008, 1); q[1].position, q[1].color = 1., (1., .52, .115, 1)
    v = t.n('VolumePrincipled', {'Color': (.35, .20, .12), 'Density': t.math('MULTIPLY', d, k.outputs[0]), 'Anisotropy': .1, 'Density Attribute': '', 'Emission Color': r.outputs[0], 'Emission Strength': t.math('MULTIPLY', t.math('POWER', d, 2.6), e.outputs[0])}); t.t.links.new(v.outputs[0], t.out.inputs['Volume']); t.m.cycles.volume_interpolation = 'LINEAR'; return t.m, k.outputs[0], e.outputs[0]
def matrix(sh, kind, which=0):
    """film matrix of an exported part at both ends of the shutter"""
    out = []
    for A in sh.fr['sub']:
        L = [k for k, i in enumerate(A['ob']) if PS.content(sh, i) == kind]
        if not L: return None
        out.append(sh.sa(A['M']).reshape(-1, 4, 4)[L[which]].T.astype(np.float64))
    return out
class Lights:
    """point lights of the shared rig, plain floats only"""
    def __init__(s, rig): s.rig = rig
    def point(s, nm, p, power, col, r, hero=False): return s.rig.point(nm, tuple(float(q) for q in p), float(power), tuple(float(q) for q in col), float(r), hero=hero)
class Smoke:
    def __init__(s, sh):
        s.sh = sh; s.ash = cloudmat('pal_ash', (.52, .47, .42), 1., .25); s.fire, s.fk, s.fe = firemat('pal_fire'); r = np.random.default_rng(17); n = 90; s.n = n; a = r.random(n) * 6.283; e = r.uniform(.15, 1.25, n); s.d = np.stack([np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)], 1); s.v = r.uniform(.45, 1., n); s.b = np.sort(r.random(n) ** 1.6); s.g = r.uniform(.7, 1.3, n)
    def dens(s, m, k, em=None):
        n = m.node_tree.nodes; q = [x for x in n if x.type == 'MATH' and x.operation == 'MULTIPLY'][-1]; q.inputs[1].default_value = k
        if em is not None: v = [x for x in n if x.type == 'PRINCIPLED_VOLUME'][0]; v.inputs['Emission Strength'].default_value = em
    def burst(s, p, axis, t, dur, speed, r0, grow, rise, spread=1., wide=1., vox=7e6, dens=.10, fire=1., nm='ash', light=0., fix=False):
        """p: source (film), axis: main direction, t: seconds since the blast; fix: the billow pattern belongs to the source, not to the hero who flies away from it"""
        if t <= 0: return
        w0 = s.sh.pts(np.asarray(p, float)[None])[0] if fix else 0.
        sh = s.sh; age = t - s.b * dur; m = age > 0
        if not m.any(): return
        a = age[m][:, None]; ax = unit(axis); d = s.d[m]; d = d * spread + ax * np.maximum(1.2 - spread, .2); d /= np.linalg.norm(d, axis=1, keepdims=True); k = 1.7; q = (1 - np.exp(-a * k)) / k; X = np.asarray(p) + d * s.v[m][:, None] * speed * q * [wide, 1, wide] + np.array([0, 1, 0]) * rise * a ** 1.25; R = (r0 + grow * np.sqrt(a[:, 0])) * s.g[m]; P = np.c_[sh.pts(X), R]; h = float(np.median(R)) / 11; o = puffs(nm, P, s.ash, h, flow=np.array([0, 0, -t * speed * .22]) - w0, per=float(np.median(R)) * 4.2, amp=.95, soft=.55, maxn=vox); s.dens(s.ash, dens / max(float(np.median(R)) / 6, .3)); o and sh.add(o)
        y = a[:, 0] < .55
        if fire and y.any(): F = np.c_[P[y][:, :3] * .72 + sh.pts(np.asarray(p)[None]) * .28, R[y] * .62]; f = puffs(nm + 'f', F, s.fire, h * 1.1, flow=np.array([0, 0, -t * speed * .5]) - w0, per=float(np.median(R)) * 2.2, amp=1.45, soft=.55, maxn=vox * .4); q = max(float(np.median(R)) / 6, .3); s.fk.default_value = .34 / q; s.fe.default_value = .34 * fire / q; f and sh.add(f)
    def drift(s, kinds, nm, rmax, dens, vox, clear=12., flow=(0, 0, 0), keep=1., q=None):
        """real smoke from the film's own mist particles (their stacked cards run out of transparent bounces and turn black). q: (radius for the pattern, radius for the thickness) instead of the median of the frame: the median jumps, and a pattern that is stretched with it is a new one in every frame; the pattern then lies still in the palace, as the smoke does, and no puff pops in or out"""
        sh = s.sh; R = [q for q in (sh.parts.pair(k) for k in kinds) if q is not None]
        if not R: return
        a = np.concatenate([q[0] for q in R]); P = np.concatenate([q[1] for q in R]); m = (a[:, 7] > .012) & ((a[:, 8] * .618 % 1) < keep); a, P = a[m], P[m]
        if not len(P): return
        r = np.minimum(a[:, 3], rmax) * .8; c = sh.camM[:3, 3]; h = sh.pts(sh.org[None])[0]; v = h - c; L = max(np.linalg.norm(v), 1e-3); v = v / L; t = np.clip((P - c) @ v, 0, L); d = np.linalg.norm(P - c - t[:, None] * v, axis=1); D1, D2 = d - r * .75 - 2.5 * (t / L), np.linalg.norm(P - c, axis=1) - r - clear; ok = (D1 > 0) & (D2 > 0); r = r if q is None else r * ss(.012, .028, a[:, 7]) * ss(0, 15., D1) * ss(0, 45., D2); ok &= r > (0 if q is None else .8); P, r = P[ok], r[ok]      # keep the lens and the line of sight to the hero open
        if not len(P): return
        q, e = (float(np.median(r)),) * 2 if q is None else q; o = puffs(nm, np.c_[P, r], s.ash, q / 9, flow=flow, per=q * 3.6, amp=1.0, soft=.6, maxn=vox); s.dens(s.ash, dens / max(e / 6, .3)); o and sh.add(o)
    def own(s, nm):
        """a smoke material per cloud, so that two clouds in one frame can have different thickness"""
        s.mats = getattr(s, 'mats', {}); s.mats.setdefault(nm, None)
        if s.mats[nm] is None: s.mats[nm] = cloudmat('pal_ash_' + nm, (.52, .47, .42), 1., .25)
        s.ash = s.mats[nm]
    def flow(s, fr, opt):
        """long take: coals, blast, drifting smoke and the burst through the gate overlap instead of switching at the former cuts"""
        sh, rig, t = s.sh, Lights(s.sh.rig), fr['t']; g = float(opt.get('smoke', 1)); fx = float(opt.get('smfix', 1)) > 0; b = t - T_BLAST; w = 1 - ss(24.9, 25.9, t); v = ss(24.8, 25.6, t) * (1 - ss(27.7, 28.6, t))
        if 22. < t < 26.2:
            M = matrix(sh, 'ding'); M = M and M[0]
            if M is not None:
                mouth = (M @ [0, 13.2, 0, 1])[:3]; up = M[:3, 1]; glow = ss(T_KICK, T_KICK + .3, t) * .35 + .5 + ss(0, .12, b) * 2.2; PM.set_heat(float(glow)); PM.set_core(float(glow * 2.2 if b < 0 else 1.6 * math.exp(-b * 2.4) + .10)); on = ss(22., 22.6, t); rig.point('coals', sh.pts((M @ [0, 9.5, 0, 1])[None, :3])[0], 1.5e4 * glow * w * on, (1., .31, .05), 5.)
                leak = ss(T_KICK, T_KICK + .25, t); rig.point('leak', sh.pts((mouth + up * 1.2)[None])[0], (3e3 * leak + 5.5e3 * ss(0, .10, b) * math.exp(-max(b, 0) * 1.1)) * w, (1., .30, .045), 3.)
                if g and w > .02: s.own('kick'); s.burst(mouth, up, b, .42, 105., 3.0, 13., 16., spread=.62, vox=8e6, dens=.20 * w, fire=float(w) * .6, fix=fx)
        if v > .02:
            if g: s.own('slip'); s.drift(('slipM',), 'slip', 20., .075 * v * (1 - ss(27.5, 27.70, t)), 4.2e6, flow=YZ[:3, :3] @ sh.org - [0, 0, t * 6.] if fx else (0, -t * 60., t * 20.), q=(13., float(np.interp(t, (25., 25.9, 27.5), (9., 13., 14.4)))) if fx else None); s.own('wall'); s.burst((0, 350, -6), (0, 1, 0), b, 1.6, 70., 9., 30., 34., spread=.8, vox=2.2e6, dens=.075 * v, fire=0., nm='wall', fix=fx)
            rig.point('slip', sh.pts((sh.org + [0, 1.5, 16.])[None])[0], 1.6e4 * v, (1., .32, .055), 3.); rig.point('coals5', sh.pts(np.array([[0., 372, -8]]))[0], 8e5 * math.exp(-max(b - .5, 0) * .7) * v, (1., .34, .065), 18.)
        if t > 27.5:
            q = t - 27.5; o = ss(.05, .5, q); rig.point('gate', sh.pts(np.array([[0., 318., -1592. - GATEL[2] * (1 - math.exp(-1.7 * max(q - .35, 0)))]]))[0], GATEL[0] * o * math.exp(-max(q - .7, 0) * GATEL[1]), (1., .44, .12), 14.)
            if g: s.own('gate'); s.burst((0, 312, -1575), (0, .12, -1), q - .10, .55, 210., 9., 30., 5., spread=.55, vox=8e6, dens=.055, fire=.6, nm='gate', fix=fx)
    def frame(s, k, fr, opt):
        if v3.ON: return s.flow(fr, opt)
        sh, rig, t = s.sh, Lights(s.sh.rig), fr['t']; g = float(opt.get('smoke', 1))
        if k == 4:
            M = matrix(sh, 'ding'); M = M and M[0]
            if M is None: return
            mouth = (M @ [0, 13.2, 0, 1])[:3]; up = M[:3, 1]; b = t - T_BLAST; glow = ss(T_KICK, T_KICK + .3, t) * .35 + .5 + ss(0, .12, b) * 2.2; PM.set_heat(float(glow)); PM.set_core(float(glow * 2.2 if b < 0 else 1.6 * math.exp(-b * 2.4) + .10)); rig.point('coals', sh.pts((M @ [0, 9.5, 0, 1])[None, :3])[0], 2.6e4 * glow, (1., .36, .08), 5.)
            leak = ss(T_KICK, T_KICK + .25, t); rig.point('leak', sh.pts((mouth + up * 1.2)[None])[0], 3e3 * leak + 1.1e4 * ss(0, .10, b) * math.exp(-max(b, 0) * 1.1), (1., .34, .065), 3.)
            g and s.burst(mouth, up, b, .42, 105., 3.0, 13., 16., spread=.62, vox=8e6, dens=.20, fire=1.)
        elif k == 5:
            b = t - T_BLAST; g and s.drift(('slipM',), 'slip', 20., .075, 4.2e6, flow=(0, -t * 60., t * 20.)); g and s.burst((0, 350, -6), (0, 1, 0), b, 1.6, 70., 9., 30., 34., spread=.8, vox=2.2e6, dens=.075, fire=0.); J = sh.org; rig.point('slip', sh.pts((J + [0, 1.5, 16.])[None])[0], 2.6e4, (1., .38, .085), 3.); rig.point('coals', sh.pts(np.array([[0., 372, -8]]))[0], 1.3e6 * math.exp(-max(b - .5, 0) * .7), (1., .40, .10), 18.)
        elif k == 6:
            J = sh.org + np.array([0, 2., 26.]); b = t - 27.5; o = ss(.05, .5, b); rig.point('gate', sh.pts(np.array([[0., 318., -1592.]]))[0], 4.5e5 * o * math.exp(-max(b - .7, 0) * 1.6), (1., .44, .12), 14.); g and s.burst((0, 312, -1575), (0, .12, -1), b - .10, .55, 210., 9., 30., 5., spread=.55, vox=8e6, dens=.055, fire=.6)
