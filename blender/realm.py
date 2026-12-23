"""The Heavenly Realm under the parted clouds: film 49.5 - 60 s  (act file 4, shots 3-5)
Data from realm_gen.py (land, rocks, placement), realm_trees.py (vegetation); materials in realm_mats.py."""
from fx import *
import v3
import sys, realm_mats as RM, realm_trees as RT, realm_life as RL
O = ROOT + '/out/bl/rea_'
ORG = {3: (0., -1200., -3000.), 4: (300., -2600., -4000.), 5: (0., 1901., 0.)}
HZ = dict(air=8.5e-5, airH=1700., mist=2.4e-4, mistH=140., ph1=4., ph2=40., cool=(.150, .205, .30), warm=(1.80, .98, .42), mcol=(1.35, 1.3, 1.25), ozone=1.2, sair=1.1, skyair=.004)
HZK = {3: dict(air=8.0e-5, ph1=5., cool=(.125, .180, .285)), 4: dict(air=1.15e-4), 5: dict(air=7.5e-5, ph1=3.2, cool=(.12, .170, .27), warm=(2.3, 1.20, .48), skyair=.018)}
def on(opt, k, d=1): return float(opt.get(k, d)) > 0
def material(sh, i, H): return None
def skip(sh, r): return r['path'].startswith('realm')
def steady(sh):
    """one fixed frame for the whole shot: the land stands still and the camera moves (no motion transforms on a million instances)"""
    sh.steady = True; A, B = sh.fr['sub']; sh.org = np.array(ORG[sh.k]); T0 = np.eye(4); T0[:3, 3] = -sh.org; sh.W = YZ @ T0; sh.W2 = sh.W.copy(); key(sh.world, sh.W, sh.W2)
    MA, MB = sh.sa(A['M']).reshape(-1, 4, 4).transpose(0, 2, 1), sh.sa(B['M']).reshape(-1, 4, 4).transpose(0, 2, 1); ib = {i: k for k, i in enumerate(B['ob'])}
    for k, i in enumerate(A['ob']):
        o = sh.ob.get(i)
        if o is not None and o.parent is None: key(o, sh.W @ MA[k], sh.W2 @ (MB[ib[i]] if i in ib else MA[k]))
    sh.camera(A['cam'], B['cam'])
# ------------------------------------------------------------------------------------------------ building blocks
def still(o, sh, k=None): x, y, z = ORG[sh.k]; o.location = (-x, z, -y); return o
def stay(sh, nm, me, mat): me.materials.append(mat); return still(link(bpy.data.objects.new(nm, me)), sh)
def src(nm, me, mat): me.materials.append(mat); o = link(bpy.data.objects.new(nm, me)); o.hide_render = True; return o
def seen(sh, X, mg=300.):
    """which points can be in the picture at any time of the shot (with a wide margin for shadows): the rest need not be carried along"""
    k = np.zeros(len(X), bool); F = sh.frames; X = np.asarray(X, float)
    for i in [*range(0, len(F), 3), len(F) - 1]:
        c = F[i]['sub'][0]['cam']; p = np.array(c['pos'], float); f = np.array(c['target'], float) - p; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); n = np.linalg.norm(r); r = r / n if n > 1e-3 else np.array([1., 0, 0]); u = np.cross(r, f); t = np.tan(np.radians(c['fov'] / 2)) * 1.06; a = min(abs(c.get('roll') or 0), .8); tx, ty = t * 16 / 9, t; tx, ty = tx * np.cos(a) + ty * np.sin(a), ty * np.cos(a) + tx * np.sin(a); q = np.flatnonzero(~k); d = X[q] - p; w = d @ f; z = np.maximum(w, 0); k[q[(w > -mg) & (np.abs(d @ r) < z * tx + mg) & (np.abs(d @ u) < z * ty + mg)]] = True
    return k
def scatter(sh, ob, X, q, s, **at):
    """instances of ob at film positions X; q: quaternions wxyz in Blender axes, s: scales n x 3"""
    X = np.asarray(X, np.float64)
    if 'tint' in at and float(sh.opt.get('cull', 1)) > 0 and 'cam' not in sh.opt: k = seen(sh, X); X, q, s = X[k], q[k], s[k]; at = {n: np.asarray(v)[k] for n, v in at.items()}
    me = bpy.data.meshes.new('p_' + ob.name); me.vertices.add(len(X)); me.vertices.foreach_set('co', np.stack([X[:, 0], -X[:, 2], X[:, 1]], 1).astype(F4).ravel()); attr(me, 'q', 'QUATERNION', 'POINT', q); attr(me, 's', 'FLOAT_VECTOR', 'POINT', s); [attr(me, k, 'FLOAT_COLOR' if np.ndim(v) == 2 else 'FLOAT', 'POINT', np.c_[v, np.ones(len(v))] if np.ndim(v) == 2 else v) for k, v in at.items()]; o = link(bpy.data.objects.new('s_' + ob.name, me)); mod(o, bpy.data.node_groups.get('inst_' + ob.name) or instgroup(ob)); return still(o, sh)
