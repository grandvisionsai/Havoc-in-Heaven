"""Last step of the film: merge the repaired frames, build the master with sound, then the smaller file for X, then measure both.
FILM=film14_melt python tools/deliver.py master   -> havoc_in_heaven_master.mp4
                 python tools/deliver.py x        -> havoc_in_heaven_x.mp4 (made from the master)
                 python tools/deliver.py check    -> decodes both completely and prints what is in them"""
from paths import FFMPEG
import os, sys, subprocess, time, json
FF = FFMPEG; PY = sys.executable; W = sys.argv[1]
M, X = 'havoc_in_heaven_master.mp4', 'havoc_in_heaven_x.mp4'; t = time.time()
def run(a, **k): return subprocess.run(a, capture_output=True, text=True, encoding='utf-8', errors='replace', **k)
def size(p): return f'{os.path.getsize(p) / 1e6:.1f} MB'
if W == 'master':
    os.environ.setdefault('FILM', 'film14_melt'); p = run([PY, '-B', 'tools/collect.py']); print(p.stdout.strip() or p.stderr[-400:])
    if 'missing 0' not in p.stdout: sys.exit('frames are missing: not building the film')
    tmp = 'out/master_tmp.mp4'; p = run([PY, '-B', 'tools/finish_film.py', 'film', tmp, 'src=out/bl/end/end', 'w=1920', 'crf=15', 'tail=1', 'wav=out/audio/score.wav']); print((p.stdout + p.stderr)[-900:])
    if p.returncode or not os.path.exists(tmp): sys.exit('failed')
    os.replace(tmp, M); print(M, size(M), f'{time.time() - t:.0f} s')
if W == 'x':
    tmp = 'out/x_tmp.mp4'
    p = run([FF, '-y', '-v', 'error', '-i', M, '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '24M', '-bufsize', '30M', '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p', '-g', '48', '-bf', '2',
             '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', tmp]); print(p.stderr[-600:])
    if p.returncode: sys.exit('failed')
    os.replace(tmp, X); print(X, size(X), f'{time.time() - t:.0f} s')
if W == 'check':
    for f in (M, X):
        if not os.path.exists(f): continue
        i = run([FF, '-hide_banner', '-i', f]).stderr; print(f, size(f)); print('\n'.join(l.strip() for l in i.splitlines() if 'Duration' in l or 'Stream' in l))
        d = run([FF, '-hide_banner', '-v', 'info', '-i', f, '-vf', 'blackdetect=d=0.04:pix_th=0.02,mpdecimate=hi=64:lo=64:frac=1,showinfo=checksum=0', '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr
        n = sum('pts_time' in l for l in d.splitlines()); print('  decoded, different pictures:', n, '| black:', [l.split('black_start')[1][:30] for l in d.splitlines() if 'black_start' in l][:5], '| errors:', [l for l in d.splitlines() if 'rror' in l][:3])
        print('  sound:', ' '.join(l.strip() for l in d.splitlines()[-16:] if 'I:' in l or 'Peak:' in l))
