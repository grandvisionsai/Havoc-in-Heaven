"""camera.py bake                 records him, the Peach, the Giant over tau into src/v3/track.json (after every change of the choreography)
camera.py <name> [-q] [--old]  solves the camera from the track (a few seconds) and measures it: turns, reversals, his size and place in the picture, collisions
camera.py probe NAME ACTS '[[tau,x,y,z,yaw,pitch,fov,roll,rel],...]' [cols]"""
import subprocess, sys, os, json, math, numpy as np
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); nm = sys.argv[1]
import urllib.parse
def run(url, out='out/check', to=170):
    r = subprocess.run([sys.executable, '-B', 'tools/run.py', url, '--out', out, '--timeout', str(to), '--quiet'], cwd=R, capture_output=True, text=True, encoding='utf8', errors='replace'); return [l[:600] for l in (r.stdout + r.stderr).splitlines() if 'rror' in l or 'ERR' in l or 'TIMEOUT' in l][:4]
JO = [12, 43, 45.0, 49.5]
if nm == 'bake':
    P = [(0, 12, '1'), (12, 27.5, '2,3'), (27.5, 43, '2,3'), (43, 60, '4,5')]
    if len(sys.argv) > 2: P = [p for p in P if str(p[0]) in sys.argv[2].split(',')]
    with ThreadPoolExecutor(4) as ex: print([e for e in ex.map(lambda p: run(f'pages/camera.html?bake=1&a={p[0]}&b={p[1]}&acts={p[2]}'), P) if e])
    B = [json.load(open(f'{R}/out/check/cam_bake_{a}.json')) for a in (0, 12, 27.5, 43)]; K = {k: sum((b['K'][k] for b in B), []) for k in B[0]['K']}; n = sum(b['n'] for b in B); json.dump({'t0': 0, 'dt': 1 / 120, 'n': n, 'joins': JO, 'k': K}, open(f'{R}/src/v3/track.json', 'w'), separators=(',', ':')); print('track', n, {k: len(v) for k, v in K.items()}); sys.exit()
if nm == 'probe':
    print(run(f'pages/camera.html?acts={sys.argv[3]}&name={sys.argv[2]}&sheet={sys.argv[5] if len(sys.argv) > 5 else 3}&probe=' + urllib.parse.quote(sys.argv[4]))); sys.exit()
if '-r' not in sys.argv: print(run(f'pages/camera.html?solve=1&fps=24&name=cam_{nm}'))
if '--old' in sys.argv: P = [(0, 400), (400, 740), (740, 1100), (1100, 1520), (1520, 1800), (1800, 0)]; F = [x for q in P for x in json.load(open(f'{R}/out/check/cam_{nm}_{q[0]}.json'))]
else: F = json.load(open(f'{R}/out/check/cam_{nm}.json'))
A = lambda k: np.array([x[k] for x in F], float); T, tau, p, t, h, hd = A('T'), A('tau'), A('p'), A('t'), A('h'), A('hd'); vis = np.array([x['vis'] for x in F]); fov = np.radians(A('fov')); roll = A('roll')
d = t - p; d /= np.linalg.norm(d, axis=1, keepdims=True); w = np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))) * 24; w = np.r_[w[:1], w]; J = np.zeros(len(T), bool)
for j in (12, 29.5, 43, 49.5): J |= np.r_[False, (tau[1:] >= j) & (tau[:-1] < j)]
w[J] = 0
yaw = np.unwrap(np.arctan2(d[:, 0], d[:, 2])); pit = np.arcsin(d[:, 1]); vy, vp = np.gradient(np.degrees(yaw)) * 24 * np.cos(pit), np.gradient(np.degrees(pit)) * 24
right = np.cross(d, [0, 1., 0]); right /= np.linalg.norm(right, axis=1, keepdims=True); up = np.cross(right, d); f = np.tan(fov / 2)
def scr(q): v = q - p; z = (v * d).sum(1); a, b = (v * right).sum(1) / z / f, (v * up).sum(1) / z / f; c, s = np.cos(roll), np.sin(roll); return (c * a - s * b) * 9 / 16, s * a + c * b, z
x, y, z = scr(hd); size = np.where(z > .2, 1.75 / np.maximum(z, .1) / f / 2, 0)
dist = np.linalg.norm(p - (h + [0, 1., 0]), axis=1); vr = np.gradient(np.log(np.maximum(dist, .3))) * 24
def flips(u, eps):
    s, n, L = 0, 0, []
    for i, q in enumerate(u):
        if J[max(0, i - 1):i + 2].any(): s = 0; continue
        if abs(q) < eps: continue
        g = 1 if q > 0 else -1
        if s and g != s: n += 1; L.append(round(float(T[i]), 1))
        s = g
    return n, L
