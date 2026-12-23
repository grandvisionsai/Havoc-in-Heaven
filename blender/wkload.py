"""Loads a film export (out/bl/<name>.json/.bin) into Blender and gives it physically based materials."""
import bpy, json, os, math, numpy as np
from mathutils import Matrix, Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def yz(a): a = np.asarray(a, np.float64).reshape(-1, 3); return np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)   # y-up → z-up

class Film:
    def __init__(s, name):
        s.d = json.load(open(f'{ROOT}/out/bl/{name}.json')); s.b = open(f'{ROOT}/out/bl/{name}.bin', 'rb').read(); s.org = np.array(s.d['sockets']['head']); s.name = name; s.asset = s.d.get('asset', 'wk')
    def arr(s, r, t=np.float32): return np.frombuffer(s.b, t, r[1], r[0])
    def loc(s, p): return yz(np.asarray(p, np.float64).reshape(-1, 3) - s.org)
    def mesh(s, i, rest=False):
        m = s.d['meshes'][i]; p = s.loc(s.arr(m['p'])).astype(np.float32) if not rest else yz(s.arr(m['rest'])).astype(np.float32); f = s.arr(m['idx'], np.uint32).reshape(-1, 3).astype(np.int32)
        a = p[f]; ar = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1); keep = ar > 1e-13; f = f[keep]
        me = bpy.data.meshes.new(f'm{i}'); me.vertices.add(len(p)); me.vertices.foreach_set('co', p.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.update(calc_edges=True)
        n = yz(s.arr(m['n'])).astype(np.float32); ln = np.linalg.norm(n, axis=1, keepdims=True); n = n / np.maximum(ln, 1e-9); 
        if ln.min() > 1e-6: me.normals_split_custom_set_from_vertices(n)
        def pa(nm, ty, dom, v, k): a = me.attributes.new(nm, ty, dom); a.data.foreach_set(k, np.ascontiguousarray(v, np.float32).ravel())
        pa('rest', 'FLOAT_VECTOR', 'POINT', s.arr(m['rest']), 'vector')
        if 'uv' in m: uv = me.uv_layers.new(name='uv'); uv.data.foreach_set('uv', s.arr(m['uv']).reshape(-1, 2)[f.ravel()].ravel())
        if 'paint' in m: q = s.arr(m['paint']).reshape(-1, 4); pa('paint', 'FLOAT_COLOR', 'POINT', q, 'color'); pa('pa', 'FLOAT', 'POINT', q[:, 3], 'value')
        o = bpy.data.objects.new(f'm{i}', me); bpy.context.collection.objects.link(o); o['mat'] = m['mat']; o['keep'] = int(keep.sum()); s.keep = keep
        u2 = f'{ROOT}/out/bl/tex/{s.asset}_{i}.uv2'
        if not rest and os.path.exists(u2): q = np.fromfile(u2, np.float32).reshape(-1, 3, 2)[keep]; l = me.uv_layers.new(name='uv2'); l.data.foreach_set('uv', q.ravel())
        return o
    def hair(s, i, kids=8, spread=.0016, thin=.16, frizz=.0012, seed=0, clump=.45):
        """every film strand becomes a small lock of fine hairs"""
        m = s.d['meshes'][i]; n = m['n']; R = np.random.default_rng(seed + i); P = s.loc(s.arr(m['pts'])).reshape(n, 6, 3); L = s.arr(m['prm']).reshape(n, 4); C = s.arr(m['col']).reshape(n, 4)
        K = 6; T = np.linspace(0, 1, K); P = np.repeat(P, kids, 0); L = np.repeat(L, kids, 0); C = np.repeat(C, kids, 0); N = n * kids; ln = L[:, 0]
        off = R.normal(size=(N, 3)) * spread * np.minimum(1, ln / .02 + .35)[:, None]; tip = off * (1 - clump) + R.normal(size=(N, 3)) * (.10 * ln)[:, None] * .55
        cut = 1 - .38 * R.random(N) ** 2; idx = T[None] * cut[:, None] * (K - 1); a = np.minimum(idx.astype(int), K - 2); w = (idx - a)[..., None]; r = np.arange(N)[:, None]; Q = P[r, a] * (1 - w) + P[r, a + 1] * w
        t = T[None, :, None]; Q = Q + off[:, None] * (1 - t) + tip[:, None] * t; ph = R.random((N, 1, 3)) * 6.28; Q += np.sin(t * (5 + 7 * R.random((N, 1, 3))) + ph) * t * frizz * np.minimum(1, ln / .03)[:, None, None]
        cu = bpy.data.hair_curves.new(f'h{i}'); cu.add_curves([K] * N); cu.attributes['position'].data.foreach_set('vector', Q.astype(np.float32).ravel()) if 'position' in cu.attributes else cu.points.foreach_set('position', Q.astype(np.float32).ravel())
        rad = (np.maximum(L[:, 1:2] * thin, 2.2e-5) * (.7 + .6 * R.random((N, 1))) * (1 - .82 * T[None] ** 1.6)).astype(np.float32); at = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); at.data.foreach_set('value', rad.ravel())
        c = np.concatenate([np.clip(C[:, :3], 0, 1), np.ones((N, 1))], 1); a = cu.attributes.new('hc', 'FLOAT_COLOR', 'CURVE'); a.data.foreach_set('color', c.astype(np.float32).ravel()); a = cu.attributes.new('hw', 'FLOAT', 'CURVE'); a.data.foreach_set('value', np.maximum(-C[:, 3], 0).astype(np.float32)); a = cu.attributes.new('hr', 'FLOAT', 'CURVE'); a.data.foreach_set('value', R.random(N).astype(np.float32))
        o = bpy.data.objects.new(f'h{i}', cu); bpy.context.collection.objects.link(o); o['mat'] = m['mat']; return o
    def camera(s):
        c = s.d['cam']; p, t = Vector(s.loc(c['pos'])[0]), Vector(s.loc(c['target'])[0]); z = (p - t).normalized(); x = Vector((0, 0, 1)).cross(z).normalized(); y = z.cross(x); r = c['roll']; x, y = x * math.cos(r) + y * math.sin(r), y * math.cos(r) - x * math.sin(r)
        cd = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', cd); bpy.context.collection.objects.link(o); o.matrix_world = Matrix(((x.x, y.x, z.x, p.x), (x.y, y.y, z.y, p.y), (x.z, y.z, z.z, p.z), (0, 0, 0, 1)))
        cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.angle_y = math.radians(c['fov']); cd.clip_start = .01; cd.clip_end = 1e5; bpy.context.scene.camera = o
        if c.get('aperture'): cd.dof.use_dof = True; cd.dof.focus_distance = c['focus']; cd.dof.aperture_fstop = max(.3, cd.lens * 1e-3 / (2 * c['aperture'])); cd.dof.aperture_blades = 9
        return o