def yaw(a, tx=0., ty=0.): c, s = np.cos(a / 2), np.sin(a / 2); q = np.stack([c, tx * c + ty * s, ty * c - tx * s, s], 1); return q / np.linalg.norm(q, axis=1, keepdims=True)
def gridmesh(nm, X, Z, H, keep=None, **at):
    x, z = np.meshgrid(X, Z); P = np.stack([x, -z, H], -1).reshape(-1, 3); n = len(X); i = (np.arange(len(Z) - 1)[:, None] * n + np.arange(n - 1)[None]); Q = np.stack([i, i + n, i + n + 1, i + 1], -1).reshape(-1, 4); xc, zc = (X[:-1] + X[1:]) / 2, (Z[:-1] + Z[1:]) / 2
    if keep is not None: Q = Q[keep(*np.meshgrid(xc, zc)).ravel()]
    me = poly(nm, P, Q); [attr(me, k, 'FLOAT', 'POINT', v.astype(F4)) for k, v in at.items()]; return me
def land(sh):
    z = np.load(O + 'land.npz'); m = RM.land(); K = ('d', 'ter', 'orch', 'mass', 'gu'); g = lambda n, keep: stay(sh, 'land' + n, gridmesh('land' + n, z[n + '_x'], z[n + '_z'], z[n + '_h'], keep, **{k: z[f'{n}_{k}'] for k in K}), m)
    g('A', lambda x, z: ~((x > -1480) & (x < 2280) & (z > -6180) & (z < -220))); g('B', None); g('C', lambda x, z: ~((np.abs(x) < 7900) & (z > -13500) & (z < 5500))); a = np.array([-9e4, -2e4, -8e3, 8e3, 2e4, 9e4]); sh.wm = RM.water(); stay(sh, 'water', gridmesh('water', a, a, np.full((6, 6), -3000.)), sh.wm)
def rockmesh(nm, l): z = np.load(O + f'rock_{nm}.npz'); me = poly(f'{nm}_{l}', z[f'P{l}'], z[f'Q{l}']); attr(me, 'ao', 'FLOAT', 'POINT', z[f'ao{l}'].astype(F4)); return me
def rocks(sh, z):
    m = sh.rm = RM.rock(); near = sh.k == 4; K, X, S, Q, Ry, L = z['rK'], z['rX'], z['rS'], z['rQ'], z['rR'], z['rL']; L = L if near else np.maximum(L, 1); q = yaw(Ry)
    for k, nm in enumerate(z['rN']):
        for l in range(3):
            w = (K == k) & (L == l)
            if w.any(): scatter(sh, src(f'{nm}_{l}', rockmesh(nm, l), m), X[w], q[w], np.stack([S[w], S[w], S[w] * Q[w]], 1))
    if not os.path.exists(O + 'rock_hero.npz'): return
    o = stay(sh, 'hero', rockmesh('hero', 0), m); x, y, zz = ORG[sh.k]; o.location = (520. - x, 10000. + zz, -3000. - y)
PINE = np.array([(.042, .084, .030), (.056, .098, .028), (.034, .070, .034), (.080, .105, .028)]); LEAF = np.array([(.080, .135, .028), (.115, .155, .032), (.056, .108, .032), (.190, .165, .034), (.150, .140, .028)]); BLOOM = np.array([(.90, .83, .81), (.88, .74, .74), (.83, .62, .65), (.76, .50, .55), (.66, .37, .44)])   # white plum to peach
def groves(X, kd):
    """blossom stands in groves of one colour with green between them, never as a carpet"""
    from sculpt import fbm; o = np.zeros(len(X)); a = fbm(X[:, 0] / 150. + 3., X[:, 2] / 150., o, 3, 41); r = np.random.default_rng(12).random(len(X)); return np.where((kd == 2) & ((r < .10) | (r < ss(.47, .36, a) * .92)), np.where(r * 97. % 1. < .25, 0, 1), kd)
