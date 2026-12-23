"""Rebuilds any frame of the film in Blender from the motion export (out/bl/film). One Shot object per process; call shot.frame(i) then render.
Blender frame 1 = shutter opens, frame 2 = shutter closes. World = three.js space (y up, metres) carried by an empty; the hero sits near the origin."""
import bpy, json, os, math, glob, time, numpy as np
from mathutils import Matrix, Vector
from wkload import NT, ROOT, gpu, render_setup, area
YZ = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], np.float64)
D = ROOT + '/out/bl/film/'
def m4(e): return np.asarray(e, np.float64).reshape(4, 4).T
def link(o): bpy.context.scene.collection.objects.link(o); return o
def trs(M):
    """n×4×4 → location, quaternion (wxyz), scale; mirrored matrices get a negative x scale"""
    M = np.asarray(M, np.float64).reshape(-1, 4, 4); s = np.linalg.norm(M[:, :3, :3], axis=1); neg = np.linalg.det(M[:, :3, :3]) < 0; s[neg, 0] *= -1; R = M[:, :3, :3] / np.where(np.abs(s) < 1e-12, 1e-12, s)[:, None, :]; t = np.einsum('nii->n', R); K = np.zeros((len(M), 4, 4))
    a, b, c, d, e, f, g, h, i = [R[:, j // 3, j % 3] for j in range(9)]; K[:, 0, 0] = a - e - i; K[:, 1, 1] = e - a - i; K[:, 2, 2] = i - a - e; K[:, 3, 3] = t; K[:, 0, 1] = K[:, 1, 0] = b + d; K[:, 0, 2] = K[:, 2, 0] = c + g; K[:, 1, 2] = K[:, 2, 1] = f + h; K[:, 0, 3] = K[:, 3, 0] = h - f; K[:, 1, 3] = K[:, 3, 1] = c - g; K[:, 2, 3] = K[:, 3, 2] = d - b; w, v = np.linalg.eigh(K / 3); q = v[:, :, 3][:, [3, 0, 1, 2]]; q[q[:, 0] < 0] *= -1; return M[:, :3, 3], q, s
def attr(me, nm, ty, dom, v):
    a = me.attributes.get(nm); a and me.attributes.remove(a); a = me.attributes.new(nm, ty, dom); a.data.foreach_set({'FLOAT': 'value', 'FLOAT_COLOR': 'color', 'QUATERNION': 'value', 'INT': 'value'}.get(ty, 'vector'), np.ascontiguousarray(v, np.int32 if ty == 'INT' else np.float32).ravel()); return a
def poly(nm, P, T, N=None, smooth=True):
    P = np.asarray(P, np.float32); T = np.asarray(T, np.int32); k = T.shape[1]; me = bpy.data.meshes.new(nm); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.ravel()); me.loops.add(T.size); me.loops.foreach_set('vertex_index', T.ravel()); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, T.size, k, np.int32)); me.polygons.foreach_set('use_smooth', np.full(len(T), smooth)); me.update(calc_edges=True)
    if N is not None:
        n = np.asarray(N, np.float32); l = np.linalg.norm(n, axis=1, keepdims=True); n = np.where(l > 1e-6, n / np.maximum(l, 1e-9), [0, 0, 1]).astype(np.float32); me.normals_split_custom_set_from_vertices(n)
    return me
# ---- node groups: motion from a velocity attribute, instancing from loc/quat/scale attributes
def gn(nm):
    g = bpy.data.node_groups.get(nm)
    if g: return g, None
    g = bpy.data.node_groups.new(nm, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); return g, (lambda ty, **k: (lambda n: ([setattr(n, a, v) for a, v in k.items()], n)[1])(g.nodes.new(ty)))
def named(g, N, nm, ty): n = N('GeometryNodeInputNamedAttribute', data_type=ty); n.inputs['Name'].default_value = nm; return n.outputs['Attribute']
def velgroup():
    g, N = gn('velocity')
    if N: i, o, sp, st, sb, mu = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeSetPosition'), N('GeometryNodeInputSceneTime'), N('ShaderNodeMath', operation='SUBTRACT'), N('ShaderNodeVectorMath', operation='SCALE'); sb.inputs[1].default_value = 1; L = g.links.new; L(st.outputs['Frame'], sb.inputs[0]); L(named(g, N, 'vel', 'FLOAT_VECTOR'), mu.inputs[0]); L(sb.outputs[0], mu.inputs['Scale']); L(mu.outputs[0], sp.inputs['Offset']); L(i.outputs[0], sp.inputs[0]); L(sp.outputs[0], o.inputs[0])
    return g
