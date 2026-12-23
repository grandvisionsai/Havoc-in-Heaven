"""The cloud worlds around acts 1 and 4, painted at camera sharpness: blender -P cumulus_bake.py -- <view> px=<pixels per degree> spp=<n> out=<name> [box=x0,y0,x1,y1] [any key of KEY]
Same views, sun and large forms as storm_bake.py; the surface is billow on billow in the shader (cu_ring.vdb / cu_sea.vdb hold only depth below the surface)."""
import sys, os, math, time, bpy; sys.path.insert(0, 'blender'); bpy.ops.wm.read_factory_settings(use_empty=True)
import numpy as np
from fx import NT, link, render_setup, ROOT, Vector, unit, motion, dusk
from shotlock import lock, unlock
from cumulus_gen import WR, WS
VIEW = {'full': ((-180, 180), (-90, 58), 1900., 0), 'front': ((-78, 78), (-34, 58), 1900., 0), 'down': ((-64, 64), (-46, 50), 1900., -62), 'ring': ((-180, 180), (-12, 40), 850., 0)}
DAWN = {'d0': ((-75, 50), (-36, 42), (5, 267, -197), (.34, .93, .14)), 'd1': ((-28, 132), (-42, 62), (-4, 250, -650), (.34, .93, .14)), 'd2': ((-32, 98), (-38, 68), (-6, 265, -1070), (.78, .61, .14)), 'd3': ((-115, 98), (-44, 50), (2, 263, -1465), (.24, .96, .14))}
a = sys.argv[sys.argv.index('--') + 1:]; kind = a[0]; o = dict(x.split('=') for x in a[1:]); N_ = lambda k, d: float(o.get(k, d))
dawn = kind in DAWN; (l0, l1), (a0, a1) = (DAWN if dawn else VIEW)[kind][:2]
E = np.array([DAWN[kind][2][0], -DAWN[kind][2][2], DAWN[kind][2][1]], np.float64) if dawn else np.array([0, 0, VIEW[kind][2]]); SUN = unit(DAWN[kind][3]) if dawn else unit((.0, .9925, .122)); base = -330. if dawn else -150.; tilt = 0 if dawn else VIEW[kind][3]
FAR, GLOW = ((.40, .29, .36), (2.3, 1.22, .48)) if dawn else ((.30, .215, .30), (1.9, .92, .34))
def cloud(name, W, dens, hz, aniso, lift, levels, frac, edge, warp, exp=.8):
    """levels: (size m, height m) of single billow layers; frac: (size, height, octaves) of the finest, fractal layer; edge: (crisp, wispy) metres from air to full cloud"""
    t = NT(name); m = t.math; geo = t.n('NewGeometry').outputs['Position']; v = t.n('Attribute', attribute_name='density').outputs['Fac']; p = t.n('VectorMath', {0: geo, 1: tuple(lift)}, operation='ADD').outputs[0]
    nz = t.n('TexNoise', {'Vector': p, 'Scale': 1 / warp[0], 'Detail': 3., 'Roughness': .6}); q = t.n('VectorMath', {0: p, 1: t.n('VectorMath', {0: t.n('VectorMath', {0: nz.outputs[1], 1: (.5, .5, .5)}, operation='SUBTRACT').outputs[0], 'Scale': warp[1] * 2}, operation='SCALE').outputs[0]}, operation='ADD').outputs[0]
    big = t.n('TexNoise', {'Vector': p, 'Scale': 1 / (warp[0] * 6), 'Detail': 2.}).outputs[0]; e = m('MULTIPLY', m('SUBTRACT', v, .5), 2 * W); rough = t.ramp(big, .34, .62)
    for i, (c, h) in enumerate(levels):
        f = t.n('TexVoronoi', {'Vector': t.n('VectorMath', {0: q, 1: (c * 3.7 * i, c * 1.3, c * 5.1)}, operation='ADD').outputs[0], 'Scale': 1 / c}, feature='F1').outputs['Distance']; f = m('DIVIDE', f, .92); b = m('SQRT', m('MAXIMUM', m('SUBTRACT', 1., m('MULTIPLY', f, f)), 0.)); e = m('ADD', e, m('MULTIPLY', m('SUBTRACT', b, .52), m('MULTIPLY', h, m('ADD', .55, m('MULTIPLY', rough, .60)))))
    f = t.n('TexVoronoi', {'Vector': q, 'Scale': 1 / frac[0], 'Detail': float(frac[2]), 'Roughness': .55, 'Lacunarity': 2.1}, feature='F1', normalize=True).outputs['Distance']; e = m('ADD', e, m('MULTIPLY', m('SUBTRACT', .30, f), frac[1] * 2.2))
    wisp = t.ramp(big, .60, .40); w = m('ADD', edge[0], m('MULTIPLY', wisp, edge[1] - edge[0])); d = m('MINIMUM', m('MAXIMUM', m('DIVIDE', e, w), 0.), 1.); d = m('MULTIPLY', d, t.ramp(v, .0, .06)); k = m('MULTIPLY', d, dens)
    dist = t.n('VectorMath', {0: geo}, operation='LENGTH').outputs['Value']; f = m('MULTIPLY', m('POWER', t.ramp(dist, *hz), exp), .92); c = m('MAXIMUM', t.n('VectorMath', {0: t.n('VectorMath', {0: geo}, operation='NORMALIZE').outputs[0], 1: tuple(SUN)}, operation='DOT_PRODUCT').outputs['Value'], 0.); g = m('ADD', m('MULTIPLY', m('POWER', c, 5.), .45), m('MULTIPLY', m('POWER', c, 40.), .75)); hz_ = t.mix(g, FAR, GLOW)
    s = t.n('VolumePrincipled', {'Color': t.mix(f, (.99, .99, .993), (0., 0., 0.)), 'Density': k, 'Anisotropy': aniso, 'Density Attribute': '', 'Emission Color': t.mix(1., hz_, t.n('CombineColor', {0: f, 1: f, 2: f}).outputs[0], 'MULTIPLY'), 'Emission Strength': k}); t.t.links.new(s.outputs[0], t.out.inputs['Volume']); t.m.cycles.volume_interpolation = 'LINEAR'; return t.m
