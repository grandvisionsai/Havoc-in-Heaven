"""Static set of the Heavenly Palace: karst towers, vegetation, waterfalls; plus a look-dev viewer (view=<rock name>|g<geo>)"""
import os, sys, math, time, json
from fx import *
import palace_mats as PM, palace_rock as PR
TREE = ROOT + '/out/bl/pal_tree_'; SCAT = ROOT + '/out/bl/pal2_scatter.npz'; FALL = ROOT + '/out/bl/pal2_falls.npz'
def cls(m):
    k = m.get('key'); k = ' '.join(str(q) for q in k) if isinstance(k, list) else str(k); U = m.get('U') or {}
    if 'uMode' in U: return 'stream' if U['uMode'] == 2 else 'silk'                                                         # the streamers were waved by a vertex shader and come out as rods
    for a, b in (('hole(vUU)', 'lid'), ('h=pat(vUU)', 'ding'), ('int id=int(vM.x+.5)', 'kit'), ('hash13(floor(vOP*3', 'leaf'), ('vec3 p=vWP; float ao=vM.y', 'cliff'), ('vM.x<5.?v', 'skylan'), ('vec2 u=vUU; float band', 'ring')):
        if a in k: return b
def nv(sh, i): return sh.g['geos'][sh.objs[i]['geo']]['nv']
CLIFF = {44892, 57327, 17787, 11659, 65207}; ISLE = 10483; ARCH = 3731
def content(sh, i):
    """what export object i is: kit, cliff, isle, leaf, ding, inner, coalbase, coal, lid, core, ring, skylan, silk"""
    c = getattr(sh, 'cont', None) or setattr(sh, 'cont', {}) or sh.cont
    if i in c: return c[i]
    o = sh.objs[i]; k = cls(sh.g['mats'][o['mat']]); d = sh.g['mats'][o['mat']]
    if not o['path'].startswith('palace') or 'spears' in o['path']: k = None
    elif k is None: ks = str(d.get('key')); k = 'coal' if 'fbm(vOP*4.' in ks else 'coalbase' if 'uHeat' in ks else 'core'
    elif k == 'ding': k = 'inner' if o['mat'] == max(q['mat'] for q in sh.objs if cls(sh.g['mats'][q['mat']]) == 'ding') else 'ding'
    elif k == 'cliff': k = 'isle' if nv(sh, i) == ISLE else 'arch' if nv(sh, i) == ARCH else 'cliff'
    c[i] = k; return k
def material(sh, i):
    k = content(sh, i)
    if k is None: return None
    if k == 'kit': return PM.mk('stone', PM.stone)
    return {'ding': lambda: PM.mk('ding', PM.ding), 'inner': lambda: PM.mk('inner', PM.ding_inner), 'coal': lambda: PM.mk('coal', PM.coal), 'coalbase': lambda: PM.mk('coal', PM.coal), 'lid': lambda: PM.mk('lid', PM.lidmat), 'core': lambda: PM.mk('core', PM.ember_core), 'ring': lambda: PM.mk('ring', PM.ringgold), 'skylan': lambda: PM.mk('skylan', PM.skylantern), 'silk': lambda: PM.mk('silk', PM.silk)}.get(k, lambda: PM.mk('rockx', PM.rock, 'pal_rockx', ao='aM'))()