def instgroup(ob, vel=False):
    nm = 'inst_' + ob.name; g, N = gn(nm); i, o, ip, oi = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeInstanceOnPoints'), N('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = ob; L = g.links.new; L(oi.outputs['Geometry'], ip.inputs['Instance']); L(named(g, N, 'q', 'QUATERNION'), ip.inputs['Rotation']); L(named(g, N, 's', 'FLOAT_VECTOR'), ip.inputs['Scale']); L(i.outputs[0], ip.inputs['Points']); L(ip.outputs[0], o.inputs[0]); return g
def ptsgroup(mat):
    nm = 'pts_' + mat.name; g, N = gn(nm)
    if N: i, o, mp, sm = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeMeshToPoints'), N('GeometryNodeSetMaterial'); L = g.links.new; L(i.outputs[0], mp.inputs['Mesh']); L(named(g, N, 'r', 'FLOAT'), mp.inputs['Radius']); L(mp.outputs[0], sm.inputs[0]); sm.inputs['Material'].default_value = mat; L(sm.outputs[0], o.inputs[0])
    return g
def mod(o, g): m = o.modifiers.new(g.name, 'NODES'); m.node_group = g; return m
def key(o, A, B=None):
    """object matrix at both ends of the shutter (float64 4×4, final Blender space)"""
    o.rotation_mode = 'QUATERNION'; q0 = None
    for f, M in ((1, A), (2, A if B is None else B)):
        l, q, s = trs(M); q = q[0]; q = -q if q0 is not None and (q * q0).sum() < 0 else q; q0 = q; o.location, o.rotation_quaternion, o.scale = l[0], q, s[0]
        for ch in ('location', 'rotation_quaternion', 'scale'): o.keyframe_insert(ch, frame=f)
def follow(A, B, hero=None):
    """way of every instance while the shutter is open. hero = his own way: spears are numbered anew whenever one appears, so each looks for itself among its neighbours (it flies along its own axis)"""
    a, b = A[:, :3, 3], B[:, :3, 3]; n = len(A); on = np.abs(np.linalg.det(A[:, :3, :3])) > 1e-15; ob = np.abs(np.linalg.det(B[:, :3, :3])) > 1e-15
    if hero is None: v = b - a; v[~ob | (np.linalg.norm(v, axis=1) > 3 * np.maximum(1, np.linalg.norm(A[:, :3, 0], axis=1)))] = 0; return v
    ax = A[:, :3, 2] / np.maximum(np.linalg.norm(A[:, :3, 2], axis=1), 1e-9)[:, None]; best = np.full(n, 1e9); v = np.tile(hero, (n, 1))
    for k in range(-6, 7):
        j = np.arange(n) + k; g = (j >= 0) & (j < n); j = np.clip(j, 0, n - 1); w = b[j] - a; u = w - hero; al = (u * ax).sum(1); c = np.linalg.norm(u - al[:, None] * ax, axis=1) + np.maximum(-al, 0) + .3 * np.maximum(al - 4, 0) + 1e6 * ~(g & ob[j] & (np.linalg.norm(u, axis=1) < 9)); t = c < best - 1e-6; best[t] = c[t]; v[t] = w[t]
    v[best > 1.] = hero; return v
