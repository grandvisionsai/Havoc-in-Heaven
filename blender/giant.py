"""Southern Gate, the Celestial Giant: film 29.5 - 43 s (act file 3, shots 1-4). Parts: giant_head / giant_gen (sculpts), giant_mats, giant_rig, giant_sky (baked storm), giant_air (world, bank, lightning)"""
from fx import *
import giant_rig as GR, giant_mats as GM, giant_air as GA, giant_life as GL, giant_pose as GP, giant_breath as GB, v3
def material(sh, i, H): return GM.clone() if sh.objs[i]['path'].startswith('clones') else None
def skip(sh, r): return r['path'].startswith('giant')                      # everything of the exported giant is replaced; its matrices still drive the new one
kf = lambda t, *p: float(np.interp(t, [q[0] for q in p], [q[1] for q in p]))
sm = lambda a, b, t: float(ss(a, b, t))
turn = lambda t: sm(40.65, 41.35, t) if GA.NEW34 else float(t >= 41)                                     # shot 4: the wide view of the swarm turns into the flight to his face (was a switch at 41)
def giantlight(sh, nm, d, E, ang):
    """soft sun that only the giant receives; d towards the light, film axes"""
    o = sh.gl.get(nm)
    if o is None: l = bpy.data.lights.new(nm, 'SUN'); o = sh.gl[nm] = link(bpy.data.objects.new(nm, l)); o.light_linking.receiver_collection = sh.giaC
    E = np.asarray(E, float); m = float(E.max()); o.hide_render = m < 1e-4; o.data.energy = m; o.data.color = tuple(E / max(m, 1e-9)); o.data.angle = math.radians(ang); o.rotation_euler = Vector(sh.dirv(d)).to_track_quat('Z', 'Y').to_euler(); return o
def setup(sh, H, opt):
    bpy.context.scene.cycles.transparent_max_bounces = 256                  # the film's smoke sprites overlap more than 12 deep and would turn into solid dark quads
    pt = sh.rig.point; sh.rig.point = lambda nm, p, power, col, size=.1, hero=False: pt(nm, p, float(power), col, float(size), hero); on = lambda k: float(opt.get(k, 1)) > 0
    sh.giaC = bpy.data.collections.new('GIANT'); bpy.context.scene.collection.children.link(sh.giaC); sh.gl = {}; sh.br = GB.Breath(sh); sh.faceC = bpy.data.collections.new('GIAFACE'); bpy.context.scene.collection.children.link(sh.faceC); sh.gia = GR.Giant(sh, H, opt) if on('giant') else None; sh.storm = GA.Storm(sh) if on('storm') and os.path.exists(ROOT + '/out/bl/gia_storm.exr') else None; sh.bank = GA.Bank(sh) if on('bank') else None; sh.life = GL.Life(sh, sh.gia) if sh.gia and on('life') else None; sh.sea = Sea(sh, 'sea2', n=1, haze=(.05, .055, .075)) if float(opt.get('sea', 0)) > 0 else None
JIN = dict(jin_mid=(.62, .27, .066), jin_shade=(.12, .042, .012), jin_lit=(2.4, 1.6, .74))
def jincol(t, w):
    """shots 1-2: golden cream instead of mustard, and the lightning turns the cloud pale and cold like everything else; w = 0: the old colours"""
    F = min(GA.flash(t), 1.5); return {q: tuple(np.array(JIN[q]) * (1 - w) + w * (np.array(a) + F * np.array(b))) for q, a, b in (('jin_mid', (.63, .325, .115), (.12, .20, .33)), ('jin_shade', (.118, .056, .026), (.07, .105, .165)), ('jin_lit', (2.4, 1.72, .95), (.2, .5, .9)))}