METAL = {2, 9, 16, 20, 21}; FLAMES = True
def wicks(me, I, L):
    """flames of the stone lamps: glowing bodies of revolution (part 10) with a broad foot and a point on top become slot 110 (palace_mats.flame) and get fl = height 0..1, 1/size, seed; pearls and rings keep the plain glow"""
    if not FLAMES or not (I == 10).any(): return I
    n = len(me.vertices); P = np.empty(n * 3, F4); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); V, Q = np.unique(L.reshape(-1, 3)[I == 10], return_inverse=True); Q = Q.reshape(-1, 3); P = P[V]; b = np.arange(len(V))
    while True:
        c = b.copy(); np.minimum.at(c, Q.ravel(), np.repeat(b[Q].min(1), 3)); c = c[c]
        if (c == b).all(): break
        b = c
    _, b = np.unique(b, return_inverse=True); m = b.max() + 1; lo, hi = np.full((m, 3), 1e9), np.full((m, 3), -1e9); np.minimum.at(lo, b, P); np.maximum.at(hi, b, P); s = hi - lo; h = (P[:, 1] - lo[b, 1]) / np.maximum(s[b, 1], 1e-6); r = np.hypot(P[:, 0] - (lo[b, 0] + hi[b, 0]) / 2, P[:, 2] - (lo[b, 2] + hi[b, 2]) / 2); top, foot, wide = np.zeros(m), np.zeros(m), np.zeros(m); np.maximum.at(top, b, np.where(h > .999, r, 0)); np.maximum.at(foot, b, np.where(h < .001, r, 0)); np.maximum.at(wide, b, r); ok = (top < .02 * s[:, 1]) & (foot > .5 * wide) & (s[:, 1] > 1.7 * wide)
    if not ok.any(): return I
    fl = np.zeros((n, 3), F4); fl[V] = np.c_[h, 1 / np.maximum(s[b, 1], 1e-6), b * .618 % 1]; attr(me, 'fl', 'FLOAT_VECTOR', 'POINT', fl); I = I.copy(); I[np.flatnonzero(I == 10)[ok[b[Q[:, 0]]]]] = 110; return I
def cavity(nm, P, T, it=6):
    """signed relief per vertex, + on ridges, - in recesses, relative to the local mesh size; welded, high-passed so plain boxes stay neutral; cached"""
    f = f'{ROOT}/out/bl/pal_cav_{nm}.npy'
    if os.path.exists(f): return np.load(f).astype(F4)
    _, u, v = np.unique(np.round(P / 1e-3).astype(np.int64), axis=0, return_index=True, return_inverse=True); v = v.ravel(); X0 = P[u].astype(np.float64); Q = v[T]; n = len(u); E = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]]); dg = np.maximum(np.bincount(E[:, 0], minlength=n), 1); mean = lambda q: np.stack([np.bincount(E[:, 0], q[E[:, 1], k], n) for k in range(q.shape[1])], 1) / dg[:, None]
    e = X0[Q]; fn = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]); N = np.stack([np.bincount(Q.ravel(), np.repeat(fn[:, k], 3), n) for k in range(3)], 1); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); L = np.bincount(E[:, 0], np.linalg.norm(X0[E[:, 0]] - X0[E[:, 1]], axis=1), n) / dg; X = X0.copy()
    for _ in range(it): X = mean(X)
    c = ((X0 - X) * N).sum(1) / np.maximum(L, 1e-6); c = np.clip(c - .7 * mean(c[:, None])[:, 0], -1, 1)[v].astype(np.float16); np.save(f, c); return c.astype(F4)
PILL = {3745, 12779}; ROAD = ROOT + '/out/bl/pal2_road.npz'; PAV, BASE = (7778, 3741), 471051
def dress(sh, i, o):
    """split a kit mesh into material slots by its part ids"""
    if content(sh, i) != 'kit': return
    s = bpy.data.objects.get(f'src{i}') or o; me = s.data
    if me.get('dressed'): return
    if nv(sh, i) == BASE and os.path.exists(ROAD) and len(me.vertices) == BASE: zr = np.load(ROAD); c = zr['cut']; p = np.empty(BASE * 3, F4); me.vertices.foreach_get('co', p); p = p.reshape(-1, 3); p[zr['bi']] = zr['bp']; p[c] = (0, -3000, 0); me.vertices.foreach_set('co', p.ravel())      # the blueprint's cliff stairs
    n = len(me.vertices); a = np.empty(n * 3, F4); me.attributes['aM'].data.foreach_get('vector', a); L = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', L); I = np.rint(a[::3]).astype(int)[L[::3]]; I = wicks(me, I, L); U = np.unique(I); d = sh.g['mats'][sh.objs[i]['mat']]; me.materials.clear(); [me.materials.append(PM.by_id(int(q), d)) for q in U]; me.polygons.foreach_set('material_index', np.searchsorted(U, I).astype(np.int32)); me['dressed'] = 1; METAL & set(U.tolist()) and bake(sh, i, me); me.update()
