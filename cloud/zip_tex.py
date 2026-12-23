"""Lossless, compressed copies of the textures for the upload: out/bl/tex -> out/bl/tex_zip (same names, same pixels; small files are hard links).  python cloud/zip_tex.py"""
import os, sys, time, numpy as np, OpenImageIO as oi
from concurrent.futures import ProcessPoolExecutor
A, Z = 'out/bl/tex', 'out/bl/tex_zip'
def one(f):
    a, z = f'{A}/{f}', f'{Z}/{f}'
    if os.path.exists(z) and os.path.getmtime(z) >= os.path.getmtime(a): return f, os.path.getsize(a), os.path.getsize(z), 'there'
    if os.path.exists(z): os.remove(z)
    if not f.endswith('.exr'): os.link(a, z); return f, os.path.getsize(a), os.path.getsize(z), 'link'
    i = oi.ImageInput.open(a); s = i.spec(); P = i.read_image(0, 0, 0, s.nchannels, s.format); i.close(); n = oi.ImageSpec(s); n.attribute('compression', 'zip'); n.tile_width = n.tile_height = 0
    t = z + '.tmp.exr'; o = oi.ImageOutput.create(t); assert o.open(t, n), oi.geterror(); assert o.write_image(P), o.geterror(); o.close()
    i = oi.ImageInput.open(t); s2 = i.spec(); Q = i.read_image(0, 0, 0, s2.nchannels, s2.format); i.close()
    same = s.format == s2.format and s.channelnames == s2.channelnames and P.shape == Q.shape and P.tobytes() == Q.tobytes()
    if not same: os.remove(t); return f, os.path.getsize(a), 0, 'DIFFERENT'
    os.replace(t, z); return f, os.path.getsize(a), os.path.getsize(z), f'{s.width}x{s.height}x{s.nchannels} {s.format} was {s.getattribute("compression")}'
if __name__ == '__main__':
    os.makedirs(Z, exist_ok=True); t = time.time(); L = sorted(os.listdir(A), key=lambda f: -os.path.getsize(f'{A}/{f}'))
    with ProcessPoolExecutor(5) as ex: R = list(ex.map(one, L))
    print(R[0]); print(len(R), 'files', round(sum(r[1] for r in R) / 1e9, 2), 'GB ->', round(sum(r[2] for r in R) / 1e9, 2), 'GB,', round(time.time() - t), 's; not identical:', [r[0] for r in R if r[3] == 'DIFFERENT'])