def tone(X, r):
    from sculpt import fbm; a = fbm(X[:, 0] / 260. + 9., X[:, 2] / 260., np.zeros(len(X)), 3, 77); return np.clip(((a - .5) * 9. + 1.9 + (r - .5) * 2.2), 0, 4.99).astype(int)
def drift(X, kd):
    """seen from above the orchards run in broad soft drifts and gather round the palaces"""
    from sculpt import fbm; q = fbm(X[:, 0] / 780. + 5., X[:, 2] / 780., np.zeros(len(X)), 4, 23); c = np.load(O + 'palace.npz')['clear']; d = np.full(len(X), 1e9); [np.minimum(d, np.hypot(X[:, 0] - a, X[:, 2] - b) / r, out=d) for a, b, r, _ in c]; p = q + .16 * ss(3.4, 1.2, d); return np.where((p > .575) & (np.random.default_rng(4).random(len(X)) < .88), 2, kd)
def trees(sh, z):
    z = dict(z); far_ = sh.k != 4
    for k in ('f0', 'f1', 'f2', 'f2all', 'f3', 'cling', 'hero'): z[k] = z[k][RL.clear(z[k])]
    if far_:
        for k in ('f2', 'f2all', 'f3'): z[k][:, 3] = drift(z[k][:, :3], z[k][:, 3])
    for k in ('f0', 'f1', 'f2', 'f2all', 'f3'): z[k] = z[k].copy(); z[k][:, 3] = groves(z[k][:, :3], z[k][:, 3])
    T = RT.build(ROOT); m = RM.tree(); R = np.random.default_rng(3); C = {}
    def ob(nm):
        if nm not in C: me = poly(nm, T[nm + '_V'], T[nm + '_Q'], T[nm + '_N']); [attr(me, k, 'FLOAT', 'POINT', T[f'{nm}_{k}']) for k in ('part', 'ao', 'cv')]; C[nm] = src(nm, me, m)
        return C[nm]
    def plant(X, kind, names, s0, s1, tilt=.0):
        """kind: 0 pine 1 broad 2 blossom; names[kind] = variants"""
        r = R.random((len(X), 6)); n = 0
        for k, V in names.items():
            w0 = kind == k; pick = (r[:, 0] * len(V)).astype(int)
            for j, nm in enumerate(V):
                w = w0 & (pick == j)
                if not w.any(): continue
                c = {0: PINE, 1: LEAF, 2: BLOOM}[k]; c = c[tone(X[w], r[w, 1]) if k == 2 else (r[w, 1] * len(c)).astype(int)] * (.72 + (.40 if k == 2 else .56) * r[w, 2:3]); s = (s0 + (s1 - s0) * r[w, 3] ** 1.5)[:, None] * np.array([1, 1, 1.]) * np.c_[np.ones((w.sum(), 2)), .85 + .3 * r[w, 4]]; scatter(sh, ob(nm), X[w], yaw(r[w, 5] * 6.2832, (r[w, 1] - .5) * tilt, (r[w, 2] - .5) * tilt), s, tint=c); n += w.sum()
        return n
    near = {0: ['pine00', 'pine01', 'pine02', 'spire00'], 1: ['broad00', 'broad01', 'broad02'], 2: ['bloom00', 'bloom01', 'bloom02']}; mid = {0: ['pine10', 'pine11', 'pine12', 'spire10', 'spire11'], 1: ['broad10', 'broad11', 'broad12'], 2: ['bloom10', 'bloom11', 'bloom12']}; far = {0: [f'cpine{i}' for i in range(4)], 1: [f'cbroad{i}' for i in range(4)], 2: [f'cbloom{i}' for i in range(4)]}; n = []; kd = lambda a: a[:, 3].astype(int)
    if sh.k == 4: a, b = z['f0'], z['f1']; n += [plant(a[:, :3], kd(a), near, 1.7, 3.2, .12), plant(b[:, :3], kd(b), mid, 1.9, 3.6, .12)]
    a = z['f2'] if sh.k == 4 else np.concatenate([z['f2'], z['f2all']]); n.append(plant(a[:, :3], kd(a), far, 1.7, 2.7, .06)); a = z['f3']; n.append(plant(a[:, :3], kd(a), far, 2.6, 4.2, .06)); a = np.load(O + 'palace.npz')['garden']; a = a[(a[:, 3] == 0) | ((a[:, 3] == 1) & (sh.k != 4)) | ((a[:, 3] == 2) & (sh.k == 5))]; n.append(plant(a[:, :3], np.full(len(a), 2), far, 1.3, 2.3, .06)); a = z['cling']; w = (a[:, 3] == 0) & (a[:, 5] < 900) & (sh.k == 4); r = R.random(len(a)); k = np.where(r < .72, 0, np.where(r < .95, 1, 2)); n.append(plant(a[w][:, :3], k[w], near, 1.6, 3.4, .3)); w2 = ~w & (a[:, 3] < 2) if sh.k == 4 else a[:, 3] < 2; n.append(plant(a[w2][:, :3], k[w2], mid, 1.9, 3.9, .3)); w = a[:, 3] == 2; n.append(plant(a[w][:, :3], np.minimum(k[w], 1), {0: ['cpine0', 'cpine1'], 1: ['cbroad0', 'cbroad1']}, 1.4, 2.4, .3)); a = z['hero']; r = R.random(len(a)); n.append(plant(a, np.where(r < .7, 0, np.where(r < .93, 1, 2)), mid, .9, 1.7, .3)); print('note trees', [int(q) for q in n], int(sum(n))); return lambda X, kind, lev, s0, s1: plant(X, kind, (None, near, mid, far)[lev], s0, s1, .15)
