"""Cloud plates: every frame of the sky shots gets its own path-traced clouds from the true film camera (parallax, motion blur, focus).
  plates.py <act> <shot> <frames a-b,c|all> [w=1920] [spp=96] [out=pl] [look key=value ...]   -> out/bl/<out>/<out>_<act><shot>_<frame>.exr  (premultiplied RGBA, half float)
  view=1 also writes a quick tone-mapped jpg over the sky"""
from paths import BLENDER, CHROME
import sys, os, json, math, time, threading, subprocess, tempfile, shutil, http.server, urllib.parse, mimetypes, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(R); sys.path.insert(0, R + '/blender'); WIN = os.name == 'nt'
from shotlock import lock, unlock; from plates4 import act4
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v); Z = lambda p: np.array([p[0], -p[2], p[1]], float)
DAWN = {0: ((5, 267, -197), (.34, .93, .14)), 1: ((-4, 250, -650), (.34, .93, .14)), 2: ((-6, 265, -1070), (.78, .61, .14)), 3: ((2, 263, -1465), (.24, .96, .14))}
FILM = os.environ.get('FILM')          # long take: one dawn for the whole of act 1, every setting follows film time
if FILM: DAWN = {k: DAWN[0] for k in DAWN}
def world(a, k, o):
    n = lambda q, d: float(o.get(q, d)); v = lambda q, d: [float(x) for x in o[q].split(',')] if q in o else list(d)
    if a == 1: E, S = DAWN[k]; E = Z(E); S = unit(S); w = dict(sky='d0' if FILM else f'd{k}', E=E, S=S, base=-330., rb=-330., rs=n('tall', .8), ang=-math.atan2(S[0], S[1]) + n('turn', 0), rc=(0, 0), so=(n('sx', 0), n('sy', 0)), sunE=np.array([1., .55, .23]) * 8., far=(.40, .29, .36), glow=(2.3, 1.22, .48), hz=(3500, 25000), suncol=(1., .78, .48), aure=6.)
    else: S = unit((.0, .9925, .122)); w = dict(sky='dusk', E=np.zeros(3), S=S, base=-150., rb=0., rs=1., ang=n('turn', 0), rc=(0, 0), so=(900, 0), sunE=np.array([1., .47, .18]) * 8.6, far=(.30, .215, .30), glow=(1.9, .92, .34), hz=(3500, 27000), suncol=(1., .70, .36), aure=6.)
    return w
def cam(c, E):
    p, t = Z(c['pos']), Z(c['target']); z = unit(p - t); x = unit(np.cross([0, 0, 1.], z)); y = np.cross(z, x); r = c['roll']; x, y = x * math.cos(r) + y * math.sin(r), y * math.cos(r) - x * math.sin(r); q = p - np.array([E[0], E[1], 0]); return [*x, 0, *y, 0, *z, 0, *q, 0, math.tan(math.radians(c['fov']) / 2), max(c['focus'], .05), max(c.get('aperture') or 0, 0), 0]
def uniforms(a, k, fr, o, n_=0):
    if a == 4: o = {**act4(k, fr, n_, o)[0].get('opt', {}), **o}
    n = lambda q, d: float(o.get(q, d)); v = lambda q, d: [float(x) for x in o[q].split(',')] if q in o else list(d); w = world(a, k, o); more, tail = act4(k, fr, n_, o) if a == 4 else ({}, [0.] * 40); w.update(more); E = w['E']; A, B = [cam(s['cam'], E) for s in fr['sub']]; B = list(A) if math.dist(A[12:15], B[12:15]) > 200. else B      # the shutter closes in the next shot: no smear
    sh = n('shutter', .4 if (a, k) == (4, 0) else .5); B = [p + (q - p) * sh for p, q in zip(A, B)]
    if 'pano' in o:   # az0,az1,el top,el bottom in degrees, seen from the fixed point of blender/realm.py PANO
        q = [math.radians(float(x)) for x in o['pano'].split(',')]; A[19] = 1.; A[12:15] = B[12:15] = [.8, -2.2, 1901.4]; B[3], B[7], B[11], B[15] = q
    sea = n('sea', 1); hole = v('hole', (0, 0, 0, 0)); return [*A, *B, *w['S'], n('albedo', .9992), *(w['sunE'] * n('sun', 1.2)), n('skyk', 1.), *v('far', w['far']), w['hz'][0], *v('glow', w['glow']), w['hz'][1], n('hzexp', .95), n('hzmax', .92), n('fade0', 26000), n('fade1', 37000), E[0], E[1], w['base'], 0, *w['so'], math.cos(w['ang']), math.sin(w['ang']), *v('k0', (190, 1.5, 4.5, 52.)), *v('k1', (400, 1.4, 11., 120.)), n('ss', .4), n('sr', .16), n('wisp', .52), w['rs'], *w['rc'], w['rb'], sea, *hole, *v('suncol', w['suncol']), n('aure', w['aure']), n('disc', .85), n('discE', 45.), n('erode', 1.), n('erodeD', 1600), *tail]
