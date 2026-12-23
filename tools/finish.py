"""Finishing: Blender frames -> graded, grained 24 fps film with the score.
  finish.py film  [out.mp4] [crf=15]                 all 1440 frames of out/bl/fin
  finish.py draft out.mp4 src=out/bl/mo w=640        quick cut from preview frames (missing frames hold the previous one)
  finish.py still <act> <shot> <frame> out.png [src=out/bl/fin/fin]    one graded frame
  finish.py check                                     which frames are missing or damaged"""
from paths import FFMPEG
import os, subprocess, sys, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FF = FFMPEG; F = np.float32
SHOTS = [(1, 0, 96), (1, 1, 72), (1, 2, 48), (1, 3, 72), (2, 0, 84), (2, 1, 60), (2, 2, 48), (2, 3, 60), (2, 4, 60), (2, 5, 60), (3, 0, 48), (3, 1, 96), (3, 2, 48), (3, 3, 84), (3, 4, 96), (4, 0, 60), (4, 1, 48), (4, 2, 48), (4, 3, 72), (4, 4, 60), (4, 5, 120)]
ALL = [(a, k, n) for a, k, m in SHOTS for n in range(m)]; assert len(ALL) == 1440, len(ALL)
# grade per shot: contrast (S-curve around pivot), pivot, saturation, black point, gain (r, g, b)
G0 = dict(con=.10, piv=.42, sat=1.03, blk=0., gain=(1., 1., 1.))
GRADE = {}; NOFADE = os.path.exists(ROOT + '/out/bl/fin/nofade_45.txt')
try: exec(open(ROOT + '/tools/grade.py', encoding='utf-8-sig').read())
except FileNotFoundError: pass
def load(p):
    import OpenImageIO as oi
    b = oi.ImageBuf(p); q = b.get_pixels(oi.FLOAT)
    if q is None or q.size == 0 or b.has_error: raise IOError(p)
    return np.ascontiguousarray(q[..., :3], F)
def resize(x, w, h):
    import OpenImageIO as oi
    if x.shape[1] == w: return x
    b = oi.ImageBuf(oi.ImageSpec(x.shape[1], x.shape[0], 3, oi.FLOAT)); b.set_pixels(oi.ROI(), x); return np.clip(oi.ImageBufAlgo.resize(b, filtername='lanczos3', roi=oi.ROI(0, w, 0, h, 0, 1, 0, 3)).get_pixels(oi.FLOAT), 0, 1).astype(F)
def grade(x, a, k, n):
    g = G0 | GRADE.get((a, k), {})
    if callable(g.get('at')): g = g | g['at'](n)
    x = np.clip((x - g['blk']) / (1 - g['blk']), 0, 1) * np.array(g['gain'], F); p = g['piv']; c = g['con']; l = (x @ np.array((.2126, .7152, .0722), F))[..., None]
    s = lambda v: np.where(v < p, p * (np.maximum(v, 0) / p) ** (1 + c), 1 - (1 - p) * (np.maximum(1 - v, 0) / (1 - p)) ** (1 + c))      # smooth S-curve that keeps black and white
    y = s(l); x = x * (y / np.maximum(l, 1e-4)) * .5 + s(np.clip(x, 0, 1)) * .5; l = (x @ np.array((.2126, .7152, .0722), F))[..., None]; return np.clip(l + (x - l) * g['sat'], 0, 1)
FADE = dict(zip(range(113, 120), [.93, .74, .50, .28, .12, .03, .0015]))        # end of the film: rendered at full light and closed down here, the sun goes last as on film stock
def fade(x, f): return x ** (1 + 3.5 * (1 - f)) * f ** .35 * min(f / .02, 1.)
def grain(x, i, amt=.020):
    """fine organic grain, strongest in the mid tones, a little different per channel"""
    r = np.random.default_rng(9000 + i); h, w = x.shape[:2]; N = r.normal(size=(h + 2, w + 2, 4)).astype(F); N = (N[1:-1, 1:-1] * .52 + (N[:-2, 1:-1] + N[2:, 1:-1] + N[1:-1, :-2] + N[1:-1, 2:]) * .20); l = x.mean(-1, keepdims=True); m = amt * (.35 + 2.2 * l * (1 - l)); return x + (N[..., 3:] * .8 + N[..., :3] * .35) * m
