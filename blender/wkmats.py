"""Physically based materials for Sun Wukong: baked ornament maps + hand-built wear, weave, skin and eyes."""
import os
from wkload import *
def img(t, nm, uv='uv2', sp='Non-Color'):
    f = f'{ROOT}/out/bl/tex/{nm}'; q = t.n('TexImage', {'Vector': t.n('UVMap', uv_map=uv).outputs[0]}, interpolation='Cubic'); q.image = bpy.data.images.load(f, check_existing=True); q.image.colorspace_settings.name = sp; return q
def maps(t, a, i):
    c = img(t, f'{a}_{i}_c.png'); d = img(t, f'{a}_{i}_d.exr'); g = t.n('Gamma', {'Color': c.outputs[0], 'Gamma': 2.}).outputs[0]; q = t.n('SeparateColor', {'Color': d.outputs[0]}); return g, q.outputs[0], q.outputs[1], q.outputs[2], d.outputs[1]   # colour, height (m), roughness, metal, height 0..1
def scratches(t, v, sc=700.):
    m = t.n('Mapping', {'Vector': v, 'Rotation': (.3, .5, .9), 'Scale': (1., .02, .06)}).outputs[0]; a = t.noise(m, sc, 2); m = t.n('Mapping', {'Vector': v, 'Rotation': (1.1, .2, -.6), 'Scale': (.03, 1., .05)}).outputs[0]; b = t.noise(m, sc * .8, 2); return t.math('MAXIMUM', t.ramp(a, .60, .72), t.ramp(b, .62, .74))
def gold(name, a, i, tint=(.90, .60, .27), wear=1., relief=1.35, sole=None):
    """antique gilded bronze: bright on raised edges, dark oxide in the recesses, scratches, grime. sole: height (rest pose) below which a boot is dark worn leather; its curled tip gets old bronze (pale sole + shining tip looked like the blade of a skate)"""
    t = NT(name); v = t.attr('rest', 'Vector'); c, h, r, me, hh = maps(t, a, i); big = t.noise(v, 11, 7, .62); mid = t.noise(v, 55, 8, .6); fine = t.noise(v, 600, 3); sc = scratches(t, v)
    cav = t.math('MULTIPLY', t.ramp(hh, .62, .18), .85); geo = t.n('NewGeometry').outputs['Pointiness']; edge = t.ramp(geo, .505, .56); pit = t.ramp(geo, .495, .43)
    dirt = t.math('ADD', t.math('MULTIPLY', t.math('MAXIMUM', cav, pit), t.ramp(mid, .25, .6, .55, 1.)), t.math('MULTIPLY', t.ramp(big, .50, .72), .55), clamp=True); dirt = t.math('SUBTRACT', dirt, t.math('MULTIPLY', edge, .8), clamp=True)
    isg = t.math('GREATER_THAN', me, .5); hsv = t.n('SeparateColor', {'Color': c}, mode='HSV'); lum = hsv.outputs[2]
    base = t.mix(1., c, t.mix(t.ramp(mid, .3, .7), (.74, .72, .78), (1.02, .98, .92)), 'MULTIPLY'); base = t.mix(isg, base, t.mix(.55, base, t.mix(1., tint, t.mix(t.ramp(lum, .1, .9), (.55, .5, .45), (1.1, 1.05, 1.)), 'MULTIPLY')))
    base = t.mix(t.math('MULTIPLY', edge, .55), base, (1., .80, .50)); base = t.mix(t.math('MULTIPLY', dirt, .88 * wear), base, t.mix(t.ramp(big, .4, .6), (.040, .024, .014), (.055, .060, .045)))
    ro = t.math('ADD', t.ramp(mid, .25, .75, .24, .42), t.math('MULTIPLY', sc, .16)); ro = t.math('ADD', ro, t.math('MULTIPLY', fine, .08)); ro = t.n('Mix', {0: dirt, 2: ro, 3: .68}).outputs[0]; ro = t.math('SUBTRACT', ro, t.math('MULTIPLY', edge, .10))
    met = t.math('MULTIPLY', me, t.math('SUBTRACT', 1., t.math('MULTIPLY', dirt, .62)))
    n = t.bump(t.math('MULTIPLY', h, relief), 1.); n = t.bump(t.math('ADD', t.math('MULTIPLY', mid, .00035), t.math('ADD', t.math('MULTIPLY', fine, .00006), t.math('MULTIPLY', sc, -.00005))), 1., 1., n)
    coat = t.math('MULTIPLY', t.math('SUBTRACT', 1., me), .5)
    if sole is not None: q = t.n('SeparateXYZ', {0: v}); lo = t.ramp(q.outputs[1], sole + .003, sole); up = t.math('SUBTRACT', 1., lo); base = t.mix(t.math('MULTIPLY', t.ramp(q.outputs[2], .15, .20), .8), base, t.mix(1., base, (.50, .40, .30), 'MULTIPLY')); base = t.mix(lo, base, t.mix(t.ramp(mid, .3, .7), (.050, .030, .019), (.095, .058, .036))); ro = t.n('Mix', {0: lo, 2: ro, 3: .75}).outputs[0]; met = t.math('MULTIPLY', met, up); coat = t.math('MULTIPLY', coat, up)
    return t.done(t.n('BsdfPrincipled', {'Base Color': base, 'Metallic': met, 'Roughness': ro, 'Normal': n, 'Coat Weight': coat, 'Coat Roughness': .25}).outputs[0])
