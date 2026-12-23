"""Storm around the Celestial Giant.
giant_sky.py wall|bank          (python) -> out/bl/gia_<name>.vdb, clouds in film axes (x right, y up, z towards the camera), built in slabs by parallel processes
blender -P giant_sky.py -- bake  -> out/bl/gia_storm.exr / gia_flash.exr, equirectangular views of the wall seen from the hero (lon -90..90 around -z, lat -12..58)"""
import sys, os, time, subprocess, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/blender')
from sculpt import *
LAT = (-12., 58.); PI = np.pi
#          lo                      hi                    voxel
BOX = {'wall': ((-16000, -1400, -16500), (16000, 6900, -2600), 52.), 'bank': ((-3300, -500, -6900), (3300, 2250, -3420), 14.)}
def dome(f1, k): return np.sqrt(np.maximum(1 - (f1 / k) ** 2, 0))
def billows(q, tab, s):
    e = 0.
    for c, a in tab: f1, _, _ = cells(q[0] / c, q[1] / c, q[2] / c, s + int(c)); e = e + (dome(f1, .93) - .45) * a
    return e
def towers():
    """cauliflower clouds as stacks of spheres: x, y, z, r"""
    g = np.random.default_rng(21); S = []
    for n, (az, dist, H, r0) in enumerate([(-.98, 9800, 5200, 1700), (-.70, 11500, 6100, 2100), (-.40, 10400, 4700, 1600), (-.13, 12600, 5600, 1900), (.14, 11800, 3300, 1300), (.33, 13400, 1500, 900), (.56, 13200, 1300, 900), (.74, 11600, 3500, 1400), (.98, 10600, 5000, 1700), (-.55, 8300, 2000, 900), (-.02, 9000, 1500, 850), (.84, 8800, 1800, 900)]):
        x0, z0 = np.sin(az) * dist, -np.cos(az) * dist; y, r, sx = -300., r0, g.normal(0, .18)
        while y < H:
            f = (y + 300) / (H + 300); r = r0 * (1.0 - .45 * f + .28 * f ** 4) * g.uniform(.85, 1.1); cx, cz = x0 + sx * y + g.normal(0, .22) * r, z0 + g.normal(0, .22) * r; S.append((cx, y, cz, r * .82))
            for _ in range(7): a, e = g.uniform(0, 6.28), g.uniform(-.3, .8); q = r * g.uniform(.30, .58); S.append((cx + np.cos(a) * np.cos(e) * r * .85, y + np.sin(e) * r * .7, cz + np.sin(a) * np.cos(e) * r * .85, q))
            y += r * .62
    for _ in range(170): az = g.uniform(-1.25, 1.25); d = g.uniform(7600, 15500); r = g.uniform(380, 980) * (.55 if abs(az - .44) < .16 else 1.); S.append((np.sin(az) * d, g.uniform(-650, 120) - (350 if abs(az - .44) < .16 else 0), -np.cos(az) * d, r))
    return np.array(S, F)
_S = [None]
def wall(p):
    """density 0..1: cumulonimbus towers with a break round the low sun (azimuth +25 deg) under a ragged ceiling"""
    if _S[0] is None: _S[0] = towers()
    x, y, z = p; S = _S[0]; d = np.full(x.shape, 9e3, F); out = np.zeros_like(x); lo, hi = [np.array([f(q) for q in p]) for f in (np.min, np.max)]
    for cx, cy, cz, r in S:
        if cx + r + 900 < lo[0] or cx - r - 900 > hi[0]: continue
        d = smin(d, L(x - cx, (y - cy) * 1.05, z - cz) - r, 160.)
    d = smin(d, y + 520 - 420 * (fbm(x / 2600, z / 2600, x * 0, 4, 3) - .5), 300.); k = np.nonzero(d < 700)[0]
    if len(k): q = (x[k], y[k], z[k]); w = [(fbm(q[0] / 900 + a, q[1] / 900, q[2] / 900, 3, 40) - .5) * 260 for a in (0, 9, 17)]; q = tuple(a + b for a, b in zip(q, w)); e = d[k] - billows(q, ((980, 420), (430, 205), (195, 100)), 7) + (fbm(q[0] / 230, q[1] / 230, q[2] / 230, 3, 15) - .5) * 110; out[k] = np.clip(-e / 90, 0, 1) ** .8
    base = 5600 + 900 * (fbm(x / 4200, z / 4200, x * 0, 4, 23) - .5) * 2 - 500 * ss(-.2, -1.0, np.arctan2(x, -z)); c = y - base; k = np.nonzero(c > -900)[0]
    if len(k): q = (x[k], y[k], z[k]); e = c[k] + billows(q, ((1300, 520), (560, 240), (250, 110)), 31) - 60; out[k] = np.maximum(out[k], np.clip(e / 260, 0, 1) * (.35 + .65 * fbm(q[0] / 2600, q[2] / 2600, q[0] * 0, 3, 51)))
    return out * ss(-1400, -1000, y) * ss(16000, 14500, np.abs(x))
