"""Sun Wukong in any film frame: armour, cloth, new head, fur, tail."""
from film import *; import film, wkmats, json as _j
from wkload import Film as Still, hair_mat; from wkhead import Head, quad; import groom as GR, sculpt as SC, relic, perf, wind as WI, v3
UNIT = {7: .11, 8: .11, 9: .11}   # crown pieces are modelled in head units
from head import E as _E; E0, E1, E2 = _E
def _rim(P):
    """breastplate: the neck rim ends inside the scarf instead of standing up beside his beard"""
    P = P.copy(); k = SC.ss(.244, .284, P[:, 1]); P[:, [0, 2]] *= (1 - .25 * k)[:, None]; P[:, 1] -= .012 * k; return P
def _low(P):
    """scarf: lower and closer to the neck at the sides and behind, where the beard and the mane fall when he turns his head"""
    P = P.copy(); q = np.abs(np.arctan2(P[:, 0], P[:, 2])); w = SC.ss(.45, 1.05, q); v = SC.ss(1.35, 2.0, q); P[:, [0, 2]] *= (1 - (.15 * w + .36 * v) * SC.ss(.255, .315, P[:, 1]))[:, None]; P[:, 1] = np.where(P[:, 1] > .280, P[:, 1] - (w * .60 + v * .37) * (P[:, 1] - .280), P[:, 1]); return P
def _cuff(P):
    """forearm guard: ends below the elbow with a small flare, the sleeve comes out of it. It used to reach 7 cm past the joint and stuck out like a stump when the arm folds"""
    P = P.copy(); lo, hi = P[:, 1].min(), P[:, 1].max(); P[:, 1] = lo + (P[:, 1] - lo) * (-.022 - lo) / (hi - lo); P[:, [0, 2]] *= (1 + .12 * SC.ss(-.10, -.025, P[:, 1]))[:, None]; return P
