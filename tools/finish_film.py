"""Finishing of the long-take film: any length, and the grade melts from place to place.  Frames come from out/bl/<FILM>/*.json (default film14_melt)
  finish_film.py film  out.mp4 [src=out/bl/fin9/fin9] [w=1920] [crf=15] [from=T0 to=T1] [hold=1] [wav=...]
  finish_film.py still <T seconds> out.png [src=..]        finish_film.py check        finish_film.py list"""
import os, sys, json, time, subprocess, numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import finish as FN; from finish import ROOT, FF, F, load, resize, grain, GRADE, G0
os.environ.setdefault('FILM', 'film14_melt'); FILM = os.environ['FILM']; sys.path.insert(0, ROOT + '/blender'); import v3
def table():
    out = []
    for a, name, ks in ((1, 1, range(4)), (2, 2, range(6)), (3, 2, range(6, 11)), (4, 4, range(6))):
        for k in ks:
            p = f'{ROOT}/out/bl/{FILM}/a{name}_s{k}.json'
            if os.path.exists(p): q = k - 6 if a == 3 else k; out += [(f['T'], f['t'], a, q, n) for n, f in enumerate(json.load(open(p))['frames'])]
    D = {}; o = []          # where two shots overlap (the leads of 4:4 and 4:5) both pictures are kept and dissolve into each other
    for q in sorted(out): D.setdefault(round(q[0] * 24), []).append(q)
    for n in sorted(D):
        o.append(D[n][0])
        if len(D[n]) > 1: i = j = n; i = next(q for q in range(n, -1, -1) if len(D.get(q - 1, ())) < 2); j = next(q for q in range(n, n + 999) if len(D.get(q + 1, ())) < 2); x = (n - i + 1) / (j - i + 2) if MELT else min(max((n - i - 3) / 5 if D[n][1][3] == 4 else (n - j + 3) / 4, 0.), 1.); MIXED[len(o) - 1] = (D[n][1], x * x * (3 - 2 * x))
    return o
MELT = os.environ.get('MELT', str(int(FILM.endswith('_melt')))) == '1'          # FILM=film14_melt: 4:3, 4:4 and 4:5 were rendered with it too (tools/melt.py: both sides of a dissolve wear the same cloth), 12 frames of dissolve. Else two capes would be seen, and the dissolves are only 4 and 3 frames long
MIXED = {}; ALL = table()
VEILS = [(29.5, 29.15, 29.49, 29.51, 29.87), (43., 42.64, 42.965, 43.01, 43.43)]          # the mist joins of src/v3/film.js: closes, shut, opens
def veil(t):
    """position in the mist cloud: -1 before, 0 nothing but mist, 1 clear again"""
    for at, a, b, c, d in VEILS:
        if a < t < d: return at, (min((t - b) / (b - a), 0.) if t < c else (t - c) / (d - c))
    return None
VD = ROOT + '/out/bl/veil9'
def mist(x, u, w, h):
    """the mist cloud (blender/veil.py) over the picture; its files hold straight colour and cover"""
    have = sorted(int(n[2:-4]) for n in os.listdir(VD) if n.startswith('v_') and n != 'v_-0704.png')      # that one is damaged (cover .64)
    v = int(round(u * 1000)); v = min(max(v, have[0]), have[-1]); lo = max(n for n in have if n <= v); hi = min(n for n in have if n >= v)
    if lo < 0 < hi or not have: lo = hi = min(have, key=lambda n: abs(n - v))
    import OpenImageIO as oi; c = oi.ImageSpec(); c.attribute('oiio:UnassociatedAlpha', 1)
    def one(n): m = oi.ImageBuf(f'{VD}/v_{n:+05d}.png', 0, 0, c).get_pixels(oi.FLOAT).astype(F); m[..., :3] *= m[..., 3:]; return m
    m = one(lo) if hi == lo else one(lo) * F((hi - v) / (hi - lo)) + one(hi) * F((v - lo) / (hi - lo))
    def rs(m, w, h): b = oi.ImageBuf(oi.ImageSpec(m.shape[1], m.shape[0], 4, oi.FLOAT)); b.set_pixels(oi.ROI(), np.ascontiguousarray(m)); return oi.ImageBufAlgo.resize(b, roi=oi.ROI(0, w, 0, h)).get_pixels(oi.FLOAT).astype(F).reshape(h, w, 4)
    m = rs(rs(m, 240, 135), w, h)          # mist has no fine detail: this takes the grain out of its cover
    m = m.reshape(h, w, 4); return m[..., :3] + x * (1 - m[..., 3:])
