"""Second half of a layered frame: cloud plate (tools/plates.py) + character layer (shot.py layer=1) -> lens -> film curve -> PNG
  blender -P comp.py -- <act> <shot> <a-b|a,b> [w=1920] [fg=out/bl/fg/fg] [plate=out/bl/pl/pl] [out=fin] [every key of fx.DEF]"""
import sys, os, math, bpy; sys.path.insert(0, 'blender'); bpy.ops.wm.read_factory_settings(use_empty=True)
from fx import *; import importlib, v3, numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; act, k = int(A[0]), int(A[1]); opt = dict(x.split('=') for x in A[3:]); num = lambda v: tuple(float(q) for q in v.split(',')) if ',' in v else float(v); w = int(opt.get('w', 1920)); out = opt.get('out', 'fin')
s = render_setup(w, 1, denoise=False, look='AgX - ' + opt.get('look', 'Punchy').replace('_', ' ')); s.cycles.device = 'CPU' if float(opt.get('cpu', 1)) else 'GPU'; im = s.render.image_settings; im.color_mode = 'RGB'; im.color_depth = '16' if out.startswith('fin') else '8'; sh = Shot(act, k); sh.layer = True; X = importlib.import_module(f'act{act}'); fr = list(range(*[int(v) + i for i, v in enumerate(A[2].split('-'))])) if '-' in A[2] else [int(v) for v in A[2].split(',')]; lens = Lens(s); g = lens.g; N = g.nodes.new; L = g.links.new; s.camera = link(bpy.data.objects.new('c', bpy.data.cameras.new('c'))); bg, fg = N('CompositorNodeImage'), N('CompositorNodeImage'); ao = N('CompositorNodeAlphaOver'); ip = {i.name: i for i in ao.inputs}
b_ = ip.get('Background') or ao.inputs[1]; f_ = ip.get('Foreground') or ao.inputs[2]
def fit(n):   # picture in another size than the frame
    q = N('CompositorNodeScale'); t = q.inputs.get('Type'); t.default_value = 'Render Size'; q.inputs.get('Frame Type') and setattr(q.inputs['Frame Type'], 'default_value', 'Stretch'); L(n.outputs['Image'], q.inputs['Image']); return q.outputs[0]
hg = N('CompositorNodeImage'); a2 = N('CompositorNodeAlphaOver'); i2 = {i.name: i for i in a2.inputs}      # third layer: he flies in front of the clouds (4:3 of the long take)
def smooth_alpha(o):      # dna=1: the renderer denoises colour only; the golden cloud's soft edge kept grain in its transparency (4:4 in two layers)
    if not float(opt.get('dna', 0)): return o
    q = N('CompositorNodeSeparateColor'); L(o, q.inputs[0]); d = N('CompositorNodeDenoise'); h = d.inputs.get('HDR'); h is not None and setattr(h, 'default_value', False); L(q.outputs[3], d.inputs['Image']); r = N('CompositorNodeSeparateColor'); L(d.outputs[0], r.inputs[0]); t = N('CompositorNodeSetAlpha'); ty = t.inputs.get('Type'); setattr(ty, 'default_value', 'Replace Alpha') if ty is not None else setattr(t, 'mode', 'REPLACE_ALPHA'); L(o, t.inputs['Image']); L(r.outputs[0], t.inputs['Alpha']); return t.outputs[0]
