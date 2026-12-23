"""Act 1: golden dawn, surfing backwards over the sea of clouds. The cloud world of each shot is baked once by storm_bake.py (d0-d3) and projected with parallax."""
from fx import *
import storm, v3
EYE = [(5, 267, -197), (-4, 250, -650), (-6, 265, -1070), (2, 263, -1465)]   # where each world was baked (film axes)
SUN = [(.34, .93, .14), (.34, .93, .14), (.78, .61, .14), (.24, .96, .14)]
if v3.ON: SUN = SUN[:1] * 4          # long take: one dawn
def material(sh, i, H): return None
def skip(sh, r): return False
def setup(sh, H, opt): sh.pano = False; sh.k == 2 and float(opt.get('tailsoft', 1)) > 0 and tailsoft(sh, H)
def tailsoft(sh, H, K=.75, sg=6.):
    """1:2, frames 9-46: the tail's curl runs straight away from the lens there, so foreshortening drew it as a hard corner of 90 degrees, a bent pipe. Its pieces are turned a little out of the line of sight and
    their directions smoothed along the tail (lengths and root stay), full from frame 20 to 36, melted in and out; the same for both ends of the shutter. The fur follows, it is rooted on this mesh. tailsoft=0: off"""
    i = str(H.inv.get(44)); q = lambda a, b, x: (lambda x: x * x * x * (x * (6 * x - 15) + 10))(np.clip((np.asarray(x, float) - a) / (b - a), 0., 1.)); un = lambda v: v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    if not v3.ON or len(sh.frames) != 62: return
    for n, fr in enumerate(sh.frames):
        for e, u in enumerate(fr['sub']):
            w = float(q(9, 20, n + .5 * e) * (1 - q(36, 47, n + .5 * e)))
            if w <= 0 or i not in u['def'] or int(i) not in u['ob']: continue
            V = sh.sa(u['def'][i]).astype(np.float64)
            if V.size != 61 * 11 * 3: return
            V = V.reshape(61, 11, 3); M = sh.sa(u['M']).reshape(-1, 4, 4)[u['ob'].index(int(i))].T.astype(np.float64); eye = np.linalg.solve(M, np.r_[np.array(u['cam']['pos'], np.float64), 1.])[:3]; c = V[:, :10].mean(1); d = np.diff(c, axis=0); l = np.linalg.norm(d, axis=1, keepdims=True); d = un(d); r = np.arange(60) + .5; z = un((c[1:] + c[:-1]) / 2 - eye)
            f = un(d - z * (d * z).sum(1, keepdims=True) * (K * q(24, 36, r) * (1 - q(46, 56, r)))[:, None]); G = np.exp(-.5 * ((r[:, None] - r[None]) / sg) ** 2); b = (w * q(12, 26, r) * (1 - q(50, 59, r)))[:, None]; f = un(d * (1 - b) + un(G @ f) * b); C = np.concatenate([c[:1], f * l]).cumsum(0)
            t = lambda x: un(np.concatenate([x[:1], x[1:] + x[:-1], x[-1:]])); a, g = t(d), t(f); x = np.cross(a, g)[:, None]; o = V - c[:, None]; h = np.cross(x, o); u['def'][i] = (o + h + np.cross(x, h) / (1 + (a * g).sum(1))[:, None, None] + C[:, None]).astype(np.float32)      # every ring turns with its piece of the line
T_ = lambda sh, *v: v3.num(sh, dict(enumerate(v)))      # one value per shot, melted
def look(sh, fr, opt): return dict(side=1. if float(opt.get('side', 1)) else None, rim2K=T_(sh, 1., .35, 1., 1.), puff=T_(sh, .5, .2, .5, .5), sky=.13, dust=3., sunK=1.5, sky_el=math.radians(7.), disc=.6, cirrus=.9, cir_warm=(9., 4.9, 2.2), sun_dir=SUN[sh.k], ev=-.6, flash=.25 if sh.k == 1 else 1.5, flash_g=.5 + 1.4 * float(ss(11.2, 11.6, fr['t'])) if sh.k == 3 and float(opt.get('veil', 1)) else 1.9, eyeK=v3.num(sh, dict(enumerate((1.1, .8, 1.5, .9)))))
def frame(sh, H, fr, c, opt):
    if not float(opt.get('sea', 1)) or sh.layer: return
    if not sh.pano: sh.pano = True; storm.pano(sh, f'd{sh.k}', proxy=(float(opt.get('floor', 430)), 9000.))
    p = np.array(fr['sub'][0]['cam']['pos'], np.float64) - np.array(EYE[sh.k]); [setattr(sh.panoO.inputs[i], 'default_value', float(v)) for i, v in enumerate((p[0], -p[2], p[1]))]