def front():
    """cumulus towers between the hero and the giant: a wall that hides him, flanks that stay, a collar round his waist"""
    g = np.random.default_rng(8); S = []
    def tower(x0, z0, H, r0, lean=0.):
        y = -350.
        while y < H:
            f = (y + 350) / (H + 350); r = r0 * (1.05 - .50 * f + .22 * f ** 4) * g.uniform(.85, 1.12); cx, cz = x0 + lean * y + g.normal(0, .25) * r, z0 + g.normal(0, .25) * r; S.append((cx, y, cz, r * .80))
            for _ in range(6): a, e = g.uniform(0, 6.28), g.uniform(-.2, .9); q = r * g.uniform(.28, .55); S.append((cx + np.cos(a) * np.cos(e) * r * .86, y + np.sin(e) * r * .72, cz + np.sin(a) * np.cos(e) * r * .86, q))
            y += r * .60
    for x in np.arange(-3000, 3001, 390.): tower(x + g.normal(0, 90), -4350 + g.normal(0, 190), 760 + 430 * g.random() + 420 * ss(1100, 2600, abs(x)), g.uniform(300, 430), g.normal(0, .08))
    for x in np.arange(-2800, 2801, 620.): tower(x + g.normal(0, 130), -5150 + g.normal(0, 160), 420 + 420 * g.random() + 900 * ss(1000, 2300, abs(x)), g.uniform(380, 540), g.normal(0, .1))
    for a in np.linspace(0, 6.28, 15)[:-1]: S.append((np.cos(a) * 1050, g.uniform(520, 800), -5650 + np.sin(a) * 800, g.uniform(230, 360)))
    for _ in range(90): S.append((g.uniform(-3200, 3200), g.uniform(-420, 260), g.uniform(-6700, -3750), g.uniform(180, 430)))
    return np.array(S, F)
_B = [None]
def bank(p):
    """signed field: .5 = cloud surface, +-450 m; the shader decides how much of it is there"""
    if _B[0] is None: _B[0] = front()
    x, y, z = p; d = np.full(x.shape, 9e3, F); lo, hi = [np.array([f(q) for q in p]) for f in (np.min, np.max)]
    for cx, cy, cz, r in _B[0]:
        if cx + r + 700 < lo[0] or cx - r - 700 > hi[0]: continue
        d = smin(d, L(x - cx, y - cy, z - cz) - r, 90.)
    d = smin(d, y + 330 - 300 * (fbm(x / 1300, z / 1300, x * 0, 4, 3) - .5), 160.); out = np.zeros_like(x); out[d < -700] = 1.; k = np.nonzero((d < 700) & (d >= -700))[0]
    if len(k):
        q = (x[k], y[k], z[k]); w = [(fbm(q[0] / 420 + a, q[1] / 420, q[2] / 420, 3, 40) - .5) * 120 for a in (0, 9, 17)]; q = tuple(a + b for a, b in zip(q, w)); e = d[k] - billows(q, ((430, 150), (205, 88), (100, 46), (52, 22)), 7) + (fbm(q[0] / 120, q[1] / 120, q[2] / 120, 3, 15) - .5) * 60; out[k] = np.clip(.5 - e / 900, 0, 1)
    ed = np.minimum(np.minimum(3300 - np.abs(x), y + 500), np.minimum(z + 6900, -3420 - z)); return out * ss(0, 200, ed)
def blur(D, r):
    """three box passes of radius r along each axis"""
    for _ in range(2):
        for a in range(3): q = np.moveaxis(D, a, 0); p = np.concatenate([np.repeat(q[:1], r + 1, 0), q, np.repeat(q[-1:], r, 0)]); c = np.cumsum(p, 0, dtype=np.float32); D = np.moveaxis((c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1), 0, a)
    return D
def formgrid(D):
    """lighting baked into the cloud (Blender axes): r = slope facing the low sun behind, g = slope facing the open sky, b = 1 on billows .. 0 in the creases"""
    a = blur(D, 1); g = np.stack(np.gradient(blur(D, 2)), -1); n = -g / (np.linalg.norm(g, axis=-1, keepdims=True) + 1e-5); u = lambda *v: np.array(v, np.float32) / np.linalg.norm(v); cre = np.clip(.5 + (a - blur(D, 7)) * 5.5 + (a - blur(D, 3)) * 5., 0, 1); lam = np.clip(n @ u(.62, .62, .34), 0, 1) ** 1.3 * (.25 + .75 * cre); top = np.clip(.30 + .70 * (n @ u(-.30, -.42, .85)), 0, 1) * (.12 + .88 * cre ** 1.4); m = ss(.015, .05, D); return np.stack([lam * m, top * m, cre * m], -1).astype(np.float32)