class Deck:
    """what is left of the cloud sea: periodic tiles outside the hole and the torn, rolling wall around it (one VDB per frame in shot 3)"""
    def __init__(s, sh, opt):
        s.sh = sh; n = int(opt.get('sn', 2)); s.t = RM.cloud('rea_sea', hole=True, detail=float(opt.get('sdet', 0)), dens=float(opt.get('sdens', .014))); s.w = RM.cloud('rea_wave', glow=True, detail=float(opt.get('wdet', 0)), dscale=.009, dens=float(opt.get('wdens', .011)), aniso=float(opt.get('waniso', .28 if sh.k == 5 else .55)), amb=(.055, .038, .032) if sh.k == 5 else (.036, .021, .014) if v3.ON and sh.k == 4 else (.028, .021, .020));      # 4:5 looks into the sun: strong forward scattering drew an even white outline round every cloud
        vd = bpy.data.volumes.new('deck'); vd.filepath = f"{ROOT}/out/bl/{opt.get('deck', 'sea3')}.vdb"; vd.grids.load(); vd.materials.append(s.t.m); s.o = []; s.wo = None
        from sculpt import fbm; a = np.arange(361) / 360 * 6.2832; wide = v3.ON and sh.k > 3; r = 15500. * np.exp(np.linspace(0, 4.6 if wide else 2.3, 60)); A_, R_ = np.meshgrid(a, r); x, y = np.cos(A_) * R_, np.sin(A_) * R_ + 3600; q = np.zeros_like(x); h = -60. + 620. * (fbm(x / 5200, y / 5200, q, 4, 3) - .35) + 160 * fbm(x / 1500, y / 1500, q, 3, 5); h -= 700 * ss(16800, 15500, R_); i = (np.arange(59)[:, None] * 361 + np.arange(360)).ravel(); stay(sh, 'fardeck', poly('fardeck', np.stack([x, y, h], -1).reshape(-1, 3), np.stack([i, i + 1, i + 362, i + 361], 1)), RM.fardeck(wide, (7000., 30000.) if sh.k == 4 else (15000., 85000.)))
        back = 3 if v3.ON and sh.k > 3 else 1
        for i in range(-n, n + 1):
            for j in range(-n, max(n, back) + 1):
                if j > back: continue
                o = still(link(bpy.data.objects.new('sea', vd)), sh); o.location.x += i * 7200.; o.location.y -= (j - .5) * 7200.; s.o.append(s.thin(o))
    def thin(s, o):
        k = int(s.sh.opt.get('nv', 1))
        if k > 0: o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
        if k > 1: o.visible_volume_scatter = False
        return o
    def frame(s, n, h, R1, W1, glow, y=0.):
        """n: frame of the wave file or 'end'; the tiles begin at radius R1 and are complete at R1 + W1"""
        x, y_, z = ORG[s.sh.k]; L = (x, -z, y_); [setattr(t.h['off'].inputs[1], 'default_value', tuple(L)) for t in (s.t, s.w)]; q = s.t.h; q['c'].inputs[1].default_value = (h[0], -h[1], 0); q['R'].inputs['From Min'].default_value = R1; q['R'].inputs['From Max'].default_value = R1 + W1; s.w.h['gk'].inputs[1].default_value = glow
        f = O + (f'wave_{min(max(int(round(n)), 0), 71):03d}.vdb' if n != 'end' else 'wave_end.vdb' if not (v3.ON and s.sh.k > 3 and os.path.exists(O + 'wave_ring.vdb')) else s.sh.opt.get('rwave', 'wave_ring2' if os.path.exists(O + 'wave_ring2.vdb') else print('missing rea_wave_ring2.vdb: old ring') or 'wave_ring') + '.vdb')      # long take: he is seen from all sides, so the wall goes all the way round (realm_ring.py; rwave=wave_ring: the old one with square patches of gold)
        if 'pano' not in s.sh.opt and float(s.sh.opt.get('tcull', 0)):   # test only: tiles of cloud beside or behind the lens rest (saves 2 of 20, but their shadows go too)
            iv = np.linalg.inv(s.sh.camM); t = 12 / s.sh.cam.data.lens * 1.15
            for o in s.o:
                b = np.array(o.bound_box, float)
                if np.ptp(b) < 1: continue
                q = np.c_[b + np.array(o.location), np.ones(8)] @ iv.T; z = np.maximum(-q[:, 2], 0) ; o.hide_render = bool((q[:, 2] > 400).all() or (q[:, 0] > z * t * 1.78 + 900).all() or (-q[:, 0] > z * t * 1.78 + 900).all() or (q[:, 1] > z * t + 900).all() or (-q[:, 1] > z * t + 900).all())
            if 'rlog' in s.sh.opt: print('frame tiles', sum(not o.hide_render for o in s.o), 'of', len(s.o), 'box', np.round(np.array(s.o[0].bound_box)[[0, 6]]).tolist())
        if s.wo and s.wf == f: return   # the finished wall never changes: keep it, its light grid and its tree
        if s.wo: d = s.wo.data; bpy.data.objects.remove(s.wo); bpy.data.volumes.remove(d); s.wo = None
        s.wf = f
        if os.path.exists(f) and on(s.sh.opt, 'wave'): vd = bpy.data.volumes.new('wave'); vd.filepath = f; vd.grids.load(); vd.materials.append(s.w.m); s.wo = s.thin(still(link(bpy.data.objects.new('wave', vd)), s.sh))