def bake(sh, i, me):
    n = len(me.vertices); P = np.empty(n * 3, F4); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); T = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', T); attr(me, 'cav', 'FLOAT', 'POINT', cavity('%d_%d_%d' % (n, len(T), int(abs(float(P.sum(dtype=np.float64))) * 10) % 10 ** 8), P, T.reshape(-1, 3)))
def wave(sh, t):
    """wind in the hung silks: long folds running down the cloth, stronger towards the free hem (same motion the blueprint gave them)"""
    for i, o in sh.ob.items():
        if content(sh, i) != 'silk': continue
        me = (bpy.data.objects.get(f'src{i}') or o).data; n = len(me.vertices); R0 = sh.rest.get(me.name)
        if R0 is None: p = np.empty(n * 3, F4); me.vertices.foreach_get('co', p); A = sh.geo(sh.objs[i]['geo'])[0]; v = np.empty(len(me.loops) * 2, F4); me.uv_layers['uv'].data.foreach_get('uv', v); L = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', L); uv = np.zeros((n, 2), F4); uv[L] = v.reshape(-1, 2); R0 = sh.rest[me.name] = (p.reshape(-1, 3).copy(), uv)
        P, uv = R0; H = np.ptp(P[:, 1]); q = P.copy(); k = 1 - uv[:, 1]; w = t * 3.1 + i; a = H * .042 * (.10 + k); q[:, 2] += a * (np.sin(w - k * 8.5 + uv[:, 0] * 1.6) + .38 * np.sin(w * 1.63 - k * 17 + uv[:, 0] * 3.1) + .22 * np.sin(w * 2.3 - k * 6 + uv[:, 0] * 9.)) + H * .05 * k * k; q[:, 0] += H * .012 * k * np.sin(w * .6 - k * 3); me.vertices.foreach_set('co', q.ravel()); 'custom_normal' in me.attributes and me.attributes.remove(me.attributes['custom_normal']); me.update()
def skip(sh, r):
    i = r.setdefault('_i', sh.objs.index(r)) if '_i' not in r else r['_i']; return content(sh, i) in ('cliff', 'leaf', 'isle', 'stream', 'arch') or pillar(sh, i) or (nv(sh, i) in PAV and content(sh, i) == 'kit' and os.path.exists(ROAD))
def pillar(sh, i): return nv(sh, i) in PILL and content(sh, i) == 'kit' and any(q['nv'] == 12779 for q in sh.g['geos'])
def pillars(sh):
    """the export swaps its dragon columns between two levels of detail in blocks, which strobes: place every column once, always with the detailed mesh"""
    G = [k for k, q in enumerate(sh.g['geos']) if q['nv'] == 12779]; L = [k for k, q in enumerate(sh.g['geos']) if q['nv'] == 3745]; n = 0
    for a, hi in enumerate(G):
        I = [i for i, o in enumerate(sh.objs) if o['geo'] in (hi, L[a] if a < len(L) else -1) and pillar(sh, i)]; M = {}
        for f in sh.frames:
            for i in I:
                q = f['sub'][0]['inst'].get(str(i))
                if q:
                    for m in sh.sa(q['m']).reshape(-1, 4, 4): M[tuple(np.round(m[3, :3], 1))] = m.copy()
        if not M: continue
        src = [i for i, o in enumerate(sh.objs) if o['geo'] == hi]; j = src[0] if src else I[0]; m = np.array(list(M.values())); n += len(m); hung(sh, f'pill{a}', j, hi, m)
    print('note pillars', n, flush=True)
def rockmesh(nm, mat):
    z = np.load(PR.OUT + nm + '.npz'); me = poly('R_' + nm, z['P'], z['Q'], None); attr(me, 'ao', 'FLOAT', 'POINT', z['ao'].astype(F4)); mat and me.materials.append(mat); return me