GAP = {1: 1., 2: 1., 3: 1.}                                                # shots in which haze lies before the flat bright break in the clouds
HAIR = ((29.5, 3.), (35.5, 3.), (38.4, 10.))                              # hard warm sun on beard and moustache (10 = like the armour): in the close view the moustache shone like a lump of skin
def look(sh, fr, opt):
    t, k = fr['t'], sh.k; c = dict(sunK=1., bolt=1., sky=.05, puff=1., bloom=.11, vignette=.5, **JIN); O = lambda q, d: float(opt.get(q, d))
    if k == 3:                                                             # portrait: warm three-quarter key, hard sunset rim, cool kicker, hardly any fill
        cam = sh.camM[:3, 3]; toC = unit(cam); up = np.array((0, 0, 1.)); side = unit(np.cross(up, toC)); sg = np.sign(sh.dirv(fr['L']['sunDir']) @ side) or 1.
        c.update(face_dir=toC * .50 - side * sg * .72 + up * .42, faceK=O('p_key', 3.1), keyK=O('p_key2', .26), rim_dir=-toC * .72 + side * sg * .62 + up * .32, rimK=O('p_rim', 2.4), rim2_dir=-toC * .55 - side * sg * .85 + up * .20, rim2K=O('p_kick', .7), fillK=O('p_fill', .5), sunK=.7, flash=.28, flash_g=.8 if t > 38.5 and GA.NEW34 else 1.9, embers=.9, vignette=.62, bloom=.12, ev=O('p_ev', 0.), gain=(1.03, 1., .96), lift=(.985, 1., 1.03))
    elif k == 4: w = turn(t); c.update({q: a + (b - a) * w for q, (a, b) in dict(fillK=(.4, .25), rimK=(1.7, 1.), bloom=(.13, .14), embers=(2.6, 1.), flash=((.5 if t < 39.3 else .8) if GA.NEW34 else 1.05 if t < 39.03 else .8, 1.5), bolt_light=(1., .6)).items()}, flash_g=.8 if t < 39.3 and GA.NEW34 else 1.9)
    else: c.update(rimK=2.3, rim2K=O('rim2', .4), fillK=.6, gain=(1.02, 1., .97), lift=(.99, 1., 1.025), **jincol(t, O('jinnew', 1.)))
    if not 38.5 < t < 39.2: q = GA.calm(t); c.update(flash=c.get('flash', 1.5) * q, bolt=c.get('bolt', 1.) * (.45 + .55 * min(q, 1.)), bolt_light=c.get('bolt_light', 1.) * q)
    return c
def sprites(sh, k, t, O):
    """film sprites: old scud (type 0) is replaced by the bank; puffs behind the clones stay cards, but nothing glows between the lens and the giant's face"""
    X = face(sh)
    if k == 4 and t > 42.45 and 'sp' in sh.fr and any(a < t < b for a, b in VEIL):      # fx.py takes all mist out of the joins; the cone of the sneeze is not part of the join
        x = sh.sa(sh.fr['sp'][0]).reshape(-1, 12); x = x[(x[:, 10] == 0) & (x[:, 9] >= 1.)]
        if len(x): sh.cards.add(sh.pts(x[:, :3]), x[:, 3], x[:, 4:7], x[:, 7], x[:, 10], x[:, 9], x[:, 11], x[:, 8])
    for q in sh.cards.q:
        ty, al = np.asarray(q[4]), np.array(q[3], float); sn = (ty == 0) & (np.asarray(q[5], float) >= 1.); al[(ty == 0) & ~sn] = 0.      # seed over 1: the sneeze of the giant (act3.js), a cone that comes straight at the lens
        if k == 4:
            al = np.where(ty == 4, al * (.55 + (O('pf', .28 if GA.NEW34 else .55) - .55) * sm(40.15, 40.5, t)), np.where(ty == 2, al * (.12 + (O('core', .05 if GA.NEW34 else .16) - .12) * turn(t)), al))      # far away they are round balls
            if X and t > 39.6: W = sh.W; P = (np.asarray(q[0]) - W[:3, 3]) @ W[:3, :3]; _, r, R0 = GP.aside(P, np.asarray(q[1]) * .5, *X); al = np.where(sn, al * O('sneeze', .30), al * ss(.60, 1.35, r / R0))
        q[3] = al