for nme, u, e in (('left/right turns', vy, 12), ('up/down turns', vp, 8), ('towards/away', vr, .35), ('roll', np.gradient(np.degrees(roll)) * 24, 4)): n, L = flips(u, e); print(f'{nme}: changes direction {n} times', L)
on = vis & (tau < 41.4); small = on & (size < .12) ; print(f'length {T[-1]:.1f} s; over 60 deg/s: {(w > 60).mean() * 100:.0f}% of the time, over 100: {(w > 100).mean() * 100:.0f}%; fastest {w.max():.0f} deg/s at {T[w.argmax()]:.1f}; he is under 12% of the picture: {small.sum() / 24:.1f} s, under 5%: {(on & (size < .05)).sum() / 24:.1f} s; out of frame: {(on & ((abs(x) > 1) | (abs(y) > 1) | (z < 0))).sum() / 24:.1f} s; within |x|<.08 of the centre: {(on & (abs(x) < .08)).sum() / max(1, on.sum()) * 100:.0f}%')
# --- solid things
W = []
m = (tau > 14.6) & (tau < 20.6); px = np.array([-30, -15, 15, 30.]); pz = 2000 - 24 * np.arange(46)
for i in np.where(m)[0]:
    q = p[i]
    if 920 < q[2] < 2006:
        D = np.hypot(q[0] - px[:, None], q[2] - pz[None]).min()
        if D < 4.2: W.append((T[i], 'pillar', round(float(D), 1)))
        if q[1] > 346: W.append((T[i], 'hall roof', round(float(q[1]), 1)))
        if q[1] < 301.2: W.append((T[i], 'hall floor', round(float(q[1]), 1)))
    if 2255 < q[2] < 2425 and (abs(q[0]) > 34 or not 264 < q[1] < 360): W.append((T[i], 'vermilion gate', [round(float(v)) for v in q]))
for i in np.where((tau > 22) & (tau < 25.6))[0]:
    if math.hypot(p[i][0], p[i][2]) < 20.5 and 315 < p[i][1] < 356: W.append((T[i], 'cauldron', [round(float(v), 1) for v in p[i]]))
for i in np.where((tau > 26.5) & (tau < 29.5))[0]:
    if -1705 < p[i][2] < -1520 and (abs(p[i][0]) > 44 or not 262 < p[i][1] < 405): W.append((T[i], 'south gate', [round(float(v)) for v in p[i]]))
for i in np.where(on & (dist < 1.0))[0]: W.append((T[i], 'close to him', round(float(dist[i]), 2)))
g = [];
for a in W:
    if g and g[-1][1] == a[1] and a[0] - g[-1][2] < .2: g[-1][2] = a[0]; g[-1][3].append(a[2])
    else: g.append([round(float(a[0]), 2), a[1], a[0], [a[2]]])
print('COLLISIONS', [(a, b, round(float(c), 2), min(v) if not isinstance(v[0], list) else v[0]) for a, b, c, v in g])
np.savez(f'{R}/out/check/cam_{nm}.npz', T=T, tau=tau, w=w, x=x, y=y, size=size, dist=dist, vis=vis, roll=roll, fov=np.degrees(fov), yaw=np.degrees(yaw), pit=np.degrees(pit), p=p, h=h)
if '-q' in sys.argv: sys.exit()
a0, a1 = [float(v) for v in sys.argv[2].split('-')] if len(sys.argv) > 2 and '-' in sys.argv[2][1:] else (0, 999); st = 12 if a1 < 900 else 24
print('   T  | tau  | turn deg/s (max) | dist | size | x  y | fov roll | camera from him | yaw pitch')
for i in range(0, len(T), st):
    if not a0 <= T[i] <= a1: continue
    j = slice(i, i + st); o = p[i] - h[i]; print(f'{T[i]:5.1f} | {tau[i]:5.2f} | {np.mean(w[j]):4.0f} ({np.max(w[j]):4.0f}) | {dist[i]:7.1f} | {size[i]:5.2f} | {x[i]:5.2f} {y[i]:5.2f} | {np.degrees(fov[i]):3.0f} {np.degrees(roll[i]):4.0f} | {o[0]:7.1f} {o[1]:7.1f} {o[2]:7.1f} | {np.degrees(yaw[i]):4.0f} {np.degrees(pit[i]):4.0f}' + ('' if vis[i] else '  (not in it)'))