MD = os.environ.get('MIST', f'{ROOT}/out/bl/veil_{FILM.removesuffix("_melt")}')          # the flight through the billows (tools/mist.py), one picture per frame of this film; without the folder the old mist is used
def billow(x, i, w, h):
    p = f'{MD}/m_{i:04d}.exr'
    if not os.path.exists(p): return x
    import OpenImageIO as oi; b = oi.ImageBufAlgo.resize(oi.ImageBuf(p), filtername='mitchell', roi=oi.ROI(0, w, 0, h)); m = np.clip(b.get_pixels(oi.FLOAT).astype(F).reshape(h, w, 4), 0, 1); return m[..., :3] + x * (1 - m[..., 3:])
BLOW = next((j for j, q in enumerate(ALL) if q[2:] == (4, 3, 0)), -99)          # the staff hits the bottom of the clouds: light bursts out of the hole, blinds the lens over the cut to the wide view and dies away
HIT = ((-7, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9), (0., .05, .11, .19, .31, .50, .82, 1., .78, .55, .38, .26, .17, .11, .06, .03, 0.))
def blow(x, i):
    a = float(np.interp(i - BLOW, *HIT)) if -7 < i - BLOW < 9 else 0.
    if a <= 0: return x
    h, w = x.shape[:2]; cx, cy = (.452, .70) if i < BLOW else (.505, .60); u, v = np.meshgrid((np.arange(w, dtype=F) + .5) / w - F(cx), ((np.arange(h, dtype=F) + .5) / h - F(cy)) * F(h / w)); r = np.sqrt(u * u + v * v); L = F(a) * (F(3.) * np.exp(-(r / F(.05 + .17 * a)) ** 2) + F(1.35 * a) * np.exp(-r / F(.34))); X = np.clip(x, 0, 1) ** F(2.2)
    c = np.array((1., .80, .54), F); X = X * (1 + F(.6 * a) * c); X = X + np.maximum(1 - X, 0) * (1 - np.exp(-L[..., None] * c)); return np.clip(X, 0, 1) ** F(1 / 2.2)
def settings(a, k, t):
    """grade of this moment; near a former cut a mix of both sides"""
    q = v3.seam(a, k, t); r = []
    for A, K, w in q:
        g = G0 | GRADE.get((A, K), {}); n = (t - v3.t0[(A, K)]) * 24
        if callable(g.get('at')): g = g | g['at'](n)
        r.append((w, {x: np.asarray(y, float) for x, y in g.items() if x != 'at'}))
    return {x: sum(w * g[x] for w, g in r) for x in r[0][1]}
def grade(x, a, k, t):
    g = settings(a, k, t); x = np.clip((x - F(g['blk'])) / F(1 - g['blk']), 0, 1) * g['gain'].astype(F); p, c = F(g['piv']), F(g['con']); L = np.array((.2126, .7152, .0722), F); l = (x @ L)[..., None]
    s = lambda v: np.where(v < p, p * (np.maximum(v, 0) / p) ** (1 + c), 1 - (1 - p) * (np.maximum(1 - v, 0) / (1 - p)) ** (1 + c)); y = s(l); x = x * (y / np.maximum(l, 1e-4)) * F(.5) + s(np.clip(x, 0, 1)) * F(.5); l = (x @ L)[..., None]; return np.clip(l + (x - l) * F(g['sat']), 0, 1).astype(F)
TAIL = dict(start=2165, stop=18, fade=2170, black=2188, end=2197)          # tail=1: the last movement (frames 164-171 of 4:5, rendered without their fade) eases to a stop on his grin, then fades; global picture numbers
def tail(j):
    """picture j of the lengthened ending -> (frame of the film as a fraction, brightness)"""
    D = TAIL['stop']; m = len(ALL) - 1 - TAIL['start']; u = min(max((j - TAIL['start']) / D, 0), 1); s = TAIL['start'] + m * (1 - (1 - u) ** (D / m)); v = min(max((j - TAIL['fade']) / (TAIL['black'] - TAIL['fade']), 0), 1); return s, 1 - v * v * (3 - 2 * v)
def ending(j, src, w, h, gr):
    s, f = tail(j); a = min(int(s), len(ALL) - 1); b = min(a + 1, len(ALL) - 1); r = s - a
    if f <= 0: return np.zeros((h, w, 3), np.uint16).tobytes()
    g = lambda i: grade(resize(load(path(src, i)), w, h), 4, 5, ALL[TAIL['start']][1]); x = g(a) if r < .02 or a == b else g(a) * F(1 - r) + g(b) * F(r); x = np.clip(x, 0, 1) ** F(1 + .7 * (1 - f)) * F(f)
    if gr: x = grain(x, j, gr)
    return (np.clip(x, 0, 1) * 65535 + .5).astype(np.uint16).tobytes()