px, spp = N_('px', 16), int(N_('spp', 64)); s = render_setup(int((l1 - l0) * px), spp, look='AgX - Punchy'); s.render.resolution_y = int((a1 - a0) * px); motion(s, False); s.cycles.volume_bounces = int(N_('vb', 12)); s.cycles.max_bounces = int(N_('vb', 12)) + 2; s.cycles.adaptive_threshold = N_('at', .02); s.render.film_transparent = kind == 'ring'
if 'biased' in o: s.cycles.volume_biased = N_('biased', 0) > 0; s.cycles.volume_step_rate = N_('step', 1.)
cd = bpy.data.cameras.new('c'); cam = link(bpy.data.objects.new('c', cd)); s.camera = cam; cd.type = 'PANO'; cd.clip_end = 1e6; q = cd if hasattr(cd, 'panorama_type') else cd.cycles; q.panorama_type = 'EQUIRECTANGULAR'; q.latitude_min, q.latitude_max, q.longitude_min, q.longitude_max = [math.radians(v) for v in (a0, a1, l0, l1)]; cam.rotation_euler = (math.pi / 2 + math.radians(tilt), 0, 0)
if dawn: dusk(SUN, strength=.13 * N_('sky', 1), dust=3.0, el=math.radians(7.), sun_int=.6, cirrus=1., warm=(10.5, 5., 2.), cool=(2.6, 2.3, 2.9))
else: dusk(SUN, strength=.15 * N_('sky', 1), dust=3.6, el=math.radians(4.5), sun_int=.8, cirrus=1.1, warm=(12., 4.6, 1.5), cool=(3.0, 1.9, 2.6))
n = s.world.node_tree.nodes.get('SUNDIR'); n and setattr(n.inputs[1], 'default_value', tuple(SUN)); l = bpy.data.lights.new('sun', 'SUN'); so = link(bpy.data.objects.new('sun', l)); l.energy = (8. if dawn else 8.6) * N_('sun', 1); l.color = (1., .55, .23) if dawn else (1., .47, .18); l.angle = math.radians(1.2); so.rotation_euler = Vector(SUN).to_track_quat('Z', 'Y').to_euler()
RD, SD = N_('rd', .014), N_('sd', .05)
vd = bpy.data.volumes.new('ring'); vd.filepath = f'{ROOT}/out/bl/cu_ring.vdb'; vd.grids.load(); vd.materials.append(cloud('ring', WR, RD, (7000, 25000) if dawn else (8000, 27000), .45, E, ((84., 50. * N_('amp', 1)), (38., 23. * N_('amp', 1))), (17., 13. * N_('amp', 1), 2.), (12., 90.), (260., 34.), .95)); r = link(bpy.data.objects.new('ring', vd)); r.rotation_euler = (math.pi / 2, 0, -math.atan2(SUN[0], SUN[1]) if dawn else 0); r.scale = (1., .8 if dawn else 1., 1.); r.location = (0, 0, (base - E[2]) if dawn else -E[2])
if kind != 'ring' and N_('sea', 1):
    vd = bpy.data.volumes.new('sea'); vd.filepath = f'{ROOT}/out/bl/cu_sea.vdb'; vd.grids.load(); vd.materials.append(cloud('sea', WS, SD, (3500, 21000), .5, E, ((46., 27. * N_('amp', 1)), (20., 12. * N_('amp', 1))), (8.5, 6.5 * N_('amp', 1), 3.), (4., 34.), (120., 15.)))
    for i in range(-2, 3):
        for j in range(-1, 4): q = link(bpy.data.objects.new('sea', vd)); q.scale = (1.0015,) * 3; q.location = ((i * 7200. - E[0], j * 7200. - E[1], base - E[2]) if dawn else (900 + i * 7200., j * 7200., base - E[2]))
R = s.render
if 'box' in o: R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_min_y, R.border_max_x, R.border_max_y = [float(v) for v in o['box'].split(',')]
png = o.get('png'); R.image_settings.file_format = 'PNG' if png else 'OPEN_EXR'; R.image_settings.color_mode = 'RGB' if png else 'RGBA'; R.image_settings.color_depth = '8' if png else '16'; R.use_compositing = False
if png: s.view_settings.exposure = N_('ev', -.6)
R.filepath = f"{ROOT}/out/bl/{o.get('out', 'cu_' + kind)}.{'png' if png else 'exr'}"; L = lock('gpu', 1); t = time.time(); bpy.ops.render.render(write_still=True); unlock(L); print('frame bake', kind, R.resolution_x, R.resolution_y, round(time.time() - t, 1), 's', flush=True)
