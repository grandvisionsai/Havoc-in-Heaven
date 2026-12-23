"""render frames of a shot:  shot.py -- <act file 1..4> <shot> <index,index|a-b> key=value...   options: w spp out mb kids fur jin sea ev + every key of fx.DEF
At most two copies run at a time, a new one only starts with enough free memory, and only one renders at a time (locks)."""
import sys, time, os, bpy; sys.path.insert(0, 'blender'); T = time.time()
try: import msvcrt
except ImportError: msvcrt = None; import fcntl   # Linux
def lock(nm, n):
    d = 'out/bl/tmp'; os.makedirs(d, exist_ok=True)
    while True:
        for i in range(n):
            f = open(f'{d}/{nm}{i}.lock', 'a+')
            try: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1) if msvcrt else fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return f
            except OSError: f.close()
        time.sleep(.25)
def unlock(f): f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1) if msvcrt else fcntl.flock(f, fcntl.LOCK_UN); f.close()
def seats():      # renders on the card at the same time: 1 by default, a card with more memory can take more (out/bl/tmp/gpu_seats, read before every frame)
    try: return max(1, int(open('out/bl/tmp/gpu_seats').read()))
    except (OSError, ValueError): return 1
def room():
    if not msvcrt: return 99.
    import ctypes as C
    class M(C.Structure): _fields_ = [('n', C.c_ulong), ('load', C.c_ulong)] + [(k, C.c_ulonglong) for k in ('tp', 'ap', 'tf', 'af', 'tv', 'av', 'x')]
    m = M(); m.n = C.sizeof(M); C.windll.kernel32.GlobalMemoryStatusEx(C.byref(m)); return m.af / 2 ** 30      # free memory including page file, GB
def used():
    if not msvcrt: return 0.
    import ctypes as C
    class M(C.Structure): _fields_ = [('n', C.c_ulong), ('pf', C.c_ulong)] + [(k, C.c_size_t) for k in ('a', 'ws', 'b', 'c', 'd', 'e', 'pg', 'pp')]
    m = M(); m.n = C.sizeof(M); f = C.windll.kernel32.K32GetProcessMemoryInfo; f.argtypes = [C.c_void_p, C.c_void_p, C.c_ulong]; C.windll.kernel32.GetCurrentProcess.restype = C.c_void_p; f(C.windll.kernel32.GetCurrentProcess(), C.byref(m), m.n); return m.pg / 2 ** 30      # memory of this process, GB
def linear_keys():
    """even motion while the shutter is open: Blender inserts eased keys, sparks and hair move linearly, and the mix gives every streak a kink"""
    for a in bpy.data.actions:
        for l in a.layers:
            for st in l.strips:
                for bag in st.channelbags:
                    for f in bag.fcurves:
                        q = f.keyframe_points
                        if len(q) and q[0].interpolation != 'LINEAR': q.foreach_set('interpolation', [1] * len(q)); f.update()
flag = f'out/bl/wait_{os.getpid()}' if msvcrt and not any(a.startswith(('out=fin', 'out=fg/', 'out=fg9/')) for a in sys.argv) else None      # tells the queue of final frames to let this one go first
flag and open(flag, 'w').close()
if not flag:      # final frames step back while a test waits
    young = lambda f: time.time() - os.path.getmtime(f) < 2400
    while True:
        try:
            if not any(young('out/bl/' + f) for f in os.listdir('out/bl') if f.startswith('wait_')): break
        except OSError: pass
        time.sleep(2)
start = lock('start', 1); seat = lock('seat', int(os.environ.get('SHOT_SEATS', 1)))      # SHOT_SEATS: several copies at once on a card with enough memory
while room() < float(next((a[5:] for a in sys.argv if a.startswith('room=')), 26 if sys.argv[sys.argv.index('--') + 1] in '23' else 14)): time.sleep(2)
flag and os.remove(flag)
T1 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
from fx import *; from hero import Hero; import importlib, props, traceback, v3
A = sys.argv[sys.argv.index('--') + 1:]; act, k = int(A[0]), int(A[1]); opt = dict(x.split('=') for x in A[3:]); num = lambda v: tuple(float(q) for q in v.split(',')) if ',' in v else float(v); g = lambda a, d: type(d)(float(opt[a]) if type(d) is int and a in opt else opt.get(a, d))
s = render_setup(g('w', 960), g('spp', 48), look='AgX - ' + g('look', 'Punchy').replace('_', ' ')); s.cycles.volume_bounces = g('vb', 2); s.cycles.max_bounces = g('bounces', 8); s.render.use_persistent_data = g('keep', 1) > 0; s.cycles.adaptive_threshold = g('at', .02); s.cycles.use_light_tree = g('ltree', 1) > 0; 'tex' in opt and (setattr(s.render, 'use_simplify', True), setattr(s.render, 'simplify_subdivision_render', 6), setattr(s.cycles, 'texture_limit_render', str(int(float(opt['tex']))))); im_ = s.render.image_settings; im_.color_mode = 'RGB'; im_.color_depth = '16' if str(g('out', 'fr')).startswith('fin') else '8'
layer = 'layer' in opt
if layer: s.render.film_transparent = opt['layer'] != '2'; im_.file_format = 'OPEN_EXR'; im_.color_mode = 'RGBA'; im_.color_depth = '16'; im_.exr_codec = 'ZIP'
sh = Shot(act, k); sh.layer = layer; fr = list(range(*[int(v) + i for i, v in enumerate(A[2].split('-'))])) if '-' in A[2] else [int(v) for v in A[2].split(',')]; fr = [n for n in fr if n < len(sh.frames)]; H = Hero(sh); X = importlib.import_module(f'act{act}'); sh.matf = lambda f, i: H.material(i) or X.material(f, i, H) or props.material(f, i)
H.over = {q[2:]: v for q, v in opt.items() if q.startswith('f.')}; H.gale = g('gale', 1.); rig, jin, parts, cards = Rig(sh, H), Jin(sh), Parts(sh), Cards(sh); bolts, lens = Lightning(sh, rig), Lens(s); sh.rig, sh.H, sh.opt, sh.parts, sh.lens, sh.jinc = rig, H, opt, parts, lens, jin; X.setup(sh, H, opt); motion(s, g('mb', 1) > 0); hero = lambda r: r['path'].startswith(('wukong', 'staff', 'peach', 'bigstaff')) or 'spears' in r['path']
_t = [0, 0]
def stats(*a):
    m = str(a[0]) if a else ''
    if time.time() - _t[1] > float(opt.get('log', 0)): _t[1] = time.time(); print('stat %.1f' % (time.time() - T), m[-150:], flush=True)