def roads(sh):
    """timber galleries on the cliffs and the pavilions that hang there (palace_road.py)"""
    if not os.path.exists(ROAD): return
    z = np.load(ROAD); me = poly('ROAD', z['P'], z['Q'], smooth=False); I = np.repeat(z['I'], 4); a = np.zeros((len(z['P']), 3), F4); a[z['Q'].ravel(), 0] = I; a[:, 1] = .85; attr(me, 'aM', 'FLOAT_VECTOR', 'POINT', a); attr(me, 'rest', 'FLOAT_VECTOR', 'POINT', z['P']); K = np.unique(z['I']); [me.materials.append(PM.by_id(int(k), {'U': {'uGlowK': 3}})) for k in K]; me.polygons.foreach_set('material_index', np.searchsorted(K, z['I']).astype(np.int32)); me.update(); o = link(bpy.data.objects.new('ROAD', me)); o.parent = sh.world
    for v in PAV:
        i = [i for i, q in enumerate(sh.objs) if nv(sh, i) == v and content(sh, i) == 'kit']
        if i: hung(sh, f'pav{v}', i[0], sh.objs[i[0]]['geo'], z[f'pav{v}'])
def hung(sh, nm, i, geo, m): me = sh.mesh(geo).copy(); o = link(bpy.data.objects.new(nm + '_', me)); dress(sh, i, o); cloudof(sh, nm, me, m[:, 3, :3], np.arctan2(-m[:, 0, 2], m[:, 0, 0]), np.linalg.norm(m[:, 1, :3], axis=1)); bpy.data.objects.remove(o)
LIB = ROOT + '/out/bl/pal2_rocks.blend'
def baked():
    f = [PR.OUT + k + '.npz' for k in PR.spec()]; return os.path.exists(LIB) and os.path.getmtime(LIB) > max(os.path.getmtime(q) for q in f if os.path.exists(q))
def bakelib():
    """all towers as ready Blender meshes in one library: loads in a second or two instead of ten"""
    M = {rockmesh(k, None) for k in PR.spec() if os.path.exists(PR.OUT + k + '.npz')}; bpy.data.libraries.write(LIB + '.tmp', M, compress=False); os.replace(LIB + '.tmp', LIB)
def rocks(names, mat):
    if not baked(): return {k: rockmesh(k, mat) for k in names}
    with bpy.data.libraries.load(LIB, link=False) as (a, b): b.meshes = ['R_' + k for k in names]
    R = dict(zip(names, b.meshes)); [(m.materials.clear(), m.materials.append(mat)) for m in R.values()]; return R
def seen(sh, S, names):
    """towers that enter the picture in this shot, or stand near enough to matter for shadow and reflection"""
    C = []
    for f in sh.frames[::5] + sh.frames[-1:]: c = f['sub'][0]['cam']; p, t = np.array(c['pos'], float), np.array(c['target'], float); C.append((p, t - p, math.radians(c['fov'])))
    out = []
    for k in names:
        a, X, Z, _ = S[k]; q = np.array(a['cols'], float); R = float((np.hypot(q[:, 0], q[:, 1]) + q[:, 2] * 1.15).max())
        for p, v, fv in C:
            d = np.array([X - p[0], Z - p[2]]); L = max(np.hypot(*d), 1.); h = math.hypot(v[0], v[2]); w = math.degrees(math.atan(math.tan(fv / 2) * 16 / 9)) + 14 + abs(math.degrees(math.atan2(v[1], h))) * .5; an = abs((math.degrees(math.atan2(d[0], -d[1]) - math.atan2(v[0], -v[2])) + 180) % 360 - 180)
            if L < R + 700 or an - math.degrees(math.asin(min(R / L, 1.))) < w: out.append(k); break
    return out
