"""sheet.py out.jpg cols width file...   contact sheet of pictures (globs allowed; a:b:step after a glob picks)"""
from paths import FFMPEG
import sys, glob, subprocess, math, os
out, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); F = []
for a in sys.argv[4:]:
    g, _, s = a.partition('@'); L = sorted(glob.glob(g)); F += L[slice(*[int(x) if x else None for x in s.split(':')])] if s else L
h = round(w * 9 / 16); n = len(F); i = sum((['-i', f] for f in F), []); fl = ';'.join(f'[{k}:v]scale={w}:{h}:flags=area,format=rgb24[v{k}]' for k in range(n)) + ';' + ''.join(f'[v{k}]' for k in range(n)) + f'xstack=inputs={n}:layout=' + '|'.join(f'{k % c * w}_{k // c * h}' for k in range(n)) + ':fill=black'
subprocess.run([FFMPEG, '-y', '-v', 'error', *i, '-filter_complex', fl, '-q:v', '3', out]); print(n, ' '.join(os.path.basename(f)[-8:-4] for f in F))