THREAT = ((35.55, -.52), (36.3, -.36), (37.0, -.285), (37.7, -.240), (38.3, -.185), (38.65, -.120), (38.95, -.045))      # height of the edge of the shadow over the middle of his face, metres
def threat(sh, fr, t, O):
    """close-up: while he plays with the hair the shadow of the raised glaive creeps up over his chest to his chin; his eyes and his smile stay in the light. A blade that only casts a shadow, close to him on the way to his face light; the golden light of his palm stays"""
    A = fr['sub'][0]
    if not A['face']: return
    H = np.array(A['headM'], float).reshape(4, 4).T; h = sh.pts((H @ np.array([0, -.02, .09, 1.]))[:3][None])[0]; d = unit(np.array(look(sh, fr, sh.opt)['face_dir'], float)); up = np.array((0, 0, 1.)); v = unit(up - d * (up @ d)); u = np.cross(v, d); a = O('th_a', .42); ax = u * np.cos(a) + v * np.sin(a); n = v * np.cos(a) - u * np.sin(a)
    if not hasattr(sh, 'thr'):
        x = np.linspace(0, 1, 40); edge = np.c_[-.55 + 1.35 * x, -.30 * (np.abs(2 * x - 1.) ** 2.2) * np.where(x > .5, 1.25, .75)]; back = np.array([(.80, -.375), (.52, -.40), (.34, -.385), (.24, -.49), (.17, -.375), (-.20, -.36), (-.50, -.33), (-.56, -.30), (-1.9, -.30), (-1.9, -.245)]); P = np.r_[edge, back]; me = bpy.data.meshes.new('gia_threat'); me.from_pydata([(p[0], p[1], 0) for p in P], [], [list(range(len(P)))]); sh.thr = link(bpy.data.objects.new('gia_threat', me)); nothing(sh.thr, shadow=True, diffuse=False, glossy=False, transmission=False, volume_scatter=False)
    s = kf(t, *THREAT) + .006 * np.sin(t * 9.) * np.sin(t * 4.1); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2] = ax, n, np.cross(ax, n); M[:3, 3] = h + d * O('th_d', .26) + n * s + ax * O('th_x', .02); sh.thr.matrix_world = Matrix(M.tolist()); sh.thr.hide_render = not 35.5 < t < 39. or O('threat', 1) <= 0
def glint(sh, t, O):
    """the blade of the glaive catches the golden light of the burst while it falls: a soft sun of its own in the mirror direction, so the broad side flashes to the lens and reads before the dark giant"""
    M = getattr(sh.gia, 'halM', None); I = kf(t, (39.02, 0), (39.12, 1), (39.60, 1), (39.95, .5), (40.8, .22), *(((41.1, .22), (41.4, 0)) if GA.NEW34 else ((41., 0),))) if sh.k == 4 else 0.
    if M is None: return
    if 'gblade' not in sh.gl and I <= 0: return
    n = GB.unit(M[:3, 2]); c = GB.filmcam(sh.fr['sub'][0]['cam'])[0]; v = GB.unit(c - (M @ np.array((1.5, 22., 0, 1.)))[:3]); n = n * (1. if n @ v > 0 else -1.); giantlight(sh, 'gblade', 2 * (n @ v) * n - v, np.array((1., .60, .22)) * O('gblade', 6.) * I, 46)
    if not hasattr(sh, 'blaC'): sh.blaC = bpy.data.collections.new('GIABLADE'); bpy.context.scene.collection.children.link(sh.blaC); [sh.blaC.objects.link(o) for o, bone, *_ in sh.gia.st if bone == 111]
    sh.gl['gblade'].light_linking.receiver_collection = sh.blaC; sh.gl['gblade'].data.use_shadow = False