# ---- small node helper --------------------------------------------------------------------------------------
class NT:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n('OutputMaterial')
    def n(s, ty, _in=None, **kw):
        q = s.t.nodes.new('ShaderNode' + ty)
        for k, v in kw.items(): setattr(q, k, v)
        for k, v in (_in or {}).items(): s.set(q.inputs[k], v)
        return q
    def set(s, sock, v):
        if hasattr(v, 'is_output'): s.t.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == 'RGBA': sock.default_value = (*v, 1)
        else: sock.default_value = v
    def attr(s, nm, out='Color'): return s.n('Attribute', attribute_name=nm).outputs[out]
    def noise(s, vec, sc, det=6, ro=.55, out=0): return s.n('TexNoise', {'Vector': vec, 'Scale': sc, 'Detail': det, 'Roughness': ro}).outputs[out]
    def math(s, op, a, b=0., c=None, clamp=False): q = s.n('Math', operation=op, use_clamp=clamp); s.set(q.inputs[0], a); s.set(q.inputs[1], b); c is not None and s.set(q.inputs[2], c); return q.outputs[0]
    def mix(s, f, a, b, mode='MIX'): q = s.n('Mix', data_type='RGBA', blend_type=mode); s.set(q.inputs[0], f); s.set(q.inputs[6], a if hasattr(a, 'is_output') else (*a, 1)[:4]); s.set(q.inputs[7], b if hasattr(b, 'is_output') else (*b, 1)[:4]); return q.outputs[2]
    def ramp(s, v, lo, hi, a=0., b=1.): q = s.n('MapRange', {'Value': v, 'From Min': lo, 'From Max': hi, 'To Min': a, 'To Max': b}, interpolation_type='SMOOTHSTEP'); return q.outputs[0]
    def bump(s, h, dist, st=1., nrm=None): q = s.n('Bump', {'Height': h, 'Distance': dist, 'Strength': st}); nrm is not None and s.set(q.inputs['Normal'], nrm); return q.outputs[0]
    def done(s, sh, disp=None): s.t.links.new(sh, s.out.inputs[0]); return s.m