def _beams(n, sd, R, w, s, near=0.):
    r = np.random.default_rng(sd); a, q = r.random(n) * 6.2832, R * np.sqrt(r.random(n)); return [((np.cos(t) * k, -2950., np.sin(t) * k - 2600), 4100., r.uniform(*w), r.uniform(*s), i) for i, (t, k) in enumerate(zip(a, q)) if k > near]
BEAMS = {3: _beams(40, 4, 6500, (160, 620), (.02, .09)), 4: _beams(60, 9, 7500, (80, 420), (.02, .09)), 5: _beams(40, 4, 8000, (160, 620), (.015, .07))}
BIRDS = {3: [((900, 900, 1500), (-.3, -.05, -1), 9, 26, 1)], 4: [((560, -2660, -2500), (.12, .05, -1), 11, 4.5, 2), ((640, -2700, -3300), (-.35, .1, -1), 7, 4., 3), ((60, -2380, -5200), (.6, .1, -.8), 13, 5., 4)], 5: [((-60, 1880, -150), (1, .03, -.25), 9, 3.2, 5), ((60, 1860, -330), (-1, .05, -.2), 13, 4., 6)]}
def wave_height(R): return 260 + 900 * ss(0, 5200, R) * (1 - .18 * ss(5500, 9300, R))
def stages(sh):
    """opt rlog=1: how long each stage of a render took, and how full the machine is (the lines start with 'frame' so that the cloud log keeps them)"""
    import time; st, last = {}, ['before', time.time()]; rd = lambda p: open(p).read().strip() if os.path.exists(p) else ''
    def cb(*a):
        q = [w.strip() for w in str(a[0] if a else '').split('|')]; q = [w for w in q if w and not w.startswith(('Mem', 'Remaining', 'Time', 'Peak'))]; k = 'Sample' if q and q[0].startswith('Sample') else ' '.join(w.split(' for ')[0][:24] for w in q[:2]) if q and q[0].startswith('Updating V') else q[0][:24] if q else '?'; now = time.time(); st[last[0]] = st.get(last[0], 0) + now - last[1]; last[:] = [k, now]
    def end(*a):
        cb('done'); g = [rd('/sys/fs/cgroup/memory.' + k) for k in ('current', 'max')]; print('frame stages', {k: round(v, 1) for k, v in sorted(st.items(), key=lambda w: -w[1]) if v > .25}, 'mem', [int(v) >> 20 if v.isdigit() else v for v in g], 'pressure', rd('/sys/fs/cgroup/cpu.stat').replace('\n', ' ')[:220], flush=True); st.clear(); last[:] = ['before', time.time()]
    bpy.app.handlers.render_stats.append(cb); bpy.app.handlers.render_post.append(end)
