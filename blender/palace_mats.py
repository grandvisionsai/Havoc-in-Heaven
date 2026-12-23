"""Materials of the Heavenly Palace. Every shader ends in AIR(): analytic aerial perspective (height fog + sun-tinted haze) seen by camera rays only, so the kilometres of depth cost nothing."""
import bpy, math, numpy as np
from wkload import NT, ROOT
from film import *
# ------------------------------------------------------------------------------------------------ air
U = {}                                                                                                                       # per-frame uniforms of the air group (value nodes)
def air_group():
    g = bpy.data.node_groups.get('PAL_AIR')
    if g: return g
    g = bpy.data.node_groups.new('PAL_AIR', 'ShaderNodeTree'); I = g.interface.new_socket; I('Shader', in_out='INPUT', socket_type='NodeSocketShader'); I('Amount', in_out='INPUT', socket_type='NodeSocketFloat').default_value = 1.; I('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    t = NT.__new__(NT); t.t = g; t.m = None; gi, go = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
    def val(nm, v): n = g.nodes.new('ShaderNodeValue'); n.outputs[0].default_value = v; n.label = nm; U[nm] = n.outputs[0]; return n.outputs[0]
    def rgb(nm, v): n = g.nodes.new('ShaderNodeRGB'); n.outputs[0].default_value = (*v, 1); n.label = nm; U[nm] = n.outputs[0]; return n.outputs[0]
    def vec(nm, v): n = g.nodes.new('ShaderNodeCombineXYZ'); [setattr(n.inputs[i], 'default_value', v[i]) for i in range(3)]; U[nm] = n; return n.outputs[0]
    M = t.math; geo = g.nodes.new('ShaderNodeNewGeometry'); D = t.n('CameraData').outputs['View Distance']; V = t.n('VectorMath', {0: geo.outputs['Incoming'], 1: (-1., -1., -1.)}, operation='MULTIPLY').outputs[0]; sep = t.n('SeparateXYZ', {0: geo.outputs['Position']}).outputs[2]
    yc, oy, H, k, k0 = val('camy', 0.), val('orgy', 0.), val('H', 260.), val('dens', .00022), val('dens0', .00003); y0 = val('y0', 0.)
    yp = M('ADD', sep, oy); a, b = M('POWER', 2.718, M('DIVIDE', M('SUBTRACT', y0, yc), H)), M('POWER', 2.718, M('DIVIDE', M('SUBTRACT', y0, yp), H)); dy = M('DIVIDE', M('SUBTRACT', yp, yc), H); small = M('LESS_THAN', M('ABSOLUTE', dy), .02); dys = M('ADD', dy, M('MULTIPLY', small, .05)); mean = t.n('Mix', {0: small, 2: M('DIVIDE', M('SUBTRACT', a, b), dys), 3: a}, data_type='FLOAT').outputs[0]
    tau = M('MULTIPLY', D, M('ADD', M('MULTIPLY', mean, k), k0)); f = M('SUBTRACT', 1., M('POWER', 2.718, M('MULTIPLY', tau, -1.))); f = M('MULTIPLY', f, val('max', .97)); lp = t.n('LightPath').outputs['Is Camera Ray']; f = M('MULTIPLY', M('MULTIPLY', f, lp), gi.outputs[1])
    cs = t.n('VectorMath', {0: V, 1: vec('sun', (0, 0, 1))}, operation='DOT_PRODUCT').outputs['Value']; g1 = M('POWER', M('MAXIMUM', cs, 0.), 5.); g2 = M('POWER', M('MAXIMUM', cs, 0.), 60.); away = t.ramp(cs, -.9, .8); col = t.mix(away, rgb('cool', (.26, .33, .47)), rgb('mid', (.60, .50, .42))); col = t.mix(1., col, t.mix(g1, (0., 0., 0.), rgb('warm', (.9, .52, .24))), 'ADD'); col = t.mix(1., col, t.mix(g2, (0., 0., 0.), rgb('core', (1.2, .8, .42))), 'ADD')
    lowf = t.ramp(yp, val('sy0', -250.), val('sy1', 500.)); col = t.mix(lowf, t.mix(1., col, rgb('low', (.80, .84, .95)), 'MULTIPLY'), col)
    e = t.n('Emission', {'Color': col, 'Strength': val('gain', 1.)}); mx = g.nodes.new('ShaderNodeMixShader'); g.links.new(f, mx.inputs[0]); g.links.new(gi.outputs[0], mx.inputs[1]); g.links.new(e.outputs[0], mx.inputs[2]); g.links.new(mx.outputs[0], go.inputs[0]); return g
def air(sh, d, c):
    """update the uniforms: d = direction to the sun (Blender), c = dict of look values"""
    air_group(); U['orgy'].default_value = float(sh.org[1]); U['camy'].default_value = float(sh.org[1] + sh.camM[2, 3]); [setattr(U['sun'].inputs[i], 'default_value', float(d[i])) for i in range(3)]
    for k, v in c.items():
        if k in U: U[k].default_value = (*v, 1) if isinstance(v, (tuple, list)) else float(v)
def AIR(t, shader, amount=1.):
    n = t.t.nodes.new('ShaderNodeGroup'); n.node_tree = air_group(); t.t.links.new(shader, n.inputs[0]); t.set(n.inputs[1], amount); m = t.done(n.outputs[0]); m.cycles.emission_sampling = 'NONE'; return m
# ------------------------------------------------------------------------------------------------ helpers
class T(NT):
    def cr(t, f, *stops):
        """colour ramp: (position, colour) pairs"""
        n = t.n('ValToRGB', {0: f}); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
        return n.outputs[0]
    def sc(t, v, s): return t.n('Mapping', {'Vector': v, 'Scale': s}).outputs[0]
    def xyz(t, v): return t.n('SeparateXYZ', {0: v}).outputs
    def vec(t, x, y, z=0.): return t.n('CombineXYZ', {0: x, 1: y, 2: z}).outputs[0]
    def add(t, *a):
        r = a[0]
        for q in a[1:]: r = t.math('ADD', r, q)
        return r
    def mul(t, *a):
        r = a[0]
        for q in a[1:]: r = t.math('MULTIPLY', r, q)
        return r
    def sub(t, a, b): return t.math('SUBTRACT', a, b)
    def vor(t, v, s, out='Distance', **k): return t.n('TexVoronoi', {'Vector': v, 'Scale': s}, **k).outputs[out]
    def ab_(t, a): return t.math('ABSOLUTE', a)
    def up(t): return t.xyz(t.n('NewGeometry').outputs['Normal'])[2]
    def rnd(t): return t.n('ObjectInfo').outputs['Random']
# ------------------------------------------------------------------------------------------------ rock
def rock(name='pal_rock', moss=1., scale=1., ao='ao'):
    """quartz sandstone / granite karst: bedded, jointed, iron stained, streaked by water, lichen and moss where light and rain reach"""
    t = T(name); M = t.math; P = t.n('TexCoord').outputs['Object']; P = t.sc(P, (scale,) * 3) if scale != 1 else P; ao = t.attr('ao', 'Fac') if ao == 'ao' else t.xyz(t.attr('aM', 'Vector'))[1]; up = t.up()
    big = t.noise(P, .009, 3., .55); med = t.noise(P, .05, 5., .62); fine = t.noise(P, .42, 6., .70); grit = t.noise(P, 2.6, 4., .7)
    w = t.n('VectorMath', {0: P, 1: t.n('CombineXYZ', {0: 0., 1: t.mul(t.sub(med, .5), 9.), 2: 0.}).outputs[0]}, operation='ADD').outputs[0]
    bed = t.noise(t.sc(w, (.004, .16, .004)), 1., 5., .72); bed2 = t.noise(t.sc(w, (.02, .75, .02)), 1., 3., .6); streak = t.noise(t.sc(P, (.16, .010, .16)), 1., 5., .62); streak2 = t.noise(t.sc(P, (.6, .022, .6)), 1., 4., .6)
    cr = t.vor(t.n('VectorMath', {0: t.sc(P, (.11, .045, .11)), 1: t.n('VectorMath', {0: t.n('TexNoise', {'Vector': P, 'Scale': .12, 'Detail': 3.}).outputs[1], 'Scale': .9}, operation='SCALE').outputs[0]}, operation='ADD').outputs[0], 1., feature='DISTANCE_TO_EDGE'); crack = t.ramp(cr, .0, .035)
    base = t.cr(bed, (.28, (.155, .128, .102)), (.42, (.29, .235, .178)), (.52, (.40, .345, .27)), (.62, (.335, .262, .185)), (.76, (.46, .405, .325))); base = t.mix(t.ramp(big, .44, .64, 0., .55), base, (.40, .235, .125)); base = t.mix(t.ramp(big, .56, .36, 0., .6), base, (.27, .272, .268))
    base = t.mix(t.ramp(fine, .30, .72), t.mix(1., base, (.62, .60, .58), 'MULTIPLY'), base); base = t.mix(t.mul(t.ramp(streak, .54, .70), t.ramp(up, .55, .05), .72), base, (.060, .055, .050)); base = t.mix(t.mul(t.ramp(streak2, .60, .72), t.ramp(up, .4, .0), .5), base, (.52, .48, .41)); base = t.mix(t.mul(t.sub(1., crack), .75), base, (.045, .038, .030))
    lich = t.mul(t.ramp(t.noise(P, .30, 7., .78), .60, .70), t.ramp(med, .42, .58), t.ramp(ao, .35, .8)); base = t.mix(t.mul(lich, .55), base, t.mix(t.ramp(grit, .4, .6), (.43, .45, .37), (.30, .335, .24)))
    ms = t.mul(t.ramp(t.add(up, t.mul(t.sub(fine, .5), 1.1), t.mul(t.sub(med, .5), .9)), .40, .74), t.ramp(ao, .15, .5), moss); mc = t.cr(t.noise(P, .9, 5., .7), (.32, (.022, .034, .011)), (.52, (.055, .078, .020)), (.70, (.125, .130, .040))); wet = t.mul(t.ramp(ao, .62, .20), .5); base = t.mix(ms, t.mix(wet, base, t.mix(1., base, (.42, .43, .42), 'MULTIPLY')), mc)
    h = t.add(t.mul(bed2, .55), t.mul(fine, 1.9), t.mul(grit, .30), t.mul(crack, .9), t.mul(bed, 1.2), t.mul(ms, .6)); n = t.bump(h, 1.15, .95)
    b = t.n('BsdfPrincipled', {'Base Color': t.mix(1., base, t.cr(ao, (.0, (.42, .40, .40)), (.55, (1., 1., 1.))), 'MULTIPLY'), 'Roughness': t.ramp(t.add(fine, t.mul(ms, .3)), .2, .9, .62, .96), 'Specular IOR Level': .35, 'Normal': n}); return AIR(t, b.outputs[0])
# ------------------------------------------------------------------------------------------------ architecture
_I = {}
class K(T):
    """builder with the attributes every palace mesh carries: v rest position (shifted per instance), uv, ao, up, r instance random"""
    def __init__(t, name, inst=True, s=1.):
        super().__init__(name); v = t.attr('rest', 'Vector'); t.r = t.rnd(); t.p = v; o = t.n('VectorMath', {0: v, 'Scale': s}, operation='SCALE').outputs[0]; t.v = t.n('VectorMath', {0: o, 1: t.vec(t.mul(t.r, 311.), t.mul(t.r, 97.), t.mul(t.r, 173.))}, operation='ADD').outputs[0] if inst else o; t.uv = t.n('UVMap', uv_map='uv').outputs[0]; q = t.xyz(t.uv); t.x, t.y = q[0], q[1]; a = t.xyz(t.attr('aM', 'Vector')); t.id, t.ao = a[0], a[1]
    def img(t, nm, u, v, color=False):
        k = nm; im = _I.get(k) or _I.setdefault(k, bpy.data.images.load(f'{ROOT}/out/bl/pal_tex_{nm}.png')); im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'; q = t.n('TexImage', {'Vector': t.vec(u, v)}, image=im, interpolation='Linear').outputs[0]; return q if color else t.n('SeparateColor', {0: q}).outputs
    def fl(t, a): return t.math('FLOOR', a)
    def fr(t, a): return t.math('FRACT', a)
    def ab(t, a): return t.math('ABSOLUTE', a)
    def rn(t, a, b, c=0.): return t.n('TexWhiteNoise', {'Vector': t.vec(a, b, c)}, noise_dimensions='3D').outputs
    def dark(t, c, k): return t.mix(1., c, k if hasattr(k, 'is_output') or isinstance(k, tuple) else (k, k, k), 'MULTIPLY')
    def grey(t, f): return t.n('CombineColor', {0: f, 1: f, 2: f}).outputs[0]
    def edge(t, lo=.10, hi=.50): return t.ramp(t.attr('cav', 'Fac'), lo, hi)                                             # cavity baked per vertex (palace_set.cavity): + ridge, - recess
    def pit(t, lo=-.08, hi=-.45): return t.ramp(t.attr('cav', 'Fac'), lo, hi)
    def streak(t, fx=1.1, fy=.055, s=0.): return t.noise(t.sc(t.v, (fx, fy, fx)), 1., 5., .62)
    def fin(t, col, rough, h=None, d=1., st=1., metal=0., coat=0., cr=.12, em=None, ems=0., spec=.5, trans=None, amount=1., mix=None):
        nr = t.bump(h, d, st) if h is not None else None; q = {'Base Color': col, 'Roughness': rough, 'Metallic': metal, 'Specular IOR Level': spec}
        if nr is not None: q['Normal'] = nr
        if hasattr(coat, 'is_output') or coat: q['Coat Weight'] = coat; q['Coat Roughness'] = cr
        if em is not None: q['Emission Color'] = em; q['Emission Strength'] = ems
        b = t.n('BsdfPrincipled', q).outputs[0]
        if trans: b = t.n('MixShader', {0: trans[0], 1: b, 2: t.n('BsdfTranslucent', {'Color': trans[1], **({'Normal': nr} if nr is not None else {})}).outputs[0]}).outputs[0]
        return AIR(t, b, amount)
def dust(t, c, k=.5):
    """pale wind-blown dust and pollen on what faces the sky, soot and grime where the rain never washes"""
    up = t.up(); d = t.mul(t.ramp(t.add(up, t.mul(t.sub(t.noise(t.v, 1.7, 5., .68), .5), .9)), .35, .95), k); c = t.mix(d, c, (.36, .31, .24)); return t.mix(1., c, t.cr(t.ao, (0., (.16, .13, .115)), (.5, (.66, .62, .60)), (.9, (1., 1., 1.))), 'MULTIPLY')
def lacquer(gilt=0., pat=1., s=1.):
    """vermilion lacquer over hemp and clay on timber: sun-chalked, crazed, flaking to primer and bare grey wood; gilt: cloud scrolls in gold leaf"""
    t = K('pal_lacq', s=s); v = t.v; big = t.noise(v, .22, 4., .6); grain = t.noise(t.sc(v, (7., .55, 7.)), 1., 5., .65); worn = t.noise(v, 1.5, 9., .74); st = t.streak(); w = t.n('VectorMath', {0: t.sc(v, (4.2, 2.4, 4.2)), 1: t.n('TexNoise', {'Vector': v, 'Scale': 3., 'Detail': 3.}).outputs[1]}, operation='ADD').outputs[0]; cq = t.ramp(t.vor(w, 1., feature='DISTANCE_TO_EDGE'), 0., .045)
    c = t.cr(t.add(t.mul(big, .6), t.mul(grain, .4)), (.34, (.105, .0070, .0045)), (.50, (.200, .0135, .0070)), (.66, (.270, .027, .0125))); c = t.mix(t.mul(t.ramp(st, .54, .72), .30), c, (.30, .075, .040)); c = t.mix(t.mul(t.ramp(t.streak(.8, .035), .56, .72), .6), c, (.050, .016, .012)); c = t.mix(t.mul(t.sub(1., cq), .55), c, (.055, .014, .010))
    a = t.add(worn, t.mul(t.sub(.6, t.ao), .10)); prim, bare = t.ramp(a, .655, .672), t.ramp(a, .690, .71); rough = t.add(t.ramp(worn, .3, .7, .24, .46), t.mul(prim, .4)); h = t.add(t.mul(grain, .010), t.mul(cq, .006), t.mul(prim, -.018), t.mul(bare, -.02)); met = 0.
    if gilt:
        im = t.img('scroll', t.mul(t.x, .205 * pat), t.mul(t.y, .205 * pat)); pr = t.ramp(t.noise(v, .16 * pat, 2., .5), .44, .52); g = t.mul(im[1], pr, t.ramp(worn, .62, .52), gilt); c = t.mix(g, c, t.mix(t.ramp(grain, .35, .65), (.42, .22, .065), (.86, .54, .20))); met = t.mul(g, .92); rough = t.mix(g, t.grey(rough), (.34, .34, .34)); h = t.add(h, t.mul(im[0], pr, .055 / pat))
    c = t.mix(prim, c, (.30, .215, .140)); c = t.mix(bare, c, t.mix(t.ramp(grain, .4, .6), (.075, .050, .034), (.185, .135, .095))); return t.fin(dust(t, c, .35), rough, h, 1., 1., met, coat=t.mul(t.sub(1., prim), .30), cr=.16)
def tiles(pitch=1., azure=0, gild=0.):
    """glazed roof: every tile fired differently, rolls bright, pans dark with moss and washed soil, chips to the clay"""
    t = K('pal_tile'); v = t.v; x, y = t.x, t.mul(t.y, .55); f = t.fr(x); fy = t.fr(y); r = t.rn(t.fl(x), t.fl(y), t.mul(t.r, 77.)); r1, rc = r[0], t.n('SeparateColor', {0: r[1]}).outputs; k = 1. / max(pitch, .5) ** .5; big = t.noise(v, .05 * k, 4., .6); med = t.noise(v, .55 * k, 6., .7); patch = t.noise(v, .16 * k, 5., .66)
    roll = t.math('SQRT', t.math('MAXIMUM', t.sub(1., t.math('POWER', t.sub(t.mul(f, 4.), 1.), 2.)), 0.)); roll = t.mul(roll, t.math('LESS_THAN', f, .5)); pan = t.ramp(roll, .45, .0)
    if azure: c = t.cr(r1, (.0, (.012, .055, .110)), (.5, (.020, .110, .165)), (.9, (.050, .175, .185)), (1., (.10, .13, .10)))
    else: c = t.cr(r1, (.0, (.300, .118, .014)), (.35, (.455, .205, .022)), (.75, (.590, .305, .042)), (.93, (.50, .30, .085)), (1., (.22, .13, .035)))
    c = t.mix(t.mul(t.ramp(big, .40, .66), .45), c, t.dark(c, (.46, .42, .40))); chip = t.mul(t.ramp(t.noise(v, 2.4 * k, 5., .7), .63, .66), t.math('GREATER_THAN', rc[1], .55)); c = t.mix(chip, c, (.255, .130, .080)); c = t.mix(t.mul(pan, .62), c, t.mix(t.ramp(med, .4, .6), (.045, .030, .018), (.105, .080, .050)))
    moss = t.mul(t.ramp(t.add(patch, t.mul(pan, .16), t.mul(t.sub(med, .5), .35)), .56, .70), .85); c = t.mix(moss, c, t.mix(t.ramp(med, .4, .65), (.030, .040, .012), (.110, .115, .035))); soot = t.mul(t.ramp(t.noise(t.sc(t.uv, (.9, .06, 1.)), 1., 5., .6), .52, .74), .55); c = t.mix(soot, c, (.030, .024, .019)); c = t.mix(t.mul(t.ramp(fy, .90, 1.), .55), c, t.dark(c, .35))
    if gild: c = t.mix(.35, c, (.80, .46, .13))
    ro = t.add(t.ramp(med, .3, .7, .16, .42), t.mul(rc[2], .10), t.mul(moss, .5), t.mul(chip, .4), t.mul(pan, .2)); h = t.add(t.mul(roll, .24 * pitch), t.mul(t.ramp(fy, 0., .95), .06 * pitch), t.mul(rc[0], .03 * pitch), t.mul(moss, .05 * pitch), t.mul(med, .02 * pitch)); c = t.mix(1., c, t.cr(t.ao, (0., (.3, .27, .25)), (.6, (1., 1., 1.))), 'MULTIPLY'); return t.fin(c, ro, h, 1., .9, .35 if gild else 0.)
def gold(kind='lei', s=1., bright=1., ps=1.):
    """fire-gilt bronze after centuries: gold left on the crowns, brown-black oxide in the recesses, a breath of verdigris"""
    t = K('pal_gold_' + kind, s=s); v = t.v; n1 = t.noise(v, .45, 6., .66); n2 = t.noise(v, 5., 6., .7); e = t.edge(); pit = t.pit(); H = K1 = None
    if kind == 'scale': im = t.img('scale', t.mul(t.x, .5), t.mul(t.y, .5)); H, K1 = im[0], im[1]
    elif kind == 'lei': im = t.img('lei', t.mul(t.x, .55 * ps), t.mul(t.y, .55 * ps)); H, K1 = im[0], im[1]
    elif kind == 'scroll': im = t.img('scroll', t.mul(t.x, .22 * ps), t.mul(t.y, .22 * ps)); H, K1 = im[0], im[1]
    d = t.add(t.mul(t.sub(1., t.ao), .95), t.mul(pit, .8), t.mul(t.ramp(n1, .46, .70), .62), t.mul(t.ramp(t.streak(.9, .06), .55, .72), .35))
    if H is not None: d = t.add(d, t.mul(t.sub(1., H), .42))
    d = t.math('MINIMUM', t.math('MAXIMUM', t.sub(d, t.mul(e, .7)), 0.), 1.); c = t.mix(t.ramp(n2, .3, .7), (.48, .262, .078), (.80, .50, .185)); c = t.mix(t.mul(e, .8), c, (.98, .74, .40))
    if K1 is not None: c = t.mix(t.mul(K1, .35), c, (.92, .62, .27))
    c = t.mix(d, c, t.mix(t.ramp(n2, .4, .6), (.030, .018, .010), (.095, .056, .026))); vg = t.mul(t.ramp(t.noise(v, .9, 7., .74), .60, .70), t.ramp(d, .35, .8), .75); c = t.mix(vg, c, (.120, .215, .165)); c = t.dark(c, bright) if bright != 1 else c
    h = t.add(t.mul(n2, .012), *([t.mul(H, .16 if kind == 'scale' else .05 / ps)] if H is not None else [])); return t.fin(c, t.add(t.ramp(n2, .3, .7, .22, .40), t.mul(d, .30), t.mul(vg, .2)), h, 1. / s, 1., t.math('MAXIMUM', t.sub(1., t.add(t.mul(d, .45), t.mul(vg, .5))), 0.))
def painted(kind='paint'):
    """mineral-pigment ornament (azurite, malachite, gold leaf) faded by a thousand summers, flaking off the timber"""
    t = K('pal_' + kind); v = t.v; a, b = (t.mul(t.x, .08), t.add(t.mul(t.y, .5), .25)) if kind == 'paint' else (t.mul(t.x, .25), t.y); c = t.img(kind + '_c', a, b, True); im = t.img(kind, a, b); n = t.noise(v, .8, 6., .7); f = t.noise(v, 3.1, 8., .75); gd = im[1]; c = t.mix(gd, c, t.mix(t.ramp(f, .35, .65), (.34, .18, .055), (.78, .50, .20)))
    c = t.n('HueSaturation', {'Color': c, 'Saturation': t.ramp(n, .3, .7, .92, .60), 'Value': t.ramp(f, .3, .7, .72, 1.08)}).outputs[0]; fl = t.ramp(t.add(f, t.mul(t.sub(n, .5), .35)), .60, .635); c = t.mix(fl, c, t.mix(t.ramp(n, .4, .6), (.080, .052, .036), (.215, .160, .115))); c = t.mix(t.mul(t.ramp(t.streak(1.3, .3), .52, .72), .5), c, (.030, .022, .018)); return t.fin(dust(t, c, .4), t.sub(.78, t.mul(gd, .38)), t.add(t.mul(im[0], .05), t.mul(fl, -.012), t.mul(f, .006)), 1., 1., t.mul(gd, t.sub(1., fl), .8))
def soffit(pitch=1.):
    t = K('pal_soffit'); f = t.ab(t.sub(t.fr(t.x), .5)); raf = t.ramp(f, .19, .24); n = t.noise(t.v, 1.2, 6., .7); hh = t.math('SQRT', t.math('MAXIMUM', t.sub(1., t.math('POWER', t.mul(t.sub(.5, f), 3.6), 2.)), 0.)); g = t.noise(t.sc(t.v, (3., 3., 3.)), 1., 5., .7); c = t.mix(raf, t.mix(g, (.115, .030, .017), (.20, .060, .030)), t.mix(t.ramp(n, .35, .65), (.032, .098, .076), (.075, .160, .115))); c = t.mix(t.ramp(n, .60, .64), c, (.12, .082, .055)); c = t.mix(1., c, t.cr(t.ao, (0., (.30, .26, .24)), (.7, (1., 1., 1.))), 'MULTIPLY'); return t.fin(c, .72, t.add(t.mul(hh, raf, .22 * pitch), t.mul(g, .01)), 1.)
def lattice(glow=1.):
    """carved lattice doors and windows, lamplight behind oiled paper"""
    t = K('pal_lattice'); p = t.mul(t.x, 1.); pn = t.fl(t.mul(p, 1 / 3.)); qx = t.sub(t.mul(t.fr(t.mul(p, 1 / 3.)), 3.), 1.5); a, b = t.mul(t.add(qx, t.y), 1.3), t.mul(t.sub(t.y, qx), 1.3); g = lambda z: t.ramp(t.ab(t.sub(t.fr(z), .5)), .36, .43); sq = lambda z: t.ramp(t.ab(t.sub(t.fr(z), .5)), .42, .47); mun = t.math('MAXIMUM', t.math('MAXIMUM', g(a), g(b)), t.math('MAXIMUM', sq(t.mul(qx, 1.3)), sq(t.mul(t.y, 1.3)))); frm = t.ramp(t.ab(qx), 1.22, 1.30); low = t.math('LESS_THAN', t.y, .9); wood = t.math('MAXIMUM', t.math('MAXIMUM', mun, frm), low); n = t.noise(t.v, 1.6, 7., .7)
    im = t.img('scroll', t.mul(t.x, .5), t.mul(t.y, .5)); c = t.mix(t.ramp(n, .3, .7), (.110, .016, .010), (.235, .038, .020)); c = t.mix(t.mul(low, im[1], .8), c, (.48, .27, .09)); c = t.mix(t.ramp(n, .60, .64), c, (.15, .11, .08)); r = t.rn(pn, t.fl(t.mul(t.xyz(t.p)[1], .11)), t.mul(t.r, 53.))[0]; lamp = t.mul(t.ramp(r, .25, .95, .10, 1.), t.math('POWER', 2.718, t.mul(t.math('POWER', t.sub(t.y, 2.1), 2.), -.28)), t.ramp(t.noise(t.v, .5, 3., .6), .25, .7, .5, 1.2)); em = t.mix(lamp, (1., .25, .045), (1., .50, .17))
    return t.fin(t.mix(wood, (.30, .20, .12), dust(t, c, .3)), .62, t.add(t.mul(wood, .10), t.mul(low, im[0], .05)), 1., 1., em=em, ems=t.mul(t.sub(1., wood), lamp, 2.6 * glow))
def wall():
    t = K('pal_wall'); n = t.noise(t.v, .5, 7., .68); st = t.streak(.5, .03); c = t.cr(t.add(t.mul(n, .55), t.mul(st, .45)), (.36, (.135, .022, .013)), (.50, (.255, .052, .028)), (.64, (.38, .125, .070))); fl = t.ramp(t.noise(t.v, .33, 9., .72), .605, .63); br = t.n('TexBrick', {'Vector': t.vec(t.add(t.xyz(t.p)[0], t.xyz(t.p)[2]), t.xyz(t.p)[1]), 'Color1': (.17, .15, .13), 'Color2': (.25, .22, .19), 'Mortar': (.34, .31, .27), 'Scale': 1., 'Mortar Size': .02, 'Brick Width': .55, 'Row Height': .17}); c = t.mix(fl, c, br.outputs[0]); return t.fin(dust(t, c, .4), .86, t.add(t.mul(n, .05), t.mul(fl, -.05), t.mul(t.mul(fl, br.outputs[1]), -.02)), 1.)
def stone(kind='plain', s=1.):
    """white marble gone grey: soft veins, black rain streaks, moss in the joints, a wet sheen on treads; kind plain | relief | stair | floor | mason"""
    t = K('pal_stone_' + kind, inst=kind != 'floor'); v = t.v; w = t.n('VectorMath', {0: v, 1: t.n('VectorMath', {0: t.n('TexNoise', {'Vector': v, 'Scale': .11, 'Detail': 5.}).outputs[1], 'Scale': 7.}, operation='SCALE').outputs[0]}, operation='ADD').outputs[0]; vn = t.noise(w, .10, 6., .6); n = t.noise(v, .7, 7., .7); g = t.noise(v, 6., 5., .7); vein = t.ramp(t.ab(t.sub(vn, .5)), .028, .0); P = t.xyz(t.p); up = t.up()
    c = t.mix(t.ramp(vn, .40, .64), (.50, .475, .415), (.335, .355, .325)); c = t.mix(t.mul(vein, .5), c, (.13, .15, .14)); h = t.add(t.mul(n, .03), t.mul(g, .008)); jo = None; ro = t.ramp(n, .3, .7, .36, .62); aoK = t.ao; crev = t.ramp(t.ao, .7, .2)
    if kind == 'relief': im = t.img('scroll', t.mul(t.x, .30), t.mul(t.y, .30)); c = t.mix(t.ramp(im[0], .62, .15), c, t.dark(c, (.26, .23, .20))); h = t.add(h, t.mul(im[0], .11)); c = t.mix(t.mul(im[1], t.ramp(n, .60, .5), .22), c, (.62, .43, .19))
    if kind == 'stair': f = t.fr(t.y); c = t.mix(t.ramp(f, .20, .0), c, t.dark(c, (.22, .20, .18))); h = t.add(h, t.mul(t.ramp(f, .0, .3), .10))
    if kind in ('floor', 'mason'):
        side = t.math('GREATER_THAN', t.ab(t.xyz(t.n('NewGeometry').outputs['True Normal'])[0]), .6); a, b, W, H = (t.x, t.y, 3.0, 1.5) if kind == 'floor' else (t.n('Mix', {0: side, 2: P[0], 3: P[2]}, data_type='FLOAT').outputs[0], P[1], 2.9, 1.15); row = t.fl(t.mul(b, 1 / H)); u = t.add(t.mul(a, 1 / W), t.mul(t.rn(row, 3.)[0], 1.)); r = t.rn(t.fl(u), row, 5.); r0 = r[0]; q = t.n('SeparateColor', {0: r[1]}).outputs; ex = t.mul(t.sub(.5, t.ab(t.sub(t.fr(u), .5))), W); ey = t.mul(t.sub(.5, t.ab(t.sub(t.fr(t.mul(b, 1 / H)), .5))), H); e = t.math('MINIMUM', ex, ey); wob = t.mul(t.sub(n, .5), .10); jo = t.ramp(t.add(e, wob), .075, .015); tint = t.cr(r0, (0., (.56, .55, .53)), (.45, (.84, .82, .78)), (.8, (1.06, 1.02, .95)), (1., (1.0, .86, .72))); c = t.mix(1., c, tint, 'MULTIPLY')
        if kind == 'mason': c = t.mix(.55, c, t.mix(1., t.mix(n, (.23, .205, .17), (.40, .355, .285)), tint, 'MULTIPLY'))
        c = t.mix(t.mul(jo, .85), c, t.mix(t.ramp(n, .45, .60), (.045, .036, .027), (.060, .070, .024))); h = t.add(h, t.mul(jo, -.08), t.mul(q[0], .05 if kind == 'mason' else .012), t.mul(t.ramp(e, .0, .22), .05 if kind == 'mason' else .01)); crev = t.math('MAXIMUM', crev, t.mul(jo, .8))
    st = t.mul(t.ramp(t.streak(.55, .022), .50, .70), t.ramp(up, .6, .1)); c = t.mix(t.mul(st, .72), c, (.052, .048, .042)); c = t.mix(t.mul(t.ramp(t.streak(1.7, .05), .60, .72), t.ramp(up, .5, .0), .4), c, (.34, .235, .13)); ms = t.mul(t.ramp(t.add(n, t.mul(crev, .22), t.mul(t.ramp(up, .3, .9), .05)), .585, .70), .85); c = t.mix(ms, c, t.mix(t.ramp(g, .4, .62), (.028, .036, .012), (.105, .112, .038))); c = t.mix(1., c, t.cr(t.ao, (0., (.20, .18, .165)), (.7, (1., 1., 1.))), 'MULTIPLY')
    if kind in ('floor', 'stair'): wet = t.mul(t.ramp(t.noise(v, .16, 5., .6), .50, .62), t.ramp(up, .7, .95)); ro = t.mix(t.mul(wet, t.sub(1., ms)), t.grey(ro), (.09, .09, .09)); c = t.mix(t.mul(wet, .55), c, t.dark(c, (.42, .42, .43))); h = t.mul(h, t.sub(1., t.mul(wet, .75)))
    return t.fin(c, ro if kind in ('floor', 'stair') else t.add(ro, t.mul(ms, .3)), h, 1., 1.)
def colfloor():
    """polished black stone, pale aisles, worn brass inlay: the mirror of the colonnade"""
    t = K('pal_colf', inst=False); P = t.xyz(t.p); u, w = t.add(t.mul(P[0], 1 / 72.), .5), t.add(t.mul(t.sub(2000., P[2]), 1 / 24.), .5); im = t.img('colf', u, w); n = t.noise(t.v, .5, 7., .7); g = t.noise(t.v, 7., 5., .7); vn = t.noise(t.n('VectorMath', {0: t.v, 1: t.n('VectorMath', {0: t.n('TexNoise', {'Vector': t.v, 'Scale': .13, 'Detail': 5.}).outputs[1], 'Scale': 6.}, operation='SCALE').outputs[0]}, operation='ADD').outputs[0], .16, 6., .62); vein = t.ramp(t.ab(t.sub(vn, .5)), .020, 0.)
    dk = t.mix(t.ramp(vn, .38, .66), (.012, .017, .015), (.045, .060, .050)); dk = t.mix(t.mul(vein, .65), dk, (.27, .27, .22)); pl = t.mix(t.ramp(vn, .38, .66), (.40, .37, .31), (.23, .245, .215)); pl = t.mix(t.mul(vein, .5), pl, (.09, .10, .09)); c = t.mix(im[1], dk, pl); c = t.dark(c, t.grey(t.ramp(im[2], 0., 1., .68, 1.12))); jx = lambda q: t.ramp(t.ab(t.sub(t.fr(t.mul(q, 1 / 3.)), .5)), .492, .499); jo = t.math('MAXIMUM', jx(P[0]), jx(t.sub(2000., P[2]))); jo = t.mul(jo, t.sub(1., im[0])); c = t.mix(t.mul(jo, .8), c, (.02, .017, .013))
    gd = t.mul(im[0], t.ramp(n, .66, .56)); c = t.mix(im[0], c, t.mix(t.ramp(g, .35, .65), (.20, .11, .035), (.70, .43, .16))); dst = t.mul(t.ramp(t.add(n, t.mul(t.sub(t.noise(t.v, .06, 3.), .5), .5)), .46, .72), .55); c = t.mix(dst, c, (.17, .145, .11)); ro = t.add(t.ramp(n, .32, .7, .055, .26), t.mul(g, .05), t.mul(dst, .32)); return t.fin(c, ro, t.add(t.mul(jo, -.02), t.mul(im[0], .004), t.mul(g, .0010), t.mul(t.noise(t.v, .4, 2.), .012), t.mul(im[2], .004)), 1., 1., t.mul(gd, .9))
def eave(pitch=1.):
    t = K('pal_eave'); X = t.sub(t.fr(t.add(t.x, .25)), .5); Y = t.sub(t.y, .45); d = t.math('SQRT', t.add(t.mul(X, X), t.mul(Y, Y, .64))); disc = t.ramp(d, .40, .36); rim = t.ramp(t.ab(t.sub(d, .31)), .05, .02); n = t.noise(t.v, 1.4, 7., .7); boss = t.ramp(d, .16, .02); r = t.rn(t.fl(t.add(t.x, .25)), 1., t.mul(t.r, 31.))[0]; c = t.mix(r, (.33, .155, .022), (.56, .31, .055)); c = t.mix(t.mul(t.sub(1., t.math('MAXIMUM', rim, boss)), .55), c, t.dark(c, (.30, .26, .24))); c = t.mix(disc, (.050, .032, .020), c); c = t.mix(t.ramp(n, .56, .68), c, (.075, .062, .035)); return t.fin(c, t.ramp(n, .3, .7, .24, .5), t.add(t.mul(disc, .16 * pitch), t.mul(rim, .06 * pitch), t.mul(boss, .08 * pitch)), 1.)
def glow(k=4.): t = K('pal_glow'); return t.fin((.5, .25, .08), .5, em=t.mix(t.ramp(t.n('LayerWeight', {'Blend': .4}).outputs['Facing'], 0., .9), (1., .58, .17), (1., .30, .040)), ems=k * .72)
def flame(k=.8):
    """fire on the stone lamps (slot 110, palace_set.wicks): attribute fl = height 0..1, 1/size, seed; pale gold at the wick, orange towards rim and tip, eaten into tongues by a noise that climbs"""
    t = K('pal_flame', inst=False); q = t.xyz(t.attr('fl', 'Vector')); h, P = q[0], t.xyz(t.p); tv = t.n('Value'); tv.outputs[0].default_value = 0.; TIME.append(tv.outputs[0]); sd = t.add(t.mul(q[2], 37.), t.mul(t.r, 91.)); u = t.mul(q[1], 3.4); n = t.noise(t.vec(t.add(t.mul(P[0], u), sd), t.sub(t.mul(h, 1.7), t.mul(tv.outputs[0], 2.3)), t.add(t.mul(P[2], u), sd)), 1., 3., .6); co = t.sub(1., t.n('LayerWeight', {'Blend': .5}).outputs['Facing']); n = t.sub(n, .5)
    al = t.mul(t.ramp(t.add(t.mul(co, 1.18), t.mul(h, -.60), t.mul(n, t.add(.8, t.mul(h, 2.4)))), .14, .56), t.ramp(h, -.02, .08)); ht = t.add(t.mul(co, t.sub(1., t.mul(h, .85))), t.mul(n, .8)); col = t.cr(ht, (.10, (1., .105, .008)), (.42, (1., .25, .030)), (.82, (1., .52, .14)))
    return AIR(t, t.n('MixShader', {0: al, 1: t.n('BsdfTransparent').outputs[0], 2: t.n('Emission', {'Color': col, 'Strength': t.mul(t.ramp(ht, .08, .85, 1.2, 7.5), k)}).outputs[0]}).outputs[0], al)
def lantern(k=1.):
    """red silk over bamboo ribs, flame low inside"""
    t = K('pal_lantern'); co = t.math('POWER', t.sub(1., t.n('LayerWeight', {'Blend': .5}).outputs['Facing']), 1.3); rib = t.ramp(t.ab(t.sub(t.fr(t.mul(t.x, 2.2)), .5)), .44, .49); n = t.noise(t.v, 3., 5., .7); em = t.mix(co, (.80, .050, .006), (1., .37, .065)); return t.fin(t.mix(n, (.26, .016, .010), (.42, .035, .016)), .5, t.mul(rib, .02), 1., em=em, ems=t.mul(t.add(.35, t.mul(co, 2.3)), t.sub(1., t.mul(rib, .75)), t.ramp(n, .3, .7, .65, 1.15), t.ramp(t.r, 0., 1., .75, 1.25), k * 1.05))
def plain(nm, col, ro=.8, metal=0.): t = K('pal_' + nm); n = t.noise(t.v, 1.5, 6., .7); return t.fin(dust(t, t.mix(n, t.dark(col, .6) if hasattr(col, 'is_output') else tuple(q * .6 for q in col), col), .3), ro, t.mul(n, .03), 1., 1., metal)
def silk():
    """heavy crimson brocade with gold thread, sun coming through the weave"""
    t = K('pal_silk'); im = t.img('silk', t.x, t.y); n = t.noise(t.sc(t.uv, (3., 9., 1.)), 1., 6., .7); wv = t.n('TexWave', {'Vector': t.uv, 'Scale': 90., 'Distortion': .5}).outputs[1]; c = t.mix(t.ramp(n, .3, .7), (.180, .010, .008), (.32, .026, .016)); c = t.mix(t.mul(t.ramp(t.y, .22, .0), .5), c, (.07, .012, .009)); g = im[1]; c = t.mix(g, c, t.mix(n, (.40, .22, .07), (.78, .50, .19))); return t.fin(c, t.sub(.74, t.mul(g, .3)), t.add(t.mul(im[0], .02), t.mul(wv, .004)), 1., 1., t.mul(g, .6), trans=(t.mul(t.sub(1., g), .42), (.62, .045, .020)))
def general():
    """heavenly general: weathered bronze-green stone under gilded lamellar armour, 46 m tall"""
    t = K('pal_general', inst=False); P = t.xyz(t.p); a = t.add(t.mul(t.math('ARCTAN2', P[0], P[2]), 1 / 6.28318), .5); y = t.mul(t.sub(P[1], 9.), 1 / 46.); im = t.img('general', a, y); n = t.noise(t.v, .5, 7., .7); g = t.noise(t.v, 4., 5., .7); e = t.edge(.08, .42); st = t.ramp(t.streak(.5, .03), .50, .70); c = t.mix(t.ramp(n, .35, .65), (.235, .225, .195), (.40, .375, .315)); gd = t.mul(im[1], t.ramp(n, .68, .52)); c = t.mix(im[2], c, (.12, .105, .085)); c = t.mix(gd, c, t.mix(t.ramp(g, .35, .65), (.42, .23, .07), (.80, .50, .19))); c = t.mix(t.mul(t.sub(1., im[0]), .72), c, (.030, .024, .018)); c = t.mix(t.mul(st, .6), c, (.05, .045, .038)); c = t.mix(t.mul(t.ramp(n, .60, .72), .6), c, (.10, .165, .125)); c = t.mix(t.mul(e, .4), c, (.62, .50, .34)); c = t.mix(1., c, t.cr(t.ao, (0., (.14, .12, .11)), (.7, (1., 1., 1.))), 'MULTIPLY'); return t.fin(c, t.ramp(g, .3, .7, .34, .62), t.add(t.mul(im[0], .42), t.mul(n, .10), t.mul(g, .02)), 1., .9, t.mul(gd, .85))
RINGEM = next((float(q[7:]) for q in __import__('sys').argv if q.startswith('ringem=')), .28)
def ringgold():
    """the great rings: gilt bronze with chased bands of cloud, meander and script"""
    t = K('pal_ring'); b = t.fl(t.y); f = t.fr(t.y); n1, n2 = t.noise(t.v, .05, 6., .68), t.noise(t.v, .9, 6., .7); a = t.img('scroll', t.mul(t.x, 1 / 26.), t.mul(f, .5)); l = t.img('lei', t.mul(t.x, 1 / 7.), f); od = t.math('LESS_THAN', t.math('FLOORED_MODULO', b, 2.), .5); h = t.n('Mix', {0: od, 2: a[0], 3: l[0]}, data_type='FLOAT').outputs[0]; ed = t.ramp(t.ab(t.sub(f, .5)), .43, .47); h = t.math('MAXIMUM', h, ed); d = t.math('MINIMUM', t.add(t.mul(t.sub(1., h), .50), t.mul(t.ramp(n1, .45, .7), .30)), 1.); c = t.mix(t.ramp(n2, .3, .7), (.52, .29, .085), (.86, .55, .21)); c = t.mix(d, c, (.15, .085, .032)); return t.fin(c, t.add(t.ramp(n2, .3, .7, .16, .30), t.mul(d, .3)), t.add(t.mul(h, .9), t.mul(n2, .10)), 1., 1., t.sub(1., t.mul(d, .2)), em=(1., .46, .10), ems=t.mul(t.math('POWER', h, 1.5), RINGEM))      # the chased bands hold a little sunlight of their own; seen from the shaded side at 2:3: more than half dirt read as timber
def skylantern():
    t = K('pal_skylan'); lt = t.math('GREATER_THAN', t.id, 12.); fl = t.mul(t.math('GREATER_THAN', t.id, 8.), t.math('LESS_THAN', t.id, 12.)); co = t.math('POWER', t.sub(1., t.n('LayerWeight', {'Blend': .5}).outputs['Facing']), 1.3); return t.fin((.4, .05, .02), .6, em=t.mix(fl, t.mix(co, (.75, .06, .012), (1., .33, .07)), (1., .55, .18)), ems=t.add(t.mul(lt, t.add(.5, t.mul(co, 2.2))), t.mul(fl, 9.)))
# ------------------------------------------------------------------------------------------------ the ritual cauldron
HEAT = {}
def heat_value(t): n = t.t.nodes.new('ShaderNodeValue'); n.outputs[0].default_value = 1.; HEAT.setdefault('l', []).append(n.outputs[0]); return n.outputs[0]
def set_heat(k): [setattr(q, 'default_value', k) for q in HEAT.get('l', [])]
def ding():
    """ritual bronze: malachite and azurite bloom in the recesses, black oxide, crowns rubbed to live metal, traces of gilding; aM.x picks the chased pattern"""
    t = K('pal_ding', inst=False); v = t.v; eq = lambda k: t.math('COMPARE', t.id, float(k), .3); lei = t.img('lei', t.mul(t.x, 1 / 1.24), t.mul(t.y, 1 / .62)); scr = t.img('scroll', t.mul(t.x, 1 / 3.6), t.mul(t.y, 1 / 3.6)); lf = t.img('lei', t.mul(t.x, 1 / .70), t.mul(t.y, 1 / .36)); fx, fy = t.sub(t.fr(t.mul(t.x, 1 / 1.1)), .5), t.sub(t.fr(t.y), .5); stud = t.ramp(t.math('SQRT', t.add(t.mul(fx, fx), t.mul(fy, fy))), .34, .12); rope = t.ab(t.math('SINE', t.mul(t.add(t.x, t.mul(t.y, 1.4)), 5.2)))
    H = t.add(t.mul(t.math('ADD', eq(1), 0.), lei[0]), t.mul(eq(2), scr[0]), t.mul(eq(3), stud), t.mul(eq(4), rope), t.mul(t.math('ADD', eq(7), eq(5)), lf[0], .8), t.mul(eq(0), .55)); hasp = t.sub(1., eq(0)); n1, n2, n3 = t.noise(v, .22, 7., .7), t.noise(v, 1.6, 7., .72), t.noise(v, 11., 5., .7); e = t.edge(.08, .42); pit = t.pit(); cav = t.math('MINIMUM', t.add(t.mul(t.sub(1., t.ao), .8), t.mul(pit, .8), t.mul(t.sub(1., H), hasp, .55)), 1.); rub = t.math('MAXIMUM', t.mul(e, .95), t.mul(t.ramp(H, .72, .95), hasp, .75)); rub = t.mul(rub, t.ramp(n2, .72, .42))
    c = t.mix(t.ramp(n2, .32, .68), (.095, .058, .026), (.215, .130, .058)); c = t.mix(t.mul(cav, .85), c, (.022, .016, .011)); vz = t.mul(t.ramp(t.add(n1, t.mul(t.sub(n2, .5), .55), t.mul(cav, .20)), .52, .66), t.sub(1., t.mul(rub, .9))); c = t.mix(t.mul(vz, .88), c, t.cr(t.add(t.mul(n2, .7), t.mul(n3, .3)), (.36, (.040, .105, .085)), (.50, (.085, .215, .165)), (.60, (.165, .330, .255)), (.70, (.055, .130, .170)))); c = t.mix(rub, c, t.mix(t.ramp(n3, .3, .7), (.62, .36, .13), (.96, .66, .30))); st = t.mul(t.ramp(t.streak(.7, .05), .54, .70), t.sub(1., rub), .6); c = t.mix(st, c, (.030, .034, .028))
    ro = t.add(t.ramp(n3, .3, .7, .26, .42), t.mul(vz, .34), t.mul(cav, .12), t.mul(rub, -.10)); h = t.add(t.mul(H, hasp, .085), t.mul(n2, .035), t.mul(n3, .010), t.mul(vz, .03)); return t.fin(c, ro, h, 1., 1., t.math('MAXIMUM', t.sub(1., t.add(t.mul(vz, .85), t.mul(cav, .25))), 0.))
def ding_inner():
    """soot-black wall of the bowl, glowing towards the coals"""
    t = K('pal_ding_in', inst=False); y = t.xyz(t.p)[1]; n = t.noise(t.v, .8, 7., .72); ck = t.ramp(t.vor(t.v, .9, feature='DISTANCE_TO_EDGE'), .05, .0); hot = t.mul(t.ramp(t.add(y, t.mul(t.sub(n, .5), 5.)), 14.5, 7.5), t.add(.25, t.mul(ck, .9))); return t.fin(t.mix(n, (.010, .008, .007), (.050, .036, .026)), .75, t.add(t.mul(n, .1), t.mul(ck, -.05)), 1., 1., .3, em=t.mix(hot, (1., .10, .012), (1., .34, .07)), ems=t.mul(hot, heat_value(t), 7.))
def coal():
    """embers: white-hot seams under grey ash"""
    t = K('pal_coal'); n = t.noise(t.v, 1.1, 8., .75); n2 = t.noise(t.v, 4.5, 6., .7); ck = t.ramp(t.vor(t.v, 1.5, feature='DISTANCE_TO_EDGE'), .13, .0); hot = t.math('MAXIMUM', t.ramp(n, .50, .70), t.mul(ck, .9)); up = t.up(); ash = t.mul(t.ramp(up, .2, .8), t.ramp(n2, .42, .6)); hot = t.mul(hot, t.sub(1., t.mul(ash, .8))); return t.fin(t.mix(ash, (.012, .010, .009), (.30, .27, .25)), .95, t.add(t.mul(n, .3), t.mul(n2, .06)), 1., em=t.mix(hot, (1., .085, .008), (1., .46, .12)), ems=t.mul(t.math('POWER', hot, 1.6), heat_value(t), 46.))
def lidmat():
    """pierced dome: clouds cut right through the bronze, firelight behind"""
    t = K('pal_lid', inst=False); row = t.fl(t.y); fy = t.fr(t.y); k = t.cr(t.mul(t.math('FLOORED_MODULO', row, 4.), .25), (0., (1., 1., 1.)), (.24, (.835, .835, .835)), (.49, (.665, .665, .665)), (.74, (.5, .5, .5))); im = t.img('scroll', t.mul(t.x, .55), t.mul(t.y, .40)); f = t.ab(t.sub(fy, .5)); hole = t.mul(t.ramp(im[0], .30, .22), t.math('LESS_THAN', f, .30)); n1, n2 = t.noise(t.v, .3, 7., .7), t.noise(t.v, 2.2, 7., .7); e = t.edge(.08, .42); vz = t.ramp(t.add(n1, t.mul(t.sub(n2, .5), .5)), .52, .66); c = t.mix(t.ramp(n2, .3, .7), (.11, .066, .028), (.26, .155, .065)); c = t.mix(t.mul(vz, .8), c, (.085, .215, .165)); c = t.mix(t.math('MAXIMUM', e, t.mul(t.ramp(im[0], .7, .9), t.ramp(n2, .6, .4), .8)), c, (.86, .56, .23))
    ins = t.n('NewGeometry').outputs['Backfacing']; c = t.mix(ins, c, t.mix(t.ramp(n2, .35, .65), (.010, .008, .007), (.050, .034, .024)))                       # soot inside the dome
    b = t.n('BsdfPrincipled', {'Base Color': c, 'Metallic': t.mul(t.sub(1., t.mul(vz, .8)), t.sub(1., ins)), 'Roughness': t.add(.28, t.mul(vz, .35), t.mul(n2, .1), t.mul(ins, .45)), 'Normal': t.bump(t.add(t.mul(im[0], .12), t.mul(n2, .04)), 1.)}).outputs[0]; return AIR(t, t.n('MixShader', {0: hole, 1: b, 2: t.n('BsdfTransparent').outputs[0]}).outputs[0])
def set_core(k): [setattr(q, 'default_value', k) for q in HEAT.get('c', [])]
def ember_core():
    """inside of the dome: fire while the lid is shut, then a sooty vault with a few seams of glowing scale that cool in the wind"""
    t = K('pal_core', inst=False); q = t.t.nodes.new('ShaderNodeValue'); q.outputs[0].default_value = 1.; HEAT.setdefault('c', []).append(q.outputs[0]); n = t.noise(t.v, .55, 7., .72); n2 = t.noise(t.v, 3.2, 6., .7); ck = t.ramp(t.vor(t.v, .8, feature='DISTANCE_TO_EDGE'), .07, .0); hot = t.math('MAXIMUM', t.mul(ck, t.ramp(n, .42, .62)), t.ramp(n, .60, .76, .0, .7))
    return t.fin(t.mix(n2, (.012, .010, .009), (.060, .044, .034)), .85, t.add(t.mul(n, .35), t.mul(n2, .10), t.mul(ck, -.12)), 1., 1., .1, em=t.mix(hot, (1., .10, .012), (1., .36, .075)), ems=t.mul(q.outputs[0], t.add(.06, t.mul(hot, 2.6))))
# ------------------------------------------------------------------------------------------------ foliage and water
def foliage(bloom=False):
    """needles, leaves or blossom with the sun coming through; part 0 bark, 1 foliage; tone inner to outer"""
    t = T('pal_bloom' if bloom else 'pal_leaf'); k, tn, r, v = t.attr('part', 'Fac'), t.attr('tone', 'Fac'), t.rnd(), t.attr('rest', 'Vector'); n = t.noise(v, 1.3, 4., .6); f = t.noise(v, 9., 3., .6); bark = t.mix(t.ramp(t.noise(t.sc(v, (9., 2., 9.)), 1., 5., .7), .35, .65), (.040, .028, .020), (.155, .115, .085)); q = t.add(t.mul(tn, .55), t.mul(t.sub(n, .5), .7), t.mul(t.sub(r, .5), .35), .12)
    if bloom: c = t.cr(q, (.05, (.60, .265, .285)), (.35, (.79, .49, .49)), (.8, (.92, .78, .75))); th = (.93, .62, .59)
    else: c = t.mix(1., t.cr(q, (.05, (.0140, .029, .0125)), (.35, (.036, .066, .023)), (.65, (.074, .108, .032)), (.95, (.130, .140, .044))), t.cr(r, (0., (.85, .95, 1.)), (.6, (1., 1., 1.)), (.93, (1.35, 1.08, .8)), (1., (2.1, 1.05, .6))), 'MULTIPLY'); th = (.24, .30, .065)
    c = t.mix(t.ramp(f, .3, .7, .0, .35), c, (.02, .02, .012)); b = t.n('BsdfPrincipled', {'Base Color': t.mix(k, bark, c), 'Roughness': .62, 'Specular IOR Level': .3, 'Emission Color': c, 'Emission Strength': t.mul(k, .15 if bloom else .008)}).outputs[0]; return AIR(t, t.n('MixShader', {0: t.mul(k, .52 if bloom else .42), 1: b, 2: t.n('BsdfTranslucent', {'Color': th}).outputs[0]}).outputs[0])
TIME = []
def set_time(x): [setattr(q, 'default_value', x) for q in TIME]
def water():
    """falling water: torn white threads over a thin veil, denser where it strikes the ledges, dissolving into spray towards the foot"""
    t = T('pal_water'); q = t.xyz(t.attr('fu', 'Vector')); w, sd = t.attr('fw', 'Fac'), t.attr('fs', 'Fac'); tv = t.n('Value'); tv.outputs[0].default_value = 0.; TIME.append(tv.outputs[0]); T_ = tv.outputs[0]; u = t.mul(q[0], w); y = q[1]; fall = t.mul(T_, 26.); L = lambda fx, fy, sp, o: t.noise(t.vec(t.add(t.mul(u, fx), o), t.mul(t.sub(y, t.mul(fall, sp)), fy), t.mul(sd, 91.)), 1., 5., .62)
    a, b, c = L(.42, .016, 1., 0.), L(1.9, .036, 1.25, 7.), L(.16, .012, .8, 3.); ed = t.ramp(t.add(t.ab_(q[0]), t.mul(t.sub(a, .5), 1.3), t.mul(t.sub(c, .5), .8)), 1.02, .45); den = t.sub(t.add(t.mul(a, .58), t.mul(b, .42), t.mul(q[2], .06)), t.ramp(y, 10., 330., 0., .11)); thr = t.ramp(den, .43, .60); veil = t.ramp(c, .40, .68, .03, .26); top = t.ramp(y, 0., 6.); foot = t.ramp(y, 420., 120., .35, 1.); al = t.math('MINIMUM', t.mul(ed, top, foot, t.add(t.mul(thr, .85), t.mul(veil, .55))), .96)
    col = t.mix(thr, (.42, .47, .50), (.80, .82, .82)); s = t.n('MixShader', {0: .45, 1: t.n('BsdfDiffuse', {'Color': col}).outputs[0], 2: t.n('BsdfTranslucent', {'Color': col}).outputs[0]}).outputs[0]; return AIR(t, t.n('MixShader', {0: al, 1: t.n('BsdfTransparent').outputs[0], 2: s}).outputs[0], al)
# ------------------------------------------------------------------------------------------------ choice
_C = {}
def mk(key, f, *a, **k): return _C.get(key) or _C.setdefault(key, f(*a, **k))
def by_id(i, d):
    """material for part id i; d = the export's uniform values"""
    U_ = d.get('U') or {}; tp, az, gi, pt = float(U_.get('uTileM', 1)), int(U_.get('uAzure', 0)), float(U_.get('uGild', 0)), float(U_.get('uPat', 1)); ks = ' '.join(str(q) for q in d.get('key') or []); big = gi > .9; ps = pt if pt < 1 else (.25 if big else 1.)
    if i == 110: return mk('flame', flame)
    if i == 13 and 'define COLF' in ks: return mk('colf', colfloor)
    f = {0: lambda: ('stone', stone), 1: lambda: ('lacq', lacquer), 2: lambda: (f'gold{ps}{big}', gold, 'scroll' if ps < 1 else 'lei', .2 if big else 1., 1., ps), 3: lambda: (f'tile{tp}{az}{big}', tiles, tp, az, 1. if big else 0.), 4: lambda: ('paint', painted), 5: lambda: ('latt', lattice), 6: lambda: (f'soff{tp}', soffit, tp), 7: lambda: ('wall', wall), 8: lambda: ('relief', stone, 'relief'), 9: lambda: ('bronze', plain, 'bronze', (.22, .15, .07), .45, .8), 10: lambda: (f"glow{U_.get('uGlowK', 4)}", glow, float(U_.get('uGlowK', 4))), 11: lambda: (f'eave{tp}', eave, tp), 12: lambda: ('brk', painted, 'bracket'), 13: lambda: ('floor', stone, 'floor'), 14: lambda: ('stair', stone, 'stair'), 15: lambda: ('lantern', lantern), 16: lambda: ('dragon', gold, 'scale', 1., 1.), 17: lambda: ('dark', plain, 'dark', (.055, .036, .026)), 18: lambda: ('mason', stone, 'mason'), 19: lambda: ('silk', silk), 20: lambda: ('general', general), 21: lambda: (f'lacqg{pt}', lacquer, 1., pt)}.get(i, lambda: ('stone', stone))(); return mk(*f)
