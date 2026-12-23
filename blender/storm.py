"""Storm climb, leap, slam: film 43 - 49.5 s.
0  up the throat of a thunderhead, lit by the sky far above, by lightning and by his own gold, then out into the sunset   1  the leap, sun behind him   2  the staff drives down into the sea of clouds
The far world (thunderheads, horizon, for the leap also the sea) is baked by storm_bake.py and stands behind everything as seen by the camera."""
from fx import *
import realm_life as RL
def material(sh, i, H): return None
def skip(sh, r): return False
VIEW = {'full': ((-180, 180), (-90, 58), 0), 'front': ((-78, 78), (-34, 58), 0), 'down': ((-64, 64), (-46, 50), -62), 'ring': ((-180, 180), (-12, 40), 0)}   # as in storm_bake.py
VIEW.update(d0=((-75, 50), (-36, 42), 0), d1=((-28, 132), (-42, 62), 0), d2=((-32, 98), (-38, 68), 0), d3=((-115, 98), (-44, 50), 0))
def pano(sh, *kinds, proxy=None):
    """camera rays see the baked world in front of the procedural sky; light still comes from the sky and the lamps. Later kinds lie over earlier ones"""
    nt = bpy.context.scene.world.node_tree; N = lambda ty, **k: (lambda n: ([setattr(n, a, v) for a, v in k.items()], n)[1])(nt.nodes.new('ShaderNode' + ty)); K = nt.links.new
    def M(op, a, b=None, clamp=False):
        n = N('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: K(v, n.inputs[i])
        return n.outputs[0]
    g = N('NewGeometry'); s = N('SeparateXYZ'); K(g.outputs['Incoming'], s.inputs[0]); x, y, z = [M('MULTIPLY', s.outputs[i], -1.) for i in range(3)]; d = math.radians; col = al = None
    if proxy:   # the picture lies on a floor `proxy[0]` below and a far wall at `proxy[1]`: as he travels away from the place where it was baked, near clouds slide faster than far ones
        o = sh.panoO = N('CombineXYZ'); t = M('MINIMUM', proxy[1], M('DIVIDE', proxy[0], M('MAXIMUM', M('MULTIPLY', z, -1.), 1e-4))); q = N('VectorMath', operation='NORMALIZE'); c = N('CombineXYZ'); a_ = N('VectorMath', operation='ADD'); K(o.outputs[0], a_.inputs[1]); [K(M('MULTIPLY', v, t), c.inputs[i]) for i, v in enumerate((x, y, z))]; K(c.outputs[0], a_.inputs[0]); K(a_.outputs[0], q.inputs[0]); s = N('SeparateXYZ'); K(q.outputs[0], s.inputs[0]); x, y, z = s.outputs
    for kind in kinds:
        f = f'{ROOT}/out/bl/sto_{kind}.exr'
        if not os.path.exists(f): f = f'{ROOT}/out/bl/sto_{kind}p.exr'
        if not os.path.exists(f): continue
        (l0, l1), (a0, a1), tl = VIEW[kind]; c_, s_ = math.cos(d(tl)), math.sin(d(tl)); Y, Z = (M('ADD', M('MULTIPLY', y, c_), M('MULTIPLY', z, s_)), M('SUBTRACT', M('MULTIPLY', z, c_), M('MULTIPLY', y, s_))) if tl else (y, z)
        u = M('DIVIDE', M('SUBTRACT', M('ARCTAN2', x, Y), d(l0)), d(l1 - l0)); v = M('DIVIDE', M('SUBTRACT', M('ARCSINE', Z), d(a0)), d(a1 - a0)); v = M('ABSOLUTE', v) if proxy else v; c = N('CombineXYZ'); K(u, c.inputs[0]); K(v, c.inputs[1])   # below the painted edge the clouds continue mirrored
        im = bpy.data.images.load(f); im.colorspace_settings.name = 'Linear Rec.709'; im.alpha_mode = 'PREMUL'; tx = N('TexImage', extension='CLIP', interpolation='Cubic'); tx.image = im; K(c.outputs[0], tx.inputs[0]); edge = lambda q, w: M('MULTIPLY', M('MULTIPLY', q, 1 / w, True), M('MULTIPLY', M('SUBTRACT', 1., q), 1 / w, True)); a = tx.outputs[1]
        if col is None: col, al = tx.outputs[0], a; continue
        a = M('MULTIPLY', a, M('MULTIPLY', edge(u, .05), edge(v, .05))); mx = N('Mix', data_type='RGBA'); K(a, mx.inputs[0]); K(col, mx.inputs[6]); K(tx.outputs[0], mx.inputs[7]); col = mx.outputs[2]; al = M('MAXIMUM', al, a)
    if col is None: return None
    em = N('Background'); K(col, em.inputs[0]); em.inputs[1].default_value = 1.; sh.panoK = em.inputs[1]
    out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]; old = out.inputs[0].links[0].from_socket; lp = N('LightPath'); a = M('MULTIPLY', al, lp.outputs['Is Camera Ray']); sh.panoA = am = N('Math', operation='MULTIPLY'); am.inputs[1].default_value = 1.; K(a, am.inputs[0]); mx = N('MixShader'); K(am.outputs[0], mx.inputs[0]); K(old, mx.inputs[1])
    K(em.outputs[0], mx.inputs[2]); K(mx.outputs[0], out.inputs[0]); return mx
