"""raw bakes → padded images Blender can read"""
import sys, bpy, numpy as np, os, glob; sys.path.insert(0, 'blender'); from wkload import ROOT
k, n = int(sys.argv[-2]), int(sys.argv[-1]); D = ROOT + '/out/bl/tex/'
def pad(a, mk, it=10):
    for _ in range(it):
        if mk.all(): break
        s = np.zeros_like(a, np.float32); c = np.zeros(mk.shape, np.float32)
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)): m = np.roll(mk, d, ax); s += np.roll(a, d, ax) * (m[..., None] if a.ndim == 3 else m); c += m
        new = ~mk & (c > 0); a[new] = (s[new] / (c[new][:, None] if a.ndim == 3 else c[new])); mk = mk | new
    return a
def save(nm, a, fl, sp): h = a.shape[0]; im = bpy.data.images.new(nm, h, h, alpha=True, float_buffer=fl); im.colorspace_settings.name = sp; im.pixels.foreach_set(np.ascontiguousarray(a, np.float32).ravel()); im.filepath_raw = D + nm; im.file_format = 'OPEN_EXR' if fl else 'PNG'; im.save(); bpy.data.images.remove(im)
for f in sorted(glob.glob(D + '*.c8'))[k::n]:
    b = f[:-3]; N = int((os.path.getsize(f) / 4) ** .5); c = np.fromfile(f, np.uint8).reshape(N, N, 4).astype(np.float32) / 255; r = np.fromfile(b + '.r8', np.uint8).reshape(N, N, 4).astype(np.float32) / 255; h = np.fromfile(b + '.h32', np.float32).reshape(N, N); mk = r[..., 1] > .5; nm = os.path.basename(b); met = c[..., 3].copy(); hh = r[..., 2].copy()
    c[..., 3] = 1; save(nm + '_c.png', pad(c, mk), False, 'Non-Color'); h0 = h[mk].min(); g = np.stack([h, r[..., 0], met, hh], -1); g = pad(g, mk); g[~mk & (g[..., 1] == 0)] = [h0, .5, 0, .5]; save(nm + '_d.exr', g, True, 'Non-Color')
    for e in ('.c8', '.r8', '.h32'): os.remove(b + e)
    print('tex', nm, N, 'height', float(h[mk].min()), float(h[mk].max()))
