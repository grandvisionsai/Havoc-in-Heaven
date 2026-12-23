"""Inhabitants of the realm: temples, waterfalls, valley fog, floating islands, cranes and the mile-long staff"""
from fx import *
import realm_mats as RM, realm_trees as RT, realm_staff as RS
O = ROOT + '/out/bl/rea_'
def houses(R, sh, z):
    m = RM.arch(); q = z['house']
    for k, g in enumerate((51, 50, 64, 52)):
        w = q[:, 0] == k
        if w.any(): o = R.src(f'arch{k}', sh.mesh(g).copy(), m); a = q[w]; R.scatter(sh, zup(o), a[:, 1:4], R.yaw(a[:, 5]), np.repeat(a[:, 4:5], 3, 1))
def zup(o):
    """export meshes are y up: turn the vertices once"""
    me = o.data; n = len(me.vertices); v = np.zeros(n * 3, F4); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); me.vertices.foreach_set('co', np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).ravel()); a = me.attributes.get('custom_normal'); a and me.attributes.remove(a); me.shade_flat(); me.update(); return o
def falls(R, sh, opt):
    z = np.load(O + 'falls.npz'); V = z['V']; Q = z['Q']; Q = Q if sh.k == 4 else Q[Q.max(1) < int(z['iv'])]; me = poly('falls', np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1), Q)   # from afar the island falls read as stilts; A, U = z['A'], z['U']; [attr(me, k, 'FLOAT', 'POINT', v) for k, v in (('fu', U[:, 0]), ('fv', U[:, 1]), ('fe', A[:, 0]), ('fa', A[:, 1]), ('fh', A[:, 2]), ('fi', A[:, 3]))]; sh.fm = RM.fall(); return R.stay(sh, 'falls', me, sh.fm.m)
def fog(R, sh, opt):
    t = RM.cloud('rea_fogm', detail=float(opt.get('fdet', .45 if sh.k == 4 else 0)), dscale=.0075, dens=float(opt.get('fdens', .0028 if sh.k == 4 else .0030)), aniso=.6, hz=(2500, 26000), amb=(.15, .16, .19)); vd = bpy.data.volumes.new('fog'); vd.filepath = O + opt.get('fogf', 'fog2') + '.vdb'; vd.grids.load(); vd.materials.append(t.m); o = R.still(link(bpy.data.objects.new('fog', vd)), sh); t.h['off'].inputs[1].default_value = tuple(-q for q in o.location); return o
def isles(R, sh, T, opt, nm='isles'):
    z = np.load(O + nm + '.npz'); I = z['I']; n = len(I); a = np.arange(n) * 1.7; q = R.yaw(a); near = sh.k == 4
    for v in range(3):
        for l in ((0, 1) if near else (1,)):
            w = (np.arange(n) % 3 == v) & ((np.arange(n) < 2) == (l == 0) if near else True)
            if w.any(): R.scatter(sh, R.src(f'isle{v}_{l}', R.rockmesh(f'i{v}', l), sh.rm), I[w, :3], q[w], np.repeat(I[w, 3:4] / 300., 3, 1))
    V = z['V']; R.stay(sh, 'roots', poly('roots', np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1), z['Q']), RM.root()); D = z['D']; g = R.src('rubble', R.rockmesh('i2', 2), sh.rm); r = np.random.default_rng(5).random((len(D), 2)) - .5; R.scatter(sh, g, D[:, :3], R.yaw(D[:, 4], r[:, 0] * 2, r[:, 1] * 2), np.repeat(D[:, 3:4], 3, 1) * [1.7, 1.7, 1.5])
    t = z['T']; t = t[clear(t)]; k = np.random.default_rng(6).random(len(t)); kd = np.where(k < (.52 if nm == 'isles' else .24), 0, np.where(k < (.74 if nm == 'isles' else .42), 1, 2)); w = t[:, 3] < 2; lo, hi = (1.9, 4.0) if near else (1.1, 2.3); T(t[w, :3], kd[w], 1 if near else 2, lo, hi); T(t[~w, :3], kd[~w], 2, lo - .1 * near, hi - .4 * near)
