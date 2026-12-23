"""Sky, sun and volumetric cloudscapes."""
from wkload import *
def vdb(name, loc=(0, 0, 0), rotz=0., scale=1., dens=.03, col=(1., 1., 1.), aniso=.55, detail=0., dscale=.02, emit=None, step=1.):
    bpy.ops.object.volume_import(filepath=f'{ROOT}/out/bl/{name}.vdb', align='WORLD', location=(0, 0, 0)); o = bpy.context.object; o.location = loc; o.rotation_euler = (0, 0, rotz); o.scale = (scale,) * 3; t = NT(name); d = t.n('Attribute', attribute_name='density').outputs['Fac']
    if detail: p = t.n('TexCoord').outputs['Object']; n = t.n('TexNoise', {'Vector': p, 'Scale': dscale, 'Detail': 4., 'Roughness': .62}).outputs[0]; d = t.math('MULTIPLY', t.ramp(t.math('ADD', d, t.math('MULTIPLY', t.math('SUBTRACT', n, .52), detail)), .02, .55), 1.)
    v = t.n('VolumePrincipled', {'Color': col, 'Density': t.math('MULTIPLY', d, dens / scale), 'Anisotropy': aniso, 'Density Attribute': ''})
    if emit: v.inputs['Emission Strength'].default_value = emit[0]; v.inputs['Emission Color'].default_value = (*emit[1], 1)
    t.t.links.new(v.outputs[0], t.out.inputs['Volume']); o.data.materials.clear(); o.data.materials.append(t.m); o.data.render.step_size = 0; return o
def sun(dirv, power=4., col=(1., .72, .45), ang=.8): l = bpy.data.lights.new('sun', 'SUN'); l.energy = power; l.color = col; l.angle = math.radians(ang); o = bpy.data.objects.new('sun', l); bpy.context.collection.objects.link(o); o.rotation_euler = Vector(dirv).to_track_quat('Z', 'Y').to_euler(); return o
def dusk(d, strength=.12, el=None, dust=2.2, sun_size=2.4, sun_int=.35, cirrus=.8, warm=(9., 4.6, 1.9), cool=(2.6, 2.3, 2.9)):
    """multiple-scattering sky with the sun where the film wants it"""
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); k = nt.nodes.new('ShaderNodeTexSky'); k.sky_type = 'MULTIPLE_SCATTERING'; k.sun_elevation = math.asin(d[2]) if el is None else el; k.sun_rotation = math.atan2(d[0], d[1]); k.sun_size = math.radians(sun_size); k.sun_intensity = sun_int; k.altitude = 2500; k.air_density = 1.3; k.aerosol_density = dust; k.ozone_density = 2.6
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = strength; o = nt.nodes.new('ShaderNodeOutputWorld'); sky_out = k.outputs[0] if cirrus <= 0 else high_clouds(nt, k.outputs[0], d, cirrus, warm, cool); nt.links.new(sky_out, bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 2048; return k
def high_clouds(nt, sky, d, amount, warm, cool):
    """wind-combed cirrus and altocumulus far above, lit from the sun side; node 'CIRRUS' holds the amount, 'SUNDIR' the sun direction"""
    N, L = nt.nodes.new, nt.links.new
    def m(op, a, b=0., c=None):
        q = N('ShaderNodeMath'); q.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            L(v, q.inputs[i]) if hasattr(v, 'is_output') else setattr(q.inputs[i], 'default_value', v)
        return q.outputs[0]
    def ramp(v, lo, hi, a=0., b=1.): q = N('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; L(v, q.inputs[0]); [setattr(q.inputs[i + 1], 'default_value', x) for i, x in enumerate((lo, hi, a, b))]; return q.outputs[0]
    g = N('ShaderNodeTexCoord').outputs['Generated']; s = N('ShaderNodeSeparateXYZ'); L(g, s.inputs[0]); z = s.outputs[2]; den = m('ADD', m('MAXIMUM', z, 0.), .075); cb = N('ShaderNodeCombineXYZ'); L(m('DIVIDE', s.outputs[0], den), cb.inputs[0]); L(m('DIVIDE', s.outputs[1], den), cb.inputs[1])
    def noise(sc, rot, st, det, ro, dis): mp = N('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, rot); mp.inputs['Scale'].default_value = st; L(cb.outputs[0], mp.inputs[0]); q = N('ShaderNodeTexNoise'); L(mp.outputs[0], q.inputs['Vector']); q.inputs['Scale'].default_value = sc; q.inputs['Detail'].default_value = det; q.inputs['Roughness'].default_value = ro; q.inputs['Distortion'].default_value = dis; return q.outputs[0]
    comb = noise(.62, .5, (.34, 1.5, 1.), 11., .60, .9); patch = noise(.30, 0., (1., 1., 1.), 4., .5, .3); fluff = noise(2.6, .2, (1., 1.3, 1.), 9., .62, .5); a = m('MULTIPLY', ramp(m('ADD', m('MULTIPLY', comb, .72), m('MULTIPLY', patch, .42)), .52, .74), 1.); b = m('MULTIPLY', ramp(m('ADD', m('MULTIPLY', fluff, .6), m('MULTIPLY', patch, .5)), .55, .70), .75); al = m('MAXIMUM', a, b); al = m('MULTIPLY', al, ramp(z, .012, .15)); am = N('ShaderNodeMath'); am.name = 'CIRRUS'; am.operation = 'MULTIPLY'; L(al, am.inputs[0]); am.inputs[1].default_value = amount
    dt = N('ShaderNodeVectorMath'); dt.name = 'SUNDIR'; dt.operation = 'DOT_PRODUCT'; L(g, dt.inputs[0]); dt.inputs[1].default_value = tuple(d); c = m('MAXIMUM', dt.outputs['Value'], 0.); gl = m('ADD', m('MULTIPLY', m('POWER', c, 3.), .55), m('MULTIPLY', m('POWER', c, 40.), 1.3)); thick = ramp(al, .35, 1., 1., .62)
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.clamp_factor = False; L(gl, mx.inputs[0]); mx.inputs[6].default_value = (*cool, 1); mx.inputs[7].default_value = (*warm, 1); mu = N('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1.; L(mx.outputs[2], mu.inputs[6]); cc = N('ShaderNodeCombineColor'); [L(thick, cc.inputs[i]) for i in range(3)]; L(cc.outputs[0], mu.inputs[7]); o = N('ShaderNodeMix'); o.data_type = 'RGBA'; L(am.outputs[0], o.inputs[0]); L(sky, o.inputs[6]); L(mu.outputs[2], o.inputs[7]); return o.outputs[2]
