"""The crimson neck scarf as real cloth: a loose cowl with a pointed front falls over neck, breastplate and shoulders in a cloth simulation (chest space, metres). scarf.py -- [frames] [key=value]  →  out/bl/arm_18.npz"""
import sys, bpy, time; sys.path.insert(0, 'blender'); import numpy as np, armor as AR
from sculpt import fbm, ss
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; o = dict(a.split('=') for a in A if '=' in a); g = lambda k, d: type(d)(float(o.get(k, d))); T = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; YZ = lambda P: np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)
def obj(nm, P, Q): me = bpy.data.meshes.new(nm); me.from_pydata(YZ(P.reshape(-1, 3)).tolist(), [], Q.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); q = bpy.data.objects.new(nm, me); sc.collection.objects.link(q); return q
def solid(nm, P, close=True):
    F_ = AR.quads(P.shape[0], P.shape[1], close); X = P.reshape(-1, 3); e = X[F_]; n = np.cross(e[:, 2] - e[:, 0], e[:, 3] - e[:, 1]); c0 = X.mean(0) * (1, 0, 1) + e.mean(1) * (0, 1, 0) * (nm == 'body') + X.mean(0) * (0, 1, 0) * (nm != 'body'); F_ = F_ if (n * (e.mean(1) - c0)).sum() > 0 else F_[:, ::-1]; q = obj(nm, P, F_); m = q.modifiers.new('c', 'COLLISION'); c = q.collision; c.thickness_outer = .003; c.thickness_inner = .012; c.cloth_friction = g('fric', 14.); c.damping = .6; c.use_culling = True; return q
# neck and breastplate
th = np.linspace(-np.pi, np.pi, 64, endpoint=False); Y, t = np.meshgrid(np.linspace(-.05, .287, 34), th, indexing='ij'); yy = [-.17, -.143, -.098, -.053, -.008, .037, .082, .127, .172, .217, .262, .29]; tab = lambda v: AR.lerpt(Y, yy, v) + .006
Fr, Si, Ba = tab([.094, .091, .094, .100, .108, .116, .124, .127, .118, .100, .088, .084]), tab([.118, .115, .116, .122, .136, .148, .158, .161, .154, .140, .124, .120]), tab([.095, .092, .092, .097, .105, .112, .118, .120, .113, .097, .088, .085]); body = AR.ell_shell(Y, t, Fr, Si, Ba)
nk = np.linspace(0, 1, 30); N, t2 = np.meshgrid(nk, th, indexing='ij'); r = .062 + .055 * (1 - N) ** 3; neck = np.stack([r * np.sin(t2) * 1.05, .270 + N * .20, r * np.cos(t2) + .004 + .012 * N], -1); full = np.concatenate([body, neck[1:]], 0); solid('body', full)
for sx in (-1, 1): a, b_ = np.meshgrid(np.linspace(0, np.pi, 24), th, indexing='ij'); solid('sh', np.stack([sx * .168 + .060 * np.sin(a) * np.sin(b_), .215 + .055 * np.cos(a), .075 * np.sin(a) * np.cos(b_)], -1))
# the cloth: more of it than the neck needs, so that it has to fold
nu, nv = g('nu', 132), g('nv', 48); u = np.linspace(-np.pi, np.pi, nu, endpoint=False); v = np.linspace(0, 1, nv); V, U = np.meshgrid(v, u, indexing='ij'); fr = np.exp(-(U / .85) ** 2); L = g('len', .200) + g('bib', .095) * fr; y0 = .440 + .012 * np.cos(U)
R = .080 + g('flare', .038) * V + .010 * np.sin(U * 3 + V * 4) * V + .006 * np.sin(U * 7 + 1 + V * 9); tw = g('twist', .5) * V; s = 1.; P = np.stack([R * np.sin(U + tw) * 1.08, y0 - L * V * s - .0 * V, R * np.cos(U + tw) + .010 + .020 * fr * V], -1); P = P + (np.stack([fbm(U * 2, V * 6, U * 0 + k * 9., 3) for k in range(3)], -1) - .5) * .012; c = obj('scarf', P, AR.quads(nv, nu, True)); m = c.modifiers.new('cl', 'CLOTH'); s = m.settings; s.quality = g('q', 6); s.mass = .12; s.tension_stiffness = s.compression_stiffness = g('tens', 18.); s.shear_stiffness = g('shear', 4.); s.bending_stiffness = g('bend', .06); s.tension_damping = s.compression_damping = 8.; s.shear_damping = 6.; s.bending_damping = .8; s.air_damping = 1.5; s.shrink_min = g('shrink', -.12)
k = m.collision_settings; k.use_collision = True; k.collision_quality = 2; k.distance_min = .0025; k.use_self_collision = True; k.self_distance_min = .0020; k.self_friction = 8.; k.friction = g('fric', 14.); n = g('n', 70); m.point_cache.frame_end = n + 1
for f in range(1, n + 1):
    sc.frame_set(f);
    if f % 10 == 0: e = c.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; w = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get('co', w); w = w.reshape(-1, 3); print('frame', f, '%.0f s' % (time.time() - T), 'height', w[:, 2].min().round(3), w[:, 2].max().round(3), 'width', np.abs(w[:, 0]).max().round(3), 'front', (-w[:, 1]).max().round(3), flush=True)
dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(c.evaluated_get(dg))
# the simulation only knew a simple chest: lift the cloth, all layers together, clear of the real breastplate with its rim and relief
from mathutils.bvhtree import BVHTree
z = np.load('out/bl/arm_16.npz'); keep = z['P'][:, 1][z['Q']].min(1) > .13; pl = YZ(z['P']).astype(float); bv = BVHTree.FromPolygons(pl.tolist(), z['Q'][keep].tolist()); gap = g('gap', .0048)
def need(P):
    D = np.zeros_like(P)
    for i, p in enumerate(P):
        h, n, _, d = bv.find_nearest(p.tolist(), .05)
        if h is None: continue
        n = np.array(n); q = gap - float((p - np.array(h)) @ n)
        if q > 0: D[i] = n * min(q, .02)
    return D
P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float)
for it in range(int(g('lift', 7))):
    D = need(P); m = np.linalg.norm(D, axis=1); j = np.nonzero(m > 1e-5)[0]; print('frame lift', it, len(j), 'vertices, most %.1f mm' % (m.max() * 1e3), flush=True)
    if not len(j): break
    d2 = ((P[:, None] - P[j][None]) ** 2).sum(-1); w = np.exp(-d2 / (2 * g('soft', .011) ** 2)) * m[j]; k = w.argmax(1); amp = w.max(1); dr = (w[..., None] * (D[j] / m[j, None])[None]).sum(1); dr /= np.maximum(np.linalg.norm(dr, axis=1, keepdims=True), 1e-9); P += dr * amp[:, None]
me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.update(); q = bpy.data.objects.new('out', me); sc.collection.objects.link(q); a = q.modifiers.new('s', 'SMOOTH'); a.factor = .5; a.iterations = 2; a = q.modifiers.new('a', 'SUBSURF'); a.levels = a.render_levels = 2; a = q.modifiers.new('t', 'SOLIDIFY'); a.thickness = .0030; a.offset = 0.; a = q.modifiers.new('b', 'SUBSURF'); a.levels = a.render_levels = 1
dg = bpy.context.evaluated_depsgraph_get(); me = q.evaluated_get(dg).to_mesh(); P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); Q = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', Q); Q = Q.reshape(-1, 4); P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1); p = AR.Piece(18, 260.); p.add(P, Q, 6); p.save(); D = need(YZ(P[::7]).astype(float) ); print('frame clear: %d of %d vertices closer than the gap, deepest %.1f mm under' % ((np.linalg.norm(D, axis=1) > 0).sum(), len(D), (np.linalg.norm(D, axis=1).max() - gap) * 1e3)); print('frame done', P.min(0), P.max(0), '%.0f s' % (time.time() - T))