def job(a):
    i, p, w, h, gr = a; A, k, n = ALL[i]; x = grade(resize(load(p), w, h), A, k, n)
    if (A, k) == (4, 5) and n in FADE and NOFADE: x = fade(x, FADE[n]).astype(F)
    if gr: x = grain(x, i, gr)
    return (np.clip(x, 0, 1) * 65535 + .5).astype(np.uint16).tobytes()
def path(src, i): A, k, n = ALL[i]; return f'{src}_{A}{k}_{n:04d}.png'
def film(out, src, w, crf, gr, hold=False):
    h = w * 9 // 16; P = []; last = None
    for i in range(1440):
        p = path(src, i)
        if hold and not os.path.exists(p): p = path(ROOT + '/out/bl/mo', i)
        if os.path.exists(p): last = p
        elif not hold: raise SystemExit('missing ' + p)
        P.append(last)
    f = next(i for i, p in enumerate(P) if p); P = [p or P[f] for p in P]
    cmd = [FF, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{w}x{h}', '-r', '24', '-i', '-', '-i', ROOT + '/out/audio/score.wav', '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int', '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-tune', 'film', '-crf', str(crf), '-maxrate', '80M', '-bufsize', '160M', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', '-t', '60', out]
    t = time.time(); e = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with ProcessPoolExecutor(10) as ex:
        for q in range(0, 1440, 40):          # small batches: the encoder is slower than the grading, finished frames must not pile up in memory
            for b in ex.map(job, [(i, P[i], w, h, gr) for i in range(q, min(q + 40, 1440))]): e.stdin.write(b)
            if q % 240 == 200: print(q + 40, f'{time.time() - t:.0f} s', flush=True)
    e.stdin.close(); assert e.wait() == 0; print(out, os.path.getsize(out) // 2 ** 20, 'MB', f'{time.time() - t:.0f} s')
if __name__ == '__main__':
    A = [a for a in sys.argv[1:] if '=' not in a]; o = dict(a.split('=') for a in sys.argv[1:] if '=' in a); do = A[0]
    if do == 'film': film(A[1] if len(A) > 1 else ROOT + '/out/first_cut.mp4', o.get('src', ROOT + '/out/bl/fin/fin'), int(o.get('w', 1920)), float(o.get('crf', 15)), float(o.get('grain', .020)))
    if do == 'draft': film(A[1], o['src'], int(o.get('w', 640)), float(o.get('crf', 18)), 0, hold=True)
    if do == 'still':
        import OpenImageIO as oi
        a, k, n = map(int, A[1:4]); i = ALL.index((a, k, n)); w = int(o.get('w', 1920)); x = np.frombuffer(job((i, path(o.get('src', ROOT + '/out/bl/fin/fin'), i), w, w * 9 // 16, float(o.get('grain', .020)))), np.uint16).reshape(w * 9 // 16, w, 3); b = oi.ImageBuf(oi.ImageSpec(w, w * 9 // 16, 3, oi.UINT8)); b.set_pixels(oi.ROI(), np.ascontiguousarray(x)); b.write(A[4]); print(A[4])
    if do == 'check':
        miss = {}; bad = []
        for i in range(1440):
            p = path(o.get('src', ROOT + '/out/bl/fin/fin'), i); a, k, n = ALL[i]
            if not os.path.exists(p): miss.setdefault((a, k), []).append(n)
        print('missing', sum(map(len, miss.values())), {q: (len(v), v[0], v[-1]) for q, v in miss.items()})