def job(q):
    if len(q) == 6: return ending(q[0], q[1], *q[2:5])
    i, p, w, h, gr = q; T, t, a, k, n = ALL[i]; p = p if isinstance(p, tuple) else (p,); x = grade(resize(load(p[0]), w, h), a, k, t); m = (t - 55.) * 24
    if len(p) > 1: (_, t2, a2, k2, _), q2 = MIXED[i]; x = x * F(1 - q2) + grade(resize(load(p[1]), w, h), a2, k2, t2) * F(q2)
    if (a, k) == (4, 5) and m > 112 and os.environ.get('FADE9'): f = float(np.interp(m, range(112, 120), [1., .93, .74, .50, .28, .12, .03, .0015])); x = FN.fade(x, f).astype(F)
    x = blow(x, i); q = veil(t)
    if os.path.isdir(MD): x = billow(x, i, w, h)
    elif q: x = mist(x, q[1], w, h)
    if gr: x = grain(x, i, gr)
    return (np.clip(x, 0, 1) * 65535 + .5).astype(np.uint16).tobytes()
path = lambda src, i: '%s_%d%d_%04d.png' % (src, *ALL[i][2:])
def paths(src, i): p = path(src, i); q = '%s_%d%d_%04d.png' % (src, *MIXED[i][0][2:]) if i in MIXED else None; return (p, q) if q and os.path.exists(q) else p
def film(out, o):
    src = o.get('src', ROOT + '/out/bl/fin9/fin9'); w = int(o.get('w', 1920)); h = w * 9 // 16; A, B = float(o.get('from', 0)), float(o.get('to', 1e9)); I = [i for i in range(len(ALL)) if A <= ALL[i][0] < B]; P = []; last = None
    for i in I:
        p = path(src, i); ok = os.path.exists(p); last = p if ok else last
        if not ok and 'hold' not in o: raise SystemExit('missing ' + p)
        P.append(paths(src, i) if ok else last)
    P = [p or next(q for q in P if q) for p in P]
    if 'tail' in o and I[-1] == len(ALL) - 1: I += list(range(len(ALL), TAIL['end'])); P += [None] * (len(I) - len(P))
    wav = o.get('wav', ''); au = ['-ss', str(A), '-i', wav, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '320k', '-shortest'] if wav else ['-an']
    cmd = [FF, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{w}x{h}', '-r', '24', '-i', '-', *au, '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709', '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-tune', 'film', '-crf', str(o.get('crf', 15)), '-maxrate', '80M', '-bufsize', '160M', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', out]
    t = time.time(); e = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with ProcessPoolExecutor(8) as ex:
        for q in range(0, len(I), 40):
            for b in ex.map(job, [(I[j], src, w, h, float(o.get('grain', .020)), 1) if 'tail' in o and I[j] >= TAIL['start'] else (I[j], P[j], w, h, float(o.get('grain', .020))) for j in range(q, min(q + 40, len(I)))]): e.stdin.write(b)
    e.stdin.close(); assert e.wait() == 0; print(out, len(I), 'frames', os.path.getsize(out) // 2 ** 20, 'MB', f'{time.time() - t:.0f} s')
if __name__ == '__main__':
    A = [a for a in sys.argv[1:] if '=' not in a]; o = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a)
    if A[0] == 'film': film(A[1], o)
    if A[0] == 'still':
        import OpenImageIO as oi
        T = float(A[1]); i = min(range(len(ALL)), key=lambda j: abs(ALL[j][0] - T)); w = int(o.get('w', 1920)); x = np.frombuffer(job((i, paths(o.get('src', ROOT + '/out/bl/fin9/fin9'), i), w, w * 9 // 16, 0)), np.uint16).reshape(w * 9 // 16, w, 3); b = oi.ImageBuf(oi.ImageSpec(w, w * 9 // 16, 3, oi.UINT8)); b.set_pixels(oi.ROI(), np.ascontiguousarray(x)); b.write(A[2]); print(ALL[i], A[2])
    if A[0] == 'list':
        S = {}
        for T, t, a, k, n in ALL: S.setdefault((a, k), []).append((T, t))
        print(len(ALL), 'frames,', len(MIXED), 'dissolving', [round(q[1], 2) for q in MIXED.values()], {q: (len(v), round(v[0][0], 2), round(v[0][1], 2)) for q, v in S.items()})
    if A[0] == 'veils':          # which pictures of the mist are needed: for blender/veil.py
        print(','.join(str(v) for v in sorted({round(veil(q[1])[1], 3) for q in ALL if veil(q[1])})))
    if A[0] == 'check':
        miss = {}
        for i in range(len(ALL)):
            if not os.path.exists(path(o.get('src', ROOT + '/out/bl/fin9/fin9'), i)): miss.setdefault(ALL[i][2:4], []).append(ALL[i][4])
        for (_, _, a, k, n), _ in MIXED.values():
            if not os.path.exists('%s_%d%d_%04d.png' % (o.get('src', ROOT + '/out/bl/fin9/fin9'), a, k, n)): miss.setdefault((a, k), []).append(n)
        print('missing', sum(map(len, miss.values())), {q: (len(v), v[0], v[-1]) for q, v in miss.items()})