def setup(sh, opt):
    if sh.view:
        v = sh.view; me = rockmesh(v, PM.rock()) if v[0] != 'g' or v[1:] in ('0r', '1r') else None
        if me is None: i = [i for i, o in enumerate(sh.objs) if o['geo'] == int(v[1:])][0]; me = sh.mesh(sh.objs[i]['geo']).copy(); me.materials.clear(); me.materials.append(material(sh, i) or sh.material(i)); sh.vo = link(bpy.data.objects.new('view', me)); dress(sh, i, sh.vo)
        else: sh.vo = link(bpy.data.objects.new('view', me))
        P = np.empty(len(me.vertices) * 3, F4); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); sh.vb = (P.min(0) + P.max(0)) / 2, np.linalg.norm(P.max(0) - P.min(0)) / 2; return
    T0 = time.time(); mat = PM.rock(); S = PR.spec(); ok = [k for k in S if os.path.exists(PR.OUT + k + '.npz')]; len(ok) < len(S) and print('note towers missing:', len(S) - len(ok)); see = seen(sh, S, [k for k in ok if k[0] != 'i']); RM = rocks(see + [k for k in ok if k[0] == 'i'], mat)
    for j, (x, y, z, q) in enumerate(ISL):
        if f'i{j % 3}' in ok: o = bpy.data.objects.get(f'IS{j % 3}'); me = RM[f'i{j % 3}']; n = link(bpy.data.objects.new(f'IS{j % 3}' if o is None else f'ISc{j}', me)); n.location = (x, y, z); n.rotation_euler = (0, j * 2.1, 0); n.scale = (q / 80,) * 3; n.parent = sh.world
    ok = [k for k in ok if k[0] != 'i']
    for nm in see: a, x, z, ry = S[nm]; o = link(bpy.data.objects.new('R_' + nm, RM[nm])); o.location = (x, 0, z); o.parent = sh.world
    pillars(sh); roads(sh); t1 = time.time(); float(opt.get('trees', 1)) and plants(sh, S, ok); t2 = time.time(); float(opt.get('falls', 1)) and falls(sh, S, ok); print('note set: %d towers, rock %.1f plants %.1f falls %.1f' % (len(see), t1 - T0, t2 - t1, time.time() - t2), flush=True)
# ------------------------------------------------------------------------------------------------ vegetation
KIND = ('pine0', 'pine1', 'pine2', 'pinef', 'shrub0', 'shrub1', 'leaf0')
def seat(nm, a):
    """x, z, radius and height of the terrace that carries a building: keep it clear"""
    c = a['cols'][0]; return c[0], c[1], {'c': c[2] * .86, 'n': c[2] * .80, 'f': 185., 'g': 60.}.get(nm[0], 0.), c[3] - 34
def scatter(S, ok):
    """trees where soil can lie, shrubs on ledges, bent pines out of the cracks; (kind, x, y, z, yaw, scale)"""
    r = np.random.default_rng(8); R = []
    for nm in ok:
        z = np.load(PR.OUT + nm + '.npz'); P, Q = z['P'], z['Q']; e = P[Q]; n = np.cross(e[:, 2] - e[:, 0], e[:, 3] - e[:, 1]); A = np.linalg.norm(n, axis=1) / 2; n = z['N'].astype(F4)[Q].mean(1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6); c = e.mean(1); ao = z['ao'].astype(F4)[Q].mean(1); a, X, Z, _ = S[nm]; far = nm[0] == 'f' or nm == 'cit' or min(math.hypot(X, Z - q) for q in range(-1700, 5000, 100)) > 1150; k = 3.0 if far else 1.6; sx, sz, sr, sy = seat(nm, a); free = (np.hypot(c[:, 0] - sx, c[:, 2] - sz) > sr) | (c[:, 1] < sy); hi = ss(20, 170, c[:, 1]) * free
        for w, dens, kinds, smin, smax in ((ss(.50, .82, n[:, 1]) * ss(.10, .35, ao), 1 / 26. if far else 1 / 13., (3,) if far else (0, 1, 3, 3, 6), .62, 1.35), (ss(.30, .62, n[:, 1]) * ss(.05, .25, ao), 0. if far else 1 / 16., (4, 5), .8, 2.1), (ss(.02, .22, n[:, 1]) * ss(.62, .3, n[:, 1]) * ss(.45, .75, ao), 0. if far else 1 / 260., (2,), .6, 1.15)):
            p = A * w * hi * dens / k ** 2; m = r.random(len(p)) < p; q = c[m]; j = len(q)
            if j: K = np.asarray(kinds)[r.integers(0, len(kinds), j)]; yaw = np.where(K == 2, np.arctan2(-n[m, 2], n[m, 0]), r.random(j) * 6.283); R.append(np.c_[K, q + [X, 0, Z], yaw, k * r.uniform(smin, smax, j) * np.where(ao[m] < .4, .8, 1.)])
    R = np.concatenate(R).astype(F4); np.savez(SCAT, R=R, n=len(ok), v=4); return R