def shaftmat():
    t = NT('shaft'); w = t.n('TexCoord').outputs['Object']; d = t.n('Attribute', attribute_name='density').outputs['Fac']; n = t.n('TexNoise', {'Vector': w, 'Scale': .052, 'Detail': 5., 'Roughness': .64}).outputs[0]; d = t.math('MULTIPLY', t.ramp(d, .0, .07), t.ramp(t.math('ADD', d, t.math('MULTIPLY', t.math('SUBTRACT', n, .52), .62)), .05, .62)); k = t.math('MULTIPLY', d, .115)
    v = t.n('VolumePrincipled', {'Color': (.97, .975, .985), 'Density': k, 'Anisotropy': .35, 'Density Attribute': ''}); t.t.links.new(v.outputs[0], t.out.inputs['Volume']); t.m.cycles.volume_interpolation = 'LINEAR'; return t.m
def veilmat():
    t = NT('tear'); d = t.n('Attribute', attribute_name='density').outputs['Fac']; geo = t.n('NewGeometry').outputs['Position']; h = t.n('VectorMath', {0: geo}, operation='SUBTRACT'); h.name = 'HEART'; f = t.n('VectorMath', {0: h.outputs[0], 1: (1., 1., .6)}, operation='MULTIPLY').outputs[0]; r = t.n('VectorMath', {0: f}, operation='LENGTH').outputs['Value']; w = t.n('Math', {0: r}, operation='MULTIPLY'); w.name = 'WIDE'; n = t.n('TexNoise', {'Vector': f, 'Scale': .017, 'Detail': 5., 'Roughness': .62}).outputs[0]
    x = t.math('ADD', w.outputs[0], t.math('MULTIPLY', t.math('SUBTRACT', n, .5), 1.5)); g = t.ramp(x, 1.15, .0); hot = t.n('Math', {0: t.math('POWER', g, 1.7)}, operation='MULTIPLY'); hot.name = 'HOT'; col = t.mix(t.ramp(x, .75, .05), (1., .26, .055), (1., .60, .26)); k_ = t.n('Math', {0: d, 1: .10}, operation='MULTIPLY'); k_.name = 'THICK'; k = k_.outputs[0]
    v = t.n('VolumePrincipled', {'Color': (.95, .955, .97), 'Density': k, 'Anisotropy': .45, 'Density Attribute': '', 'Emission Color': col, 'Emission Strength': t.math('MULTIPLY', k, hot.outputs[0])}); t.t.links.new(v.outputs[0], t.out.inputs['Volume']); t.m.cycles.volume_interpolation = 'LINEAR'; return t.m
def only(sh, nm, objs):
    """light nm shines on these objects only"""
    o = sh.rig.l[nm]; c = bpy.data.collections.get('L_' + nm)
    if c is None: c = bpy.data.collections.new('L_' + nm); bpy.context.scene.collection.children.link(c); o.light_linking.receiver_collection = c
    for q in objs: q.name in c.objects or c.objects.link(q)
BIG = 1.8   # the throat is a kilometre and a half of cloud
def setup(sh, H, opt):
    sh.sea = sh.shaft = None; sh.pano = False
    if sh.layer: return          # the clouds come from tools/plates.py
    if sh.k != 1 and float(opt.get('sea', 1)): sh.sea = Sea(sh, 'sea3', n=1 if sh.k == 0 else 2, hole=True, haze=(.62, .33, .24), hz=(3500, 21000), dens=.034, detail=.42, dscale=.021, tight=True)
    if sh.k == 0: vd = bpy.data.volumes.new('shaft'); vd.filepath = f'{ROOT}/out/bl/sto_shaft.vdb'; vd.grids.load(); vd.materials.append(shaftmat()); sh.shaft = link(bpy.data.objects.new('shaft', vd)); sh.shaft.parent = sh.world; sh.shaft.scale = (BIG,) * 3; sh.shaft.location = (0, 380 * (1 - BIG), 0)