L(fit(bg), b_); L(fit(fg) if (act, k) == (4, 3) else smooth_alpha(fit(fg)), f_); L(ao.outputs[0], i2.get('Background') or a2.inputs[1]); L(smooth_alpha(fit(hg)) if (act, k) == (4, 3) else fit(hg), i2.get('Foreground') or a2.inputs[2]); [L(a2.outputs[0], l.to_socket) for l in list(lens.b.inputs['Image'].links)]
none = bpy.data.images.new('none', 8, 8, alpha=True, float_buffer=True); none.pixels.foreach_set(np.zeros(256, np.float32)); none.alpha_mode = 'PREMUL'
def load(p): i = bpy.data.images.load(p); i.colorspace_settings.name = 'Linear Rec.709'; i.alpha_mode = 'PREMUL'; return i
def aureole(im, n, F):
    """the air around the low sun: the bare disc of the plate looks like a moon, forward scattering in haze makes it a sun. Fades when a cloud or the hero covers the disc"""
    import plates as PL
    a = float(opt.get('halo', {1: 1., 4: 1.}.get(act, 0.) if (act, k) in ((1, 0), (1, 1), (1, 2), (1, 3), (4, 0), (4, 1), (4, 2)) else 0.))
    if (act, k) == (4, 0): a *= float(np.clip((sh.frames[n]['t'] - 45.04) / .16, 0, 1))      # no sun inside the storm
    if a <= 0: return
    W_, H_ = im.size; W = PL.world(act, k, {}); C = np.array(PL.cam(sh.frames[n]['sub'][0]['cam'], W['E'])); S = W['S']; T = C[16]; x, y, z = C[0:3], C[4:7], C[8:11]; q = np.array([S @ x, S @ y, -S @ z])
    if q[2] <= 0: return
    u = np.linspace(-1, 1, W_, dtype=np.float32)[None] * T * W_ / H_; v = np.linspace(-1, 1, H_, dtype=np.float32)[:, None] * T; L_ = np.sqrt(u * u + v * v + 1); c = np.clip((u * q[0] + v * q[1] + q[2]) / L_, -1, 1); th = np.degrees(np.arccos(c)); b = np.empty(W_ * H_ * 4, np.float32); im.pixels.foreach_get(b); b = b.reshape(H_, W_, 4); vis = 1.; m = th < .9
    g = bpy.data.images.load(F); g.colorspace_settings.name = 'Non-Color'
    if m.any() and tuple(g.size) == (W_, H_): fa = np.empty(W_ * H_ * 4, np.float32); g.pixels.foreach_get(fa); fa = fa.reshape(H_, W_, 4)[..., 3]; lum = b[..., :3].max(2); vis = float((np.clip(lum[m] / float(opt.get('hd', 6.)), 0, 1) * (1 - fa[m] * .85)).mean())
    bpy.data.images.remove(g); vis = .25 + .75 * vis; s_ = a * vis; col = lambda r, g, b: np.array([r, g, b], np.float32); h = lambda w, p=1.: np.exp(-(th / w) ** p)[..., None]
    b[..., :3] += s_ * (h(1.35, 2.) * col(26., 21., 14.) + h(3.2) * col(5.4, 3.3, 1.35) + h(9.) * col(1.05, .55, .18) + h(24.) * col(.17, .082, .024)); im.pixels.foreach_set(b.ravel()); im.update(); print('halo', n, 'visible %.2f' % vis, flush=True)
def soften(im, n):
    """4:0, he breaks out of the storm (frames 67-84): the torn cloud edges of the plate go out of focus and warm mist lingers in the small holes; he stays sharp, only the plate is touched. Off: plate_soft=0"""
    e = float(opt.get('plate_soft', 1)) * (min(max((n - 66) / 5, 0.), 1.) * min(max((85 - n) / 7, 0.), 1.) if (act, k) == (4, 0) else 0.); e = min(e, 1.); e = e * e * (3 - 2 * e)
    if e <= 0: return
    W_, H_ = im.size; u = W_ / 1920.; b = np.empty(W_ * H_ * 4, np.float32); im.pixels.foreach_get(b); b = b.reshape(H_, W_, 4)
    def blur(a, s):   # gaussian, edges repeated
        p = int(3 * s) + 2; q = np.pad(a, ((p, p), (p, p), (0, 0)), 'edge'); h, w_ = q.shape[:2]; y = np.fft.fftfreq(h)[:, None]; x = np.fft.rfftfreq(w_)[None]; return np.fft.irfft2(np.fft.rfft2(q, axes=(0, 1)) * np.exp(-2 * np.pi ** 2 * s * s * (x * x + y * y))[..., None], (h, w_), axes=(0, 1))[p:h - p, p:w_ - p].astype(np.float32)
    c, a = np.minimum(b[..., :3], 8.), np.clip(b[..., 3:], 0, 1); h4, w4 = H_ // 4, W_ // 4; lo = lambda z: z[:h4 * 4, :w4 * 4].reshape(h4, 4, w4, 4, -1).mean((1, 3)); q = blur(np.concatenate([lo(c * a), lo(a)], 2), 17.5 * u)      # alpha of the plate = cloud cover
    def up(z):
        y, x = [np.clip((np.arange(m) + .5) / 4 - .5, 0, l - 1.001) for m, l in ((H_, h4), (W_, w4))]; i, j = y.astype(int), x.astype(int); f = (y - i)[:, None, None].astype(np.float32); g = (x - j)[None, :, None].astype(np.float32); z = z[i] * (1 - f) + z[i + 1] * f; return z[:, j] * (1 - g) + z[:, j + 1] * g
    t = np.clip((up(q[..., 3:]) - .12) / .6, 0, 1); m = .8 * e * t * t * (3 - 2 * t) * (1 - a); z = b[..., :3] * (1 - m) + up(q[..., :3] / np.maximum(q[..., 3:], .02)) * m      # small holes fill with the cloud colour around them, the open sky stays blue
    b[..., :3] = np.maximum(blur(z, 11. * u * e), 0) if u * e > .02 else z; im.pixels.foreach_set(b.ravel()); im.update(); print('soften', n, '%.2f' % e, flush=True)
