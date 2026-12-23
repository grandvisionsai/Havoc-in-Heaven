"""Headless Chrome runner for the film.

  python tools/run.py "index.html?stills=6,33&sheet=2&w=960" --out out/check
  python tools/run.py "audio.html" --out out/audio

The page talks back over HTTP:
  POST /save/<name>     body = file bytes   -> <out>/<name>
  POST /log             body = text         -> printed
  POST /vbegin          json {w,h,fps,name,crf,preset} -> opens ffmpeg
  POST /frame/<i>       body = raw RGBA (bottom-up) -> ordered into ffmpeg
  POST /vend            closes ffmpeg
  POST /done            quits
"""
from paths import CHROME, FFMPEG
import argparse, http.server, json, mimetypes, os, shutil, subprocess, sys, tempfile, threading, time, urllib.parse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

ap = argparse.ArgumentParser()
ap.add_argument('url')
ap.add_argument('--out', default='out')
ap.add_argument('--timeout', type=float, default=240)
ap.add_argument('--quiet', action='store_true')
ap.add_argument('--cpu', action='store_true')  # the browser never touches the graphics card (simulations, measuring, simple sketches)
a = ap.parse_args()
OUT = os.path.join(ROOT, a.out) if not os.path.isabs(a.out) else a.out
os.makedirs(OUT, exist_ok=True)

done = threading.Event()
state = {'code': 0, 'ff': None, 'next': 0, 'buf': {}, 'last': time.time(), 't0': time.time(), 'n': 0}
cv = threading.Condition()


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *x):
        pass

    def _send(self, code, body=b'ok', ctype='text/plain'):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        p = urllib.parse.unquote(urllib.parse.urlparse(self.path).path).lstrip('/') or 'index.html'
        f = os.path.abspath(os.path.join(ROOT, p))
        if not f.startswith(ROOT) or not os.path.isfile(f):
            return self._send(404, b'not found')
        ct = 'text/javascript' if f.endswith('.js') else (mimetypes.guess_type(f)[0] or 'application/octet-stream')
        with open(f, 'rb') as fh:
            self._send(200, fh.read(), ct)

    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(n) if n else b''
        state['last'] = time.time()
        p = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
        if p.startswith('/save/'):
            name = os.path.normpath(p[6:]).replace('..', '')
            f = os.path.join(OUT, name)
            os.makedirs(os.path.dirname(f), exist_ok=True)
            with open(f, 'wb') as fh:
                fh.write(body)
            if not a.quiet:
                print('saved', os.path.relpath(f, ROOT), len(body), flush=True)
        elif p == '/log':
            print(body.decode('utf8', 'replace')[:4000], flush=True)
        elif p == '/vbegin':
            o = json.loads(body)
            cmd = [FFMPEG, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba',
                   '-s', f"{o['w']}x{o['h']}", '-r', str(o['fps']), '-i', '-',
                   '-vf', 'vflip,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
                   '-c:v', 'libx264', '-preset', o.get('preset', 'slow'), '-crf', str(o.get('crf', 14)),
                   '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                   '-movflags', '+faststart', os.path.join(OUT, o['name'])]
            state['ff'] = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            state['next'] = o.get('first', 0)
            state['buf'] = {}
            state['t0'] = time.time(); state['n'] = 0
        elif p.startswith('/frame/'):
            i = int(p[7:])
            with cv:
                state['buf'][i] = body
                while state['next'] in state['buf']:
                    state['ff'].stdin.write(state['buf'].pop(state['next']))
                    state['next'] += 1
                    state['n'] += 1
                    if state['n'] % 60 == 0:
                        print(f"frame {state['next']}  {state['n']/(time.time()-state['t0']):.2f} fps", flush=True)
        elif p == '/vend':
            state['ff'].stdin.close()
            state['ff'].wait()
            print('video closed', state['ff'].returncode, flush=True)
        elif p == '/done':
            if body:
                print(body.decode('utf8', 'replace'), flush=True)
            if body.startswith(b'ERR'):
                state['code'] = 1
            self._send(200)
            done.set()
            return
        self._send(200)


class Srv(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass  # browser closing sockets at exit is expected


srv = Srv(('127.0.0.1', 0), H)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
port = srv.server_address[1]
prof = tempfile.mkdtemp(prefix='wkfilm_')
url = f'http://127.0.0.1:{port}/{a.url.lstrip("/")}'
proc = subprocess.Popen([
    CHROME, '--headless=new', f'--user-data-dir={prof}', '--no-first-run', '--no-default-browser-check',
    *(['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-compositing'] if a.cpu else [*(['--use-angle=d3d11'] if os.name == 'nt' else []), '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu']),
    '--disable-gpu-watchdog', '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
    '--disable-extensions', '--disable-sync', '--disable-component-update', '--disable-default-apps', '--mute-audio',
    '--autoplay-policy=no-user-gesture-required', '--js-flags=--max-old-space-size=8192',
    '--window-size=1280,720', url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
t0 = time.time()
while not done.wait(0.5):
    if proc.poll() is not None:
        print('chrome exited early', proc.returncode); state['code'] = 2; break
    if time.time() - t0 > a.timeout:
        print('TIMEOUT'); state['code'] = 3; break
subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) if os.name == 'nt' else proc.kill()
srv.shutdown()
time.sleep(0.3)
shutil.rmtree(prof, ignore_errors=True)
print(f'[{time.time()-t0:.1f}s]', flush=True)
sys.exit(state['code'])
