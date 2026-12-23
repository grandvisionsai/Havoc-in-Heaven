"""Final frames on Modal, with the same Blender scripts as on a local machine.
  modal run cloud/render_modal.py::push
  modal run cloud/render_modal.py::go --jobs "4 4 112-171 spp=28 ltree=0 tex=2048;..." --cap 4.0      frames arrive one by one in out/bl/fin; stops itself at --cap dollars"""
import os, sys, time, subprocess, glob, threading, queue
import modal
app = modal.App('havoc-in-heaven')
V = '5.3.1'; DRIVERS = ['620.70.10']; GPU = 'L40S'; PRICE = 1.99 + .25     # dollars per hour, card + processor and memory
image = (modal.Image.debian_slim().apt_install('curl', 'xz-utils', 'libxi6', 'libxxf86vm1', 'libxfixes3', 'libxrender1', 'libgl1', 'libegl1', 'libxkbcommon0', 'libsm6', 'libice6', 'libgomp1', 'libx11-6')
         .run_commands(f'mkdir -p /opt/b && curl -fsSL https://download.blender.org/release/Blender{V[:3]}/blender-{V}-linux-x64.tar.xz | tar xJ -C /opt/b --strip-components=1')
         .run_commands(*[f'mkdir -p /opt/nv/{D} && cd /tmp && (curl -fsSL -o d.run https://us.download.nvidia.com/tesla/{D}/NVIDIA-Linux-x86_64-{D}.run || curl -fsSL -o d.run https://download.nvidia.com/XFree86/Linux-x86_64/{D}/NVIDIA-Linux-x86_64-{D}.run) && sh d.run --extract-only --target nv && cp nv/libnvoptix.so.{D} nv/nvoptix.bin nv/libnvidia-rtcore.so.{D} nv/libnvidia-gpucomp.so.{D} /opt/nv/{D}/; rm -rf d.run nv; ls -la /opt/nv/{D}' for D in DRIVERS]))
vol = modal.Volume.from_name('havoc-in-heaven', create_if_missing=True)
RT = 'D=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1); if [ -f /opt/nv/$D/libnvoptix.so.$D ]; then cp -n /opt/nv/$D/*.so.* /usr/lib/x86_64-linux-gnu/; ln -sf libnvoptix.so.$D /usr/lib/x86_64-linux-gnu/libnvoptix.so.1; mkdir -p /usr/share/nvidia; cp -n /opt/nv/$D/nvoptix.bin /usr/share/nvidia/; ldconfig; echo "ray tracing library $D ready"; else echo "NO ray tracing library for driver $D"; fi'

