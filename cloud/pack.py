"""Collects the loose data files that a render needs into out/bl/pack (hard links, no extra disk space), so that the upload is three folders:
out/bl/film14 (motion), out/bl/tex_zip (textures, see cloud/zip_tex.py), out/bl/pack (everything else).
  python cloud/pack.py           build or refresh the pack, print its size"""
import os, glob
B = 'out/bl'; P = f'{B}/pack'
USE = ['arm_*.npz', 'billow.npy', 'gia_*.npz', 'gia_bank2.vdb', 'gia_wall.vdb', 'gia_flash*.exr', 'gia_storm*.exr', 'groom.npz', 'hand_staff.npz', 'head.npz', 'hs.bin', 'hs.json', 'orn_*.npy',
       'pal_cav_*.npy', 'pal_tree_*.npz', 'pal_tex_*.png', 'pal2_*.npz', 'rea_*.npz', 'rea_fog*.vdb', 'rea_wave_ring*.vdb', 'rea_pano.exr', 'sea*.vdb', 'deck.vdb', 'sto_*.exr', 'sto_*.vdb']
SKIP = {'rea_base.npz'} | {os.path.basename(f) for f in glob.glob(f'{B}/rea_ring_*.npz')}
def pack():
    L = sorted({os.path.basename(f) for u in USE for f in glob.glob(f'{B}/{u}')} - SKIP); os.makedirs(P, exist_ok=True)
    for f in os.listdir(P):
        if f not in L: os.remove(f'{P}/{f}')
    for f in L:
        a, b = f'{B}/{f}', f'{P}/{f}'
        if os.path.exists(b):
            if os.path.samefile(a, b): continue
            os.remove(b)
        os.link(a, b)
    return L
if __name__ == '__main__':
    L = pack(); n = lambda d: (len(os.listdir(d)), sum(e.stat().st_size for e in os.scandir(d)) / 1e9); T = 0
    for d in (f'{B}/film14', f'{B}/tex', P): c, g = n(d); T += g; print(f'{d}: {c} files, {g:.2f} GB')
    print(f'upload in total: {T:.2f} GB')