def treemesh(nm, mat):
    z = np.load(TREE + nm + '.npz'); me = poly('T_' + nm, z['P'], z['Q'], None); [attr(me, a, 'FLOAT', 'POINT', z[b]) for a, b in (('part', 'k'), ('tone', 'tn'))]; attr(me, 'rest', 'FLOAT_VECTOR', 'POINT', z['P']); me.materials.append(mat); return me
def cloudof(sh, nm, me, P, yaw, sc):
    """instances of mesh me at film points P"""
    src = link(bpy.data.objects.new('TS_' + nm, me)); src.hide_render = True; pm = bpy.data.meshes.new('TP_' + nm); pm.vertices.add(len(P)); pm.vertices.foreach_set('co', np.asarray(P, F4).ravel()); attr(pm, 'q', 'QUATERNION', 'POINT', np.c_[np.cos(yaw / 2), np.zeros(len(P)), np.sin(yaw / 2), np.zeros(len(P))]); attr(pm, 's', 'FLOAT_VECTOR', 'POINT', np.repeat(np.asarray(sc)[:, None], 3, 1)); o = link(bpy.data.objects.new('TI_' + nm, pm)); mod(o, instgroup(src)); o.parent = sh.world; return o
def exported(sh, nvs):
    """every matrix the export ever used for foliage of the given vertex counts"""
    M = {}
    for i in range(len(sh.objs)):
        if content(sh, i) == 'leaf' and nv(sh, i) in nvs:
            g = sh.g['geos'][sh.objs[i]['geo']]['a']['position']; top = float(sh.ga(g).reshape(-1, 3)[:, 1].max())
            for f in sh.frames[::12] + sh.frames[-1:]:
                q = f['sub'][0]['inst'].get(str(i))
                if q:
                    for m in sh.sa(q['m']).reshape(-1, 4, 4): M[tuple(np.round(m[3, :3], 1))] = (m.T, top * np.linalg.norm(m[1, :3]))
    return np.array([q[0] for q in M.values()]).reshape(-1, 4, 4), np.array([q[1] for q in M.values()])
ISL = [(-560, 800, 2700, 60), (610, 860, 2850, 44), (-800, 900, 1500, 74), (800, 830, 1750, 52), (-1150, 1080, 250, 96), (1130, 1040, 100, 78), (-1420, 1420, -900, 110), (-760, 1200, 1450, 82), (900, 1180, 950, 90), (-1750, 1500, 2900, 104), (1950, 1330, 2400, 120), (560, 600, 3700, 24)]
def plants(sh, S, ok):
    z = np.load(SCAT) if os.path.exists(SCAT) else None; R = z['R'] if z is not None and int(z['n']) == len(ok) and 'v' in z and int(z['v']) == 4 else scatter(S, ok); g, b = PM.foliage(), PM.foliage(True); cnt = []
    for k, nm in enumerate(KIND): q = R[R[:, 0] == k]; cnt.append(len(q)); len(q) and cloudof(sh, nm, treemesh(nm, g), q[:, 1:4], q[:, 4], q[:, 5])
    M, h = exported(sh, {1388, 592}); I = np.array(ISL, float)
    if len(M): d = np.linalg.norm(M[:, None, :3, 3] - I[None, :, :3], axis=2) / I[None, :, 3]; M = M[(d < 1.3).any(1)]; len(M) and cloudof(sh, 'isle', treemesh('pinef', g), M[:, :3, 3] - [0, .3, 0], np.arange(len(M)) * 2.4, .55 + .5 * (np.arange(len(M)) * .618 % 1))
    M, h = exported(sh, {13172, 9572, 3292}); r = np.random.default_rng(4); K = r.integers(0, 3, len(M))
    for j, nm in enumerate(('plum0', 'plum1', 'plumn')): m = M[K == j]; len(m) and cloudof(sh, 'b' + nm, treemesh(nm, b), m[:, :3, 3], r.random(len(m)) * 6.28, h[K == j] / 7.)
    print('note plants', cnt, 'blossom', len(M), flush=True)