@app.function(image=image, gpu=GPU, volumes={'/w': vol}, timeout=3 * 3600, cpu=6., memory=65536, max_containers=1)
def render(todo: list, P: int = 3):
    t0 = time.time(); W = '/tmp/w'
    r = subprocess.run("""mkdir -p /tmp/w; cp -r /w/film/* /tmp/w/ && cd /tmp/w && mkdir -p out/bl/tmp out/bl/fin && for f in out/bl/pack/*; do ln -sfn $PWD/$f out/bl/$(basename $f); done; ln -sfn $PWD/out/bl/tex_zip out/bl/tex
find blender -name '*.py' -o -name '*.ver' | xargs touch -d @946684800; touch out/bl/pack/head.npz; touch -d "$(date -r out/bl/pack/head.npz) + 2 seconds" out/bl/pack/groom.npz; echo 3 > out/bl/tmp/gpu_seats; du -sh /tmp/w | cut -f1""", shell=True, capture_output=True, text=True, executable='/bin/bash')
    yield 'log', f'ready {r.stdout.strip()} {r.stderr[-300:]} {time.time() - t0:.0f} s'
    yield 'log', subprocess.run(RT, shell=True, executable='/bin/bash', capture_output=True, text=True).stdout[-300:]
    Q = queue.Queue(); [Q.put(j) for j in todo]; msg = queue.Queue(); E = {**os.environ, 'FILM': 'film14', 'SHOT_SEATS': '32', 'BLENDER_DIR': '/opt/b'}
    def work(i):
        time.sleep(i * 10)
        while True:
            try: a, k, F, op = Q.get_nowait()
            except queue.Empty: return
            t = time.time(); p = subprocess.run(['/opt/b/blender', '--background', '--factory-startup', '--python', 'blender/shot.py', '--', a, k, ','.join(map(str, F)), 'out=fin/fin', 'w=1920', *op], cwd=W, env=E, capture_output=True, text=True, errors='replace')
            ok = sum(os.path.exists(f'{W}/out/bl/fin/fin_{a}{k}_{x:04d}.png') for x in F); msg.put(f'{a} {k} {F[0]}-{F[-1]} {ok}/{len(F)} {(time.time() - t) / len(F):.1f} s per frame ' + (' / '.join(l.split('pose')[1].strip()[:60] for l in p.stdout.splitlines() if l.startswith('frame') and 'pose' in l)[-130:] if ok == len(F) else ' '.join([l for l in (p.stdout + p.stderr).splitlines() if 'rror' in l or 'line ' in l][-6:])[-900:]))
    T = [threading.Thread(target=work, args=(i,), daemon=True) for i in range(P)]; [t.start() for t in T]; sent = set(); beat = 0
    while True:
        live = any(t.is_alive() for t in T)
        while not msg.empty(): yield 'log', msg.get()
        for f in sorted(os.listdir(W + '/out/bl/fin')):
            p = f'{W}/out/bl/fin/{f}'
            if f in sent or not f.endswith('.png') or (live and time.time() - os.path.getmtime(p) < 4): continue
            sent.add(f); yield f, open(p, 'rb').read()
        if not live and msg.empty(): return
        time.sleep(2); beat += 1
        if beat % 10 == 0: yield 'tick', b''

@app.local_entrypoint()
def push():
    F = [f.replace(os.sep, '/') for g in ('blender/*.py', 'blender/head.ver', 'blender/lamp.json', 'out/bl/pack/*', 'out/bl/tex_zip/*', 'out/bl/film14/a4*', 'out/bl/rea_wave_ring2.vdb', *[f'out/bl/{q}.bin' for q in ('pl_sea', 'pl_ring', 'pl_sky_d0', 'pl_skyh_d0', 'pl_sky_dusk', 'pl_skyh_dusk')]) for f in glob.glob(g) if os.path.isfile(f) and not f.endswith('.exported')]
    print(len(F), 'files', round(sum(map(os.path.getsize, F)) / 1e9, 2), 'GB', flush=True); t = time.time()
    with vol.batch_upload(force=True) as b:
        for p in F: b.put_file(p.replace('/film14/', '/film14_melt/'), '/film/' + p)          # both sides of the last dissolves wear the same cloth
    print('sent', f'{time.time() - t:.0f} s', flush=True)

@app.local_entrypoint()
def go(jobs: str, cap: float = 4.0, chunk: int = 5, rate: float = 3.1):
    todo = []
    for j in jobs.split(';'):
        a, k, f, *op = j.split(); F = [x for q in f.split(',') for x in (range(int(q.split('-')[0]), int(q.split('-')[1]) + 1) if '-' in q else [int(q)])]; F = [x for x in F if not os.path.exists(f'out/bl/fin/fin_{a}{k}_{x:04d}.png')]
        todo += [(a, k, F[i:i + chunk], op) for i in range(0, len(F), chunk)]
    print(sum(len(j[2]) for j in todo), 'frames in', len(todo), 'chunks', flush=True); t = None; n = 0
    os.makedirs('out/bl/fin', exist_ok=True)
    for f, b in render.remote_gen(todo):
        t = t or time.time() - 60
        if f == 'log': print(time.strftime('%H:%M'), b, flush=True)
        elif f != 'tick': open('out/bl/fin/' + f, 'wb').write(b); n += 1; (n % 10 == 1) and print(time.strftime('%H:%M'), n, 'frames, last', f, '%.2f dollars' % ((time.time() - t) / 3600 * rate), flush=True)
        if (time.time() - t) / 3600 * rate > cap: print('spending limit reached', flush=True); break
    print('end', n, 'frames', flush=True)