class Oidn:
    """Intel Open Image Denoise from the Blender folder; keeps the billows, removes the sample noise"""
    def __init__(s, w, h):
        import ctypes as C; d = os.path.join(os.path.dirname(BLENDER), 'blender.shared'); s.C = C; WIN and os.add_dll_directory(d); import glob; L = s.L = C.CDLL(d + r'\OpenImageDenoise.dll' if WIN else sorted(glob.glob(os.environ.get('BLENDER_DIR', '/opt/blender') + '/lib/libOpenImageDenoise.so*'))[0]); P = C.c_void_p; Z_ = C.c_size_t
        for n, r, a in (('oidnNewDevice', P, [C.c_int]), ('oidnCommitDevice', None, [P]), ('oidnNewBuffer', P, [P, Z_]), ('oidnWriteBuffer', None, [P, Z_, Z_, P]), ('oidnReadBuffer', None, [P, Z_, Z_, P]), ('oidnNewFilter', P, [P, C.c_char_p]), ('oidnSetFilterImage', None, [P, C.c_char_p, P, C.c_int, Z_, Z_, Z_, Z_, Z_]), ('oidnSetFilterBool', None, [P, C.c_char_p, C.c_bool]), ('oidnCommitFilter', None, [P]), ('oidnExecuteFilter', None, [P]), ('oidnGetDeviceError', C.c_int, [P, C.POINTER(C.c_char_p)])): q = getattr(L, n); q.restype = r; q.argtypes = a
        s.d = L.oidnNewDevice(0 if WIN else 1); L.oidnCommitDevice(s.d); s.n = w * h * 12; s.b = L.oidnNewBuffer(s.d, s.n); s.o = L.oidnNewBuffer(s.d, s.n); s.f = {}
        for hdr in (True, False): f = L.oidnNewFilter(s.d, b'RT'); L.oidnSetFilterImage(f, b'color', s.b, 3, w, h, 0, 0, 0); L.oidnSetFilterImage(f, b'output', s.o, 3, w, h, 0, 0, 0); L.oidnSetFilterBool(f, b'hdr', hdr); L.oidnCommitFilter(f); s.f[hdr] = f
    def __call__(s, x, hdr=True):
        x = np.ascontiguousarray(x, np.float32); y = np.empty_like(x); s.L.oidnWriteBuffer(s.b, 0, s.n, x.ctypes.data); s.L.oidnExecuteFilter(s.f[hdr]); s.L.oidnReadBuffer(s.o, 0, s.n, y.ctypes.data); m = s.C.c_char_p(); e = s.L.oidnGetDeviceError(s.d, s.C.byref(m))
        if e: raise RuntimeError(m.value)
        return y
def stop(p):
    if WIN: subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return
    import signal
    try: os.killpg(p.pid, signal.SIGKILL)
    except ProcessLookupError: pass
