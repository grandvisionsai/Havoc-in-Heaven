"""Long-take film: puts the sky frames together as soon as the character layer and the cloud plate exist, a piece at a time.  python tools/join_clouds.py [shots e.g. 10 43]"""
from paths import BLENDER
import os, sys, subprocess, time, json
B = BLENDER; FILM = os.environ.setdefault('FILM', 'film14_melt'); os.makedirs('out/bl/fin9', exist_ok=True)
S = [tuple(map(int, x)) for x in sys.argv[1:]] or [(1, 0), (1, 1), (1, 2), (1, 3), (4, 0), (4, 1), (4, 2), (4, 3)]; N = {q: len(json.load(open(f'out/bl/{FILM}/a{q[0]}_s{q[1]}.json'))['frames']) for q in S}
T3 = [f['t'] for f in json.load(open(f'out/bl/{FILM}/a4_s3.json'))['frames']]; third = lambda a, k, i: (a, k) == (4, 3) and T3[i] > 50.7          # from here on he flies in front of the clouds and has a layer of his own
old = lambda p: os.path.exists(p) and time.time() - os.path.getmtime(p) > 20
while True:
    left = 0
    for (a, k), n in N.items():
        todo = [i for i in range(n) if not os.path.exists(f'out/bl/fin9/fin9_{a}{k}_{i:04d}.png')]; left += len(todo); ready = [i for i in todo if old(f'out/bl/fg9/fg9_{a}{k}_{i:04d}.exr') and old(f'out/bl/pl9/pl9_{a}{k}_{i:04d}.exr') and (not third(a, k, i) or old(f'out/bl/hg9/hg9_{a}{k}_{i:04d}.exr'))]
        if len(ready) < 12 and len(ready) < len(todo) or not ready: continue
        fg, pl = ('pl9/pl9', 'fg9/fg9') if (a, k) == (4, 3) else ('fg9/fg9', 'pl9/pl9'); t = time.time(); p = subprocess.run([B, '--background', '--factory-startup', '-P', 'blender/comp.py', '--', str(a), str(k), ','.join(map(str, ready[:120])), 'out=fin9', f'fg=out/bl/{fg}', f'plate=out/bl/{pl}', *(['dna=1'] if (a, k) == (4, 3) else [])], capture_output=True, text=True, encoding='utf-8', errors='replace')
        ok = sum(os.path.exists(f'out/bl/fin9/fin9_{a}{k}_{i:04d}.png') for i in ready[:120]); print(time.strftime('%H:%M'), a, k, f'{ok}/{len(ready[:120])} composited, {time.time() - t:.0f} s', '' if ok == len(ready[:120]) else (p.stdout + p.stderr)[-500:], flush=True)
    if not left: break
    time.sleep(20)
print('all sky frames done', flush=True)