def cloth(name, a, i, weave=(900., 900.), sheen=.55, silk=.35, thread=True, deep=1.):
    """silk brocade: thread-level weave, raised metallic embroidery, sheen, creases and faded wear"""
    t = NT(name); v = t.attr('rest', 'Vector'); uv = t.n('UVMap', uv_map='uv').outputs[0]; c, h, r, me, hh = maps(t, a, i); q = t.n('SeparateColor', {'Color': c}); g = t.ramp(t.math('DIVIDE', q.outputs[1], t.math('ADD', q.outputs[0], .02)), .22, .40); g = t.math('MULTIPLY', g, t.ramp(q.outputs[0], .25, .45)) if thread else 0.
    s = t.n('SeparateXYZ', {0: uv}); sx = t.math('SINE', t.math('MULTIPLY', s.outputs[0], weave[0] * 6.283)); sy = t.math('SINE', t.math('MULTIPLY', s.outputs[1], weave[1] * 6.283)); w = t.math('ADD', t.math('MULTIPLY', sx, sy), t.math('MULTIPLY', t.math('ADD', sx, sy), .35))
    big = t.noise(uv, 5, 6, .6); mid = t.noise(uv, 60, 6); fz = t.noise(uv, 900, 2)
    base = t.mix(1., c, t.mix(t.ramp(big, .3, .7), (.62, .55, .55), (1.05, 1., .98)), 'MULTIPLY'); base = t.mix(1., base, (deep, deep * .80, deep * .78) if deep < 1 else (1., 1., 1.), 'MULTIPLY'); base = t.mix(t.math('MULTIPLY', t.ramp(w, .2, -1.1), .45), base, t.mix(1., base, (.25, .2, .2), 'MULTIPLY')); base = t.mix(g, base, t.mix(t.ramp(mid, .3, .7), (.55, .33, .12), (.95, .66, .30)))
    n = t.bump(t.math('ADD', t.math('MULTIPLY', w, .00011), t.math('ADD', t.math('MULTIPLY', mid, .0011), t.math('ADD', t.math('MULTIPLY', g, .0009), t.math('MULTIPLY', fz, .0001)))), 1.)
    tint = t.mix(.6, base, (1., .55, .42)); p = t.n('BsdfPrincipled', {'Base Color': base, 'Metallic': t.math('MULTIPLY', g, .85), 'Roughness': t.n('Mix', {0: g, 2: t.ramp(mid, .3, .7, .46, .66), 3: .36}).outputs[0], 'Sheen Weight': t.math('MULTIPLY', t.math('SUBTRACT', 1., g), sheen), 'Sheen Roughness': .32, 'Sheen Tint': tint, 'Specular IOR Level': silk, 'Anisotropic': .4, 'Normal': n})
    tr = t.n('BsdfTranslucent', {'Color': t.mix(1., base, (1., .35, .25), 'MULTIPLY'), 'Normal': n}); return t.done(t.n('MixShader', {0: t.math('MULTIPLY', t.math('SUBTRACT', 1., g), .22), 1: p.outputs[0], 2: tr.outputs[0]}).outputs[0])
