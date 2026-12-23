"""4:4 of the long take in two layers (he + golden cloud: out/bl/hh9, land + staff: out/bl/bb9): puts frames together as soon as both are there.  FILM=film14_melt python tools/join_realm.py"""
from paths import BLENDER
import os, sys, subprocess, time
B = BLENDER; F = [*range(12, 68), 89, 90, 91, 95, 96, *range(99, 112)]
old = lambda p: os.path.exists(p) and time.time() - os.path.getmtime(p) > 15; out = lambda i: f'out/bl/fin9/fin9_44_{i:04d}.png'; hh, bb = [lambda i, k=k: f'out/bl/{k}/{k}_44_{i:04d}.exr' for k in ('hh9', 'bb9')]
fresh = lambda i: os.path.exists(out(i)) and os.path.exists(hh(i)) and os.path.getmtime(out(i)) > max(os.path.getmtime(hh(i)), os.path.getmtime(bb(i)) if os.path.exists(bb(i)) else 0)
while True:
    todo = [i for i in F if not fresh(i)]; ready = [i for i in todo if old(hh(i)) and old(bb(i))]
    if not todo: break
    if len(ready) < 8 and len(ready) < len(todo): time.sleep(20); continue
    t = time.time(); p = subprocess.run([B, '--background', '--factory-startup', '-P', 'blender/comp.py', '--', '4', '4', ','.join(map(str, ready[:60])), 'out=fin9', 'fg=out/bl/hh9/hh9', 'plate=out/bl/bb9/bb9', 'dna=1', 'hero=none'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    ok = sum(fresh(i) for i in ready[:60]); print(time.strftime('%H:%M'), f'{ok}/{len(ready[:60])} composited, {time.time() - t:.0f} s', '' if ok == len(ready[:60]) else (p.stdout + p.stderr)[-500:], flush=True)
print('all done', flush=True)