SKY = dict(dust=3.6, sky_el=math.radians(4.5), cir_warm=(12., 4.6, 1.5), cir_cool=(3.0, 1.9, 2.6), sun_ang=1.)
def look(sh, fr, opt):
    t = fr['t']; fr.pop('rain', None) if sh.k else None
    if sh.k == 0:
        k = float(ss(44.90, 45.06, t)); m = lambda a, b: a + (b - a) * k
        lit = float(ss(44.08, 44.22, t) * (1 - ss(44.88, 45.10, t)))          # he sweeps past the lens laughing: a glow from the cloud below keeps the face readable
        if sh.layer: lit *= .45   # no fog between him and his lights any more
        lit += .75 * float(ss(44.58, 44.70, t) * (1 - ss(44.86, 44.96, t)))      # head down before the leap: the crown shades the face
        e, b, f = float(ss(44.80, 45.00, t)), float(ss(44.65, 44.80, t) * (1 - ss(45.05, 45.20, t))), float(ss(44.95, 45.00, t)); b *= float(opt.get('lump', 0))          # the breakout: the lens stops down before the light bursts in, the flash of the film is only a warm breath; lump=1: the somersault cloud glows against it (off by default)
        return dict(SKY, flash=1.5 - 1. * f, flash_g=1.9 - 1.1 * f, shutter=m(.22, .4), sky=m(.012, .15) if sh.layer else m(.05, .15), sunK=m(.02, 1.5) if sh.layer else 1.5, cirrus=m(.4, 1.1), disc=.8, ev=.35 - .80 * e, keyK=m(.8, .9), faceK=m(1.6, 1.9) + 1.2 * lit, fillK=m(.45, .60) + 2.1 * lit, rimK=m(1.2, 1.3), rim2K=m(1.8, 1.), bolt=2.6, bolt_light=1.5 if sh.layer else 4.5, bloom=.12, wb=m(6800, 6400), glow=.5, puff=.18, jin_glow=m(.26, .22) + .16 * b, jin_add=m(.41, .25) + .20 * b, jin_shadow=.90, jin_fill=.20, jin_lit=(2.3, 1.48, .54), jin_mid=(1.10, .54, .13), jin_shade=(.20 + .10 * b, .070 + .060 * b, .018 + .027 * b))      # inside the storm the sun is off: the somersault cloud shines by itself, else it is a brown rock
    if sh.k == 1: up = float(ss(46.25, 46.40, t) * (1 - ss(46.75, 46.95, t))); return dict(SKY, ring=0., sky=.15, sunK=1.55, disc=.0, cirrus=1.1, ev=-.55, faceK=2.3 + 1.1 * up, fillK=.60 + .6 * up, rimK=.9, rim2K=.7, bloom=.07, streak=.05, glow=.35, jin_glow=.27, jin_add=.22, jin_shadow=.85, jin_fill=.20, jin_lit=(2.2, 1.42, .52), jin_mid=(1.12, .58, .155), jin_shade=(.19, .068, .018))
    return dict(SKY, sky=.30, sunK=1.7, sun_dir=(0, .97, .24), disc=.0, cirrus=1.1, ev=-.45, faceK=2.0, fillK=.5, rimK=1.1, bloom=.10, fire=1.4, flute=float(ss(48.50, 48.72, t)), glow=.5, ring=0., flash=.4)