def skin(name, a, i, natural=.62, scale=.0030, tone=(1., 1., 1.)):
    t = NT(name); v = t.attr('rest', 'Vector'); c, h, r, me, hh = maps(t, a, i); q = t.n('SeparateColor', {'Color': c}, mode='HSV'); blot = t.noise(v, 34, 6, .6); cap = t.ramp(t.noise(v, 160, 8, .7), .52, .68); por = t.n('TexVoronoi', {'Vector': t.n('VectorMath', {0: v, 1: t.n('VectorMath', {0: t.n('TexNoise', {'Vector': v, 'Scale': 300.}).outputs[1], 'Scale': .0012}, operation='SCALE').outputs[0]}, operation='ADD').outputs[0], 'Scale': 780., 'Randomness': 1.}, feature='F1').outputs[0]
    pore = t.ramp(por, .0, .34); warp = t.n('Mapping', {'Vector': v, 'Scale': (1., 2.6, 1.)}).outputs[0]; wr = t.n('TexVoronoi', {'Vector': warp, 'Scale': 260.}, feature='DISTANCE_TO_EDGE').outputs[0]; crease = t.ramp(wr, .0, .10)
    red = t.ramp(q.outputs[1], .80, .97); base = t.mix(t.math('MULTIPLY', red, natural), c, (.40, .135, .095)); base = t.mix(natural * .55, base, t.mix(t.ramp(blot, .3, .7), (.40, .20, .14), (.62, .36, .27))); base = t.mix(t.math('MULTIPLY', cap, .35), base, (.46, .10, .075)); base = t.mix(t.math('MULTIPLY', t.math('SUBTRACT', 1., pore), .45), base, t.mix(1., base, (.45, .32, .28), 'MULTIPLY')); base = t.mix(t.math('MULTIPLY', t.math('SUBTRACT', 1., crease), .30), base, t.mix(1., base, (.5, .36, .32), 'MULTIPLY')); base = t.mix(1., base, tone, 'MULTIPLY')
    n = t.bump(t.math('ADD', t.math('MULTIPLY', pore, .00022), t.math('ADD', t.math('MULTIPLY', crease, .00030), t.math('ADD', t.math('MULTIPLY', h, 1.0), t.math('MULTIPLY', t.noise(v, 90, 6), .0011)))), 1.)
    ro = t.math('ADD', t.ramp(blot, .3, .7, .36, .52), t.math('MULTIPLY', t.math('SUBTRACT', 1., pore), .15)); return t.done(t.n('BsdfPrincipled', {'Base Color': base, 'Roughness': ro, 'Subsurface Weight': 1., 'Subsurface Radius': (1., .30, .16), 'Subsurface Scale': scale, 'Specular IOR Level': .5, 'Coat Weight': .12, 'Coat Roughness': .28, 'Normal': n}).outputs[0])
def eye(name, a, i):
    t = NT(name); c, h, r, me, hh = maps(t, a, i); v = t.attr('rest', 'Vector'); return t.done(t.n('BsdfPrincipled', {'Base Color': t.mix(1., c, (.82, .74, .66), 'MULTIPLY'), 'Roughness': .30, 'Subsurface Weight': .35, 'Subsurface Radius': (1., .4, .2), 'Subsurface Scale': .0012, 'Coat Weight': 1., 'Coat Roughness': .015, 'Coat IOR': 1.45, 'Coat Normal': t.bump(t.noise(v, 90, 2), .00012), 'Normal': t.bump(t.noise(v, 420, 4), .0002)}).outputs[0])
def teeth(name, a, i):
    t = NT(name); c, *_ = maps(t, a, i); v = t.attr('rest', 'Vector'); c = t.mix(1., c, t.mix(t.ramp(t.noise(v, 90, 5), .3, .7), (.66, .52, .36), (.86, .78, .66)), 'MULTIPLY'); return t.done(t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .28, 'Subsurface Weight': .8, 'Subsurface Radius': (1., .7, .5), 'Subsurface Scale': .0016, 'Coat Weight': .5, 'Coat Roughness': .08, 'Normal': t.bump(t.noise(v, 260, 4), .0003)}).outputs[0])
def gem(name):
    t = NT(name); return t.done(t.n('BsdfPrincipled', {'Base Color': (.62, .010, .018), 'Roughness': .04, 'Transmission Weight': .75, 'IOR': 1.76, 'Coat Weight': 1.}).outputs[0])