# ------------------------------------------------------------------------------------------------ cranes
def bird(ph, sp=1.):
    """one crane, x right, y forward, z up, span 2.4: vertices, colour code (0 white, 1 black, 2 red)"""
    up = np.sin(ph); lag = np.sin(ph - .9); V, C, Q = [], [], []
    B = [(-.62, 0., .02), (-.34, 0., .10), (0., 0., .16), (.26, .02, .13), (.44, .05, .06), (.66, .09, .042), (.88, .12, .038), (.98, .13, .05), (1.16, .11, .008)]; k = 6; a = np.arange(k) / k * 6.2832
    for i, (y, z, r) in enumerate(B): V.append(np.c_[np.cos(a) * r, np.full(k, y), z + np.sin(a) * r * .85]); C += [1. if y > .5 and y < .9 or y < -.5 else 2. if y > .9 and y < 1. else 0.] * k
    for i in range(len(B) - 1): Q += [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for j in range(k)]
    for x in (-.03, .03): o = sum(map(len, V)); V.append(np.array([(x - .012, -.5, 0), (x + .012, -.5, 0), (x + .012, -1.25, -.05), (x - .012, -1.25, -.05)])); C += [1.] * 4; Q.append((o, o + 1, o + 2, o + 3))
    for s in (-1, 1):
        o = sum(map(len, V)); X = [0, .32, .72, 1.02, 1.28]; ch = [.46, .50, .40, .30, .06]; b = [0, .10, .02, -.12, -.30]; an = [0, .62 * up + .16, .50 * up + .20 * lag + .1, .30 * up + .55 * lag, .2 * up + .75 * lag]; px, pz = 0., .06
        for i in range(5):
            if i: d = X[i] - X[i - 1]; px += d * np.cos(an[i]); pz += d * np.sin(an[i])
            V.append(np.array([(s * px, .20 + b[i], pz), (s * px, .20 + b[i] - ch[i] * .5, pz + .02), (s * px, .20 + b[i] - ch[i], pz - .015)])); C += [0., 0. if i < 3 else 1., 1. if i > 0 else 0.]
        Q += [(o + i * 3 + j, o + i * 3 + j + 1, o + i * 3 + j + 4, o + i * 3 + j + 3) for i in range(4) for j in range(2)]
    return np.concatenate(V), np.array(C), np.array(Q)
def flock(sh, L, t, dt, size=1.):
    """L: list of (position, direction, count, spread, seed) in film space at time 0 of the shot; flies with ~14 m/s"""
    def pose(t):
        P, C, Q = [], [], []; o = 0
        for p, d, n, w, sd in L:
            r = np.random.default_rng(sd); d = np.array(d, float); d /= np.linalg.norm(d); sx = np.cross(d, [0, 1, 0]); sx /= np.linalg.norm(sx); uy = np.cross(sx, d)
            for i in range(n):
                j = (i + 1) // 2 * (1 if i % 2 else -1); q = np.array(p) + sx * (j * w + r.normal() * w * .25) - d * (abs(j) * w * .9 + r.normal() * w * .3) + uy * (r.normal() * w * .3 + np.sin(t * .7 + i) * .6) + d * t * 14 * (1 + .02 * r.normal()); v, c, k = bird(r.random() * 1.6 + abs(j) * .5 + t * 2 * np.pi * r.uniform(1.0, 1.25)); s = size * r.uniform(.9, 1.1); P.append(q + s * (v[:, :1] * sx + v[:, 1:2] * d + v[:, 2:3] * uy)); C.append(c); Q.append(k + o); o += len(v)
        return np.concatenate(P), np.concatenate(C), np.concatenate(Q)
    A, C, Q = pose(t); B = pose(t + dt)[0]; a, v = sh.pts(A, B); me = poly('cranes', a, Q, smooth=False); attr(me, 'bc', 'FLOAT', 'POINT', C); attr(me, 'vel', 'FLOAT_VECTOR', 'POINT', v); me.materials.append(bpy.data.materials.get('rea_bird') or RM.birdmat()); o = link(bpy.data.objects.new('cranes', me)); mod(o, velgroup()); return sh.add(o)
