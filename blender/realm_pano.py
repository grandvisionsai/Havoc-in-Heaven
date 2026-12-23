"""joins the pieces of the panorama behind the last shot: blender --background --factory-startup --python blender/realm_pano.py -- 6 0.01 5616"""
import bpy, sys, os, numpy as np
def heal(o, ppd, az0=-182., el1=2., line=False):
    """o (top row first): takes out the joints of the fog and cloud tiles that the lens sees edge on (azimuth -90: hairlines; about 0 and 4 degrees: straight edges in the cloud wall) and stray petals frozen in the sky"""
    o = o.copy(); H, W = o.shape[:2]; col = lambda a: int(round((a - az0) * ppd)); row = lambda e: int(round((el1 - e) * ppd)); ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
    # hairlines: what the narrow band is darker or brighter than its two sides, as a median over many rows, is divided out
    c, h = col(-90.) , 9; y0, y1 = row(-1.5), row(-40.); b = np.log(o[y0:y1, c - h - 4:c + h + 5].mean(2) + 1e-4); n = b.shape[1]; l, r = b[:, :4].mean(1), b[:, -4:].mean(1); u = (np.arange(n) - 1.5) / (n - 4); d = b - (l[:, None] * (1 - u) + r[:, None] * u)
    k = 12; q = np.pad(d, ((k, k), (0, 0)), 'edge'); m = np.median(np.lib.stride_tricks.sliding_window_view(q, 2 * k + 1, 0), -1); m -= np.linspace(0, 1, n) * (m[:, -4:].mean(1) - m[:, :4].mean(1))[:, None] + m[:, :4].mean(1)[:, None]; g = (np.arange(y1 - y0) < row(-9.4) - y0)[:, None]; m = np.where(g, np.clip(m, -.8, .8), np.where(np.abs(m) > .5, 0., np.clip(m, -.3, .3))); e = (np.arange(y1 - y0)[:, None] + y0) / ppd - el1; z = ss(30.5, 31., e); m = (m * (1 - z) + np.median(m[row(-20.) - y0:row(-30.) - y0], 0) * z) * (1 - ss(35.4, 36.4, e)); w = ss(0, 4, np.arange(n)) * ss(0, 4, n - 1 - np.arange(n)); o[y0:y1, c - h - 4:c + h + 5] *= np.exp(-m * w)[..., None]; print('frame heal line', float(np.abs(m).max()))
    if line: return o
    # petals: small dark dots against the sky and the cloud wall
    y1 = row(-9.4); L = o[:y1].mean(2); k = 4; md = np.empty_like(L); q = np.pad(L, k, 'edge')
    for y in range(y1): md[y] = np.median(np.lib.stride_tricks.sliding_window_view(q[y:y + 2 * k + 1], (2 * k + 1, 2 * k + 1))[0].reshape(W, -1), -1)
    s = L < .9 * md; r = 12; cs = np.pad(np.pad(s.astype(float), r, 'edge').cumsum(0).cumsum(1), ((1, 0), (1, 0))); a = 2 * r + 1; s &= (cs[a:, a:] - cs[:-a, a:] - cs[a:, :-a] + cs[:-a, :-a]) < .07 * a * a; s = s | np.roll(s, 1, 0) | np.roll(s, -1, 0) | np.roll(s, 1, 1) | np.roll(s, -1, 1); o[:y1][s] *= (md / np.maximum(L, 1e-4))[s][:, None]; print('frame heal dots', int(s.sum()))
    # straight edges in the cloud wall: the picture is pushed sideways by a soft noise, so that they become as ragged as a cloud
    x0, x1, y0, y1 = col(-4.), col(9.), row(-3.2), row(-10.4); rng = np.random.default_rng(3); X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); f = np.zeros(X.shape)
    for wl, am, sp in ((4.2, 12., .6), (1.9, 6., 1.), (.9, 2.4, 1.3)):
        for a in rng.uniform(0, 6.2832, 5): v = rng.uniform(-sp, sp); f += am / 2.2 * np.sin((Y * np.cos(v) + X * np.sin(v)) / (wl * ppd) * 6.2832 * rng.uniform(.8, 1.25) + a)
    k = ss(x0, x0 + 2.4 * ppd, X) * ss(-x1, -x1 + 2.4 * ppd, -X) * ss(y0, y0 + 1.1 * ppd, Y) * ss(-y1, -y1 + .9 * ppd, -Y); S = o[y0:y1].copy(); acc = 0
    for j in np.linspace(-1, 1, 15): xs = np.clip(X + (f + j * 13.) * k, 0, W - 2); i = xs.astype(int); t = (xs - i)[..., None]; acc = acc + S[Y - y0, i] * (1 - t) + S[Y - y0, i + 1] * t
    o[y0:y1, x0:x1] = acc / 15; return o
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\', '/'); A = sys.argv[sys.argv.index('--') + 1:]; n, ov = int(A[0]), float(A[1]); S = []
for i in range(n):
    im = bpy.data.images.load(f'{ROOT}/out/bl/rea_pn_45_{70 + i:04d}.exr'); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); S.append(a.reshape(h, w, 4)[..., :3])
W, H = int(A[2]), S[0].shape[0]; out = np.zeros((H, W, 3)); wt = np.zeros(W)
for i, a in enumerate(S):
    x0 = int(round(max(i / n - ov, 0.) * W)); w = min(a.shape[1], W - x0); k = np.ones(w); f = int(2 * ov * W); r = (np.arange(f) + .5) / f
    if i > 0: k[:f] = np.minimum(k[:f], r[:w])
    if i < n - 1: k[-f:] = np.minimum(k[-f:], r[::-1][-w:])
    out[:, x0:x0 + w] += a[:, :w] * k[None, :, None]; wt[x0:x0 + w] += k
out /= np.maximum(wt, 1e-6)[None, :, None]; print('frame pano', W, H, 'weights', wt.min(), wt.max(), 'mean', out.mean((0, 1)), 'max', out.max(), 'bad', int((~np.isfinite(out)).sum()))
strip = A[3] if len(A) > 3 else None; out = heal(out[::-1], W / 216., line=bool(strip))[::-1]   # Blender keeps the bottom row first
if strip:      # the traced cloud wall (tools/plates.py pano=-182,34,2,-14) lies in front of the realm
    c = bpy.data.images.load(f'{ROOT}/{strip}'); c.alpha_mode = 'PREMUL'; w, h = c.size; q = np.empty(w * h * 4, np.float32); c.pixels.foreach_get(q); q = q.reshape(h, w, 4); assert w == W; out[H - h:] = out[H - h:] * (1 - q[..., 3:]) + q[..., :3]; print('frame clouds over', h)
im = bpy.data.images.new('pano', W, H, alpha=False, float_buffer=True); im.pixels.foreach_set(np.concatenate([out, np.ones((H, W, 1))], 2).astype(np.float32).ravel()); im.filepath_raw = f'{ROOT}/out/bl/rea_pano.exr'; im.file_format = 'OPEN_EXR'; s = bpy.context.scene; f = s.render.image_settings; f.file_format = 'OPEN_EXR'; f.color_mode = 'RGB'; f.color_depth = '16'; f.exr_codec = 'ZIP'; im.save_render(im.filepath_raw, scene=s); t = bpy.data.images.load(im.filepath_raw); b = np.empty(W * H * 4, np.float32); t.pixels.foreach_get(b); print('frame check: largest difference to the joined picture', float(np.abs(b.reshape(H, W, 4)[..., :3] - out).max()), 'mean', float(np.abs(b.reshape(H, W, 4)[..., :3] - out).mean())); print('frame saved', os.path.getsize(im.filepath_raw))