def shade(m, by, full, tint):
    """a value (0 = nothing changes) that darkens the base colour of a material where its socket `by` is on"""
    nt = m.node_tree; p = [q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED'][0]; a, b = p.inputs['Base Color'].links[0].from_socket, p.inputs[by].links[0].from_socket; v = nt.nodes.new('ShaderNodeValue'); v.outputs[0].default_value = 0.; k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY_ADD'; k.use_clamp = True; k.inputs[2].default_value = 0.; mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 1 / full; x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[7].default_value = (*tint, 1.); L = nt.links.new; L(b, mu.inputs[0]); L(mu.outputs[0], k.inputs[0]); L(v.outputs[0], k.inputs[1]); L(k.outputs[0], x.inputs[0]); L(a, x.inputs[6]); L(x.outputs[2], p.inputs['Base Color']); return v.outputs[0]
def shades(sh, t, O):
    """close-up: the gold hem of the cape is darker while its corner flaps up beside his arm (it looked like a scrap of paper), and so is the white of his eye while he rolls it at the pluck"""
    if not hasattr(sh, 'shv'): sh.shv = shade(sh.H.mats[36], 'Metallic', .85, (.36, .27, .17)) if 36 in sh.H.mats else None, shade(sh.H.head.m['iris'], 'Subsurface Weight', .6, (.55, .50, .47))
    for v, w in zip(sh.shv, (kf(t, (36.76, 0), (36.90, 1), (37.46, 1), (37.90, 0)) * O('hem', 0.), kf(t, (36.34, 0), (36.44, 1), (36.66, 1), (36.76, 0)) * O('white', 1.))):
        if v is not None: v.default_value = w
def face(sh):
    """centre of the giant's face and the lens, film space"""
    return ((sh.gia.hm[0] @ np.array((0, -.25, .9, 1.)))[:3], GB.filmcam(sh.fr['sub'][0]['cam'])) if sh.gia else None
def clones(sh):
    """instances on the line from the lens to his face slide round it"""
    if not sh.gia: return
    if not hasattr(sh, 'swarm'): sh.swarm = GP.Swarm(sh.frames, sh.sa, [i for i in sh.ob if sh.objs[i]['path'].startswith('clones')], GR.T4(GR.PIV) @ GR.S4(GR.SH) @ GR.T4(-GR.PIV) @ GR.S4(GR.HS), GB.filmcam)
    nf = sh.frames.index(sh.fr)
    for i, o in sh.ob.items():                                             # every mesh is a whole clone in another pose
        if o.hide_render or not sh.objs[i]['path'].startswith('clones') or not len(o.data.vertices) or o.get('gx') == o.get('src'): continue
        n = len(o.data.vertices); P = np.empty(n * 3, F4); o.data.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float); d = sh.swarm.shift(nf, i, P); o.data.vertices.foreach_set('co', (P + d).astype(F4).ravel()); o.data.update(); o['gx'] = o['src']