def hair_mat(rough=.30, coat=.15, bright=1.0, sat=.86, ior=1.55, hue=.482):
    t = NT('hair'); T = t.n('HairInfo').outputs['Intercept']; k = t.mix(t.attr('hw', 'Fac'), (.22, .13, .10), (.95, .90, .95)); c = t.mix(1., t.attr('hc'), t.mix(t.ramp(T, 0., .85), k, (1.10, 1.06, 1.)), 'MULTIPLY')
    c = t.n('HueSaturation', {'Hue': hue, 'Color': c, 'Saturation': sat, 'Value': t.ramp(t.attr('hr', 'Fac'), 0, 1, .55 * bright, 1.25 * bright)}).outputs[0]
    b = t.n('BsdfHairPrincipled', {'Color': c, 'Roughness': rough, 'Radial Roughness': .40, 'Coat': coat, 'Random Roughness': .3, 'IOR': ior, 'Random': t.attr('hr', 'Fac')}, model='CHIANG', parametrization='COLOR'); return t.done(b.outputs[0])

def gpu():
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
def render_setup(w=960, spp=96, denoise=True, exposure=0., look='AgX - Medium High Contrast'):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; gpu(); c = s.cycles; c.device = 'GPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = denoise; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = True
    c.max_bounces = 10; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transmission_bounces = 8; c.volume_bounces = 2; c.transparent_max_bounces = 64; c.sample_clamp_indirect = 8; s.render.resolution_x = w; s.render.resolution_y = round(w * 9 / 16); s.render.resolution_percentage = 100
    s.render.hair_type = 'STRIP' if hasattr(s.render, 'hair_type') else None
    s.view_settings.view_transform = 'AgX'
    try: s.view_settings.look = look
    except TypeError: pass
    s.view_settings.exposure = exposure; s.render.image_settings.file_format = 'PNG'; return s
def sky(film, sun_el=None, strength=.12, sun_int=.9, turn=0.):
    d = yz(film.d['sunDir'])[0]; el = math.asin(d[2]) if sun_el is None else sun_el; az = math.atan2(d[0], d[1]); w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    k = nt.nodes.new('ShaderNodeTexSky'); types = [i.identifier for i in k.bl_rna.properties['sky_type'].enum_items]; k.sky_type = 'MULTIPLE_SCATTERING' if 'MULTIPLE_SCATTERING' in types else types[0]; print('sky', types)
    k.sun_elevation = el; k.sun_rotation = az + turn; k.sun_size = math.radians(1.2); k.sun_intensity = sun_int; k.altitude = 1900
    for a, v in (('aerosol_density', 1.6), ('dust_density', 1.6), ('air_density', 1.1), ('ozone_density', 1.4)):
        if hasattr(k, a): setattr(k, a, v)
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = strength; o = nt.nodes.new('ShaderNodeOutputWorld'); nt.links.new(k.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0]); return k
def area(film, pos, target, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = power; l.color = col; l.shape = 'DISK'; l.size = size; o = bpy.data.objects.new('a', l); bpy.context.collection.objects.link(o); p, t = Vector(pos), Vector(target); o.location = p; o.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler(); return o