def slab(nm, a, n):
    lo, hi, h = BOX[nm]; N = [int((hi[i] - lo[i]) / h) for i in range(3)]; xs = np.array_split(np.arange(N[0]), n)[a]; X, Y, Z = np.meshgrid(xs * h + lo[0], np.arange(N[1]) * h + lo[1], np.arange(N[2]) * h + lo[2], indexing='ij'); f = globals()[nm]; D = np.concatenate([f([q.astype(F) for q in (x.ravel(), y.ravel(), z.ravel())]) for x, y, z in zip(X, Y, Z)]).reshape(X.shape); np.save(f'{R}/out/bl/gia__{nm}_{a}.npy', D.astype(np.float16))
def make(nm, n=12):
    import openvdb as vdb; t = time.time(); lo, hi, h = BOX[nm]; env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1'); P = [subprocess.Popen([sys.executable, os.path.abspath(__file__), 'slab', nm, str(a), str(n)], env=env) for a in range(n)]; [p.wait() for p in P]; D = np.concatenate([np.load(f'{R}/out/bl/gia__{nm}_{a}.npy') for a in range(n)]).astype(np.float32); [os.remove(f'{R}/out/bl/gia__{nm}_{a}.npy') for a in range(n)]
    # film axes -> Blender axes: (x, y, z) -> (x, -z, y)
    D = np.ascontiguousarray(D.transpose(0, 2, 1)[:, ::-1]); lo2 = (lo[0], -(lo[2] + (D.shape[1] - 1) * h), lo[1]); G = vdb.FloatGrid(0.); G.name = 'density'; G.copyFromArray(D, tolerance=.003); G.gridClass = vdb.GridClass.FOG_VOLUME; G.transform = vdb.createLinearTransform([[h, 0, 0, 0], [0, h, 0, 0], [0, 0, h, 0], [*lo2, 1]]); f = f'{R}/out/bl/gia_{nm}.vdb'; gs = [G]
    if nm == 'bank': H = vdb.Vec3SGrid((0., 0., 0.)); H.name = 'form'; H.copyFromArray(formgrid(D), tolerance=(.004, .004, .004)); H.gridClass = vdb.GridClass.FOG_VOLUME; H.transform = G.transform.deepCopy(); gs.append(H)
    vdb.write(f, grids=gs); print('cloud', nm, D.shape, 'filled %.2f' % (D > .01).mean(), '%.0f MB' % (os.path.getsize(f) / 1e6), round(time.time() - t, 1), 's')