def setup(sh, H, opt):
    if 'rlog' in opt: stages(sh)
    T = time.time(); old = set(bpy.context.scene.collection.objects); c = bpy.context.scene.cycles; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 3; c.transparent_max_bounces = 16; c.adaptive_min_samples = int(opt.get('mins', 12)); c.adaptive_threshold = float(opt.get('at', {3: .06, 4: .02, 5: .03}[sh.k])); c.volume_bounces = int(opt.get('vb', 2 if sh.k == 4 else 1)); [setattr(c, a, type(getattr(c, a))(float(opt[k]))) for k, a in (('vbias', 'volume_biased'), ('vstep', 'volume_step_rate'), ('vmax', 'volume_max_steps'), ('tb', 'transparent_max_bounces'), ('ad', 'use_adaptive_sampling')) if k in opt and hasattr(c, a)]; z = np.load(O + 'place.npz'); say = lambda n: print('note', n, round(time.time() - T, 1), flush=True)
    if sh.k == 5:   # the iris lies in fluid behind the cornea: no gloss of its own, or the face light turns the pupils grey
        for q in H.head.m['iris'].node_tree.nodes:
            if q.type == 'BSDF_PRINCIPLED': q.inputs['Specular IOR Level'].default_value = 0.
    sh.sea = sh.dome = None; sh.mine = set()
    if sh.k == 5 and 'pano' not in opt and on(opt, 'dome') and os.path.exists(O + 'pano.exr'): sh.dome = RL.dome(sh, PANO); say('dome'); return   # everything beyond the staff is one picture
    if on(opt, 'land'): land(sh); say('land')
    if on(opt, 'rock'): rocks(sh, z); say('rock')
    me = sys.modules[__name__]; pl = trees(sh, z) if on(opt, 'tree') else (lambda *a: 0); say('tree')
    if on(opt, 'isle') and on(opt, 'rock'): RL.isles(me, sh, pl, opt); say('isles')
    if on(opt, 'isle') and on(opt, 'rock') and sh.k == 5: RL.isles(me, sh, pl, opt, 'isles5')
    if on(opt, 'house'): RL.houses(me, sh, z); say('houses')
    if on(opt, 'palace'): RL.palaces(me, sh); say('palaces')
    if sh.k == 5 and on(opt, 'veil'): RL.veils(sh)
    pass
    if on(opt, 'fall'): RL.falls(me, sh, opt)
    if on(opt, 'fog'): RL.fog(me, sh, opt); say('falls, fog')
    sh.mine = {o for o in bpy.context.scene.collection.objects if o not in old}
    sh.sea = Deck(sh, opt) if on(opt, 'sea') and (sh.k != 4 or v3.ON) else None
