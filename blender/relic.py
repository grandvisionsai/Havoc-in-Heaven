"""One material for all sculpted armour. attribute k: 0 gilded bronze, 1 blackened recess, 2 crimson cord/lacquer, 3 leather, 4 jade, 5 ruby; cav: + ridge, - recess"""
from wkload import *
from wkmats import scratches
def attrs(me, q, unit=1.):
    for n in ('k', 'cav'): a = me.attributes.new(n, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(q[n], np.float32))
    a = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', (np.asarray(q['P'], np.float32) * unit).ravel())
def relic(name='relic', scale=1., tint=(.92, .60, .24), wear=1.):
    """scale: world units per metre (1 in the film)"""
    t = NT(name); M = t.math; v = t.attr('rest', 'Vector'); k = t.attr('k', 'Fac'); cv = t.attr('cav', 'Fac'); eq = lambda n: M('COMPARE', k, n, .5)
    big = t.noise(v, 13, 6, .62); mid = t.noise(v, 70, 7, .62); fine = t.noise(v, 900, 3); sc = scratches(t, v, 900.); edge = t.ramp(M('ADD', cv, M('MULTIPLY', M('SUBTRACT', mid, .5), .25)), .06, .42); pit = t.ramp(M('ADD', cv, M('MULTIPLY', M('SUBTRACT', mid, .5), .35)), .02, -.30)
    occ = t.ramp(cv, -.02, -.55); dirt = M('ADD', M('MULTIPLY', M('MAXIMUM', pit, occ), .92), M('MULTIPLY', t.ramp(big, .46, .72), .42), clamp=True); dirt = M('SUBTRACT', dirt, M('MULTIPLY', edge, .75), clamp=True); dirt = M('MULTIPLY', dirt, wear)
    verd = M('MULTIPLY', t.ramp(t.noise(v, 34, 6, .66), .60, .72), dirt)
    gold = t.mix(t.ramp(mid, .3, .7), tuple(c * f for c, f in zip(tint, (.80, .74, .66))), tint); gold = t.mix(M('MULTIPLY', t.ramp(big, .35, .65), .30), gold, (.80, .42, .16)); gold = t.mix(M('MULTIPLY', edge, .65), gold, (1., .80, .46)); gold = t.mix(M('MULTIPLY', dirt, .90), gold, t.mix(verd, (.045, .024, .012), (.050, .095, .070)))
    iron = t.mix(t.ramp(mid, .3, .7), (.030, .022, .018), (.085, .055, .034)); red = t.mix(t.ramp(mid, .3, .75), (.11, .006, .006), (.25, .012, .010)); red = t.mix(M('MULTIPLY', dirt, .8), red, (.035, .008, .006)); lea = t.mix(t.ramp(mid, .3, .7), (.040, .016, .010), (.12, .050, .026)); lea = t.mix(M('MULTIPLY', edge, .5), lea, (.26, .13, .07)); jade = t.mix(t.ramp(t.noise(v, 42, 8, .7), .35, .65), (.10, .30, .19), (.42, .62, .46)); jade = t.mix(M('MULTIPLY', dirt, .7), jade, (.03, .06, .035)); ruby = t.mix(t.ramp(mid, .3, .7), (.32, .003, .006), (.62, .010, .014))
    s3 = t.n('SeparateXYZ', {0: v}); wv = M('MULTIPLY', M('SINE', M('MULTIPLY', M('ADD', s3.outputs[0], s3.outputs[2]), 9000.)), M('SINE', M('MULTIPLY', s3.outputs[1], 9000.))); wool = t.mix(t.ramp(big, .3, .7), (.105, .0035, .0045), (.19, .0065, .0075)); wool = t.mix(M('MULTIPLY', t.ramp(cv, .15, -.5), .75), wool, (.030, .002, .002)); wool = t.mix(t.ramp(wv, .2, -1.), wool, (.060, .003, .003))
    c = gold
    for n, q in ((1, iron), (2, red), (3, lea), (4, jade), (5, ruby), (6, wool)): c = t.mix(eq(n), c, q)
    ro = M('ADD', t.ramp(mid, .25, .75, .22, .42), M('MULTIPLY', sc, .16)); ro = M('ADD', ro, M('MULTIPLY', dirt, .40)); ro = M('SUBTRACT', ro, M('MULTIPLY', edge, .07)); sel = lambda a, n, x: t.n('Mix', {0: eq(n), 2: a, 3: x}).outputs[0]
    for n, x in ((1, .55), (2, .62), (3, .58), (4, .16), (5, .05), (6, .78)): ro = sel(ro, n, x)
    met = M('SUBTRACT', 1., M('MULTIPLY', dirt, .55))
    for n, x in ((1, .75), (2, 0.), (3, 0.), (4, 0.), (5, 0.), (6, 0.)): met = sel(met, n, x)
    ss_ = M('ADD', M('MULTIPLY', eq(4), .65), M('MULTIPLY', eq(5), .25)); coat = M('ADD', M('MULTIPLY', eq(4), .6), M('ADD', M('MULTIPLY', eq(5), 1.), M('MULTIPLY', eq(3), .15)))
    ham = t.n('TexVoronoi', {'Vector': v, 'Scale': 260.}, feature='SMOOTH_F1').outputs[0]; h = M('ADD', M('MULTIPLY', ham, .00022), M('ADD', M('MULTIPLY', mid, .00045), M('ADD', M('MULTIPLY', fine, .00007), M('ADD', M('MULTIPLY', sc, -.00006), M('MULTIPLY', M('MULTIPLY', wv, eq(6)), .00012))))); n = t.bump(M('MULTIPLY', h, scale), 1.)
    return t.done(t.n('BsdfPrincipled', {'Base Color': c, 'Metallic': met, 'Roughness': ro, 'Normal': n, 'Subsurface Weight': ss_, 'Subsurface Radius': (.4, 1., .6), 'Subsurface Scale': .004 * scale, 'Coat Weight': coat, 'Coat Roughness': .05, 'Sheen Weight': M('ADD', M('MULTIPLY', eq(2), .12), M('MULTIPLY', eq(6), .30)), 'Sheen Tint': (1., .16, .12, 1.), 'Sheen Roughness': .35}).outputs[0])