class Shot:
    """assets of one act + the motion of one shot"""
    def __init__(s, act, shot, mats=None, only=None):
        T = time.time(); bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; s.act, s.k = act, shot; V3 = os.environ.get('FILM'); D = ROOT + f'/out/bl/{V3}/' if V3 else ROOT + '/out/bl/film2/' if os.path.exists(f'{ROOT}/out/bl/film2/a{act}.ok') else ROOT + '/out/bl/film/'; act, shot = {3: (2, shot + 6)}.get(act, (act, shot)) if V3 else (act, shot); s.g = json.load(open(f'{D}a{act}_geo.json')); s.gb = b''.join(open(f'{D}a{act}_geo.bin.{i}', 'rb').read() for i in range(len(glob.glob(f'{D}a{act}_geo.bin.*')))); s.d = json.load(open(f'{D}a{act}_s{shot}.json')); s.b = np.memmap(f'{D}a{act}_s{shot}.bin', np.uint8, 'r'); s.mend(f'{D}a{act}_s{shot}_kilt.npz'); s.frames = s.d['frames']; s.objs = s.d['objs']; s.take = s.frames if not V3 else __import__('v3').take(D, f'a{act}', {1: 4, 2: 11, 4: 6}[act], s.frames, shot); s.mc, s.ob, s.matf, s.only = {}, {}, mats or (lambda f, i: None), only; s.tmp = []; s.world = link(bpy.data.objects.new('WORLD', None)); s.org = np.zeros(3); s.mcache = {}; print('shot', act, shot, 'frames', len(s.frames), 'load', round(time.time() - T, 1))
    def mend(s, f):
        """corrected cloth from its own small file: K[frame, shutter end, point, xyz]"""
        if not os.path.exists(f): return
        z = np.load(f); K = z['K']; i = str([j for j, o in enumerate(s.d['objs']) if o['def'] and o['path'].startswith('wukong/') and s.g['geos'][o['geo']]['nv'] == K.shape[2]][0]); assert len(K) == len(s.d['frames'])
        for n, fr in enumerate(s.d['frames']):
            for e, u in enumerate(fr['sub']):
                if i in u['def']: u['def'][i] = K[n, e]
    def ga(s, r): t = {'f4': np.float32, 'u4': np.uint32}[r[2]]; return np.frombuffer(s.gb, t, r[1], r[0])
    def whole(s, n):
        """last frame of a shot whose shutter closes in the next shot already (3:0 f83, 4:2 f67): both ends of the shutter from this shot"""
        fr = s.frames[n]; a, b = [set(u['ob']) for u in (fr['sub'][0], fr['sub'][-1])]; hero = {i for i in a if s.d['objs'][i]['path'].startswith('wukong')}
        if len(fr['sub']) > 1 and hero and len(hero & b) < .7 * len(hero): fr = s.frames[n] = dict(fr, sub=[s.frames[n - 1]['sub'][-1], fr['sub'][0]]); print('frame', n, 'without the next shot', flush=True)
        return fr
    def sa(s, r):
        if isinstance(r, np.ndarray): return r.ravel()
        t = {'f4': np.float32, 'f8': np.float64}[r[2]]; return s.b[r[0]:r[0] + r[1] * (8 if t is np.float64 else 4)].view(t)
    def geo(s, i):
        """compact numpy geometry: position, normal, uv + every other attribute, triangles"""
        g = s.g['geos'][i]; T = s.ga(g['idx']).astype(np.int64) if g['idx'] else np.arange(g['nv']); a0, n = g.get('range', (0, -1)); T = T[a0:a0 + n] if n >= 0 else T[a0:]; T = T[:len(T) // 3 * 3]; A = {k: s.ga(v).reshape(-1, v[3]) for k, v in g['a'].items()}; u = None
        if len(T) and len(T) < g['nv'] * 2: u, inv = np.unique(T, return_inverse=True); (len(u) < g['nv'] * .9) and (A := {k: v[u] for k, v in A.items()}) and (T := inv); u = u if len(u) < g['nv'] * .9 else None
        return A, T.reshape(-1, 3), u
    def mesh(s, i, mat=None):
        if (i, mat) in s.mc: return s.mc[i, mat]
        A, T, u = s.geo(i); P = A['position']; e = P[T]; keep = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1) > 1e-14; me = poly(f'g{i}', P, T[keep], A.get('normal')); me['keep'] = 1; s.kept = keep
        for k, v in A.items():
            if k in ('position', 'normal'): continue
            if k == 'uv': l = me.uv_layers.new(name='uv'); l.data.foreach_set('uv', v[T[keep].ravel()].astype(np.float32).ravel()); continue
            c = v.shape[1]; attr(me, k, 'FLOAT' if c == 1 else 'FLOAT_COLOR' if c in (3, 4) else 'FLOAT_VECTOR', 'POINT', v if c in (1, 4) else np.c_[v, np.ones(len(v))] if c == 3 else np.c_[v, np.zeros(len(v))])
            if c == 4: attr(me, k + 'A', 'FLOAT', 'POINT', v[:, 3])
        attr(me, 'rest', 'FLOAT_VECTOR', 'POINT', P); s.mc[i, mat] = me; return me
    def material(s, i):
        o = s.objs[i]; k = o['mat']; m = s.matf(s, i)
        if m is not None: return m
        if k not in s.mcache:
            d = s.g['mats'][k]; t = NT(f'def{k}'); g = s.g['geos'][o['geo']]['a']; c = tuple(d.get('color') or (.7, .7, .7)); col = t.mix(1., t.attr('paint' if 'paint' in g else 'color'), c, 'MULTIPLY') if ('paint' in g or 'color' in g) else c; s.mcache[k] = t.done(t.n('BsdfPrincipled', {'Base Color': col, 'Metallic': float(d.get('metal') or 0), 'Roughness': float(d['rough'] if d.get('rough') is not None else .6)}).outputs[0])
        return s.mcache[k]
    def make(s, i):
        """Blender object for export object i (instanced ones become a point cloud of instances)"""
        r = s.objs[i]; m = s.material(i); me = s.mesh(r['geo'], r['mat'] if r['def'] else None); me = me.copy() if r['def'] else me; o = bpy.data.objects.new(f'o{i}', me); m and (me.materials.clear(), me.materials.append(m)) if not me.materials else None
        if m and me.materials[0] is not m: me = me.copy(); me.materials.clear(); me.materials.append(m); o.data = me
        if r['kind'] == 'inst': src = o; src.name = f'src{i}'; link(src); src.hide_render = src.hide_viewport = False; src.location = (0, 0, 0); src.hide_render = True; pm = bpy.data.meshes.new(f'p{i}'); o = bpy.data.objects.new(f'o{i}', pm); link(o); o['path'] = r['path']; ('spears' in r['path'] or r['path'].startswith('clones')) and mod(o, velgroup()); mod(o, instgroup(src))
        else: link(o); r['def'] and mod(o, velgroup())
        return o
    def hero(s, i): p = s.objs[i]['path'].split('/')[0]; return p in ('wukong', 'staff', 'peach', 'bigstaff', 'giant')
    def instances(s, o, L, N=None):
        """N: the same instances when the shutter closes; what flies on its own is blurred along its own way"""
        if o.get('src') == L['m'][0]: return
        M = s.sa(L['m']).reshape(-1, 4, 4).transpose(0, 2, 1); ok = np.abs(np.linalg.det(M[:, :3, :3].astype(np.float64))) > 1e-15; l, q, sc = trs(M[ok]); me = o.data; me.clear_geometry(); me.vertices.add(len(l)); me.vertices.foreach_set('co', l.astype(np.float32).ravel()); attr(me, 'q', 'QUATERNION', 'POINT', q); attr(me, 's', 'FLOAT_VECTOR', 'POINT', sc)
        for k, v in L.items():
            if k in ('n', 'm'): continue
            x = s.sa(v).reshape(-1, v[3])[ok]; attr(me, k, 'FLOAT_COLOR', 'POINT', np.c_[x, np.ones((len(x), 4 - x.shape[1]))])
        if N and N['m'][0] != L['m'][0]:
            Z = s.sa(N['m']).reshape(-1, 4, 4).transpose(0, 2, 1); v = np.zeros((len(M), 3))
            if len(Z) == len(M): v = follow(M.astype(np.float64), Z.astype(np.float64), (s.W[:3, 3] - s.W2[:3, 3]) @ YZ[:3, :3] if 'spears' in o.get('path', '') else None)
            attr(me, 'vel', 'FLOAT_VECTOR', 'POINT', v[ok])
        o['src'] = L['m'][0]; me.update()
    def frame(s, n, skip=lambda r: False):
        """pose everything for film frame n of this shot"""
        fr = s.fr = s.whole(n); A, B = fr['sub']; s.clear(); hp = m4(A['headM'])[:3, 3] if A['face'] else np.array(A['cam']['pos']); hq = m4(B['headM'])[:3, 3] if A['face'] and B['face'] else np.array(B['cam']['pos']); s.org = hp.copy(); T0 = np.eye(4); T0[:3, 3] = -hp; s.W = YZ @ T0; T0 = np.eye(4); T0[:3, 3] = -hq; s.W2 = YZ @ T0; key(s.world, s.W, s.W2); MA, MB = s.sa(A['M']).reshape(-1, 4, 4).transpose(0, 2, 1), s.sa(B['M']).reshape(-1, 4, 4).transpose(0, 2, 1); ia, ib = {i: k for k, i in enumerate(A['ob'])}, {i: k for k, i in enumerate(B['ob'])}; seen = set()
        for i, k in ia.items():
            r = s.objs[i]
            if skip(r) or (s.only and not s.only(r)): continue
            o = s.ob.get(i) or s.ob.setdefault(i, s.make(i)); seen.add(i); a, b = MA[k], MB[ib.get(i, 0)] if i in ib else MA[k]
            if r['kind'] == 'inst': s.instances(o, A['inst'][str(i)], B['inst'].get(str(i)))
            if np.abs(a - b).max() > 1e-7 or s.hero(i): o.parent = None; key(o, s.W @ a, s.W2 @ b)
            else:
                if o.animation_data: o.animation_data_clear()
                o.parent = s.world; o.matrix_parent_inverse = Matrix.Identity(4); l, q, sc = trs(a); o.rotation_mode = 'QUATERNION'; o.location, o.rotation_quaternion, o.scale = l[0], q[0], sc[0]
            if r['def'] and str(i) in A['def']:
                p, p2 = s.sa(A['def'][str(i)]).reshape(-1, 3), s.sa(B['def'].get(str(i), A['def'][str(i)])).reshape(-1, 3); me = o.data
                if len(p) == len(me.vertices): me.vertices.foreach_set('co', p.astype(np.float32).ravel()); attr(me, 'vel', 'FLOAT_VECTOR', 'POINT', p2 - p); me.attributes.get('custom_normal') and me.attributes.remove(me.attributes['custom_normal']); me.update()
        for i, o in s.ob.items(): h = i not in seen; o.hide_render = h
        s.camera(A['cam'], B['cam']); return fr
    def camera(s, a, b):
        if not hasattr(s, 'cam'): cd = bpy.data.cameras.new('cam'); s.cam = link(bpy.data.objects.new('cam', cd)); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.clip_start = .02; cd.clip_end = 2e5; cd.dof.aperture_blades = 9; bpy.context.scene.camera = s.cam
        cd = s.cam.data; Ms = []
        for f, c, WW in ((1, a, s.W), (2, b, s.W2)):
            p, t = [(WW @ np.r_[np.array(c[k], np.float64), 1.])[:3] for k in ('pos', 'target')]; z = (p - t) / np.linalg.norm(p - t); x = np.cross([0, 0, 1.], z); x /= np.linalg.norm(x); y = np.cross(z, x); r = c['roll']; x, y = x * math.cos(r) + y * math.sin(r), y * math.cos(r) - x * math.sin(r); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, p; Ms.append(M); cd.lens = 12 / math.tan(math.radians(c['fov']) / 2); cd.keyframe_insert('lens', frame=f); cd.dof.focus_distance = max(c['focus'], .05); cd.dof.keyframe_insert('focus_distance', frame=f)
        key(s.cam, *Ms); s.camM = Ms[0]; cd.dof.use_dof = (a.get('aperture') or 0) > 1e-5; cd.dof.aperture_fstop = max(.2, cd.lens * 1e-3 / (2 * max(a.get('aperture') or 0, 1e-5)))
    def add(s, o, temp=True): temp and s.tmp.append(o); return o
    def clear(s):
        for o in s.tmp:
            try: d = o.data; bpy.data.objects.remove(o); d is not None and d.users == 0 and getattr(bpy.data, {'Mesh': 'meshes', 'Curves': 'hair_curves', 'Volume': 'volumes'}.get(type(d).__name__, 'meshes')).remove(d)
            except ReferenceError: pass
        s.tmp = []
    def pt(s, p): return (s.W @ np.r_[np.asarray(p, np.float64), 1.])[:3]
    def pts(s, a, b=None):
        """film positions at both shutter ends → Blender positions and velocity"""
        A = np.asarray(a, np.float64) @ s.W[:3, :3].T + s.W[:3, 3]; return A if b is None else (A, np.asarray(b, np.float64) @ s.W2[:3, :3].T + s.W2[:3, 3] - A)
    def dirv(s, d): v = YZ[:3, :3] @ np.asarray(d, np.float64); return v / np.linalg.norm(v)
def points(shot, pA, rad, mat, vel=None, **attrs):
    """points already in Blender space (use shot.pts)"""
    P = np.asarray(pA, np.float32); me = bpy.data.meshes.new('pts'); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.ravel()); attr(me, 'r', 'FLOAT', 'POINT', rad); attr(me, 'vel', 'FLOAT_VECTOR', 'POINT', (np.zeros_like(P) if vel is None else vel)); [attr(me, k, 'FLOAT_COLOR' if np.ndim(v) == 2 else 'FLOAT', 'POINT', v) for k, v in attrs.items()]; o = link(bpy.data.objects.new('pts', me)); mod(o, velgroup()); mod(o, ptsgroup(mat)); return shot.add(o)
def motion(s, on=True, shutter=1.): s.render.use_motion_blur = on; s.render.motion_blur_shutter = shutter; s.render.motion_blur_position = 'START'; s.frame_set(1)