def look(sh, fr, opt):
    steady(sh); sh.hz = {k: (tuple(float(q) for q in opt[k].split(',')) if ',' in opt.get(k, '') else float(opt[k])) if k in opt else v for k, v in {**HZ, **HZK[sh.k]}.items()}; n = v3.index(sh, fr); w = ss(58, 74, n) if sh.k == 5 else 0.; tc = sh.camM[:3, 3] / np.linalg.norm(sh.camM[:3, 3]); sd = np.cross([0, 0, 1.], tc); sd /= np.linalg.norm(sd)
    face = dict(face_dir=tc * (.62 + .18 * w) + sd * .62 + np.array([0, 0, .55 - .27 * w]), faceK=1.3 + .45 * w, fillK=.25 - .20 * w)   # last look: the light drops under the brow and the crown
    if sh.k == 4 and 'air' not in opt: sh.hz['air'] -= 3.0e-5 * ss(40, 60, n)      # ends in the air it had before (8.5e-5), next to the clearer air of 4:5
    cr = {}      # 4:5, last second (frames 142-171): the cool rim light took its side from the sign of sun x lens and jumped across him when the lens crossed the line to the sun; it then lit one lock of his cheek fur like a pale grey-blue patch. It stays on the side where it was and sinks. rim5=0: old
    if sh.k == 5 and n > 80 and on(opt, 'rim5'):
        d = sh.dirv(fr['L']['sunDir'])
        if np.dot(d, sd) > 0: cr = dict(rim2_dir=unit(-d * .15 - tc * .75 + sd * .8 + [0, 0, .1]), rim2K=DEF['rim2K'] * (1. - .7 * float(ss(92, 104, n))))
    own = opt.get('only') == 'hero'; me = own or 'layer' not in opt; a = ss(48, 68, n) if sh.k == 3 else 1.; mix = lambda u, v, w: tuple(x + (y - x) * w for x, y in zip(u, v)); g = 1. - ss(36, 48, n) if sh.k == 4 else 1.      # me: a picture with him in it (the background layer of 4:3 keeps the old values)
    hk = {q: v + (DEF[q] - v) * a for q, v in dict(keyK=.42, faceK=.38, rimK=.96, fillK=.25).items()} if me else {}      # 4:3: a little less light from the lens side, rising to the light of 4:4 before the two are dissolved
    jc = dict(jin_mid=mix(DEF['jin_mid'], (1.0, .615, .17), g), jin_shade=mix(DEF['jin_shade'], (.30, .14, .036), g)) if me else {}
    return {3: dict(**(dict(sunK=.50 + .30 * a, jin_glow=.44) if own else {}), **hk, **jc, jin_free=1, jin_max=24. - 17. * ss(50, 68, n),cirrus=.9, sky=.25, ev=.2 + .15 * ss(24, 48, n), sat=1.12, ring=0., flash=.26, glow=1. - .85 * ss(5, 15, n) if on(opt, 'ball', 0) else 1. - .7 * ss(8, 24, n)), 4: dict(**hk, **jc, jin_free=1, jin_age=.7,jin_max=7., cirrus=1.2, sky=.21, flash=.35, ev=.35, sat=1.12, shutter=.32, cir_warm=(11., 5.6, 2.2)), 5: dict(**face, **cr, glow=.55 if fr['t'] > 59.39 else 0., eyeK=.5 * w, cirrus=1.5, sky=.14, ev=.15, sat=1.08, dust=3., cir_warm=(12., 6., 2.4), cir_cool=(3.6, 2.7, 2.9))}[sh.k]
# last shot: the camera moves 20 m, the nearest island is 3 km away. The realm behind him is rendered once: '4 5 70-75 pano=6 comp=0 head=0 bird=0 petals=0 embers=0 dust=0 puff=0 spp=64 at=.02 out=rea_pn' (one piece per frame), then realm_pano.py joins the pieces
PANO = dict(az=(-182., 34.), el=(-82., 2.), ppd=26., pos=(.8, 1901.4, 2.2))
def panorama(sh, fr):
    a = dict(fr['sub'][0]['cam']); p = PANO['pos']; a.update(pos=p, target=(p[0], p[1], p[2] - 1.), fov=50., roll=0., aperture=0.); sh.camera(a, a); cd = sh.cam.data; cd.type = 'PANO'; cd.panorama_type = 'EQUIRECTANGULAR'; r = np.radians; cd.longitude_min, cd.longitude_max = r(PANO['az'][0]), r(PANO['az'][1]); cd.latitude_min, cd.latitude_max = r(PANO['el'][0]), r(PANO['el'][1])
    R = bpy.context.scene.render; R.resolution_x, R.resolution_y = [int(round((PANO[k][1] - PANO[k][0]) * float(sh.opt.get('ppd', PANO['ppd'])))) for k in ('az', 'el')]; R.image_settings.file_format = 'OPEN_EXR'; R.image_settings.color_depth = '16'; m = int(sh.opt['pano']); i = sh.frames.index(fr) - 70; R.use_border = R.use_crop_to_border = m > 1; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = max(i / m - .01, 0.), min((i + 1) / m + .01, 1.), 0., 1.
    for i, o in sh.ob.items():
        if sh.objs[i]['path'].startswith('bigstaff'): o.visible_camera = False
        else: o.hide_render = True