PLUME = tuple(map(float, os.environ.get('PLUME', '1,.10').split(',')))      # sheen, gloss of the plumes (gloss 1 mirrored the sky: seen edge-on the plume turned pale pink)
def feather(name):
    """pheasant plume: every barb drawn, dark bars, splits where the wind opened the vane, oily sheen"""
    t = NT(name); v = t.n('SeparateXYZ', {0: t.n('UVMap', uv_map='uv').outputs[0]}); u, y = v.outputs[0], v.outputs[1]; a = t.math('ABSOLUTE', u); sg = t.math('SIGN', u); f = t.math('SUBTRACT', t.math('MULTIPLY', y, 260.), t.math('MULTIPLY', t.math('POWER', a, .8), 15.)); lock = t.math('FLOOR', t.math('MULTIPLY', f, .16)); wn = lambda q, k: t.n('TexWhiteNoise', {'W': t.math('ADD', q, t.math('MULTIPLY', sg, k))}, noise_dimensions='1D').outputs[0]; rl, rb = wn(lock, 91.), wn(t.math('FLOOR', f), 991.); fr = t.math('ABSOLUTE', t.math('SUBTRACT', t.math('FRACT', f), .5)); gap = t.math('ABSOLUTE', t.math('SUBTRACT', t.math('FRACT', t.math('MULTIPLY', f, .16)), .5)); open_ = t.math('MULTIPLY', t.math('GREATER_THAN', gap, t.math('SUBTRACT', .5, t.math('MULTIPLY', t.math('MULTIPLY', a, a), .17))), t.math('GREATER_THAN', rl, .45))
    lim = t.math('SUBTRACT', 1., t.math('ADD', t.math('MULTIPLY', rl, .20), t.math('MULTIPLY', rb, .10))); quill = t.ramp(a, .085, .035); al = t.math('MULTIPLY', t.math('LESS_THAN', a, lim), t.math('SUBTRACT', 1., open_)); al = t.math('MULTIPLY', al, t.math('LESS_THAN', fr, t.math('SUBTRACT', .53, t.math('MULTIPLY', t.math('POWER', a, 3.), .22)))); al = t.math('MAXIMUM', al, quill)
    bar = t.math('SINE', t.math('ADD', t.math('MULTIPLY', y, 150.), t.math('MULTIPLY', a, -7.))); bar = t.math('MULTIPLY', t.ramp(bar, .55, .92), t.ramp(a, .98, .55)); col = t.mix(rb, (.20, .006, .005), (.36, .016, .008)); col = t.mix(t.ramp(a, .45, 1.), col, (.44, .055, .010)); col = t.mix(t.math('MULTIPLY', bar, .85), col, (.016, .004, .006)); col = t.mix(quill, col, (.50, .26, .10)); n = t.bump(t.math('ADD', t.math('MULTIPLY', fr, -.0010), t.math('MULTIPLY', quill, .0016)), 1.)
    lw = t.n('LayerWeight', {'Blend': .4}).outputs['Facing']; p = t.n('BsdfPrincipled', {'Base Color': col, 'Roughness': .36, 'Sheen Weight': t.math('MULTIPLY', t.ramp(lw, .80, .40), .22 * PLUME[0]), 'Sheen Tint': (1., .30, .15), 'Specular IOR Level': t.math('MULTIPLY', t.ramp(lw, .70, .30), .45 * PLUME[1]), 'Specular Tint': (1., .62, .42), 'Anisotropic': .7, 'Normal': n}); m = t.n('MixShader', {0: .20, 1: p.outputs[0], 2: t.n('BsdfTranslucent', {'Color': t.mix(1., col, (1.6, 1.1, .9), 'MULTIPLY')}).outputs[0]}); return t.done(t.n('MixShader', {0: al, 1: t.n('BsdfTransparent').outputs[0], 2: m.outputs[0]}).outputs[0])
def dress(F, fur=9, body=6, skip=()):
    a = F.asset; hm = hair_mat(); out = {}
    for i, m in enumerate(F.d['meshes']):
        d = F.d['mats'][m['mat']]; k = d['id']
        if i in skip: continue
        if m['kind'] == 'hair': o = F.hair(i, kids=fur if m['n'] > 1e5 else body); o.data.materials.append(hm); out[i] = o; continue
        o = F.mesh(i); out[i] = o; has = os.path.exists(f'{ROOT}/out/bl/tex/{a}_{i}_c.png'); mt = f'{a}{i}'; K = d['key']
        if 'vQ' in K or not has: M = feather(mt)
        elif i in (1, 2): M = eye(mt, a, i)
        elif i == 4: M = teeth(mt, a, i)
        elif i in (0, 3, 34, 35): M = skin(mt, a, i)
        elif i == 9: M = gem(mt)
        elif (d['metal'] or 0) > .5: M = gold(mt, a, i)
        else: M = cloth(mt, a, i, weave=(620., 800.) if i == 36 else (190., 260.))
        o.data.materials.append(M)
    return out