def near(im, n):
    """4:0, frames 80-95: the camera drops out of the storm and the nearest clouds, below the sun, race through the picture; sharp they were torn into white blocks. They get the blur of that speed (mostly up and down) and lie out of focus; sky, far clouds and Wukong stay as they are. Off: plate_near=0"""
    e = float(opt.get('plate_near', 1)) * (min(max((n - 79) / 4, 0.), 1.) * min(max((96 - n) / 4, 0.), 1.) if (act, k) == (4, 0) else 0.)
    if e <= 0: return
    W_, H_ = im.size; u = W_ / 1920.; b = np.empty(W_ * H_ * 4, np.float32); im.pixels.foreach_get(b); b = b.reshape(H_, W_, 4)
    def blur(a, sy, sx):
        p = int(3 * max(sy, sx)) + 2; q = np.pad(a, ((p, p), (p, p), (0, 0)), 'edge'); h, w_ = q.shape[:2]; y = np.fft.fftfreq(h)[:, None]; x = np.fft.rfftfreq(w_)[None]; return np.fft.irfft2(np.fft.rfft2(q, axes=(0, 1)) * np.exp(-2 * np.pi ** 2 * (sx * sx * x * x + sy * sy * y * y))[..., None], (h, w_), axes=(0, 1))[p:h - p, p:w_ - p].astype(np.float32)
    a = np.clip(b[..., 3:], 0, 1); y = np.arange(H_)[:, None, None] / H_; z = np.minimum(b[..., :3], 12.); m = np.clip(blur(a, 26 * u, 26 * u) * 1.9, 0, 1) * np.clip((NEAR[1] - y) / (NEAR[1] - NEAR[0]), 0, 1) * e      # rows count from below
    b[..., :3] = b[..., :3] * (1 - m) + np.maximum(blur(z, 13 * u, 6 * u), 0) * m; im.pixels.foreach_set(b.ravel()); im.update(); print('near', n, '%.2f' % e, flush=True)
NEAR = (.13, .31)
sys.path.insert(0, 'tools'); sh.camM = np.ones((4, 4))      # only the lens and film settings of the look are used here, not its light directions
if act == 4 and k > 2: import realm; realm.steady = lambda sh: None; sh.camM = np.ones((4, 4))   # the look needs no scene here
for n in fr:
    F, P = [f"{ROOT}/{opt.get(a, d)}_{act}{k}_{n:04d}.exr" for a, d in (('fg', 'out/bl/fg/fg'), ('plate', 'out/bl/pl/pl'))]
    if not (os.path.exists(F) and os.path.exists(P)): print('missing', n); continue
    f = sh.fr = sh.frames[n]; c = dict(DEF); c.update(v3.look(X, sh, f, opt, DEF)); c.update({q: num(v) for q, v in opt.items() if q in DEF}); old = [i for i in (bg.image, fg.image, hg.image) if i and i != none]; bg.image, fg.image = load(P), load(F); h_ = f"{ROOT}/{opt.get('hero', 'out/bl/hg9/hg9')}_{act}{k}_{n:04d}.exr"; hg.image = load(h_) if os.path.exists(h_) else none; soften(bg.image, n); near(bg.image, n); aureole(bg.image, n, F); [bpy.data.images.remove(i) for i in old]; lens.set(f, c)
    s.view_settings.exposure = c['ev'] + math.log2(f['L']['exposure']); s.view_settings.use_white_balance = True; s.view_settings.white_balance_temperature = c['wb']; s.render.filepath = f'{ROOT}/out/bl/{out}/{out}_{act}{k}_{n:04d}.png' if out.startswith('fin') else f'{ROOT}/out/bl/{out}_{act}{k}_{n:04d}.png'; bpy.ops.render.render(write_still=True); print('comp', act, k, n, flush=True)