# ------------------------------------------------------------------------------------------------ waterfalls
def fallmesh(S, ok, nu=20, nv_=130):
    """curtains that leave a summit facing the approach and slide down the real rock: at every height the water lies just outside the stone, never moving back in"""
    r = np.random.default_rng(12); V, A = [], []
    for nm in ok:
        a, X, Z, _ = S[nm]
        if nm[0] not in 'cg' or not a['top']: continue
        t = PR.Tower(nm, **a); to = np.array([-X * 1.0, 0, 2600 - Z + 700.]); to /= np.linalg.norm(to); L = [q for q in a['top'] if q[4] == 0 and np.dot([q[0], q[2]], to[[0, 2]]) > 0]; L.sort(key=lambda q: -q[1] * (.6 + np.dot([q[0], q[2]], to[[0, 2]]) / 500.))
        for q in L[:2 if nm[0] == 'g' else 3 if a['H'] > 800 else 2]:
            n = np.array([q[0], 0, q[2]]) / max(math.hypot(q[0], q[2]), 1) * .55 + to * .6; n /= np.linalg.norm(n); u = np.array([-n[2], 0, n[0]]); w = float(np.clip(q[3] * r.uniform(.11, .24), 5., 17.)); y0 = q[1] - q[3] * .12; y = np.linspace(y0, 10, nv_); U_ = np.linspace(-1, 1, nu); s = np.arange(0, q[3] * 2.6, 2.2); G = np.array([q[0], 0, q[2]]) + (u * w)[None, None] * U_[None, :, None] * (1 + .9 * ((y0 - y) / max(y0, 1))[:, None, None]); X3 = G[:, :, None] + n * s[None, None, :, None]; X3 = np.broadcast_to(X3, (nv_, nu, len(s), 3)).copy(); X3[..., 1] = y[:, None, None]; d = t([X3[..., i].ravel().astype(F4) for i in range(3)]).reshape(nv_, nu, len(s)); last = np.where((d < 1.4).any(2), len(s) - 1 - np.argmax((d < 1.4)[:, :, ::-1], 2), 0); sf = (last + 1) * 2.2; k = np.ones(7) / 7; sf = np.apply_along_axis(lambda z: np.convolve(np.pad(z, 3, 'edge'), k, 'valid'), 1, sf); s1 = np.maximum.accumulate(sf, 0); fr_ = s1 - sf
            for off, wk in ((0., 1.), (1.8, .78), (4.2, .5)):          # three sheets with their own threads: the fall has depth
                s2 = np.maximum(s1 + off * .4, s1[:1] + (1.5 + .22 * off) * np.sqrt(np.maximum(y0 - y, 0))[:, None] - 1.2 * U_[None] ** 2) + off * .5; sh_ = r.uniform(-.35, .35) * (1 - wk) * w; P = np.array([q[0], 0, q[2]]) + (u * w * wk)[None, None] * U_[None, :, None] * (1 + .9 * ((y0 - y) / max(y0, 1))[:, None, None]) + u * sh_ + n * s2[..., None]; P[..., 1] = y[:, None] + 1.; V.append(P + [X, 0, Z]); A.append(np.stack([np.broadcast_to(U_, (nv_, nu)), np.broadcast_to((y0 - y)[:, None], (nv_, nu)), np.clip(1 - (s2 - sf) / 6, 0, 1), np.full((nv_, nu), w * wk)], -1))
    V, A = np.array(V, F4), np.array(A, F4); np.savez(FALL, V=V, A=A, n=len(ok)); return V, A