def main():
    import os as _o, sys as _s
    a, k = int(sys.argv[1]), int(sys.argv[2]); o = dict(x.split('=', 1) for x in sys.argv[4:]); W = int(o.get('w', 1920)); H = int(o.get('h', W * 9 // 16)); spp = int(o.get('spp', 96)); out = o.get('out', 'pl'); D = f'{R}/out/bl/{out}'; os.makedirs(D, exist_ok=True)
    f = f'{R}/out/bl/{FILM}/a{a}_s{k}.json' if FILM else f'{R}/out/bl/film2/a{a}_s{k}.json'; f = f if os.path.exists(f) else f.replace('film2', 'film'); fr = json.load(open(f))['frames']; ns = range(len(fr)) if sys.argv[3] == 'all' else [x for q in sys.argv[3].split(',') for x in (range(int(q.split('-')[0]), int(q.split('-')[1]) + 1) if '-' in q else [int(q)])]; name = lambda n: f'{out}_{a}{k}_{n:04d}'
    if o.get('skip'): ns = [n for n in ns if not os.path.exists(f'{D}/{name(n)}.exr')]
    if not len(ns): return
    for n in ns:
        u = uniforms(a, k, fr[n], o, n); assert len(u) == 136, len(u)
    job = dict(w=W, h=H, spp=spp, chunk=int(o.get('chunk', 2)), frames=[dict(name=name(n), seed=n + 1000 * k, sky=world(a, k, o)['sky'], u=[float(x) for x in uniforms(a, k, fr[n], o, n)]) for n in ns]); done = threading.Event(); st = {'code': 0}; dl = threading.Lock()
    import OpenImageIO as oi
    def save(nm, b):
        x = np.frombuffer(b, np.float32).reshape(H, W, 4) / spp
        if o.get('dn', '1') == '1':
            with dl:
                if 'd' not in st: st['d'] = Oidn(W, H)
                c = st['d'](x[..., :3]); al = st['d'](np.repeat(x[..., 3:], 3, 2), False)[..., :1]; x = np.concatenate([np.maximum(c, 0), np.clip(al, 0, 1)], 2)
        q = oi.ImageBuf(oi.ImageSpec(W, H, 4, oi.HALF)); q.set_pixels(oi.ROI(), np.ascontiguousarray(x)); q.specmod().attribute('compression', 'zip'); q.write(f'{D}/{nm}.exr')
        if o.get('view'): look(x, nm)
    def look(x, nm):
        y = x[..., :3] * 2 ** float(o.get('ev', -.6))
        y = np.maximum(y, 0); y = y * (2.51 * y * .6 + .03) / (y * .6 * (2.43 * y * .6 + .59) + .14) * .6; y = np.clip(y, 0, 1) ** (1 / 2.2); b = oi.ImageBuf(oi.ImageSpec(W, H, 3, oi.UINT8)); b.set_pixels(oi.ROI(), np.ascontiguousarray((y * 255 + .5).astype(np.uint8))); b.specmod().attribute('CompressionQuality', 93); b.write(f'{D}/{nm}.jpg')
    class S_(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(s, *x): pass
        def send(s, c, b=b'ok', t='text/plain'): s.send_response(c); s.send_header('Content-Type', t); s.send_header('Content-Length', str(len(b))); s.send_header('Cache-Control', 'no-store'); s.end_headers(); s.wfile.write(b)
        def do_GET(s):
            p = urllib.parse.urlparse(s.path).path.lstrip('/')
            if p == 'lock':
                if o.get('lock', '1') == '1' and not st.get('L'): st['L'] = lock('gpu', 1)
                return s.send(200)
            if p == 'free': st.get('L') and unlock(st.pop('L')); return s.send(200)
            if p == 'job': return s.send(200, json.dumps(job).encode(), 'application/json')
            f = os.path.abspath(os.path.join(R, p)); ok = f.startswith(R) and os.path.isfile(f); s.send(200 if ok else 404, open(f, 'rb').read() if ok else b'', mimetypes.guess_type(f)[0] or 'application/octet-stream')
        def do_POST(s):
            b = s.rfile.read(int(s.headers.get('Content-Length') or 0)); p = s.path
            if p.startswith('/save/'): save(os.path.basename(p), b)
            elif p == '/log': print(b.decode('utf8', 'replace')[:3000], flush=True)
            elif p == '/done':
                if b.startswith(b'ERR'): st['code'] = 1; print(b.decode('utf8', 'replace'), flush=True)
                s.send(200); done.set(); return
            s.send(200)
    class Q(http.server.ThreadingHTTPServer):
        def handle_error(s, *x): pass
    srv = Q(('127.0.0.1', 0), S_); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start(); prof = tempfile.mkdtemp(prefix='wkplate_'); t0 = time.time()
    NODE = os.environ.get('NODE', '/usr/bin/node'); p = subprocess.Popen([NODE, f'{R}/tools/plates.mjs', f'http://127.0.0.1:{srv.server_address[1]}'], start_new_session=True) if not WIN and os.path.exists(NODE) else subprocess.Popen([CHROME, '--headless=new', *([] if WIN else ['--no-sandbox', '--disable-dev-shm-usage', '--enable-features=Vulkan,VulkanFromANGLE,DefaultANGLEVulkan', '--use-angle=vulkan', '--disable-vulkan-surface']), f'--user-data-dir={prof}', '--no-first-run', '--no-default-browser-check', '--enable-unsafe-webgpu', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu', '--disable-gpu-watchdog', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-extensions', '--disable-sync', '--disable-component-update', '--mute-audio', '--window-size=640,360', f'http://127.0.0.1:{srv.server_address[1]}/tools/plates.html'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL if WIN else open('/tmp/chrome.log', 'a'), start_new_session=not WIN)
    while not done.wait(.3):
        if p.poll() is not None: print('chrome exited', p.returncode); st['code'] = 2; break
        if time.time() - t0 > float(o.get('timeout', 40000)): print('TIMEOUT'); st['code'] = 3; break
    stop(p); st.get('L') and unlock(st.pop('L')); time.sleep(.3); shutil.rmtree(prof, ignore_errors=True); print(f'[{time.time() - t0:.1f} s]', flush=True); sys.exit(st['code'])
if __name__ == '__main__': main()