def elbow(sh, hero, room=2.3):
    """the clones sit on a spiral where every eighth is a neighbour in the same pose: two that come too close push each other away, so none stands inside another or inside him"""
    G = []
    for i, o in sh.ob.items():
        if not sh.objs[i]['path'].startswith('clones') or o.hide_render or not len(o.data.vertices) or o.get('cr') == (o.get('src'), sh.fr['t']).__repr__(): continue
        n = len(o.data.vertices); P = np.empty(n * 3, F4); o.data.vertices.foreach_get('co', P); S = np.empty(n * 3, F4); o.data.attributes['s'].data.foreach_get('vector', S); G.append((o, P.reshape(-1, 3).astype(float), S.reshape(-1, 3)[:, 0].astype(float)))
    if not G: return
    C = np.concatenate([g[1] for g in G]); s = np.concatenate([g[2] for g in G]); A = C.copy(); ok = (s > .3) & (s < 3.); h = np.modf(np.abs(np.sin(np.arange(len(C)) * 78.233 + 1.7)) * 43758.5453)[0] * 6.2832; tie = np.stack([np.cos(h), np.sin(h), 0 * h], 1) * .08; I = np.nonzero(ok)[0]; x = A[I]; q = s[I]; e = tie[I]
    for _ in range(14):
        d = x[:, None] - x[None] + e[:, None] - e[None]; L = np.sqrt((d ** 2).sum(-1)) + 1e-9; R = room * .5 * (q[:, None] + q[None]); w = np.clip(R - L, 0, None) * (1 - np.eye(len(I))); x = x + (d / L[..., None] * w[..., None]).sum(1) * .30
        if hero is not None: v = x + np.array((0, .9, 0)) * q[:, None] - hero; L = np.linalg.norm(v, axis=1) + 1e-9; x = x + v / L[:, None] * np.clip(1.9 - L, 0, None)[:, None] * .5
    A[I] = x; j = 0
    for o, P, _ in G: n = len(P); o.data.vertices.foreach_set('co', A[j:j + n].astype(F4).ravel()); o.data.update(); j += n
    sh.opt.get('cdiag') and print('frame elbow', len(I), 'clones, moved', int((np.linalg.norm(A - C, axis=1) > .05).sum()), 'most %.2f m' % np.linalg.norm(A - C, axis=1).max(), flush=True)
def crowd(sh, t, O):
    """the clones that pop up around him look at us and grin before they dash off (their backs were only capes and tails); a warm light of their own; none fills the lens"""
    if not hasattr(sh, 'cloC'):
        sh.cloC = bpy.data.collections.new('CLONES'); bpy.context.scene.collection.children.link(sh.cloC)
    p, x, y, z, fo = GB.filmcam(sh.fr['sub'][0]['cam']); hero = np.array(sh.fr['sub'][0]['headM'], float).reshape(4, 4).T[:3, 3] if sh.fr['sub'][0]['face'] else None; wrap = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
    if t < 41 and O('cl_elbow', 0): elbow(sh, hero)                         # src/v3/swarm.js keeps them apart now
    for i, o in sh.ob.items():
        if not sh.objs[i]['path'].startswith('clones'): continue
        src = bpy.data.objects.get(f'src{i}'); [sh.cloC.objects.link(w) for w in (o, src) if w and w.name not in sh.cloC.objects]
        if o.hide_render or not len(o.data.vertices) or t >= 41 or o.get('cr') == (o.get('src'), sh.fr['t']).__repr__(): continue
        me = o.data; n = len(me.vertices); P = np.empty(n * 3, F4); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float); Q = np.empty(n * 4, F4); me.attributes['q'].data.foreach_get('value', Q); Q = Q.reshape(-1, 4).astype(float); S = np.empty(n * 3, F4); me.attributes['s'].data.foreach_get('vector', S); S = S.reshape(-1, 3)
        w_, a, b, c_ = Q.T; f = np.stack([2 * (a * c_ + w_ * b), 2 * (b * c_ - w_ * a), 1 - 2 * (a * a + b * b)], 1); v = p - P - np.array((0, .9, 0)) * S[:, :1]; d = v @ z; h = np.modf(np.abs(np.sin((i * 12.9898 + np.arange(n) * 78.233))) * 43758.5453)[0]; yaw = np.arctan2(v[:, 0], v[:, 2]) + (h - .5) * 1.1; k = 1 - ss(8., 15., np.linalg.norm(v, axis=1)); da = wrap(yaw - np.arctan2(f[:, 0], f[:, 2])) * k / 2 * O('cl_turn', 0)   # they already turn to us in swarm.js, and banked or upside down this would flip them
        cw, sw = np.cos(da), np.sin(da); R = np.stack([cw * w_ - sw * b, cw * a + sw * c_, cw * b + sw * w_, cw * c_ - sw * a], 1); S = S * (d > O('cl_near', 2.6))[:, None]; me.attributes['q'].data.foreach_set('value', R.astype(F4).ravel()); me.attributes['s'].data.foreach_set('vector', S.astype(F4).ravel()); me.update(); o['cr'] = (o.get('src'), sh.fr['t']).__repr__()
    u = 1. + (O('cl_far', .75) - 1.) * turn(t); giantlight(sh, 'gclone', z * .75 - x * .55 + np.array((0, .45, 0)), np.array((1., .70, .42)) * O('cl_key', 3.2) * u, 12); giantlight(sh, 'gclone2', -z * .8 + x * .5 + np.array((0, .35, 0)), np.array((1., .52, .20)) * O('cl_rim', 6.) * u, 8)
    for q in ('gclone', 'gclone2'): sh.gl[q].light_linking.receiver_collection = sh.cloC