# ------------------------------------------------------------------------------------------------ the staff
def staff(sh, H, fr, c, opt):
    """swap the blueprint's lathes for the chased head and rings; shaft of star-iron"""
    if not hasattr(sh, 'sf'):
        z = RS.build(ROOT); sh.sf = {}; sh.sm = RM.staff(); sh.ss = RM.staff(True)
        for k, g in (('head', 45), ('ring', 46)): me = poly('rea_' + k, z[k + '_V'], z[k + '_Q']); [attr(me, a, 'FLOAT', 'POINT', z[f'{k}_{a}']) for a in ('rel', 'fire', 'iron')]; me.materials.append(sh.sm.m); sh.sf[g] = me
        n = 256; a = np.arange(n) / n * 6.2832; h = np.linspace(-.5, .5, 65); P = np.stack([np.cos(a)[None].repeat(65, 0), h[:, None].repeat(n, 1), np.sin(a)[None].repeat(65, 0)], -1).reshape(-1, 3); i = (np.arange(64)[:, None] * n + np.arange(n)).ravel(); j = (np.arange(64)[:, None] * n + (np.arange(n) + 1) % n).ravel(); me = poly('rea_shaft', P, np.stack([i, i + n, j + n, j], 1)); me.materials.append(sh.ss.m); sh.sf[44] = me
    for i, o in sh.ob.items():
        r = sh.objs[i]
        if not r['path'].startswith('bigstaff') or r['geo'] not in sh.sf: continue
        t = bpy.data.objects.get(f'src{i}') if r['kind'] == 'inst' else o
        if t is not None and t.data is not sh.sf[r['geo']]: t.data = sh.sf[r['geo']]
        if r['geo'] == 44: s = o.scale; sh.ss.h.outputs[0].default_value = abs(s[1] / max(abs(s[0]), 1e-6))
    f = float(opt.get('fire', c.get('fire', 1.)))
    for m in (sh.sm, sh.ss): m.fire.outputs[0].default_value = f
    sh.ss.fl.outputs[0].default_value = float(c.get('flute', 0.))      # the lens races along the bare shaft: only lines that run with it survive the blur
# ------------------------------------------------------------------------------------------------ light
FD = np.array([.40, .58, -.71])   # direction towards the light that falls through the opening (film axes)
def flood(sh, fr, gain):
    """the sun that comes through the opening: second lamp for land, trees, water and mist only"""
    K = np.array(fr['L']['key']); o = sh.rig.lamp('flood', unit(sh.dirv(FD)), K * gain * [.92, 1.02, 1.12], 1.2)
    if not hasattr(sh, 'landcol'):
        c = sh.landcol = bpy.data.collections.new('LAND'); bpy.context.scene.collection.children.link(c); no = {'sea', 'wave', 'fardeck'}
        for q in bpy.context.scene.collection.objects:
            if q.type in ('MESH', 'VOLUME') and q in sh.mine and q.name.split('.')[0] not in no: c.objects.link(q)
        o.light_linking.receiver_collection = c
def beams(sh, fr, B, gain):
    """B: list of (foot position, length, width, strength, seed) in film space; the beam rises towards the light"""
    cam = np.array(fr['sub'][0]['cam']['pos'], float); P, U, V_, I, S = [], [], [], [], []; d = FD / np.linalg.norm(FD)
    for p, L, w, s, sd in B:
        p = np.asarray(p, float); m = p + d * L * .5; sx = np.cross(d, m - cam); sx /= max(np.linalg.norm(sx), 1e-6)
        for v in (0, 1):
            for u in (-1, 1): P.append(p + d * L * (1 - v) + sx * u * w * (.75 + .5 * v)); U.append(u); V_.append(v); I.append(sd); S.append(s * gain)
    n = len(B); a = sh.pts(np.array(P)); q = np.arange(n)[:, None] * 4; me = poly('beams', a, np.c_[q, q + 1, q + 3, q + 2], smooth=False); [attr(me, k, 'FLOAT', 'POINT', x) for k, x in (('bu', U), ('bv', V_), ('bi', I), ('bs', S))]; me.materials.append(bpy.data.materials.get('rea_beam') or RM.beam()); o = link(bpy.data.objects.new('beams', me)); nothing(o, cam=True, glossy=False, diffuse=False, transmission=False, volume_scatter=False); return sh.add(o)