TUCK = {16: _rim, 18: _low, 11: _cuff, 14: _cuff}
class Hero:
    over = {}; gale = 1.
    def __init__(s, shot):
        s.sh = shot; s.still = Still('hs'); s.head = Head(); s.brush = hair_mat(rough=.60, coat=.0, bright=.40, sat=1.15, ior=1.2); s.body = hair_mat(rough=.36, coat=.0, bright=.95, sat=1.05, ior=1.32); s.idx = {}; hm = [i for i, m in enumerate(s.still.d['meshes']) if m['kind'] == 'mesh']; w = [i for i, o in enumerate(shot.objs) if o['path'].startswith('wukong/')]
        assert len(w) == len(hm) or len(w) == 0, (len(w), len(hm)); s.idx = dict(zip(w, hm)); s.inv = {b: a for a, b in s.idx.items()}
        for a, b in s.idx.items(): assert shot.g['geos'][shot.objs[a]['geo']]['nv'] == s.still.d['meshes'][b]['nv'], (a, b)
        s.mats = {}; s.arm = {}; s.gone = set()
        for b, a in s.inv.items():
            f = f'{ROOT}/out/bl/arm_{b}.npz'
            if os.path.exists(f): s.arm[b] = 1; s.armour(f, shot.objs[a]['geo'], UNIT.get(b, 1.), TUCK.get(b))
        if 7 in s.arm: s.gone |= {8, 9}
        if 18 in s.arm: s.gone.add(17)                  # stiff neck collar: the sculpted scarf covers it, and its rim cut through his beard when he looks over his shoulder
    def skip(s, r): i = s.sh.objs.index(r) if not isinstance(r, int) else r; return s.idx.get(i, 99) in range(7) or s.idx.get(i) in s.gone
    def armour(s, f, geo, unit, fit=None):
        if (geo, None) in s.sh.mc: return
        q = np.load(f); me = poly('arm', fit(q['P']) if fit else q['P'], q['Q']); relic.attrs(me, q, unit); s.sh.mc[geo, None] = me
    def material(s, i):
        b = s.idx.get(i)
        if b is None: return None
        if b in s.arm: s.mats['relic'] = s.mats.get('relic') or relic.relic('wkrelic'); return s.mats['relic']
        if b not in s.mats:
            m = s.still.d['meshes'][b]; d = s.still.d['mats'][m['mat']]; has = os.path.exists(f'{ROOT}/out/bl/tex/wk_{b}_c.png'); nm = f'wk{b}'; W = wkmats; s.mats[b] = W.feather(nm) if ('vQ' in d['key'] or not has) else W.skin(nm, 'wk', b, natural=.72, scale=.0015, tone=(.62, .50, .44)) if b in (34, 35) else W.gem(nm) if b == 9 else W.gold(nm, 'wk', b, sole=-.068 if b in (19, 23) and (s.sh.act == 2 or (s.sh.act, s.sh.k) == (3, 0)) else None) if (d['metal'] or 0) > .5 else W.cloth(nm, 'wk', b, weave=(620., 800.) if b == 36 else (420., 210.) if b == 37 else (190., 260.), **(dict(sheen=.22, silk=.45, deep=.55) if b == 37 else {}))
            if b == 36 and s.sh.act == 1 and float(s.sh.opt.get('dull', 1)): t = s.mats[b].node_tree; p = [q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'][0].inputs['Roughness']; s.dull = t.nodes.new('ShaderNodeMath'); t.links.new(p.links[0].from_socket, s.dull.inputs[0]); s.dull.inputs[1].default_value = 0.; t.links.new(s.dull.outputs[0], p)      # the cape's gloss can be taken back shot by shot (frame)
            r = s.sh.objs[i]; me = s.sh.mesh(r['geo'], r['mat'] if r['def'] else None); f = f'{ROOT}/out/bl/tex/wk_{b}.uv2'
            if os.path.exists(f) and 'uv2' not in me.uv_layers: A, T, u = s.sh.geo(s.sh.objs[i]['geo']); e = A['position'][T]; keep = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1) > 1e-14; q = np.fromfile(f, np.float32).reshape(-1, 3, 2)[keep]; me.uv_layers.new(name='uv2').data.foreach_set('uv', q.ravel())
        return s.mats[b]
    def spot(s, A, what):
        """film position of something he can look at"""
        sh = s.sh
        if what == 'cam': return np.array(A['cam']['pos'], np.float64)
        if what == 'handR': return s.world(A, 35)[:3, 3]
        i = [k for k, o in enumerate(sh.objs) if o['path'].startswith(what) and k in A['ob']]
        return sh.sa(A['M']).reshape(-1, 4, 4)[A['ob'].index(i[0])].T[:3, 3] if i else None
    def aim(s, A, what):
        lim = lambda a, m: a if abs(a) < .7 * m else math.copysign(m * (.7 + .3 * math.tanh((abs(a) / m - .7) / .3)), a)      # the eyes really reach the lens, up to 40 degrees sideways and 32 up or down
        if what == 'fwd': return 0., 0., 0.
        if not isinstance(what, str): return what[0], what[0], what[1]
        p = s.spot(A, what)
        if p is None: return 0., 0., 0.
        q = (np.linalg.inv(m4(A['headM'])) @ np.r_[p, 1.])[:3] * 10; v = [q - np.array([sd * E0, E1, E2]) for sd in (1, -1)]; return (*[lim(math.atan2(a[0], a[2]) if a[2] > 0 or abs(a[0]) > 1 else 0., .70) for a in v], lim(math.atan2(v[0][1], math.hypot(v[0][0], v[0][2])), .56))
    def face(s, A): f = perf.face((s.sh.act, s.sh.k), s.sh.fr['t'], lambda w: s.aim(A, w), v3.rate(s.sh)); f.update({k: float(v) for k, v in s.over.items()}); return f
    def frame(s, kids=2, fur=True):
        sh = s.sh; A, B = sh.fr['sub']
        if not A['face']: return
        MA, MB = m4(A['headM']), m4(B['headM']); e = np.eye(4); w = A['wind']; Ri = np.linalg.inv(MA[:3, :3]); s.wd = s.breeze(A, np.array(w['d'], np.float64)) * min(w['s'] / 24, 1.25) * 1.45 * s.gale; wl = Ri @ s.wd; wl *= np.linalg.norm(s.wd) / max(np.linalg.norm(wl), 1e-9); R2 = MB[:3, :3] @ np.linalg.inv(MA[:3, :3]); om = np.array([R2[2, 1] - R2[1, 2], R2[0, 2] - R2[2, 0], R2[1, 0] - R2[0, 1]]) / 2 * 48; wl = wl - np.cross(Ri @ om / 1.1, [0, .3, .4]) * .05
        for o in s.head.place(e, s.face(A), kids=kids, wind=wl, t=A['story']): sh.add(o); key(o, sh.W @ MA @ np.linalg.inv(YZ), sh.W2 @ MB @ np.linalg.inv(YZ))
        s.elbows(A, B); s.flutter(A, B)
        if hasattr(s, 'dull'): s.dull.inputs[1].default_value = v3.num(sh, {1: .14, 2: .12, 3: .07})      # against the low sun the folds shone like latex
        if fur: s.arms(A, B); s.hands(A, B); s.tail(A, B)
    def breeze(s, A, d):
        """hair streams the way the cape streams, so that everything on him feels the same air"""
        i = s.inv.get(36); k = str(i)
        if i is None or k not in A['def'] or i not in A['ob']: return d
        V = s.sh.sa(A['def'][k]).reshape(131, 111, 3).astype(np.float64); M = s.world(A, 36); c = M[:3, :3] @ (V[70:].mean((0, 1)) - V[:6].mean((0, 1))); c /= max(np.linalg.norm(c), 1e-9); c[1] = c[1] * .7 + .12; n = d * .30 + c * .80; return n / max(np.linalg.norm(n), 1e-9)
    # cloth in the wind: waves run down the cape, sashes and scarf ends towards the hem, with finer ripples riding on them and long folds between
    CLOTH = {36: (111, 131, 2.25, 1.9, 1.), 37: (105, 27, .5, 2., .22), **{k: (11, 73, 1.5, .2, .8) for k in (38, 39, 40, 41)}}
    def gapw(s): t = s.sh.fr['t']; return float(s.sh.opt.get('gap', 1)) * float(1 - SC.ss(11.70, 11.98, t)) if s.sh.act == 1 else 0.      # share of the limiter below: act 1, melted out in the flash that ends it
    def gap(s, V, g):
        """how far the ripple may push each point of the cape before it meets another layer of the folded cloth: the gold hem used to poke through the red in loose chips"""
        nu, nv, ln, wd, _ = g; V = V.reshape(nv, nu, 3)
        if not hasattr(s, '_gap'):
            iu, iv = np.linspace(0, nu - 1, 38).round().astype(int), np.linspace(0, nv - 1, 45).round().astype(int); u, v = np.meshgrid(iu / (nu - 1) * wd, iv / (nv - 1) * ln); q = np.c_[u.ravel(), v.ravel()].astype(np.float32); s._gap = (np.ix_(iv, iu), ((q[:, None] - q[None]) ** 2).sum(2), *[np.stack([np.interp(np.arange(n), i, e) for e in np.eye(len(i))], 1) for n, i in ((nv, iv), (nu, iu))])
        I, c, Wv, Wu = s._gap; N = np.cross(np.gradient(V, axis=1), np.gradient(V, axis=0)); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12); p = V[I].reshape(-1, 3); p = (p - p.mean(0)).astype(np.float32); N = N[I].reshape(-1, 3).astype(np.float32); q = (p * p).sum(1); d2 = q[:, None] + q[None] - 2 * p @ p.T; h = (p @ N.T - (p * N).sum(1)[None]) ** 2      # squared distance to the plane of every other piece
        h += np.maximum(np.sqrt(np.maximum(d2 - h, 0)) - .036, 0) ** 2 + 40 * np.maximum(d2 - .2 * c, 0); h[c < .006] = 9.; L = np.minimum(np.maximum(np.sqrt(h.min(1)).reshape(len(I[0]), -1) - .012, 0) * .45, .2)      # only pieces that are much closer in space than along the cloth count
        for _ in range(4): q = np.pad(L, 1, 'edge'); L = np.minimum(L, (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4)
        return Wv @ L @ Wu.T
    def ripple(s, V, t, g, S, sd, L=None, w=1.):
        nu, nv, ln, wd, k = g; V = V.reshape(nv, nu, 3).copy()
        if k < .5:
            for _ in range(7): V[1:-1] = (V[:-2] + 2 * V[1:-1] + V[2:]) / 4; V[:, 1:-1] = (V[:, :-2] + 2 * V[:, 1:-1] + V[:, 2:]) / 4      # scarf: no single stitches sticking out
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); a, b = np.gradient(V, axis=1), np.gradient(V, axis=0); N = np.cross(a, b); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12); n = lambda x, y, z: (SC.noise(x.astype(np.float32).ravel() + 40., y.astype(np.float32).ravel() + 90., np.full(x.size, z + 60., np.float32), sd).reshape(x.shape) - .5) * 2; y, x = v * ln, u * wd; up = SC.ss(.05, .85, v)
        d = .034 * up * np.sin(6.2832 * (y / .66 - t * 2.9) + 3.4 * n(x * 1.6, y * 1.1 - t * 2., t * .9)) + .015 * up * np.sin(6.2832 * (y / .27 - t * 5.6) + 4.2 * n(x * 3.2, y * 2.3 - t * 4., t * 1.6)) + .0065 * SC.ss(.0, .3, v) * np.sin(6.2832 * x / .125 + 5. * n(x * 2.6, y * .9 - t * 1.1, t * .7)) + .0030 * np.sin(6.2832 * (x / .060 + y / .21) + 5 * n(x * 6, y * 3 - t * 2., t))
        d = d * k * (.35 + .75 * S)
        if L is not None: d = d + w * (L * np.tanh(d / np.maximum(L, 1e-5)) - d)
        return (V + N * d[..., None]).reshape(-1, 3)
    def fine(s, o, lv):
        """cloth as smooth quads: the film's triangle grid is joined and subdivided, so folds are round in close-ups"""
        if o.modifiers.get('fine'): return
        import bmesh; me = o.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.join_triangles(bm, faces=bm.faces[:], cmp_seam=False, cmp_sharp=False, cmp_uvs=False, cmp_vcols=False, cmp_materials=False, angle_face_threshold=3.15, angle_shape_threshold=3.15); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); m = o.modifiers.new('fine', 'SUBSURF'); m.levels = m.render_levels = lv; m.boundary_smooth = 'PRESERVE_CORNERS'; o.modifiers.move(len(o.modifiers) - 1, 0)
    def elbows(s, A, B):
        """the sleeves keep their round shape where the arm folds: plain skinning flattens the tube there from 6 cm to 2, and the elbow ends like a cut pipe"""
        for b in (29, 31):
            i = s.inv.get(b); k = str(i)
            if i is None or k not in A['def'] or i not in s.sh.ob: continue
            me = s.sh.ob[i].data
            if len(me.vertices) != 61 * 41: continue
            r = np.empty(61 * 41 * 3, np.float32); me.attributes['rest'].data.foreach_get('vector', r); O = r.reshape(61, 41, 3).astype(np.float64); O = O - O[:, :-1].mean(1, keepdims=True)
            def turn(X, Y): U, _, V = np.linalg.svd(X.reshape(-1, 3).T @ Y.reshape(-1, 3)); return V.T @ np.diag([1, 1, np.sign(np.linalg.det(V.T @ U.T))]) @ U.T
            def rot(a, v): K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(v) * K + (1 - math.cos(v)) * K @ K
            P = []
            for q in (A, B):
                V = s.sh.sa(q['def'].get(k, A['def'][k])).reshape(61, 41, 3).astype(np.float64); c = V[:, :-1].mean(1, keepdims=True); D = V - c; R0, R1 = turn(O[2:20], D[2:20]), turn(O[46:59], D[46:59]); c = c[:, 0]; d0, d1 = [v / max(np.linalg.norm(v), 1e-9) for v in (c[18] - c[4], c[57] - c[45])]; b_ = np.cross(d0, d1); f = math.atan2(np.linalg.norm(b_), d0 @ d1)
                if f < .25: P.append(V.reshape(-1, 3)); continue
                # fold about the elbow's own axis, and the twist of the forearm apart from it; the ring at the tip of the elbow is the middle of both
                b_ /= np.linalg.norm(b_); T = rot(b_, f).T @ R1 @ R0.T; e = np.cross(d0, b_); ta = math.atan2(np.cross(e, T @ e) @ d0, e @ (T @ e)); x = c @ (d0 - d1); j = 20 + np.average(np.arange(30), weights=np.maximum(x[20:50] - x[20:50].max() + .01, 0) ** 2); n_ = np.arange(61.); w = SC.ss(j - 8, j + 8, n_)
                W = np.stack([rot(b_, f * v) @ rot(d0, ta * v) @ R0 for v in w]); keep = (np.minimum(SC.ss(12, 20, n_), 1 - SC.ss(48, 56, n_)) * SC.ss(.25, .8, f))[:, None, None]; P.append((c[:, None] + D * (1 - keep) + np.einsum('nij,nkj->nki', W, O) * keep).reshape(-1, 3))
            me.vertices.foreach_set('co', P[0].astype(np.float32).ravel()); attr(me, 'vel', 'FLOAT_VECTOR', 'POINT', P[1] - P[0]); me.update()
    def flutter(s, A, B):
        S = min(float(np.linalg.norm(s.wd)), 1.2) * float(s.sh.opt.get('cloth', 1))
        for b, g in s.CLOTH.items():
            i = s.inv.get(b); k = str(i)
            if i is None or k not in A['def'] or i not in s.sh.ob: continue
            if len(s.sh.ob[i].data.vertices) == g[0] * g[1]: s.fine(s.sh.ob[i], 2 if b == 37 else 1)
            w = s.gapw() if b == 36 else 0.; L = s.gap(s.sh.sa(A['def'][k]).astype(np.float64), g) if w > 0 else None; P = [s.ripple(s.sh.sa(q['def'].get(k, A['def'][k])).reshape(-1, 3).astype(np.float64), q['story'], g, S, b, L, w) for q in (A, B)]; me = s.sh.ob[i].data
            if len(me.vertices) != len(P[0]): continue
            me.vertices.foreach_set('co', P[0].astype(np.float32).ravel()); attr(me, 'vel', 'FLOAT_VECTOR', 'POINT', P[1] - P[0]); me.update()
    def strands(s, b, kids):
        if not hasattr(s, '_st'): s._st = {}
        if b not in s._st: m = s.still.d['meshes'][b]; n = m['n']; s._st[b] = (s.still.arr(m['pts']).reshape(n, 6, 3).astype(np.float64), s.still.arr(m['prm']).reshape(n, 4), s.still.arr(m['col']).reshape(n, 4))
        return s._st[b]
    def curves(s, P, L, C, kids, vel=None, spread=.0014, M=None, out=None, k=1., mat=None):
        P = P if out is None else WI.bend(P, (s.wd if M is None else np.linalg.inv(M[:3, :3]) @ s.wd / np.linalg.norm(np.linalg.inv(M[:3, :3])[:, 0])) * k, s.sh.fr['sub'][0]['story'], np.linalg.norm(P[:, -1] - P[:, 0], axis=1), .030, out)
        R = np.random.default_rng(7); n = len(P); K = P.shape[1]; T = np.linspace(0, 1, K)[None, :, None]; I = np.repeat(np.arange(n), kids); Q = P[I] + R.normal(size=(len(I), 1, 3)) * spread * (1 + 1.6 * T); cu = bpy.data.hair_curves.new('bfur'); cu.add_curves([K] * len(I)); cu.attributes['position'].data.foreach_set('vector', Q.astype(np.float32).ravel()); r = np.repeat(np.maximum(L[I, 1] * .16, 2.6e-5)[:, None] * (1 - .8 * np.linspace(0, 1, K)[None] ** 1.6), 1, 0).astype(np.float32); at = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); at.data.foreach_set('value', r.ravel()); c = np.clip(C[I, :3] * np.array([.85, .95, 1.1]) + .01, 0, 1)
        for nm, ty, v in (('hc', 'FLOAT_COLOR', np.c_[c, np.ones(len(I))]), ('hw', 'FLOAT', np.zeros(len(I))), ('hr', 'FLOAT', R.random(len(I)))): a = cu.attributes.new(nm, ty, 'CURVE'); a.data.foreach_set('color' if ty == 'FLOAT_COLOR' else 'value', v.astype(np.float32).ravel())
        o = link(bpy.data.objects.new('bfur', cu)); cu.materials.append(mat or s.body)
        if vel is not None: a = cu.attributes.new('vel', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', vel[I].astype(np.float32).ravel()); mod(o, velgroup())
        return s.sh.add(o)
    def world(s, sub, b): i = s.inv[b]; return s.sh.sa(sub['M']).reshape(-1, 4, 4)[sub['ob'].index(i)].T
    def palm(s, b):
        """vertices of the stiff part of a hand (wrist and palm) in its rest shape"""
        if not hasattr(s, f'_p{b}'): P = s.still.arr(s.still.d['meshes'][b]['rest']).reshape(-1, 3).astype(np.float64); sd = 1 if b == 34 else -1; ax = np.array([.044 * sd, -.999, .004]); t = (P - P[P[:, 1] > P[:, 1].max() - .03].mean(0)) @ ax / .229; i = np.flatnonzero((t > .0) & (t < .30)); setattr(s, f'_p{b}', (i, P[i]))
        return getattr(s, f'_p{b}')
    def arms(s, A, B):
        """wrist fur: rides on the palm (rigid fit of the hand's stiff part)"""
        def fit(X, Y): cx, cy = X.mean(0), Y.mean(0); U, _, Vt = np.linalg.svd((X - cx).T @ (Y - cy)); R = (U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt).T; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = cy - R @ cx; return M
        for hb, b in ((10, 34), (13, 35)):
            k = str(s.inv[b])
            if k not in A['def']: continue
            P, L, C = s.strands(hb, 5); i, X = s.palm(b)
            if not hasattr(s, f'_a{hb}'): M = np.linalg.inv(fit(X, s.still.arr(s.still.d['meshes'][b]['p']).reshape(-1, 3).astype(np.float64)[i])); setattr(s, f'_a{hb}', P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
            Pa = getattr(s, f'_a{hb}').reshape(P.shape); c = Pa[:, 0].mean(0); ax = np.array([0, 1., 0]); ou = Pa[:, 0] - c; ou -= (ou @ ax)[:, None] * ax; ou /= np.maximum(np.linalg.norm(ou, axis=1, keepdims=True), 1e-9)
            F, G = [s.world(sub, b) @ fit(X, s.sh.sa(sub['def'][k]).reshape(-1, 3).astype(np.float64)[i]) for sub in (A, B)]; o = s.curves(Pa, L, C, 5, M=F, out=ou); key(o, s.sh.W @ F, s.sh.W2 @ G)
    def outw(s, P): d = P[:, 1] - P[:, 0]; return d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    def hands(s, A, B):
        """fur on the backs of the hands, rooted on the deforming skin"""
        for b in (34, 35):
            k = str(s.inv[b])
            if k not in A['def']: continue
            if not hasattr(s, f'_h{b}'):
                m = s.still.d['meshes'][b]; P = s.still.arr(m['rest']).reshape(-1, 3).astype(np.float64); T = s.still.arr(m['idx'], np.uint32).reshape(-1, 3).astype(np.int64); e = P[T]; n = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]); ar = np.linalg.norm(n, axis=1); n /= np.maximum(ar, 1e-15)[:, None]; c = e.mean(1); sd = 1 if b == 34 else -1; N = np.array([.21 * sd, .006, -.978]); ax = np.array([.044 * sd, -.999, .004]); top = P[P[:, 1] > P[:, 1].max() - .03].mean(0); t = (c - top) @ ax / .229; R = np.random.default_rng(b); w = ar * SC.ss(-.05, .55, n @ N) * SC.ss(-.05, .06, t) * (1 - SC.ss(.52, .74, t) * .93) * (1 - SC.ss(.74, .80, t)); i = R.choice(len(T), 15000, p=w / w.sum()); u = np.sqrt(R.random(len(i))); v = R.random(len(i)); bc = np.stack([1 - u, u * (1 - v), u * v], 1)
                fr = lambda q: (lambda a, z: np.stack([a, np.cross(z, a), z], 2))(*(lambda a, c_: (a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12), c_ / np.maximum(np.linalg.norm(c_, axis=1, keepdims=True), 1e-15)))(q[:, 1] - q[:, 0], np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])))
                d = ax * .92 + R.normal(size=(len(i), 3)) * .16 + n[i] * .30; d -= n[i] * np.minimum((d * n[i]).sum(1), 0)[:, None]; d /= np.linalg.norm(d, axis=1, keepdims=True); L = (.011 * (1 - SC.ss(.35, .72, t[i]) * .62)) * R.uniform(.65, 1.25, len(i)); dl = np.einsum('nji,nj->ni', fr(e[i]), d); g = R.random(len(i))[:, None]; col = np.c_[np.array([[.36, .20, .095]]) * (1 - g) + np.array([[.66, .45, .25]]) * g, np.ones(len(i))]; setattr(s, f'_h{b}', (T[i], bc, dl, L, np.c_[L, np.full(len(i), 4.2e-4), L, L], col, fr))
            T, bc, dl, L, pr, col, fr = getattr(s, f'_h{b}'); q = np.linspace(0, 1, 5)
            def at(sub, W): M = W @ s.world(sub, b); V = s.sh.sa(sub['def'][k]).reshape(-1, 3).astype(np.float64); e = V[T] @ M[:3, :3].T + M[:3, 3]; F = fr(e); r = (e * bc[..., None]).sum(1); d = np.einsum('nij,nj->ni', F, dl); z = F[:, :, 2]; return r[:, None] - z[:, None] * .0004 + d[:, None] * (L[:, None] * q)[..., None] - z[:, None] * (L[:, None] * .30 * q ** 2)[..., None]
            a, c = at(A, s.sh.W), at(B, s.sh.W2); s.curves(a, pr, col, 2, vel=c - a, spread=.0010, M=s.sh.W, out=s.outw(a), k=.8)
    def rings(s, V):
        V = V.reshape(-1, 11, 3)[:, :10]; c = V.mean(1); t = np.gradient(c, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); x = V[:, 0] - c; x -= t * (x * t).sum(1, keepdims=True); x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9); return c, np.stack([x, np.cross(t, x), t], 2)
    def coat(s, C, tip):
        """umber to honey like his mane, a dark brush at the end"""
        R = np.random.default_rng(12); h = np.clip(R.beta(2.2, 2.2, len(C)) + .12, 0, 1)[:, None]; c = np.where(h < .5, SC.mix(np.array([.10, .047, .020]), np.array([.245, .112, .038]), h * 2), SC.mix(np.array([.245, .112, .038]), np.array([.46, .245, .085]), h * 2 - 1)); c = SC.mix(c, c * np.array([.55, .48, .43]), SC.ss(.72, .95, tip + R.normal(size=len(C)) * .05)[:, None]); return np.c_[c, np.ones(len(C))]
    def tail(s, A, B):
        if (s.sh.act, s.sh.k) == (4, 0) and s.sh.fr['f'] - 1493 >= 80 and float(s.sh.opt.get('tailhide', 1)): o = s.sh.ob.get(s.inv[44]); o and setattr(o, 'hide_render', True); return      # only its sunlit tip showed there, between his legs above the cloud: easily misread
        P, L, C = s.strands(45, 4)
        if not hasattr(s, '_tl'): c, F = s.rings(s.still.arr(s.still.d['meshes'][44]['p']).astype(np.float64)); i = np.argmin(((P[:, 0, None] - c[None]) ** 2).sum(2), 1); s._tl = (i, np.einsum('nji,nkj->nki', F[i], P - c[i][:, None]))
        i, loc = s._tl; k = str(s.inv[44])
        if not hasattr(s, '_tc'): r = loc[:, :1].copy(); q = SC.ss(.80, 1., i / max(i.max(), 1))[:, None, None]; s._tc = loc = r + (loc - r) * np.array([.62, .62, 1.12]) * (1 + q * np.array([-.35, -.35, .9])); s._tl = (i, loc)      # sleek: the hair lies along the tail, and runs out in a pointed brush
        if k not in A['def']: return
        def at(sub, W): M = s.world(sub, 44); V = s.sh.sa(sub['def'][k]).reshape(-1, 3).astype(np.float64) @ M[:3, :3].T + M[:3, 3]; c, F = s.rings(V); return ((c[i][:, None] + np.einsum('nij,nkj->nki', F[i], loc)) @ W[:3, :3].T + W[:3, 3])
        a, b = at(A, s.sh.W), at(B, s.sh.W2); s.curves(a, L, s.coat(C, i / max(i.max(), 1)), 4, vel=b - a, spread=.002, M=s.sh.W, out=s.outw(a), k=.8, mat=s.brush)