def bake(w=3072, spp=160, prev=False):
    import bpy; sys.path.insert(0, 'blender'); from shotlock import lock, unlock; seat = lock('seat', 2); bpy.ops.wm.read_factory_settings(use_empty=True); from fx import NT, link, render_setup, math, ROOT, Vector, unit, motion
    s = render_setup(w, spp, look='AgX - Punchy'); s.render.resolution_y = int(w * (LAT[1] - LAT[0]) / 180); motion(s); s.cycles.volume_bounces = 6; s.cycles.max_bounces = 8; cd = bpy.data.cameras.new('c'); cam = link(bpy.data.objects.new('c', cd)); s.camera = cam; cd.type = 'PANO'; cd.clip_end = 1e6; q = cd if hasattr(cd, 'panorama_type') else cd.cycles; q.panorama_type = 'EQUIRECTANGULAR'; q.latitude_min, q.latitude_max, q.longitude_min, q.longitude_max = math.radians(LAT[0]), math.radians(LAT[1]), -PI / 2, PI / 2; cam.location = (0, 0, 420); cam.rotation_euler = (PI / 2, 0, 0)
    t = NT('wall'); d = t.n('Attribute', attribute_name='density').outputs['Fac']; geo = t.n('NewGeometry').outputs['Position']; d = t.ramp(t.math('ADD', d, t.math('MULTIPLY', t.math('SUBTRACT', t.n('TexNoise', {'Vector': geo, 'Scale': .0045, 'Detail': 4., 'Roughness': .62}).outputs[0], .5), .5)), .05, .75); v = t.n('VolumePrincipled', {'Color': (.93, .94, .97), 'Density': t.math('MULTIPLY', d, .0042), 'Anisotropy': .55, 'Density Attribute': ''}); t.t.links.new(v.outputs[0], t.out.inputs['Volume']); vd = bpy.data.volumes.new('wall'); vd.filepath = f'{ROOT}/out/bl/gia_wall.vdb'; vd.grids.load(); vd.materials.append(t.m); link(bpy.data.objects.new('wall', vd))
    w_ = bpy.data.worlds.new('w'); s.world = w_; w_.use_nodes = True; nt = w_.node_tree; bg = nt.nodes['Background']; sun = unit((.4185, .897, .139)); tc = nt.nodes.new('ShaderNodeTexCoord'); dt = nt.nodes.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; dt.inputs[1].default_value = tuple(sun); nt.links.new(tc.outputs['Generated'], dt.inputs[0]); mr = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(dt.outputs['Value'], mr.inputs[0]); e = mr.color_ramp.elements; e[0].position, e[0].color = .0, (.030, .042, .070, 1); e[1].position, e[1].color = 1., (2.6, 1.25, .46, 1); a = e.new(.80); a.color = (.060, .066, .095, 1); a = e.new(.94); a.color = (.38, .20, .115, 1); a = e.new(.985); a.color = (1.15, .52, .20, 1); nt.links.new(mr.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.
    l = bpy.data.lights.new('sun', 'SUN'); so = link(bpy.data.objects.new('sun', l)); l.energy = 9.; l.color = (1., .50, .21); l.angle = math.radians(1.5); so.rotation_euler = Vector(sun).to_track_quat('Z', 'Y').to_euler(); s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '16'
    L_ = lock('gpu', 1); t0 = time.time(); s.render.filepath = f'{ROOT}/out/bl/gia_storm.exr'; bpy.ops.render.render(write_still=True); print('storm', round(time.time() - t0, 1), flush=True); so.hide_render = True; bg.inputs[1].default_value = 0.
    for p, e_ in (((-1450, 10600, 2700), 1.), ((-3600, 7900, 3300), .7), ((-6300, 7500, 3400), .9), ((6700, 7500, 2300), .5), ((1500, 9800, 5300), .6)): q = bpy.data.lights.new('f', 'POINT'); q.energy = 5e9 * e_; q.color = (.62, .72, 1.); q.shadow_soft_size = 260; o = link(bpy.data.objects.new('f', q)); o.location = p
    s.cycles.samples = spp // 2; s.render.filepath = f'{ROOT}/out/bl/gia_flash.exr'; bpy.ops.render.render(write_still=True); unlock(L_); print('flash', round(time.time() - t0, 1), flush=True)
def ceiling():
    """the baked ceiling is a finite slab: pull it over the whole upper sky (raw bakes kept as *_raw.exr)"""
    import OpenImageIO as oiio, shutil
    rd = lambda p: oiio.ImageBuf(p).get_pixels(oiio.FLOAT)[..., :3]
    for nm in ('storm', 'flash'):
        p = f'{R}/out/bl/gia_{nm}.exr'; q = p.replace('.exr', '_raw.exr'); os.path.exists(q) or shutil.copy(p, q); a = rd(q); h, w, _ = a.shape; y = np.arange(h) / h; hw = np.interp(y, [0, .12, .25, .38, .50, .56], [.235, .295, .350, .385, .41, .5]); u = (np.arange(w) + .5) / w - .5; o = np.empty_like(a)
        for i in range(h):
            k = hw[i] / .5; v = u * k if y[i] < .56 else u; x = np.clip((v + .5) * w - .5, 0, w - 1.001); j = x.astype(int); f_ = (x - j)[:, None]; o[i] = a[i, j] * (1 - f_) + a[i, j + 1] * f_
        m = o[:max(int(h * .10), 2)].mean((0, 1)); t = np.clip(y / .10, 0, 1)[:, None, None]; t = t * t * (3 - 2 * t); o = o * t + m * (1 - t); hi = np.percentile(o, 99.95); cap = max(hi, 4.) if nm == 'storm' else 9.; L_ = o.max(-1, keepdims=True); o = o * np.where(L_ > cap * .5, (cap * .5 + (L_ - cap * .5) / (1 + (L_ - cap * .5) / (cap * .5))) / np.maximum(L_, 1e-6), 1.); b = oiio.ImageBuf(oiio.ImageSpec(w, h, 3, oiio.HALF)); b.set_pixels(oiio.ROI(), o.astype(np.float32)); b.write(p); print('ceiling', nm, 'max', o.max().round(2))
if __name__ == '__main__':
    if '--' in sys.argv: a = sys.argv[sys.argv.index('--') + 1:]; o = dict(x.split('=') for x in a[1:]); bake(int(o.get('w', 3072)), int(o.get('spp', 160)))
    elif sys.argv[1] == 'ceiling': ceiling()
    elif sys.argv[1] == 'slab': slab(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    else: make(sys.argv[1])