# ------------------------------------------------------------------------------------------------ the shock front
def sparks(sh, n, dt, N=2600):
    """burning motes torn up by the pressure front: thrown outward and up, falling back into the realm"""
    fps = 24.; R = np.array([f['sea']['uHole'][2] for f in sh.frames], float); tR = np.arange(len(R)) / fps; r = np.random.default_rng(12); T0 = r.random(N) ** 1.4 * 2.6 - .05; th = r.random(N) * 6.2832; lf = r.uniform(.5, 1.5, N); up = r.gamma(2.2, 130., N); k = r.uniform(.55, 1.12, N); sw = r.normal(0, .06, N); t = n / fps
    R0 = np.interp(T0, tR, R); v = np.interp(T0 + .04, tR, R) - np.interp(T0 - .04, tR, R); v = v / .08; h0 = r.uniform(-260, 200, N)
    def at(t): a = np.maximum(t - T0, 0); d = 1.1 * (1 - np.exp(-a / 1.1)); q = R0 * r2 + v * k * d; an = th + sw * a; return np.stack([np.cos(an) * q, h0 + up * a - 130 * a * a, np.sin(an) * q], 1)
    r2 = r.uniform(.93, 1.03, N); a = t - T0; m = (a > 0) & (a < lf); 
    if m.sum() < 3: return None
    A, V = sh.pts(at(t)[m], at(t + dt)[m]); f = (1 - a[m] / lf[m]); cam = sh.camM[:3, 3]; d = np.linalg.norm(A - cam, axis=1); rad = np.maximum(r.uniform(1.2, 4.2, N)[m] * (.4 + .6 * f), d * 3.2e-4); mt = bpy.data.materials.get('rea_spark') or RM.spark(); return points(sh, A, rad, mt, V, sk=f ** 1.5 * r.uniform(.3, 1., N)[m])

# ------------------------------------------------------------------------------------------------ palaces
def clear(X, pad=1.):
    """which trees may stay: none inside the walls of a palace"""
    c = np.load(O + 'palace.npz')['clear']; k = np.ones(len(X), bool)
    for x, z, r, y in c: k &= ~((np.abs(X[:, 0] - x) < r * pad) & (np.abs(X[:, 2] - z) < r * pad) & (np.hypot(X[:, 0] - x, X[:, 2] - z) < r * pad) & (np.abs(X[:, 1] - y) < 160))
    return k
def terrace():
    """three marble steps with a coping, on battered walls that reach far into the ground (unit half width, top at 0)"""
    L = [(1., 0.), (1., -.045), (.985, -.05), (.985, -.17), (1.05, -.175), (1.05, -.215), (1.035, -.22), (1.035, -.36), (1.10, -.365), (1.10, -.405), (1.085, -.41), (1.16, -1.9)]; P = [(sx * r, sy * r, y) for r, y in L for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; Q = [(0, 1, 2, 3)] + [(4 * i + j, 4 * i + 4 + j, 4 * i + 4 + (j + 1) % 4, 4 * i + (j + 1) % 4) for i in range(len(L) - 1) for j in range(4)]; me = poly('terrace', np.array(P, float), np.array(Q), smooth=False); attr(me, 'part', 'FLOAT', 'POINT', np.full(len(P), 2.)); return me
def lantern():
    P = np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1.3), (0, 0, -1.3)], float); Q = np.array([(0, 1, 4, 4), (1, 2, 4, 4), (2, 3, 4, 4), (3, 0, 4, 4), (1, 0, 5, 5), (2, 1, 5, 5), (3, 2, 5, 5), (0, 3, 5, 5)]); me = bpy.data.meshes.new('lantern'); me.from_pydata(P.tolist(), [], [q[:3].tolist() for q in Q]); attr(me, 'part', 'FLOAT', 'POINT', np.full(6, 7.)); return me
def palaces(R, sh):
    W = np.load(O + 'palace.npz')['rows']; W = W[(W[:, 8] == 0) | ((W[:, 8] == 1) & (sh.k != 4)) | ((W[:, 8] == 2) & (sh.k == 5))]; m = sh.pm = RM.palace()
    for k, g in enumerate((51, 50, 64, 52, None, None)):
        w = W[W[:, 0] == k]
        if not len(w): continue
        o = R.src(f'pal{k}', sh.mesh(g).copy() if g else terrace() if k == 4 else lantern(), m); R.scatter(sh, zup(o) if g else o, w[:, 1:4], R.yaw(w[:, 7]), w[:, [4, 6, 5]] if g is None else w[:, 4:7])
def gold(sh, E, pos, col=(1., .60, .26), r=260.):
    """low sun under the clouds: one huge lamp beside the realm below the deck, the same strength everywhere (constant falloff), so that no cloud stands between it and the land"""
    o = bpy.data.objects.get('gold')
    if o is None:
        l = bpy.data.lights.new('gold', 'POINT'); l.shadow_soft_size = r; l.use_nodes = True; T = l.node_tree; e = [n for n in T.nodes if n.type == 'EMISSION'][0]; q = T.nodes.new('ShaderNodeLightFalloff'); q.inputs[0].default_value = 1.; T.links.new(q.outputs['Constant'], e.inputs['Strength']); o = link(bpy.data.objects.new('gold', l)); o.light_linking.receiver_collection = sh.landcol
    p = np.asarray(pos, float) - sh.org; o.location = (p[0], -p[2], p[1]); o.data.energy = E * 4 * np.pi; o.data.color = col; return o