def frame(sh, H, fr, c, opt):
    t, k, L = fr['t'], sh.k, fr['L']; O = lambda q, d: float(opt.get(q, d)); F = GA.flash(t) * O('fl', 1.)
    if sh.storm: sh.storm.set(O('sk', 1.7), O('fk', .22) * F, low=turn(t) if k == 4 else 0., gap=O('gap', v3.num(sh, GAP)))
    if sh.bank:
        near, bw = (O('b0', 2200) + (O('b1', 3900) - O('b0', 2200)) * sm(40.65, 41.4, t), O('bw', 2500)) if GA.NEW34 else (4980. if t >= 41 else -9e3, 400.); op =1.25 if k > 1 else 1.25 * sm(30.75, 32.75, t) ** 1.15; early = 1 - sm(30.5, 31.1, t) if k == 1 else 0.; i = min(range(len(GA.LT)), key=lambda q: abs(GA.LT[q][0] + .06 - t)); px, pz = ((-900, 1500), (820, 1250), (-250, 2050), (1300, 1700))[i % 4]
        sh.bank.set(T=O('bT', kf(t, (29.5, .47), (30.9, .485), (32.4, .52), (33.5, .56)) if k == 1 else .56), open=O('bo', op), dx=-(t - 29.5) * 22., dz=(t - 29.5) * 9., cz=kf(t, (30.8, 2250), (32.6, 1550)) if k == 1 else 1550, rho=O('rho', .030), lx=px, ly=O('ly', 4300), lz=pz, lr=O('lr', -620), lum=O('lum', 1.5) * F, lcol=(.60, .72, 1.), amb=np.array((.050, .072, .116)) * O('bamb', 1.) * (1 + 1.6 * F), warm=np.array((1., .43, .125)) * O('bwarm', 2.7) * (1 + .5 * early), col=(0., 0., 0.), f0=near - .7 * bw if k == 4 else -9e3, f1=near + .3 * bw if k == 4 else -8.9e3)      # shot 4: the cloud thins out before the lens flies in; gone up to 'near', whole again .3 bw behind it
    if sh.gia:
        mx = lambda a, b: a + (b - a) * (turn(t) if k == 4 else 0.); sh.gia.dt = v3.dt(sh, c['shutter']); sh.gia.frame(t, GL.storm(sh)); ig = sm(32.45, 32.6, t) if k == 1 else 1.; giantlight(sh, 'gkey', (-.55, .50, .70), mx(np.array((.55, .70, 1.)) * O('gkey', 3.), np.array((.60, .72, 1.)) * O('gface', 3.0)), 24); giantlight(sh, 'grim', (.62, .30, -.70), np.array((1., .50, .19)) * O('grim', 10.), 6); giantlight(sh, 'grim2', (-.80, .35, -.45), np.array((.45, .62, 1.)) * O('grim2', 2.2), 12); giantlight(sh, 'gbolt', (-.35 if sum(a <= t + .02 for a, _ in GA.LT) in (1, 4, 6, 8, 10, 12, 14, 16) else .45, .75, .50), np.array((.66, .76, 1.)) * O('gbolt', 4.2) * F, 4)
        for o in sh.gia.objs():
            if o.name not in sh.giaC.objects: sh.giaC.objects.link(o)
        if k < 4:
            if not hasattr(sh, 'haiC'): sh.haiC, sh.solC = [bpy.data.collections.new(q) for q in ('GIAHAIR', 'GIASOLID')]; [bpy.context.scene.collection.children.link(q) for q in (sh.haiC, sh.solC)]; H_ = [h[0].o_ for q, h in sh.gia.hair.items() if q != 'brow']; [(sh.haiC if o in H_ else sh.solC).objects.link(o) for o in sh.gia.objs()]
            giantlight(sh, 'grimh', (.62, .30, -.70), np.array((1., .50, .19)) * O('grimh', kf(t, *HAIR)), 6); sh.gl['grimh'].light_linking.receiver_collection = sh.haiC; sh.gl['grim'].light_linking.receiver_collection = sh.solC
        g = sh.gia; fo = [g.skin, g.helm, *g.eyes, *[q for n, q in g.bits.items() if 'teeth' in n], *[h[0].o_ for h in g.hair.values()]]; [sh.faceC.objects.link(o) for o in fo if o.name not in sh.faceC.objects]; cam = GB.filmcam(fr['sub'][0]['cam']); d = GB.unit(cam[0] - g.hm[0][:3, 3]); sd = np.cross((0, 1., 0), d); soft = (3.0 if k < 3 else .5 if k == 3 else mx(1.9, O('nsoft', 1.7))) * (sm(31.2, 32.4, t) if k == 1 else 1.); giantlight(sh, 'gsoft', d * .90 - sd * .34 + np.array((0, .22, 0)) if k < 3 else d * .75 - sd * .62 + np.array((0, .42, 0)), np.array((1., .86, .70)) * O('gsoft', 1.) * soft, 50); sh.gl['gsoft'].light_linking.receiver_collection = sh.faceC      # broad soft light so brows, nose and tusks read
        if k == 4 and (t > 41.5 or 'gfill' in sh.gl):                      # the close-up: a weak cool light from below for beard, robe and armour, which were one black shape; skin and eyes keep their own light
            if not hasattr(sh, 'bodC'): sh.bodC = bpy.data.collections.new('GIABODY'); bpy.context.scene.collection.children.link(sh.bodC); [sh.bodC.objects.link(o) for o in g.objs() if o not in (g.skin, *g.eyes, *g.bits.values(), *[h[0] for h in g.hands.values()])]
            giantlight(sh, 'gfill', d * .75 - sd * .20 - np.array((0, .55, 0)), np.array((.45, .62, 1.)) * O('gfill', 1.2 if GA.NEW34 else 0.) * sm(41.5, 41.9, t), 40).light_linking.receiver_collection = sh.bodC
        GM.set_air(dens=O('dens', .000045), h0=0., hk=-.0011, cool=np.array((.030, .040, .062)) * (1 + 1.1 * F), warm=(.55, .24, .085), sun=sh.dirv(L['sunDir'])); m = sh.gia.m; GM.setv(m['eye'], 'eye', O('eye', mx(1.5, 1.05)) * ig + .05); [GM.setv(m[q], 'crack', O('crack', .7) * (.25 + .75 * ig)) for q in ('jade', 'hand')]; GM.setv(m['gum'], 'maw', .5 * ig); GM.setv(m['metal'], 'ember', O('ember', 1.6) * (.2 + .8 * ig))
    dt = v3.dt(sh, c['shutter']); k == 4 and t > 39.6 and clones(sh); k == 4 and sh.gia and crowd(sh, t, O); k == 3 and threat(sh, fr, t, O); k == 3 and shades(sh, t, O);k == 3 and O('breath', 1) > 0 and sh.br.frame(t, dt, O); sprites(sh, k, t, O); k == 4 and O('breath', 1) > 0 and sh.br.frame(t, dt, O)
    sh.gia and glint(sh, t, O)
    sh.life and sh.life.frame(t, v3.dt(sh, c['shutter']), c, opt)
    sh.sea and sh.sea.frame(O('sy', -330))