def frame(sh, H, fr, c, opt):
    if 'pano' in opt: panorama(sh, fr)
    RL.staff(sh, H, fr, c, opt); n = v3.index(sh, fr); tt = {3: 49.5, 4: 52.5, 5: 55.}[sh.k] + n / 24
    if hasattr(sh, 'fm'): sh.fm.T.outputs[0].default_value = tt
    if sh.k in (3, 4) and opt.get('only') == 'hero' and on(opt, 'under') and 'headM' in fr['sub'][0]: RL.under(sh)
    if sh.k == 4 and opt.get('only') == 'hero' and on(opt, 'shade') and os.path.exists('blender/lamp.json'):      # 4:4 in two layers: his lamps shine through the cloud ring and the fog, which are missing in his own layer (measured: tools/lampfit.py)
        import json; z = json.load(open('blender/lamp.json')); z = float(np.interp(min(range(len(sh.frames)), key=lambda j: abs(sh.frames[j]['t'] - fr['t'])), z['n'], z['k']))      # number of the picture, not the story clock n
        for q in bpy.data.lights:
            if q.type == 'SUN': q.energy *= z
        print('note lamps x %.3f' % z, flush=True)
    if on(opt, 'bird'): RL.flock(sh, BIRDS[sh.k], n / 24, v3.dt(sh, .5))
    RM.haze_set(sh, sh.hz); RM.twins(); RM.skyhaze(sh, sh.hz)
    if sh.dome: return
    if hasattr(sh, 'wm'): [n for n in sh.wm.node_tree.nodes if n.type == 'VECT_MATH' and n.operation == 'SUBTRACT'][0].inputs[1].default_value = tuple(sh.camM[:3, 3])
    if sh.sea:
        if sh.k == 4 and 'amb' in sh.sea.w.h: q = 1. - ss(0, 24, n); sh.sea.w.h['amb'].inputs[7].default_value = tuple(a + (b - a) * q for a, b in zip((.036, .021, .014), (.12, .10, .14))) + (1.,)      # the wall of 4:3 is pale violet: the ring takes over its colour and warms up within a second
        h = (-400., -900., 11500., 2600.) if v3.ON and sh.k > 3 else fr['sea']['uHole']; w = wave_height(h[2]) if sh.k == 3 else 820.; sh.sea.frame(n if sh.k == 3 else 'end', h, h[2] + 1.5 * w, 1.6 * w, float(opt.get('glow', 1.8 if sh.k == 5 or v3.ON and sh.k == 4 else 2.)))
    if sh.k == 3 and on(opt, 'spark'): RL.sparks(sh, n, v3.dt(sh, .5))
    if opt.get('only') == 'hero' and not (hasattr(sh, 'landcol') and len(sh.landcol.objects)): opt = {**opt, 'flood': 0, 'bounce': 0}      # he alone: without any land the group these lamps are meant for is empty, and an empty group means EVERYTHING - flood, gold (40!) and bounce made him white as plaster
    e4 = float(opt.get('lead', 1.)) * (1. - ss(0, 24, n)) if sh.k == 4 else 0.      # 4:4 begins in the light of 4:3 (flood 1.7, gold 40, bounce 1.3) and changes over one second
    if on(opt, 'flood'): RL.flood(sh, fr, float(opt.get('fk', {3: 1.7 * ss(1500, 6000, fr['sea']['uHole'][2]), 4: .6 + 1.1 * e4, 5: 1.3}[sh.k])))
    if on(opt, 'flood') and on(opt, 'gold'): RL.gold(sh, float(opt.get('gk', {3: 40. * ss(2500, 6500, fr['sea']['uHole'][2]), 4: 20. + 20. * e4, 5: 24.}[sh.k])), {3: (14000., -640., 3600.), 4: (13000., -1000., -3300.), 5: (14500., -560., -3500.)}[sh.k])
    if on(opt, 'bounce'): RL.bounce(sh, (-.55, .42, .72), float(opt.get('bg', {3: 1.3, 4: 3. - 1.7 * e4, 5: 1.4}[sh.k])), (1., .80, .62))
    if RM.GL: RM.GL['v'].outputs[0].default_value = float(opt.get('gl', {3: 7. * ss(4000, 7500, fr['sea']['uHole'][2]), 4: 0., 5: 1.6}[sh.k]))
    if on(opt, 'beam'): RL.beams(sh, fr, BEAMS[sh.k], float(opt.get('bk', 1.)) * (ss(2500, 7000, fr['sea']['uHole'][2]) if sh.k == 3 else 1. - .88 * ss(18, 30, n) if sh.k == 4 else 1.))      # 4:4: once the lens looks up into the clear sky, beams would only be pale stripes on blue
    if 'cam' in opt:
        p = [float(q) for q in opt['cam'].split(',')]; a, b = dict(fr['sub'][0]['cam']), 0; a.update(pos=p[:3], target=p[3:6], fov=p[6], roll=0, aperture=0); sh.camera(a, a); RM.haze_set(sh, sh.hz)