def bounce(sh, d, E, col, ang=70.):
    o = sh.rig.lamp('bounce', unit(sh.dirv(np.array(d, float))), np.array(col) * E, ang); o.light_linking.receiver_collection = sh.landcol; return o
def under(sh, H=1100., R=7200.):
    """4:3, his own layer: the dark land below him. The lens does not see it, but his armour mirrors it and no light comes up from there (without it the bright haze of the horizon fills him from below like plaster)"""
    o = bpy.data.objects.get('floor')
    if o is None:
        t = RM.NT('rea_floor'); P = t.n('TexCoord').outputs['Object']; n = t.ramp(t.noise(P, .0016, 4, .6), .44, .66); r = t.n('VectorMath', {0: P}, operation='LENGTH').outputs['Value']; e = t.n('Emission', {'Color': t.mix(n, (.020, .034, .034), (.115, .130, .155)), 'Strength': 1.}); m = t.done(t.n('MixShader', {0: t.ramp(r, R * .55, R), 1: e.outputs[0], 2: t.n('BsdfTransparent').outputs[0]}).outputs[0]); m.cycles.emission_sampling = 'NONE'
        a = np.arange(48) / 48 * 2 * np.pi; me = poly('floor', np.r_[np.zeros((1, 3)), np.c_[np.cos(a) * R, np.sin(a) * R, a * 0]], np.array([(0, i + 1, (i + 1) % 48 + 1) for i in range(48)]), smooth=False); me.materials.append(m); o = link(bpy.data.objects.new('floor', me)); nothing(o, cam=False, shadow=False, volume_scatter=False)
    M = m4(sh.fr['sub'][0]['headM']); p = sh.pts(M[None, :3, 3]); p = np.asarray(p, float).reshape(-1, 3)[0]; o.location = (p[0], p[1], p[2] - H); return o
def veils(sh):
    """layers of mist between the far ridges, like washes of ink: soft standing cards, only behind the last shot"""
    r = np.random.default_rng(9); P, U, V, I, S, Q = [], [], [], [], [], []; n = 0
    for i, (z, y0, y1, s) in enumerate(((-12300, -3000, -2050, .55), (-13900, -3000, -1900, .62), (-15800, -3000, -1700, .66), (-18200, -3000, -1450, .72), (-21500, -3000, -1150, .80), (-26000, -3000, -800, .85))):
        w = 26000.; P += [(-w, y0, z), (w, y0, z), (w, y1, z), (-w, y1, z)]; U += [-w, w, w, -w]; V += [0, 0, 1, 1]; I += [i] * 4; S += [s] * 4; Q.append((n, n + 1, n + 2, n + 3)); n += 4
    P = np.array(P, float); me = poly('veils', np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1), np.array(Q), smooth=False); [attr(me, k, 'FLOAT', 'POINT', np.array(x, float)) for k, x in (('bu', U), ('bv', V), ('bi', I), ('bs', S))]; me.materials.append(RM.veil()); import realm as R; o = R.still(link(bpy.data.objects.new('veils', me)), sh); nothing(o, cam=True, glossy=False, diffuse=False, transmission=False, volume_scatter=False, shadow=False); return o
ORG5 = (0., 1901., 0.)
def dome(sh, P):
    """the realm around the last shot as one panorama on a far shell (camera and reflections see it; light and shadow stay as they are)"""
    p = np.array([P['pos'][0], -P['pos'][2], P['pos'][1]]) - np.array([ORG5[0], -ORG5[2], ORG5[1]]); a, e = np.radians(np.linspace(-180, 180, 181)), np.radians(np.linspace(-90, 1.3, 47)); A, E = np.meshgrid(a, e); V = np.stack([np.sin(A) * np.cos(E), np.cos(A) * np.cos(E), np.sin(E)], -1).reshape(-1, 3) * 9e4; i = (np.arange(46)[:, None] * 181 + np.arange(180)).ravel()
    me = poly('dome', V, np.stack([i, i + 1, i + 182, i + 181], 1), smooth=False); me.materials.append(RM.dome(P)); o = link(bpy.data.objects.new('dome', me)); o.location = p; nothing(o, cam=True, glossy=True, diffuse=True, transmission=True, volume_scatter=False, shadow=False); return o