def freefall(o, out, w, y1, throw, spread=1.5, nu=20, nv_=130):
    """water leaping clear of a wall: parabola from the lip o in direction out"""
    out = np.array([out[0], 0., out[1]]); out /= np.linalg.norm(out); side = np.array([-out[2], 0, out[0]]); U_ = np.linspace(-1, 1, nu); q = np.linspace(0, 1, nv_) ** 1.5; P = np.asarray(o, float) + out * (throw * np.sqrt(q) + .6)[:, None, None] + side * (U_[None] * w / 2 * (1 + (spread - 1) * q)[:, None])[..., None]; P[..., 1] = (o[1] - (o[1] - y1) * q)[:, None] - 1.2 * U_[None] ** 2; return P, np.stack([np.broadcast_to(U_, (nv_, nu)), np.broadcast_to(((o[1] - y1) * q)[:, None], (nv_, nu)), np.full((nv_, nu), .4), np.full((nv_, nu), w / 2)], -1)
def builtfalls():
    """cloud-falls the architects led out of walls and terraces: Southern Gate, colonnade edge"""
    L = []
    for s in (-1, 1):
        L += [((s * x, y, -1692), (0, -1), w, -140, 30, 1.9) for x, w, y in ((158, 26, 134), (191, 36, 208), (230, 26, 134))] + [((s * x, y, -1600 + z - 6), (0, -1), w, -140, 34, 1.7) for x, y, w, z in ((375, 250, 44, -33), (490, 250, 40, -33), (630, 250, 48, -33), (284, 330, 30, -58))]
    L += [(((1 if k % 2 else -1) * 44, 289, 1980 - k * 117), (1 if k % 2 else -1, 0), 30, -140, 22, 1.5) for k in range(10)]; R = [freefall(*q) for q in L]; return np.array([q[0] for q in R], F4), np.array([q[1] for q in R], F4)
def falls(sh, S, ok):
    z = np.load(FALL) if os.path.exists(FALL) else None; V, A = (z['V'], z['A']) if z is not None and int(z['n']) == len(ok) else fallmesh(S, ok); V2, A2 = builtfalls(); V, A = np.concatenate([V, V2]), np.concatenate([A, A2]); m, a, b = V.shape[:3]; i = (np.arange(m)[:, None, None] * a * b + np.arange(a - 1)[None, :, None] * b + np.arange(b - 1)[None, None]).ravel(); me = poly('FALLS', V.reshape(-1, 3), np.stack([i, i + 1, i + b + 1, i + b], 1)); C = A.reshape(-1, 4); attr(me, 'fu', 'FLOAT_VECTOR', 'POINT', C[:, :3]); attr(me, 'fw', 'FLOAT', 'POINT', C[:, 3]); attr(me, 'fs', 'FLOAT', 'POINT', np.repeat(np.arange(m) * .37 % 1, a * b)); me.materials.append(PM.water()); o = link(bpy.data.objects.new('FALLS', me)); o.parent = sh.world; o.visible_shadow = False; print('note falls', m, flush=True)
def frame(sh, fr, opt):
    sh.rest = getattr(sh, 'rest', None) or {}; sh.view or wave(sh, fr['t'])
    if sh.view:
        C = sh.camM; c, r = sh.vb; f = float(opt.get('vz', 2.2)); a = math.radians(float(opt.get('va', 30))); R = np.eye(4); R[:3, :3] = [[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]; T0 = np.eye(4); T0[:3, 3] = -c - np.array([0, float(opt.get('vy', 0)) * r, 0]); A = np.eye(4); A[:3, 3] = C[:3, 3] - C[:3, 2] * r * f; key(sh.vo, A @ YZ @ R @ T0); return
    done = getattr(sh, 'dressed', None) or setattr(sh, 'dressed', set()) or sh.dressed
    for i, o in sh.ob.items():
        if i in done: continue
        dress(sh, i, o); done.add(i)
        if content(sh, i) in ('ding', 'lid'): s = bpy.data.objects.get(f'src{i}') or o; 'cav' in s.data.attributes or bake(sh, i, s.data)