def frame(sh, H, fr, c, opt):
    t = fr['t']; p = sh.pts(np.array([sh.org]))[0]; s = sh.sea; up = np.array([0, 0, 1.])
    if not sh.pano and not sh.layer: sh.pano = True; pano(sh, *(('ring',), ('full', 'front'), ('full', 'down'))[sh.k])
    if sh.k == 0:
        u_ = float(ss(44.18, 44.30, t)); G = float(opt.get('gold', 1)) * (1 - .8 * float(ss(44.8, 45.1, t))); sh.rig.point('gold', p - up * 16, 5.5e5 * G, (1., .42, .10), 5.); sh.shaft and only(sh, 'gold', [sh.shaft]); sh.rig.point('goldh', p - up * 2.6 + sh.camM[:3, 2] * .8, 110 * G * (1 - .5 * u_ if sh.layer else 1.), (1., .52, .16), .7, hero=True)
        u = float(ss(44.18, 44.30, t)); w = float(ss(44.86, 45.02, t)); sh.rig.point('open', p + up * 7. + np.array([1.2, 0, 0]), (3600 - 1200 * w) * (.22 + .5 * w if sh.layer else 1.) * u * (1 - .75 * float(ss(45.1, 45.4, t))), tuple(np.array([.50, .68, 1.15]) * (1 - w) + np.array([1.15, .60, .28]) * w), 2.2, hero=True)   # daylight falls down the throat onto him
        D = float(opt.get('blue', 1)); sh.rig.lamp('skyb', unit((.25, .35, 1.)), np.array([.42, .60, 1.25]) * 4.5 * D * (1 - .7 * float(ss(44.9, 45.1, t))), 55.); sh.shaft and only(sh, 'skyb', [sh.shaft])
        if hasattr(sh, 'panoA'): sh.panoA.inputs[1].default_value = 1. if t > 44.6 else 0.
        if sh.layer: [setattr(sh.rig.l[q], 'hide_render', True) for q in ('gold', 'skyb') if q in sh.rig.l]; return
        sh.shaft.hide_render = bool(t > 45.3)
        if s: s.frame(float(opt.get('sy', 180))); s.hole(0, 0, 700 if t < 45.3 else 90, 130, 0., 80, 60.); [setattr(o, 'hide_render', bool(o.hide_render or t < 44.5)) for *_, o in s.o]
        if t > 44.20:   # the last ceiling of the storm: dark, with a molten heart where the sunset shines through; he flies into it and it tears open
            u = t - 44.97; w = max(u, 0.); R = np.random.default_rng(4); n = 170; a = np.arange(n) * 2.399; e = np.sqrt((np.arange(n) + .5) / n); o_ = 1 - math.exp(-w * 7); W = 560.
            q = np.array([0, 376., 0]) + np.stack([np.cos(a) * W * e * (1 + .9 * o_), R.normal(0, 16, n) - 150 * e ** 2 + 210 * np.exp(-(e / .22) ** 2) * o_ * R.uniform(.5, 1.1, n), np.sin(a) * W * e * (1 + .9 * o_)], 1); r = (34 + 40 * R.random(n)) * (.75 + .55 * e) * (1 - .35 * np.exp(-(e / .16) ** 2) * o_); sh.pm = m = getattr(sh, 'pm', None) or veilmat(); g_ = float(ss(44.12, 44.90, t)); nd = m.node_tree.nodes; c0 = sh.pts(np.array([[0, 376., 0]]))[0]; nd['HEART'].inputs[1].default_value = tuple(c0); nd['WIDE'].inputs[1].default_value = 1 / (55. + 210. * g_ ** 1.6); nd['HOT'].inputs[1].default_value = (.25 + 1.45 * g_ ** 1.4) * float(opt.get('veil', 1)); nd['THICK'].inputs[1].default_value = .10 * (1 - float(ss(.0, .15, u))); o = puffs('tear', np.c_[sh.pts(q), r], m, 2.0, per=74., amp=.80, soft=.6, maxn=6e6) if u < .15 else None
            o and sh.add(o)
        return
    if s or sh.layer:
        L = lerpk(t, LEN); bot = 1900 - L; far = t > 48.40; s and s.frame(float(opt.get('sy', -150)), x0=900); pierce = float(ss(500, -700, bot)); s and s.hole(0, 0, 10 + 420 * pierce ** 1.5, 60 + 260 * pierce, 7. * pierce, 60 + 260 * pierce, 60 + 240 * pierce, (1., .50, .15)); [setattr(o, 'hide_render', bool(o.hide_render or not far)) for *_, o in (s.o if s else ())]
        if hasattr(sh, 'panoA'): sh.panoA.inputs[1].default_value = 0. if far else 1.
        RL.staff(sh, H, fr, c, opt); q = sh.pts(np.array([[0, bot, 0]]))[0]; d = np.linalg.norm(q - sh.camM[:3, 3]); h = max(bot - 350, 60.); sh.rig.point('tip', q, min(7e8, h * h * 270) * float(ss(48.3, 48.7, t)) * float(opt.get('tip', 1)), (1., .44, .11), max(h * .03, .3))
LEN = [(47.45, 1.7), (47.5, 1.9), (47.72, 26), (48.0, 34), (48.22, 220), (48.5, 280), (48.72, 760), (49.0, 900), (49.38, 1470), (49.5, 4900)]
def lerpk(t, K): return float(np.interp(t, *zip(*K)))
