"""Works through a render list (tools/film_queue.txt) on the local card, one line per shot:  <act> <shot> <frames a-b,c,...> [chunk=16] [any shot.py option]
The list is read again before every batch, so shots can be added or moved while it runs. Frames that exist in out/bl/fin9 are skipped. A line STOP ends the worker.
tag=<name>: another folder for this layer (hg9: he alone, in front of the clouds of 4:3).
  python tools/render_queue.py <worker name> [list]"""
from paths import BLENDER
import sys, os, subprocess, time
B = BLENDER; os.environ.setdefault('FILM', 'film14_melt'); L9 = '9'; FIN, FG = 'fin' + L9, 'fg' + L9; D = 'out/bl/' + FIN; me = sys.argv[1]; os.makedirs(D, exist_ok=True); QF = sys.argv[2] if len(sys.argv) > 2 else 'tools/film_queue.txt'
def frames(s): return [x for q in s.split(',') for x in (range(int(q.split('-')[0]), int(q.split('-')[1]) + 1) if '-' in q else [int(q)])]
def claim(f):
    p = f'{D}/{f}.claim'
    if os.path.exists(p) and time.time() - os.path.getmtime(p) > 2400: os.remove(p)
    try: os.close(os.open(p, os.O_CREAT | os.O_EXCL)); return True
    except OSError: return False
def tests():      # test renders that wait for a seat go first
    n = 0
    for f in os.listdir('out/bl'):
        if f.startswith('wait_'):
            try: n += time.time() - os.path.getmtime('out/bl/' + f) < 1800
            except OSError: pass
    return n
while True:
    job = None
    if tests(): time.sleep(3); continue
    for l in open(QF, encoding='utf-8-sig').read().splitlines():
        l = l.split('#')[0].split()
        if not l: continue
        if l[0] == 'ONLY' and me not in l[1]: break
        if l[0] == 'ONLY': continue
        if l[0] == 'STOP': print('stop', flush=True); sys.exit()
        a, k, fr, *op = l; o = dict(x.split('=', 1) for x in op); n = int(o.pop('chunk', 16)); G = o.pop('tag', FG); F = []; lay = 'layer' in o; X = (lambda x, G=G: f'out/bl/{G}/{G}_{a}{k}_{x:04d}.exr') if lay else (lambda x: f'{D}/{FIN}_{a}{k}_{x:04d}.png'); os.makedirs('out/bl/' + G, exist_ok=True)
        for x in frames(fr):
            f = f'{G if lay else FIN}_{a}{k}_{x:04d}'
            if not os.path.exists(X(x)) and claim(f): F.append(x)
            if len(F) == n: break
        if F: job = (a, k, F, o, X, G if lay else FIN); break
    if not job: time.sleep(20); continue
    a, k, F, o, X, tag = job; t = time.time(); p = subprocess.run([B, '--background', '--factory-startup', '--python', 'blender/shot.py', '--', a, k, ','.join(map(str, F)), f'out={tag}/{tag}', *[f'{x}={y}' for x, y in ({'w': 1920, 'spp': 40} | o).items()]], capture_output=True, text=True, encoding='utf-8', errors='replace')
    for x in F:
        try: os.remove(f'{D}/{tag}_{a}{k}_{x:04d}.claim')
        except OSError: pass
    ok = sum(os.path.exists(X(x)) for x in F); print(time.strftime('%H:%M'), me, a, k, f'{F[0]}-{F[-1]}', f'{ok}/{len(F)} frames, {(time.time() - t) / len(F):.1f} s per frame', '|', ' / '.join([l.split('pose')[1] for l in p.stdout.splitlines() if l.startswith('frame') and 'pose' in l][-3:]), flush=True)
    if ok < len(F): print('\n'.join([l for l in (p.stdout + p.stderr).splitlines() if 'rror' in l or 'line ' in l][-8:]), flush=True); time.sleep(10)
