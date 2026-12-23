import os, time
try: import msvcrt
except ImportError: msvcrt = None; import fcntl
def lock(nm, n):
    d = 'out/bl/tmp'; os.makedirs(d, exist_ok=True)
    while True:
        for i in range(n):
            f = open(f'{d}/{nm}{i}.lock', 'a+')
            try: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1) if msvcrt else fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return f
            except OSError: f.close()
        time.sleep(.25)
def unlock(f): f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1) if msvcrt else fcntl.flock(f, fcntl.LOCK_UN); f.close()