if 'log' in opt: bpy.app.handlers.render_stats.append(stats)
for n in fr:
    t = time.time(); f = sh.frame(n, skip=lambda r: r['path'].startswith('wukong') and H.skip(r) or X.skip(sh, r)); c = dict(DEF); c.update(v3.look(X, sh, f, opt, DEF)); c.update({q: num(v) for q, v in opt.items() if q in DEF}); props.ruyi(sh, float(opt.get('fire', c.get('fire', .8)))); n0 = len(sh.tmp); s.render.motion_blur_shutter = c['shutter']; g('head', 1) and H.frame(kids=g('kids', 2), fur=g('fur', 1) > 0); hs = sh.tmp[n0:]; g('lights', 1) and rig.set(f['L'], c); g('jin', 1) and jin.frame(f, c)
    for q in EMB: parts.embers(q, c['embers'], **({'size': .4} if q == 'rain' else {}))
    for q in PET: c['petals'] and parts.petals(q, c['petals'])
    for q in MIST: parts.mist(q, c['puff'])
    cards.film(f, c['glow'], c['puff']); rings(sh, f, c['ring']); bolts.frame(f, c); X.frame(sh, H, f, c, opt); opt.get('only') == 'hero' and [setattr(o, 'hide_render', True) for i, o in sh.ob.items() if not sh.objs[i]['path'].startswith(('wukong', 'staff', 'peach'))]; 'hold' in opt and [(setattr(o, 'hide_render', False), [setattr(q, 'is_holdout', True) for q in (o, bpy.data.objects.get(f'src{i}')) if q is not None]) for i, o in sh.ob.items() if sh.objs[i]['path'].startswith('bigstaff')]; cards.flush(); rig.join([o for i, o in sh.ob.items() if hero(sh.objs[i]) and not o.hide_render] + [o for i, o in sh.ob.items() if 'spears' in sh.objs[i]['path']] + hs + [o for o in bpy.data.objects if o.name.startswith('src') and hero(sh.objs[int(o.name[3:])])]); lens.set(f, c); s.render.use_compositing = g('comp', 1) > 0 and not layer; s.view_settings.exposure = c['ev'] + math.log2(f['L']['exposure']); s.view_settings.use_white_balance = True; s.view_settings.white_balance_temperature = c['wb']
    if 'crop' in opt:   # only the part of the frame around the head: crop=<half height in head sizes>
        p = sh.camM; v = np.linalg.inv(p) @ np.r_[np.zeros(3), 1]; z = -v[2]; k2 = sh.cam.data.lens / 12; cx, cy, hh = v[0] / z * k2 * 9 / 16 / 2 + .5, v[1] / z * k2 / 2 + .5, .17 * float(opt['crop']) / z * k2 / 2; R = s.render; R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = [min(max(q, 0.), 1.) for q in (cx - hh * 9 / 16 * 1.15, cx + hh * 9 / 16 * 1.15, cy - hh, cy + hh)]
    if 'box' in opt: R = s.render; R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_min_y, R.border_max_x, R.border_max_y = num(opt['box'])   # part of the frame, 0..1 from the bottom left
    if 'hook' in opt: exec(compile(open(opt['hook'], encoding='utf-8').read(), opt['hook'], 'exec')); continue      # a measuring script instead of a picture
    if 'suns' in opt:      # the same moment under several suns, tiny pictures: suns=113:18,70:20
        s.frame_set(1); start = start and unlock(start); L = lock('gpu', seats())
        for q in opt['suns'].split(','):
            opt['az'], opt['el'] = q.split(':'); c = dict(DEF); c.update(v3.look(X, sh, f, opt, DEF)); rig.set(f['L'], c); X.frame(sh, H, f, c, opt); lens.set(f, c); s.render.filepath = f"{ROOT}/out/bl/{g('out', 'fr')}_{act}{k}_{n:04d}_{opt['az']}.png"; bpy.ops.render.render(write_still=True)
        unlock(L); print('frame suns', act, k, n, 't %.2f' % f['t'], round(time.time() - T1, 1), flush=True); continue
    linear_keys(); s.frame_set(1); start = start and unlock(start); L = lock('gpu', seats()); t1 = time.time(); s.render.filepath = f"{ROOT}/out/bl/{g('out', 'fr')}_{act}{k}_{n:04d}.{'exr' if layer else 'png'}"; bpy.ops.render.render(write_still=True); unlock(L); print('frame', act, k, n, 't %.2f pose %.1f render %.1f total %.1f mem %.1f' % (f['t'], t1 - t, time.time() - t1, time.time() - T1, used()), flush=True)
for f in os.listdir('out/bl/tmp'):
    if f.startswith(f'{os.getpid()}_'):
        try: os.remove('out/bl/tmp/' + f)
        except OSError: pass
