"""Toolkit shared by every shot: light rig, golden Somersault cloud, sea of clouds, embers / petals / mist / lightning, lens and grade.
All positions handed to Blender are in the hero's travelling frame (shot.W at shutter open, shot.W2 at shutter close)."""
import bpy, os, math, time, numpy as np
from film import *; from world import sun as _sun, dusk
from wkload import NT, ROOT
import jincloud
F4 = np.float32
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): v = np.asarray(v, np.float64); return v / max(np.linalg.norm(v), 1e-12)
def nothing(o, cam=False, shadow=False, **k):
    o.visible_camera = cam; o.visible_shadow = shadow
    for a, v in k.items(): setattr(o, 'visible_' + a, v)
# ------------------------------------------------------------------------------------------------ lights
class Rig:
    """film lights: world sun = L.key along L.sunDir; hero-only key / rim / cool rim / fill as soft suns (light linking), same irradiance units as the blueprint"""
    def __init__(s, sh, H):
        s.sh, s.H = sh, H; s.hero = bpy.data.collections.new('HERO'); bpy.context.scene.collection.children.link(s.hero); s.l = {}; s.sky = None
    def lamp(s, nm, d, E, ang, hero=False):
        """d: direction towards the light (Blender space); E: irradiance rgb"""
        o = s.l.get(nm)
        if o is None:
            l = bpy.data.lights.new(nm, 'SUN'); o = s.l[nm] = link(bpy.data.objects.new(nm, l))
            if hero: o.light_linking.receiver_collection = s.hero
        E = np.maximum(np.asarray(E, np.float64), 0); m = float(E.max()); o.hide_render = m < 1e-4; o.data.energy = m; o.data.color = tuple(E / max(m, 1e-9)); o.data.angle = math.radians(ang); o.rotation_euler = Vector(unit(d)).to_track_quat('Z', 'Y').to_euler(); return o
    def set(s, L, c):
        sh = s.sh; d = sh.dirv(L['sunDir']); d = unit(c['sun_dir']) if c.get('sun_dir') is not None else d
        if s.sky is None: s.sky = dusk(d, strength=c['sky'], dust=c['dust'], el=c.get('sky_el'), sun_int=c['disc'], cirrus=c['cirrus'], warm=c['cir_warm'], cool=c['cir_cool']); s.bg = [n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'BACKGROUND'][0]
        s.sky.sun_elevation = math.asin(d[2]) if c.get('sky_el') is None else c['sky_el']; s.sky.sun_rotation = math.atan2(d[0], d[1]); q = bpy.context.scene.world.node_tree.nodes.get('SUNDIR'); q and setattr(q.inputs[1], 'default_value', tuple(d)); s.bg.inputs[1].default_value = c['sky']; s.d = d
        s.lamp('sun', d, np.array(L['key']) * c['sunK'], c['sun_ang']); cam = sh.camM; kd = sh.dirv(L['hKeyDir']); toC = unit(cam[:3, 3]); side = unit(np.cross([0, 0, 1.], toC)); k = c['heroK']
        s.lamp('hkey', c.get('key_dir', kd), np.array(L['hKey']) * k * c['keyK'], 14, True); s.lamp('hrim', unit(c.get('rim_dir', d * .8 - toC * .55 + [0, 0, .25])), np.array(L['hRim']) * k * c['rimK'], 10, True)
        sg = g2 = np.sign(np.dot(d, side) or 1)
        if c.get('side') is not None: sg, g2 = float(c['side']), float(np.clip(np.dot(d, side) / .3, -1, 1))      # look setting side: the face light stays on this side. When the sun stands right behind him its side changes from frame to frame, and with it the lights on his face jumped to and fro
        s.lamp('hrim2', unit(c.get('rim2_dir', -d * .15 - toC * .75 - side * g2 * .8 + [0, 0, .1])), np.array(L['hRim2']) * k * c['rim2K'], 14, True); s.lamp('hface', unit(c.get('face_dir', toC * .62 + side * sg * .62 + np.array([0, 0, .55]))), np.array(L['hKey']) * k * c['faceK'] * np.array([1., .90, .78]), 22, True); s.lamp('hfill', unit(toC + [0, 0, .15]), np.array(L['hFill']) * k * c['fillK'], 60, True)
        s.eye(c['eyeK'], toC, side * sg)
    def eye(s, k, toC, side):
        """a small soft lamp that follows his face: light on the skin and a spark in the eyes; k in the units of the key light, fades when he turns away from the lens"""
        A = s.sh.fr['sub'][0]; 
        if k <= 0 or 'headM' not in A: s.l.get('eye') and setattr(s.l['eye'], 'hide_render', True); return
        M = np.array(A['headM'], np.float64).reshape(4, 4).T; p = np.array(s.sh.pts(M[None, :3, 3])[0]); f = np.array(s.sh.dirv(M[:3, 2])); w = float(ss(-.35, .2, float(np.dot(unit(f), toC)))); s.point('eye', p + unit(toC * .75 + side * .45 + np.array([0, 0, .42])) * 2.2, 190. * k * w, (1., .90, .78), .32, hero=True)
    def join(s, objs):
        for o in objs:
            if o.name not in s.hero.objects: s.hero.objects.link(o)
    def point(s, nm, p, power, col, size=.1, hero=False):
        """point light at a Blender-space position, power in W"""
        o = s.l.get(nm)
        if o is None:
            o = s.l[nm] = link(bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'POINT')))
            if hero: o.light_linking.receiver_collection = s.hero
        o.location = tuple(p); o.data.energy = float(power); o.data.color = tuple(col); o.data.shadow_soft_size = size; o.hide_render = bool(power <= 0); return o
# ------------------------------------------------------------------------------------------------ volumes
_n = [0]
def volume(name, D, h, lo, mat, extra=()):
    """numpy density → Volume object (temporary VDB)"""
    import openvdb as vdb
    f = volfile(name); G = vdb.FloatGrid(0.); G.name = 'density'; G.copyFromArray(D.astype(F4), tolerance=.002); G.gridClass = vdb.GridClass.FOG_VOLUME; G.transform = vdb.createLinearTransform([[h, 0, 0, 0], [0, h, 0, 0], [0, 0, h, 0], [*[float(v) for v in lo], 1]]); X = []
    for nm, E, hh, off in extra: g = vdb.FloatGrid(0.); g.name = nm; g.copyFromArray(E.astype(F4), tolerance=.002); g.gridClass = vdb.GridClass.FOG_VOLUME; g.transform = vdb.createLinearTransform([[hh, 0, 0, 0], [0, hh, 0, 0], [0, 0, hh, 0], [*[float(v) + off for v in lo], 1]]); X.append(g)
    vdb.write(f, grids=[G] + X); v = bpy.data.volumes.new(name); v.filepath = f; v.grids.load(); v.materials.append(mat); return link(bpy.data.objects.new(name, v))
_bil = [None]
def billow(q, per):
    """trilinear lookup of the periodic billow field; q: n×3 metres, per: period in metres"""
    if _bil[0] is None: _bil[0] = np.load(ROOT + '/out/bl/billow.npy').astype(F4)
    B = _bil[0]; N = B.shape[0]; m = N - 1; u = (q / per * N); i = np.floor(u); f = (u - i).astype(F4); i = i.astype(np.int64).astype(np.int32); a = i & m; b = (i + 1) & m; B = B.ravel(); x0, x1 = a[:, 0] * N * N, b[:, 0] * N * N; y0, y1 = a[:, 1] * N, b[:, 1] * N; z0, z1 = a[:, 2], b[:, 2]; X, Y, Z = f.T; T = B.take
    def L(p, q, t): q -= p; q *= t; q += p; return q
    a, b, c, d = x0 + y0, x1 + y0, x0 + y1, x1 + y1; return L(L(L(T(a + z0), T(b + z0), X), L(T(c + z0), T(d + z0), X), Y), L(L(T(a + z1), T(b + z1), X), L(T(c + z1), T(d + z1), X), Y), Z)
def sunlight(O, h, d, sigma, q=4, steps=12, fill=None):
    """light reaching every point of density O (coarse grid): direct + soft multiple scattering from direction d, plus sky from above"""
    n = [-(-m // q) for m in O.shape]; C = np.pad(O, [(0, a * q - m) for a, m in zip(n, O.shape)]).reshape(n[0], q, n[1], q, n[2], q).mean((1, 3, 5)); H = h * q
    def shift(A, v):
        i = np.floor(v).astype(int); f = v - i; R = np.zeros_like(A)
        for c in np.ndindex(2, 2, 2):
            w = float(np.prod([f[k] if c[k] else 1 - f[k] for k in range(3)])); o = i + c
            if w < 1e-3 or any(abs(o[k]) >= A.shape[k] for k in range(3)): continue
            src = tuple(slice(max(o[k], 0), A.shape[k] + min(o[k], 0)) for k in range(3)); dst = tuple(slice(max(-o[k], 0), A.shape[k] + min(-o[k], 0)) for k in range(3)); R[dst] += w * A[src]
        return R
    def tau(u, g, m=None):
        t, x = np.zeros_like(C), .5
        for k in range(m or steps): w = g ** k; t += shift(C, np.asarray(u) * x) * w; x += (w + w * g) / 2
        return t * H * sigma
    a = tau(unit(d), 1.22); b = tau((0, 0, 1.), 1.35); f = 0. if fill is None or fill[1] <= 0 else fill[1] * (.74 * np.exp(-tau(unit(fill[0]), 1.22)) + .26 * np.exp(-b * .5)); ao = sum(np.exp(-tau(u, 1.5, 4) * 1.1) for u in ((1, 0, 0.), (-1, 0, 0.), (0, 1, 0.), (0, -1, 0.), (0, 0, 1.), (0, 0, 1.), (0, 0, -1.))) / 7      # open billow tops against the creases between them
    g = f + .66 * np.exp(-a) + .24 * np.exp(-a * .16) + .10 * np.exp(-b * .12); return g * (.50 + 1.15 * ao) + .10 * ao, H, h * (q - 1) / 2
def smin_field(P, lo, n, h):
    """smooth union of spheres: signed distance in radii, and the radius that rules there"""
    D = np.full(n, 9., F4); W = np.zeros(n, F4)
    for x, y, z, q in P:
        a = np.maximum(((np.array([x, y, z]) - q * 1.7 - lo) / h).astype(int), 0); b = np.minimum(((np.array([x, y, z]) + q * 1.7 - lo) / h).astype(int) + 2, n); g = [(np.arange(a[i], b[i]) * h + lo[i] - (x, y, z)[i]).astype(F4) for i in range(3)]; d = np.sqrt(g[0][:, None, None] ** 2 + g[1][None, :, None] ** 2 + g[2][None, None, :] ** 2) / q - 1; s = np.s_[a[0]:b[0], a[1]:b[1], a[2]:b[2]]; o = D[s]; k = .45; e = np.maximum(k - np.abs(o - d), 0) / k; D[s] = np.minimum(o, d) - e * e * k / 4; W[s] = np.maximum(W[s], np.where(d < .7, q, 0))
    return D, W
_vf = []
def volfile(tag):
    """a new file name for every volume: Blender keeps grids by file name and would show an old cloud when a name comes back"""
    d = f'{ROOT}/out/bl/tmp'; os.makedirs(d, exist_ok=True); _n[0] += 1; f = f'{d}/{os.getpid()}_{tag}_{_n[0]}.vdb'; _vf.append(f)
    for q in _vf[:-40]:
        try: os.remove(q); _vf.remove(q)
        except FileNotFoundError: _vf.remove(q)
        except OSError: pass
    return f
def upsample(G, u):
    """separable linear interpolation of grid G at index positions u = (ux, uy, uz)"""
    for a in range(3):
        x = np.clip(u[a], 0, G.shape[a] - 1.001); i = x.astype(np.int64); f = (x - i).astype(F4); f = f.reshape([-1 if k == a else 1 for k in range(3)]); lo = i[0]; G = G[tuple(slice(lo, i[-1] + 2) if k == a else slice(None) for k in range(3))]; G = np.take(G, i - lo, a) * (1 - f) + np.take(G, i - lo + 1, a) * f
    return G
def small(W, m):
    """0 on the small curls, 1 on the big billows, soft in between: small parts get small billows, or they would look like smooth balls"""
    a, b = W.copy(), (W > 0).astype(F4)
    for _ in range(3):
        for x in range(3): a, b = [(q + np.maximum(np.roll(q, 1, x), 0) + np.roll(q, -1, x)) / 3 for q in (a, b)]
    return ss(.38, .85, np.where(b > 1e-3, a / np.maximum(b, 1e-3), m) / m).astype(F4)
def cumulus(name, P, mat, cam, pix, tan, flow, per, amp, soft, sun, px=2., hmin=.012, ratio=2., budget=2600, dens=60., relief=0., wisp=0., tail=None, nmap=None):
    """billowing cloud around soft spheres P (n x 4), rebuilt with several detail levels: voxels stay about px pixels wide everywhere.
    cam: 4x4 camera matrix, pix: radians per pixel, tan: half-frame tangents, sun: (direction, extinction per metre)"""
    from concurrent.futures import ThreadPoolExecutor; import openvdb as vdb, time; t0 = time.time()
    P = np.asarray(P, np.float64); P = P[P[:, 3] > 1e-3]
    if not len(P): return []
    r = P[:, 3:]; lo, hi = (P[:, :3] - r * 1.75).min(0), (P[:, :3] + r * 1.75).max(0); hc = max(float(np.median(r)) / 7, float(np.prod(hi - lo) / 2.5e6) ** (1 / 3)); n = np.ceil((hi - lo) / hc).astype(int) + 2; D, W = smin_field(P, lo, n, hc); D = np.minimum(D, 1.2); small_ = small(W, float(np.median(r))); flow = np.asarray(flow, np.float64)
    co = nmap or (lambda x: ((x + flow).astype(F4), None, None))      # where a point sits in the pattern: the pattern belongs to the billows and travels with them
    def bil(y, p, o=0., m=None):
        a, b, w = y; g = lambda q: billow((q if m is None else q * F4(m)) + F4(o), p)
        if b is None: return g(a)
        r = np.zeros(len(a), F4); i, j = w < .998, w > .002; r[i] += g(a[i]) * (1 - w[i]); r[j] += g(b[j]) * w[j]; return r
    I = np.argwhere(D < .75); X = I * hc + lo; e = D[tuple(I.T)] + (.80 - bil(co(X), per)) * amp * 2.1; O = np.zeros(n, F4); O[tuple(I.T)] = np.clip(-e / .3 + .3, 0, 1); q = 2 if hc < .16 else 1; G, H, off = sunlight(O, hc, sun[0], sun[1], q=q, fill=sun[2] if len(sun) > 2 else None)
    ld = unit(unit(sun[0]) * .35 + unit(sun[2][0]) * .65).astype(F4) if len(sun) > 2 else unit(sun[0]).astype(F4)
    Ri = np.linalg.inv(cam); eye = cam[:3, 3]; Rf, Rt = Ri[:3, :3].T.astype(F4), Ri[:3, 3].astype(F4)
    def dist(X):
        v = X.astype(F4) @ Rf; v += Rt; d = np.sqrt((v * v).sum(-1)); z = np.maximum(-v[..., 2], 1e-3); a = np.maximum(np.abs(v[..., 0]) / (z * tan[0]), np.abs(v[..., 1]) / (z * tan[1])); return np.maximum(d, .05) * (1 + 5 * ss(1.15, 2.2, a))
    occ = X[(D[tuple(I.T)] < .70)]; dc = dist(occ)
    # which parts of the cloud can the lens see? blocks without a visible part need no detail
    v = eye - occ; dl = np.linalg.norm(v, axis=1).astype(F4); v = (v / dl[:, None] / hc).astype(F4); p0 = ((occ - lo) / hc + .5).astype(F4); tau = np.zeros(len(occ), F4); st = float(np.median(r)) * .16; nn = np.array(n)
    for i in range(20): g = st * (i + .6); q = (p0 + v * g).astype(np.int32); m = np.nonzero(((q >= 0) & (q < nn)).all(1) & (g < dl))[0]; tau[m] += O[q[m, 0], q[m, 1], q[m, 2]] * (st * dens)
    see = tau < 11.
    d0 = max(float(dc.min()) - hc, .3); h0 = max(d0 * pix * px, hmin, hc / 14); d0 = h0 / (pix * px); N = max(int(math.ceil(math.log(max(dc.max() / d0, 1.01), ratio))), 1); B = 48; T = []; lg = lambda d: np.log(np.maximum(d / d0, 1e-3)) / math.log(ratio)
    while True:
        T = []; l = lg(dc)
        for L in range(N):
            h = h0 * ratio ** L; m = (l > L - .2 if L else True) & (l < L + 1.2 if L < N - 1 else True); x = occ[m] if np.ndim(m) else occ
            if not len(x): continue
            nb = np.ceil((hi - lo + 4 * hc) / (h * B)).astype(int) + 2; Q = np.zeros(nb, np.uint8); se = see[m] if np.ndim(m) else see
            for c in np.ndindex(2, 2, 2): q = np.floor((x + (np.array(c) * 1.5 - .75) * hc - lo) / (h * B)).astype(np.int32) + 1; np.clip(q, 0, nb - 1, out=q); np.maximum.at(Q, (q[:, 0], q[:, 1], q[:, 2]), 1 + se)
            T += [(L, h, tuple(c), Q[tuple(c + 1)] < 2) for c in np.argwhere(Q) - 1]
        if len(T) <= budget: break  # blocks of 48^3 voxels
        h0 *= 1.18
        d0 = h0 / (pix * px); N = max(int(math.ceil(math.log(max(dc.max() / d0, 1.01), ratio))), 1)
    def block(z):
        L, h, c, hz = T[z]; o = np.array(c) * B; ax = [((o[i] + np.arange(B)) * h) for i in range(3)]; d = upsample(D, [a / hc for a in ax])
        if d.min() > .46: return None
        M = np.argwhere(d < .46).astype(np.int32); x = M.astype(F4); x *= h; x += (o * h + lo).astype(F4); w = lg(dist(x)); S = lambda t: ss(-.09, .09, t); w = (S(w - L) if L else 1.) * (1 - S(w - L - 1) if L < N - 1 else 1.); w = np.broadcast_to(w, (len(M),)); k = w > .004
        if not k.any(): return None
        M = M[k]; w = w[k]; x = x[k]; e = d[tuple(M.T)]; b = np.full(len(M), .8 if hz else 1., F4); u = e > (9. if hz else -.75); y = co(x[u]); sm = upsample(small_, [a / hc for a in ax])[tuple(M[u].T)]; b[u] = bil(y, per) * (.10 + .48 * sm) + bil(y, per * .36, 3.7) * (.50 - .21 * sm) + bil(y, per * .13, 9.1) * (.40 - .27 * sm); e = e + (.80 - b) * amp * 2.1; u = 0.
        if tail is not None: u = np.clip((np.linalg.norm(x - np.asarray(tail[0], x.dtype), axis=1) - tail[1]) / max(tail[2] - tail[1], 1e-3), 0, 1); u = u * tail[3]; e = e + .16 * u      # older vapour: softer, thinner, more torn
        v = np.clip(-e / (soft * (1 + 4.5 * u)), 0, 1); v = v * v * (3 - 2 * v) * np.exp(-3.4 * np.asarray(u, F4))      # thin enough at the end to see through
        if wisp > 0 and not hz: g = (e > 0) & (e < .42); y = co(x[g]); q = bil(y, per * .55, 5.3, (.40, .8, 1.3) if nmap else (.55, .55, 1.5)) * .6 + bil(y, per * .17, 2.1) * .4; v[g] = wisp * (1 + 1.6 * (u[g] if tail is not None else 0.)) * (1 - e[g] / .42) ** 1.6 * np.clip((.76 - q) * 2.8, 0, 1)        # torn vapour round the billows
        v = v * w; R = np.zeros((B, B, B), F4); R[tuple(M.T)] = v
        if v.max() < .003: return None
        g = upsample(G, [(a - off) / H for a in ax]); K = np.zeros((B, B, B), F4); K[tuple(M.T)] = (.16 + .84 * ss(.62, .90, b)) * (.14 + .86 * ss(.05, .50, upsample(O, [a / hc for a in ax])[tuple(M.T)]))      # loose tufts in front of a shaded side stay soft
        if relief: a = np.gradient(R); m = np.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2) + 1e-4; K *= np.clip(1 - relief * (a[0] * ld[0] + a[1] * ld[1] + a[2] * ld[2]) / m * ss(.004, .05, m), .12, 1.75)      # every billow has a lit and a shaded side
        return L, h, o, R, ((g + (.075 if relief else 0.)) * np.where(R > 0, K, 0)).astype(F4)      # a little ambient light keeps the billows readable in the shade
    grids = {}
    with ThreadPoolExecutor(14) as ex:
        for t in ex.map(block, range(len(T))):
            if t is None: continue
            L, h, o, R, g = t
            if L not in grids:
                A = []
                for nm in ('density', 'glow'): Z = vdb.FloatGrid(0.); Z.name = nm; Z.gridClass = vdb.GridClass.FOG_VOLUME; Z.saveFloatAsHalf = True; Z.transform = vdb.createLinearTransform([[h, 0, 0, 0], [0, h, 0, 0], [0, 0, h, 0], [*[float(a) for a in lo], 1]]); A.append(Z)
                grids[L] = A
            for Z, a in zip(grids[L], (R, g)): Z.copyFromArray(a, ijk=tuple(int(a) for a in o), tolerance=.002)
    out = []
    for L, A in grids.items(): f = volfile(f'{name}{L}'); vdb.write(f, grids=A); v = bpy.data.volumes.new(name); v.filepath = f; v.grids.load(); v.materials.append(mat); out.append(link(bpy.data.objects.new(name, v)))
    cumulus.info = f'{time.time() - t0:.1f} s, {len(T)} blocks ({sum(bool(t[3]) for t in T)} hidden), {N} levels, h {h0:.3f}, hc {hc:.3f}'; return out
def puffs(name, P, mat, h, flow=(0, 0, 0), per=5.2, amp=.62, soft=.5, along=None, stretch=1., maxn=2.2e7):
    """union of soft spheres P (n×4, Blender metres) carved by the billow field"""
    P = np.asarray(P, np.float64); P = P[P[:, 3] > 1e-3]
    if not len(P): return None
    r = P[:, 3:]; lo, hi = (P[:, :3] - r * 1.7).min(0), (P[:, :3] + r * 1.7).max(0); h = max(h, (np.prod(np.maximum(hi - lo, h)) / maxn) ** (1 / 3)); n = np.ceil((hi - lo) / h).astype(int) + 1; D = np.full(n, 9., F4); W = np.zeros(n, F4)
    for x, y, z, q in P:
        a = np.maximum(((np.array([x, y, z]) - q * 1.7 - lo) / h).astype(int), 0); b = np.minimum(((np.array([x, y, z]) + q * 1.7 - lo) / h).astype(int) + 2, n); g = [(np.arange(a[i], b[i]) * h + lo[i] - (x, y, z)[i]).astype(F4) for i in range(3)]; d = np.sqrt(g[0][:, None, None] ** 2 + g[1][None, :, None] ** 2 + g[2][None, None, :] ** 2) / q - 1; s = np.s_[a[0]:b[0], a[1]:b[1], a[2]:b[2]]; o = D[s]; k = .45; e = np.maximum(k - np.abs(o - d), 0) / k; D[s] = np.minimum(o, d) - e * e * k / 4; W[s] = np.maximum(W[s], np.where(d < .7, q, 0))
    I = np.argwhere(D < .62); q = I * h + lo + np.asarray(flow); w = W[I[:, 0], I[:, 1], I[:, 2]]
    if along is not None: a = unit(along); t = q @ a; q = q + np.outer(t * (1 / stretch - 1), a)
    b = billow(q, per) * .62 + billow(q * 1.0 + 3.7, per * .37) * .38; e = D[I[:, 0], I[:, 1], I[:, 2]] + (.80 - b) * amp * 2.1; v = np.clip(-e / soft, 0, 1); v = v * v * (3 - 2 * v); O = np.zeros(n, F4); O[I[:, 0], I[:, 1], I[:, 2]] = v; return volume(name, O, h, lo, mat)
def cloudmat(name, col, dens, aniso=.35, emit=None, detail=0., dscale=1., own=False):
    t = NT(name); d = t.n('Attribute', attribute_name='density').outputs['Fac']
    if detail: d = t.ramp(t.math('ADD', d, t.math('MULTIPLY', t.math('SUBTRACT', t.n('TexNoise', {'Vector': t.n('TexCoord').outputs['Object'], 'Scale': dscale, 'Detail': 2.}).outputs[0], .5), detail)), .05, .8)
    v = t.n('VolumePrincipled', {'Color': col, 'Density': t.math('MULTIPLY', d, dens), 'Anisotropy': aniso, 'Density Attribute': ''})
    if emit: v.inputs['Emission Strength'].default_value = 1.; v.inputs['Emission Color'].default_value = (*emit, 1); own and t.t.links.new(t.math('MULTIPLY', d, dens), v.inputs['Emission Strength'])
    t.t.links.new(v.outputs[0], t.out.inputs['Volume']); t.m.cycles.volume_interpolation = 'LINEAR'; return t.m
def plume(X, fill=1.):
    """closes the gaps of the trail behind the rider: at high speed its puffs are several radii apart and would show as single balls. Order and offsets depend only on the puffs' place in the row, so nothing jumps between frames"""
    d = np.linalg.norm(X[:, :3] - X[0, :3], axis=1); m = float(np.median(X[:, 3])); o = np.sort(d); j = np.nonzero(np.diff(o) > 40 * m)[0]
    if len(j): X = X[d <= o[j[0]]]; d = np.linalg.norm(X[:, :3] - X[0, :3], axis=1)      # unused puffs are parked far away: never build a bridge to them
    T = np.nonzero(d > 3.5 * m)[0]
    if len(T) < 3 or not fill: return X
    T = T[np.argsort(d[T], kind='stable')]; C = np.r_[X[np.setdiff1d(np.arange(len(X)), T)][[np.argmax(d[np.setdiff1d(np.arange(len(X)), T)])]], X[T]]; n = len(C); A = []
    for i in range(n - 1):
        p, q = C[i], C[i + 1]; g = np.linalg.norm(q[:3] - p[:3]); rm = max((p[3] + q[3]) / 2, .3 * m); k = min(int(math.ceil(g / (.62 * rm))), 14)
        if k < 2: continue
        o, e = C[max(i - 1, 0), :3], C[min(i + 2, n - 1), :3]; z = np.random.default_rng(i * 131 + 7).normal(size=(k, 4)).clip(-1.6, 1.6)
        for j in range(1, k): s = j / k; a0, a1 = (q[:3] - o) / 2, (e - p[:3]) / 2; h = (2 * s ** 3 - 3 * s * s + 1) * p[:3] + (s ** 3 - 2 * s * s + s) * a0 + (3 * s * s - 2 * s ** 3) * q[:3] + (s ** 3 - s * s) * a1; A.append([*(h + z[j, :3] * rm * .26), ((1 - s) * p[3] + s * q[3]) * (.86 + .20 * z[j, 3])])
    if not A: return X
    Y = np.r_[X, np.array(A)]; d = np.linalg.norm(Y[:, :3] - X[0, :3], axis=1); u = np.clip((d - 3.5 * m) / max(d.max() - 3.5 * m, 1e-3), 0, 1); Y[:, 3] *= np.where(u > 0, 1.12 - .80 * u ** 1.7, 1.); return Y
def ride(sh):
    """where the land stands still and he flies (realm), everything that belongs to him has to travel with him while the shutter is open"""
    A, B = sh.fr['sub']
    if not getattr(sh, 'steady', False) or not (A['face'] and B['face']): return None
    return sh.pts(m4(A['headM'])[None, :3, 3], m4(B['headM'])[None, :3, 3])[1][0]
class Jin:
    """Somersault cloud: sunlit gold cumulus rebuilt every frame from the film's puffs; its light is marched here (grid 'glow') so it shines through"""
    def __init__(s, sh):
        s.sh = sh; t = s.t = NT('jin'); d = t.n('Attribute', attribute_name='density').outputs['Fac']; g = t.n('Attribute', attribute_name='glow').outputs['Fac']; s.k = t.n('Value'); s.lit, s.mid, s.shade = [t.n('RGB') for _ in range(3)]; col = t.mix(t.ramp(g, .015, .36), s.shade.outputs[0], s.mid.outputs[0]); col = t.mix(t.ramp(g, .30, .80), col, s.lit.outputs[0]); e = t.math('MULTIPLY', d, s.k.outputs[0]); v = t.n('VolumePrincipled', {'Color': (.62, .50, .34), 'Density': e, 'Anisotropy': .3, 'Density Attribute': '', 'Emission Color': col, 'Emission Strength': e}); t.t.links.new(v.outputs[0], t.out.inputs['Volume']); t.m.cycles.volume_interpolation = 'LINEAR'; s.m = t.m
    def path(s):
        """for every frame of the shot: where he is, story time, and how far the vapour has streamed back (fast when he races, almost still when he hovers)"""
        if hasattr(s, 'pt'): return s.pt
        F = s.sh.take; p, st, on = [], [], []
        for q in F:
            u = q['jin']['u'] if q['jin']['n'] else None; on.append(u is not None); p.append(np.array(u['uHead'], float) if u else np.zeros(3)); st.append(float((np.array(u['uFlow']) + p[-1]) @ np.array(u['uHF'])) / 9 if u else 0.)
        p, st, on = np.array(p), np.array(st), np.array(on); ds = np.r_[0., np.clip(np.diff(st), 0, .2)] * (on & np.r_[False, on[:-1]]); v = np.r_[0., np.linalg.norm(np.diff(p, axis=0), axis=1)] / np.maximum(ds, 1e-4); v[ds <= 0] = 0; v = np.minimum(v, 260.)
        if (ds > 0).any(): v[ds <= 0] = v[ds > 0][0]; k = np.ones(9) / 9; v = np.convolve(np.pad(v, 4, mode='edge'), k, 'valid')
        s.pt = p, st, on, np.cumsum(ds * (1.1 + 9.5 * ss(4., 130., v))); return s.pt
    body, free = jincloud.body, jincloud.free      # form and wake
    def frame(s, fr, c):
        J = fr['jin']
        if not J['n'] or not c['jin']: return
        sh = s.sh; ty = 12 / sh.cam.data.lens; X, nm = s.body(fr, c); r = max(np.median(X[:, 3]), .3); k = c['jin_dens'] / r; s.k.outputs[0].default_value = k
        L = fr['L']; E = float(np.max(L['key'])) * c['sunK'] / math.pi * c['jin_glow']; E += float(np.max(L['hKey'])) * .08 + c.get('jin_add', 0.)      # jin_add: light of its own, for places without sun
        for n, v in ((s.lit, c['jin_lit']), (s.mid, c['jin_mid']), (s.shade, c['jin_shade'])): n.outputs[0].default_value = (*[q * E for q in v], 1)
        d = getattr(sh.rig, 'd', None) if hasattr(sh, 'rig') else None; d = sh.dirv(L['sunDir']) if d is None else d
        o = cumulus('jin', X, s.m, np.array(sh.camM), ty / 540, (ty * 16 / 9, ty), (0, 0, 0), c['jin_per'] * max(r, .5), c['jin_amp'], c['jin_soft'], (d, k * c['jin_shadow'], (np.array(sh.camM)[:3, :3] @ np.array([-.55, .75, .35]), c['jin_fill'])), px=c['jin_px'], budget=int(c['jin_n']), dens=k, relief=c['jin_rel'], wisp=c['jin_wisp'], tail=(X[0, :3], 4. * r, float(np.linalg.norm(X[:, :3] - X[0, :3], axis=1).max()), c['jin_age']), nmap=nm); [sh.add(q) for q in o]; m = ride(sh)
        if m is not None: A = np.eye(4); B = np.eye(4); B[:3, 3] = m; [key(q, A, B) for q in o]
        return o
# ------------------------------------------------------------------------------------------------ sea of clouds
class Sea:
    """tiled cloud sea with aerial perspective, a flight lane, and a hole with a glowing rim"""
    def __init__(s, sh, name='sea2', dens=.03, detail=.45, dscale=.018, haze=(.55, .36, .24), hz=(5000, 26000), n=3, aniso=.55, hole=False, tint=(1, 1, 1), tight=False, lens=False):
        s.sh = sh; t = NT('sea'); s.t = t; geo = t.n('NewGeometry').outputs['Position']; d = t.n('Attribute', attribute_name='density').outputs['Fac']; s.off = t.n('VectorMath', {0: geo, 1: (0., 0., 0.)}, operation='ADD'); w = s.off.outputs[0]
        if detail: d0 = d; d = t.ramp(t.math('ADD', d, t.math('MULTIPLY', t.math('SUBTRACT', t.n('TexNoise', {'Vector': w, 'Scale': dscale, 'Detail': 4., 'Roughness': .62}).outputs[0], .52), detail)), .02, .55); d = t.math('MULTIPLY', d, t.ramp(d0, .0, .06)) if tight else d
        k = t.math('MULTIPLY', d, dens); s.h = {}; s.lens = None
        if lens: s.lens = t.n('MapRange', {'Value': t.n('CameraData').outputs['View Distance'], 'From Min': -2., 'From Max': -1.}, interpolation_type='SMOOTHSTEP'); k = t.math('MULTIPLY', k, s.lens.outputs[0])      # thins the sea out close to the lens, where a cumulus head is only a smooth lump
        if hole:
            q = t.n('SeparateXYZ', {0: w}); s.h['c'] = c = t.n('VectorMath', {0: t.n('CombineXYZ', {0: q.outputs[0], 1: q.outputs[1]}).outputs[0], 1: (0., 0., 0.)}, operation='SUBTRACT'); r = t.n('VectorMath', {0: c.outputs[0]}, operation='LENGTH').outputs['Value']; wob = t.math('MULTIPLY', t.math('SUBTRACT', t.n('TexNoise', {'Vector': c.outputs[0], 'Scale': .0016, 'Detail': 3.}).outputs[0], .5), 1.); s.h['wob'] = wm = t.n('Math', {0: wob, 1: 900.}, operation='MULTIPLY'); r = t.math('ADD', r, wm.outputs[0]); s.h['R'] = mr = t.n('MapRange', {'Value': r, 'From Min': 0., 'From Max': 1.}, interpolation_type='SMOOTHSTEP'); k = t.math('MULTIPLY', k, mr.outputs[0])
            s.h['g0'] = g0 = t.n('Math', {0: r, 1: 0.}, operation='SUBTRACT'); s.h['gw'] = gw = t.n('Math', {0: g0.outputs[0], 1: 300.}, operation='DIVIDE'); gl = t.math('POWER', 2.718, t.math('MULTIPLY', t.math('MULTIPLY', gw.outputs[0], gw.outputs[0]), -1.)); s.h['ga'] = ga = t.n('Math', {0: gl, 1: 0.}, operation='MULTIPLY')
        dist = t.n('VectorMath', {0: geo}, operation='LENGTH').outputs['Value']; f = t.math('POWER', t.ramp(dist, *hz), .8); inv = t.math('SUBTRACT', 1., f); v = t.n('VolumePrincipled', {'Color': t.mix(f, tint, (.0, .0, .0)), 'Density': k, 'Anisotropy': aniso, 'Density Attribute': ''}); s.hz = t.n('RGB'); s.hz.outputs[0].default_value = (*haze, 1); em = t.mix(1., s.hz.outputs[0], t.n('CombineColor', {0: f, 1: f, 2: f}).outputs[0], 'MULTIPLY')
        if hole: s.h['col'] = gc = t.n('RGB'); gc.outputs[0].default_value = (1., .55, .2, 1); em = t.mix(1., em, t.mix(1., gc.outputs[0], t.n('CombineColor', {0: ga.outputs[0], 1: ga.outputs[0], 2: ga.outputs[0]}).outputs[0], 'MULTIPLY'), 'ADD')
        t.set(v.inputs['Emission Color'], em); t.set(v.inputs['Emission Strength'], k); t.t.links.new(v.outputs[0], t.out.inputs['Volume']); vd = bpy.data.volumes.new(name); vd.filepath = f'{ROOT}/out/bl/{name}.vdb'; vd.grids.load(); vd.materials.append(t.m); s.o = []; s.n = n; s.vd = vd
        for i in range(-n, n + 1):
            for j in range(-n, n + 1): o = link(bpy.data.objects.new('sea', vd)); s.o.append((i, j, o))
    def frame(s, y, x0=0., z0=0., rot=0, near=None):
        """y: film height of the deck level; x0, z0: shift of the pattern in film metres; tiles follow the hero"""
        T = 7200.; sh = s.sh; c = sh.org; i0, j0 = round((c[0] - x0) / T), round((c[2] - z0) / T); p0 = sh.W @ np.array([0, 0, 0, 1.]); s.off.inputs[1].default_value = tuple(-p0[:3])
        for i, j, o in s.o: A = np.eye(4); A[:3, 3] = [x0 + (i + i0) * T, y, z0 + (j + j0) * T]; A = A @ np.linalg.inv(YZ); key(o, sh.W @ A, sh.W2 @ A); o.hide_render = near is not None and max(abs(i), abs(j)) > near
    def hole(s, cx, cz, R, width, rim=0., rimw=300., wob=900., col=(1., .55, .2)):
        """clear the sea inside radius R (film x,z centre); rim: glow strength of the wave front"""
        h = s.h; h['c'].inputs[1].default_value = (cx, -cz, 0); h['R'].inputs['From Min'].default_value = R; h['R'].inputs['From Max'].default_value = R + max(width, 1); h['wob'].inputs[1].default_value = wob; h['g0'].inputs[1].default_value = R + width * .6; h['gw'].inputs[1].default_value = rimw; h['ga'].inputs[1].default_value = rim; h['col'].outputs[0].default_value = (*col, 1)
# ------------------------------------------------------------------------------------------------ particles
def emat(name, k=1., additive=True):
    t = NT(name); e = t.n('Emission', {'Color': t.attr('col'), 'Strength': t.math('MULTIPLY', t.attr('en', 'Fac'), k)}); return t.done(e.outputs[0])
def petalmesh():
    n, m = 9, 7; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m), indexing='ij'); w = np.sin(np.pi * np.clip(u, 0, 1) ** .72) ** .8 * .42 + .02; notch = .08 * np.exp(-(v * 3) ** 2) * (u > .9); x = v * w; y = u - .5 - notch; z = .16 * (v * v) * w * 2 + .22 * (u - .5) ** 2 - .05 * np.sin(u * 5 + v * 2); P = np.stack([x, y, z], -1).reshape(-1, 3); i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).ravel(); return P, np.stack([i, i + 1, i + m + 1, i + m], 1)
class Parts:
    def __init__(s, sh):
        s.sh = sh; s.em = emat('ember'); t = NT('petal'); c = t.attr('col'); o = t.n('ObjectInfo').outputs['Random']; p = t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .45, 'Subsurface Weight': .0, 'Sheen Weight': .3}); s.pm = t.done(t.n('MixShader', {0: .45, 1: p.outputs[0], 2: t.n('BsdfTranslucent', {'Color': c}).outputs[0]}).outputs[0]); P, Q = petalmesh(); me = poly('petal', P, Q); me.materials.append(s.pm); s.petal = link(bpy.data.objects.new('petal', me)); s.petal.hide_render = True
        g = s.g = instgroup(s.petal); [n for n in g.nodes if n.bl_idname == 'GeometryNodeInstanceOnPoints']; st = t.n('Attribute', attribute_name='icol', attribute_type='INSTANCER'); [t.t.links.new(st.outputs['Color'], l.to_socket) for l in list(t.t.links) if l.from_node.type == 'ATTRIBUTE' and l.from_node.attribute_name == 'col']
    def pair(s, k):
        A, B = s.sh.fr['sub'];
        if k not in A['fx']: return None
        a = s.sh.sa(A['fx'][k][0]).reshape(-1, 9); b = s.sh.sa(B['fx'][k][0]).reshape(-1, 9) if k in B['fx'] else a; ib = np.full(int(max(a[:, 8].max(), b[:, 8].max())) + 1, -1); ib[b[:, 8].astype(int)] = np.arange(len(b)); j = ib[a[:, 8].astype(int)]; m = j >= 0; a, b = a[m], b[j[m]]; P, V = s.sh.pts(a[:, :3], b[:, :3]); d = np.linalg.norm(V, axis=1); ok = d < 60; return a[ok], P[ok], V[ok]
    def embers(s, k, gain=1., size=1., px=.55):
        r = s.pair(k)
        if r is None: return
        a, P, V = r; M = s.sh.camM; z = (P - M[:3, 3]) @ -M[:3, 2]; f = s.sh.cam.data.lens / 12; m = z > .25; a, P, V, z = a[m], P[m], V[m], z[m]; ps = z / (f * 540); r0 = a[:, 3] * .30 * size; r = np.maximum(r0, ps * px); r = np.minimum(r, .25 * z); en = np.minimum((r0 / r) ** 2, 1) * a[:, 7]; th = getattr(s, 'thin', None); en = en * th(k, a) if th else en; en = en * (1 - ss(973.5, 981.5, s.sh.fr['f'])) if (s.sh.act, s.sh.k, k) == (3, 0, 'slipE') else en; hot = (s.sh.act, s.sh.k) == (1, 3) and k.startswith('spark'); lo = .8 if hot else .02
        if hot and float(s.sh.opt.get('spk', 1)): lo = .02; en = en * (.35 + 1.9 * ((np.sin(a[:, 8] * 12.9898) * 43758.5453) % 1) ** 2); q = ss(3., 26., en * a[:, 4])[:, None]; a[:, 5:7] *= np.array([.50, .15]) + q * np.array([.42, .45]); en = en * ss(.25, 1.1, en * a[:, 4])      # steel sparks: a few white-hot ones among many deep orange ones, and they die away instead of going out at once
        m = en * a[:, 4] > lo; return points(s.sh, P[m], r[m], s.em, vel=V[m], col=np.c_[a[m, 4:7], np.ones(m.sum())], en=en[m] * gain)
    def petals(s, k, size=1., keep=1.):
        r = s.pair(k)
        if r is None: return
        a, P, V = r; sh = s.sh; M = sh.camM; z = (P - M[:3, 3]) @ -M[:3, 2]; m = (a[:, 3] > 1e-4) & (z > .5); m &= (a[:, 8] * .6180339 % 1) < keep; m &= ~np.isin(a[:, 8].astype(int), (1844, 2961)) if (sh.act, sh.k, k) == (2, 4, 'petals') else True; a, P, V = a[m], P[m], V[m]; i = a[:, 8]; h = lambda q: (np.sin(i * q) * 43758.5453) % 1; t = sh.fr['sub'][0]['story']; ang = h(12.9898) * 6.28 + t * (2 + 6 * h(78.233)); ax = np.stack([h(3.17) - .5, h(5.71) - .5, h(9.13) - .5], 1); ax /= np.linalg.norm(ax, axis=1, keepdims=True); q = np.c_[np.cos(ang / 2), ax * np.sin(ang / 2)[:, None]]; ang2 = ang + (2 + 6 * h(78.233)) * sh.d['sh']
        me = bpy.data.meshes.new('petals'); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype(F4).ravel()); sz = a[:, 3:4] * 1.7 * size * (.7 + .6 * h(2.33))[:, None]; sz = sz * (.34 + .66 * np.clip((((P - M[:3, 3]) @ -M[:3, 2])[:, None] - .8) / 3.2, 0, 1)) if (sh.act, sh.k) == (2, 5) else sz; attr(me, 'q', 'QUATERNION', 'POINT', q); attr(me, 's', 'FLOAT_VECTOR', 'POINT', np.repeat(sz, 3, 1)); attr(me, 'vel', 'FLOAT_VECTOR', 'POINT', V); attr(me, 'icol', 'FLOAT_COLOR', 'POINT', np.c_[np.clip(a[:, 4:7] * (.75 + .4 * h(7.7))[:, None] * (1 + (np.array(PWARM) - 1) * ss(27.6, 28., sh.fr['t']) if (sh.act, sh.k) == (3, 0) else 1.), 0, 1), np.ones(len(a))]); o = link(bpy.data.objects.new('petals', me)); mod(o, velgroup()); mod(o, s.g); return sh.add(o)
    def mist(s, k, gain=1.):
        r = s.pair(k)
        if r is None: return
        a, P, V = r; return s.sh.cards.add(P, a[:, 3], a[:, 4:7], a[:, 7] * gain, 4, vel=V)
VEIL = ((29.15, 29.87), (42.50, 43.43)) if os.environ.get('FILM') else ()
GATE = dict(core=0., slip=.4, blast=.45, heart=(14., 9., 4.)) if os.environ.get('FILM') else None      # glows of 3:0, see Cards.film; blast: size, heart: colour of its core
PWARM = (1.15, .92, .60)      # petals of 3:0: before the dark gate the blue sky turned the pink ones violet
class Cards:
    """camera-facing additive glows, hot cores, rings and lit mist"""
    def __init__(s, sh):
        s.sh = sh; sh.cards = s; t = NT('card'); uv = t.n('UVMap', uv_map='uv').outputs[0]; q = t.n('VectorMath', {0: uv, 1: (.5, .5, 0)}, operation='SUBTRACT').outputs[0]; r = t.math('MULTIPLY', t.n('VectorMath', {0: q}, operation='LENGTH').outputs['Value'], 2.); ty, al, sd = t.attr('ty', 'Fac'), t.attr('en', 'Fac'), t.attr('sd', 'Fac'); ed = t.ramp(r, 1., .55)
        glow = t.math('MULTIPLY', t.math('POWER', 2.718, t.math('MULTIPLY', t.math('MULTIPLY', r, r), -5.)), ed); core = t.math('MULTIPLY', t.math('POWER', 2.718, t.math('MULTIPLY', t.math('MULTIPLY', r, r), -140.)), 14.); ring = t.math('POWER', 2.718, t.math('MULTIPLY', t.math('POWER', t.math('DIVIDE', t.math('SUBTRACT', r, .80), .055), 2.), -1.)); n = t.n('TexNoise', {'Vector': t.n('CombineXYZ', {0: t.n('SeparateXYZ', {0: q}).outputs[0], 1: t.n('SeparateXYZ', {0: q}).outputs[1], 2: t.math('MULTIPLY', sd, 37.)}).outputs[0], 'Scale': 2.6, 'Detail': 6., 'Roughness': .62, 'Distortion': .5}).outputs[0]; puff = t.math('MULTIPLY', t.math('MULTIPLY', t.ramp(n, .36, .72), t.ramp(r, 1., .15)), 1.2)
        eq = lambda k: t.math('COMPARE', ty, float(k), .4); m = t.math('MULTIPLY', eq(1), glow)
        for k, x in ((2, t.math('ADD', core, t.math('MULTIPLY', glow, .35))), (3, ring), (0, puff), (4, puff)): m = t.math('ADD', m, t.math('MULTIPLY', eq(k), x))
        m = t.math('MULTIPLY', m, al); e = t.n('Emission', {'Color': t.attr('col'), 'Strength': m}); s.m = t.done(t.n('AddShader', {0: e.outputs[0], 1: t.n('BsdfTransparent').outputs[0]}).outputs[0]); s.m.cycles.emission_sampling = 'NONE'; s.q = []
    def add(s, P, size, col, al, ty, sd=None, stretch=1., rot=0., vel=None): n = len(P); s.q.append([np.asarray(P, np.float64), np.broadcast_to(size, n), np.asarray(col).reshape(-1, 3) * np.ones((n, 1)), np.broadcast_to(al, n), np.broadcast_to(ty, n), np.arange(n) * .137 if sd is None else sd, np.broadcast_to(stretch, n), np.broadcast_to(rot, n), np.zeros((n, 3)) if vel is None else vel])
    def film(s, fr, gain, puff):
        for k in ('sp', 'spFar'):
            if k not in fr: continue
            x = s.sh.sa(fr[k][0]).reshape(-1, 12)
            if VEIL and any(a < fr['t'] < b for a, b in VEIL): x = x[x[:, 10] != 0]      # the mist of the two joins is a real cloud, laid over in finish_film.py
            g = np.where((x[:, 10] == 0) | (x[:, 10] == 4), puff, gain)
            if (s.sh.act, s.sh.k) == (4, 0): g = g * np.where((x[:, 10] == 1) | (x[:, 10] == 0) & (x[:, 4] > 3 * x[:, 6]), .03, 1.)      # the gold slipstream lies in one straight line there and adds up to a searchlight; the grey scud stays
            if (s.sh.act, s.sh.k) == (2, 0):      # no helper light at his head (it is there to find him in the browser's small picture); behind him in the hall the slipstream would add up to a headlight
                H = m4(fr['sub'][0]['headM'])[:3, 3]; near = np.linalg.norm(x[:, :3] - H, axis=1) < 3.5; g = g * np.where(near & (x[:, 3] > 1.9) & (x[:, 10] > 0) & (x[:, 10] < 3), 0., 1.) * np.where(x[:, 10] == 1, 1. - .78 * float(ss(14.7, 15.3, fr['t'])), 1.)
            if (s.sh.act, s.sh.k) == (2, 1): g = g * np.where(x[:, 10] == 1, .22 + .78 * float(ss(15.8, 16.4, fr['t'])), 1.)      # ... until the lens has moved to his side
            if (s.sh.act, s.sh.k) == (3, 0) and GATE:      # out of the gate: the helper light at his head was a cream ball of 1 m that hid him, and his slipstream, seen from the front, adds up to a second one; the blast (150 m, evenly mustard) gets a size at which it falls off inside the picture, and a hot heart
                H = m4(fr['sub'][0]['headM'])[:3, 3]; near = np.linalg.norm(x[:, :3] - H, axis=1) < 3.5; u = float(ss(28.18, 28.42, fr['t'])); big = (x[:, 10] == 1) & (x[:, 3] > 60.5); x = x.copy(); z = np.maximum(np.linalg.norm(s.sh.pts(x[:, :3]) - s.sh.camM[:3, 3], axis=1), .1); g = g * np.where(near & (x[:, 3] > 1.9) & (x[:, 10] > 0) & (x[:, 10] < 3), 1. - (1. - GATE['core']) * u, 1.) * np.where((x[:, 10] == 1) & (x[:, 3] < 3.), (1. - (1. - GATE['slip']) * u) * .55 * (1. - ss(.05, .14, x[:, 3] / z)), 1.); x[big, 3] = np.maximum(x[big, 3] * GATE['blast'], 60.)
                if big.any() and GATE['heart']: e = x[big]; e[:, 3] *= .30; e[:, 4:7] = GATE['heart']; x, g = np.r_[x, e], np.r_[g, g[big]]
            if (s.sh.act, s.sh.k) == (1, 3):      # steel on steel: a hard flash that dies within three frames instead of a ball of light that hangs in the air
                b, h = x[:, 10] == 2, x[:, 10] == 1; q = np.clip(x[:, 7] / np.where(b, .94, .37), 0, 1); g = g * np.where(b, .55 * q ** 8, np.where(h, q ** 6, 1.)); x = x.copy(); x[:, 3] *= np.where(b, .20 + .25 * q, 1.)
            if (s.sh.act, s.sh.k) == (4, 1): x = x.copy(); x[:, 3] *= .34; x[:, 4:7] *= (.30, .20, .10)      # the gleam on the staff's tip was as large as the sun beside it and lay over the cape
            if (s.sh.act, s.sh.k) == (4, 5) and fr['t'] > 59.39:      # the glint of the wink sat on the temple as a hard white star: nearer to the lid, finer, warmer
                b = ((x[:, 10] == 1) | (x[:, 10] == 2)) & (x[:, 3] < .05); H = m4(fr['sub'][0]['headM'])[:3, 3]; e = np.cross(np.array(fr['sub'][0]['cam']['pos'], float) - H, [0, 1., 0]); x = x.copy(); x[b, :3] += e / max(np.linalg.norm(e), 1e-9) * .016 - np.array([0, .004, 0]); x[b, 3] *= np.where(x[b, 10] == 1, .72, .85); x[b, 4:7] *= (1., .84, .62)
            if s.sh.act == 2 and k == 'sp':      # the old slipstream sprites hung as orange balls before the lens; the golden cloud is a real volume here and needs them only far away
                z = np.maximum(np.linalg.norm(s.sh.pts(x[:, :3]) - s.sh.camM[:3, 3], axis=1), .1); warm = (x[:, 10] == 1) | (x[:, 10] == 0) & (x[:, 4] > 3 * x[:, 6]); g = g * np.where(warm, .55 * (1. - ss(.05, .14, x[:, 3] / z)), 1.)
            m = ride(s.sh); P = s.sh.pts(x[:, :3]); s.add(P, x[:, 3], x[:, 4:7], x[:, 7] * g, x[:, 10], x[:, 9], x[:, 11], x[:, 8], None if m is None else m * (np.linalg.norm(P - s.sh.pts(m4(s.sh.fr['sub'][0]['headM'])[None, :3, 3]), axis=1) < 40.)[:, None])
    def flush(s):
        if not s.q: return
        P, sz, C, al, ty, sd, st, ro, V = [np.concatenate([q[i] for q in s.q]) for i in range(9)]; s.q = []; M = s.sh.camM; m = (al * C.max(1) > 1e-3) & ((P - M[:3, 3]) @ -M[:3, 2] > .12); P, sz, C, al, ty, sd, st, ro, V = [q[m] for q in (P, sz, C, al, ty, sd, st, ro, V)]; n = len(P)
        if not n: return
        # cards at the same depth hide each other (a ray meets only one of them): spread them a little along the view, the largest behind
        z = (P - M[:3, 3]) @ -M[:3, 2]; I = np.argsort(z); j = np.zeros(n)
        for a, b in zip(I[:-1], I[1:]): j[b] = j[a] + 1 if z[b] - z[a] < 1.5e-4 * z[a] else 0
        lead = I[np.maximum.accumulate(np.where(j[I] == 0, np.arange(n), 0))]; rk = np.empty(n); o_ = np.lexsort((sz[I], np.maximum.accumulate(np.where(j[I] == 0, np.arange(n), 0)))); rk[I[o_]] = j[I]; w = 1 + 3e-4 * rk; P = M[:3, 3] + (P - M[:3, 3]) * w[:, None]; sz = sz * w
        x, y = M[:3, 0], M[:3, 1]; c, d = np.cos(ro)[:, None], np.sin(ro)[:, None]; X, Y = (x * c + y * d) * (sz * st)[:, None], (y * c - x * d) * sz[:, None]; co = np.stack([P - X - Y, P + X - Y, P + X + Y, P - X + Y], 1).reshape(-1, 3); me = poly('cards', co, np.arange(4 * n).reshape(-1, 4), smooth=False); me.uv_layers.new(name='uv').data.foreach_set('uv', np.tile([0, 0, 1, 0, 1, 1, 0, 1], n).astype(F4)); e = lambda q: np.repeat(q, 4, 0); attr(me, 'col', 'FLOAT_COLOR', 'POINT', np.c_[e(C), np.ones(4 * n)]); [attr(me, k, 'FLOAT', 'POINT', e(q)) for k, q in (('en', al), ('ty', ty), ('sd', sd))]; attr(me, 'vel', 'FLOAT_VECTOR', 'POINT', e(V)); me.materials.append(s.m); o = link(bpy.data.objects.new('cards', me)); mod(o, velgroup()); nothing(o, cam=True, diffuse=False, glossy=False, volume_scatter=False); return s.sh.add(o)
class Lightning:
    def __init__(s, sh, rig): s.sh, s.rig = sh, rig; t = NT('bolt'); s.e = t.n('Emission', {'Color': (.62, .70, 1.), 'Strength': 60.}); s.m = t.done(s.e.outputs[0])
    def frame(s, fr, c):
        for i in range(6): s.rig.l.get(f'bolt{i}') and setattr(s.rig.l[f'bolt{i}'], 'hide_render', True)
        for i, b in enumerate(fr['bolts']):
            p = s.sh.sa(b['p']).reshape(9, 48, 2, 3)[:, :, 0].astype(np.float64); X = s.sh.pts(p.reshape(-1, 3)).reshape(9, 48, 3); L = np.linalg.norm(np.diff(X, axis=1), axis=2).sum(1); ok = (L > 1) & (np.abs(p).max((1, 2)) > 1e-3); X = X[ok]
            if not len(X) or b['al'] < .01: continue
            cu = bpy.data.hair_curves.new('bolt'); cu.add_curves([48] * len(X)); cu.attributes['position'].data.foreach_set('vector', X.astype(F4).ravel()); w = np.where(np.arange(9)[ok] == 0, 1., .42)[:, None] * np.linspace(1, .35, 48)[None] * b['w'] * .035; (cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', np.broadcast_to(w, (len(X), 48)).astype(F4).ravel()); cu.materials.append(s.m); s.e.inputs['Strength'].default_value = 90 * b['al'] * c['bolt']; o = s.sh.add(link(bpy.data.objects.new('bolt', cu))); q = X[0]; mid = q[len(q) // 2]; cam = s.sh.camM[:3, 3]; d = np.linalg.norm(mid - cam); s.rig.point(f'bolt{i}', mid, b['al'] * c['bolt_light'] * d * d * 30, (.62, .70, 1.), d * .03)
def rings(sh, fr, gain=1.):
    for r in fr['rings']:
        if r['al'] < .004: continue
        n, m = 256, 10; a, v = np.meshgrid(np.arange(n) / n * 2 * np.pi, np.linspace(0, 1, m), indexing='ij'); k = r['R'] * (1 + .1 * v * v); L = np.stack([np.cos(a) * k, v * r['H'], np.sin(a) * k], -1).reshape(-1, 3); M = m4(r['M']); X = sh.pts(L @ M[:3, :3].T + M[:3, 3]); i = np.arange(n)[:, None] * m + np.arange(m - 1)[None]; j = (np.arange(n)[:, None] + 1) % n * m + np.arange(m - 1)[None]; me = poly('ring', X, np.stack([i, j, j + 1, i + 1], -1).reshape(-1, 4)); attr(me, 'ra', 'FLOAT_VECTOR', 'POINT', np.stack([np.cos(a), np.sin(a), v], -1).reshape(-1, 3)); g = bpy.data.materials.get('ring') or ringmat(); me.materials.append(g); o = link(bpy.data.objects.new('ring', me)); o['al'] = float(r['al'] * gain); o.color = (*[c * r['al'] * gain for c in r['col']], 1); nothing(o, cam=True, glossy=True); sh.add(o)
def ringmat():
    t = NT('ring'); v = t.attr('ra', 'Vector'); h = t.n('SeparateXYZ', {0: v}).outputs[2]; st = t.n('TexNoise', {'Vector': t.n('Mapping', {'Vector': v, 'Scale': (26., 26., .8)}).outputs[0], 'Scale': 1.6, 'Detail': 5.}).outputs[0]; k = t.math('ADD', t.math('MULTIPLY', t.math('POWER', t.math('SUBTRACT', 1., h), 2.4), t.ramp(st, .40, .75, 0., 1.3)), t.math('MULTIPLY', t.math('POWER', 2.718, t.math('MULTIPLY', h, -20.)), 1.4)); e = t.n('Emission', {'Color': t.n('ObjectInfo').outputs['Color'], 'Strength': k}); m = t.done(t.n('AddShader', {0: e.outputs[0], 1: t.n('BsdfTransparent').outputs[0]}).outputs[0]); m.name = 'ring'; return m
# ------------------------------------------------------------------------------------------------ lens, grade
class Lens:
    """bloom, anamorphic streak, vignette, fringe, colour balance, flash and fade – after the render, before the film curve"""
    def __init__(s, sc):
        g = s.g = bpy.data.node_groups.new('lens', 'CompositorNodeTree'); sc.compositing_node_group = g; g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); N = g.nodes.new; L = g.links.new; rl = N('CompositorNodeRLayers'); b = s.b = N('CompositorNodeGlare'); b.inputs['Type'].default_value = 'Bloom'; b.inputs['Quality'].default_value = 'High'; b.inputs['Threshold'].default_value = 1.; b.inputs['Smoothness'].default_value = .5; b.inputs['Maximum'].default_value = 30.; b.inputs['Size'].default_value = .62; L(rl.outputs['Image'], b.inputs['Image'])
        k = s.k = N('CompositorNodeGlare'); k.inputs['Type'].default_value = 'Streaks'; k.inputs['Quality'].default_value = 'High'; k.inputs['Threshold'].default_value = 6.; k.inputs['Maximum'].default_value = 60.; k.inputs['Streaks'].default_value = 2; k.inputs['Streaks Angle'].default_value = 0.; k.inputs['Iterations'].default_value = 4; k.inputs['Fade'].default_value = .93; k.inputs['Color Modulation'].default_value = .12; k.inputs['Tint'].default_value = (1., .72, .42, 1); L(b.outputs['Image'], k.inputs['Image'])
        c = s.c = N('CompositorNodeColorBalance'); L(k.outputs['Image'], c.inputs['Image']); hs = s.hs = N('CompositorNodeHueSat'); L(c.outputs['Image'], hs.inputs['Image']); d = s.d = N('CompositorNodeLensdist'); L(hs.outputs['Image'], d.inputs['Image']); d.inputs['Fit'].default_value = True
        e = N('CompositorNodeEllipseMask'); e.inputs['Size'].default_value = (.92, .92); bl = N('CompositorNodeBlur'); bl.inputs['Size'].default_value = (sc.render.resolution_x * .26,) * 2; L(e.outputs[0], bl.inputs['Image']); s.v = v = N('ShaderNodeMix'); v.data_type = 'RGBA'; v.blend_type = 'MULTIPLY'; v.inputs[0].default_value = .4; L(d.outputs[0], v.inputs[6]); L(bl.outputs[0], v.inputs[7])
        s.f = f = N('ShaderNodeMix'); f.data_type = 'RGBA'; f.blend_type = 'ADD'; f.inputs[0].default_value = 1.; f.inputs[7].default_value = (0, 0, 0, 1)
        m = s.fm = N('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; m.inputs[0].default_value = 1.; m.inputs[7].default_value = (1, 1, 1, 1); L(v.outputs[2], m.inputs[6]); L(m.outputs[2], f.inputs[6])          # a flash is light: the picture itself flares up, with a hot heart that falls off to the edges
        e2 = s.fe = N('CompositorNodeEllipseMask'); e2.inputs['Size'].default_value = (.42, .50); b2 = N('CompositorNodeBlur'); b2.inputs['Size'].default_value = (sc.render.resolution_x * .36,) * 2; L(e2.outputs[0], b2.inputs['Image']); q = s.fg = N('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = 'MULTIPLY'; q.inputs[0].default_value = 1.; q.inputs[7].default_value = (0, 0, 0, 1); L(b2.outputs[0], q.inputs[6]); L(q.outputs[2], f.inputs[7]); s.x = x = N('CompositorNodeExposure'); L(f.outputs[2], x.inputs['Image']); o = N('NodeGroupOutput'); L(x.outputs[0], o.inputs[0]); sc.render.compositor_device = 'GPU'; sc.render.use_compositing = True
    def set(s, fr, c):
        p = fr['post']; bb = p.get('bloomBoost', 1); s.b.inputs['Strength'].default_value = min(c['bloom'] * bb, 1.); s.k.inputs['Strength'].default_value = min(c['streak'] * bb, 1.); s.v.inputs[0].default_value = c['vignette']; s.d.inputs['Dispersion'].default_value = c['fringe'] + p.get('caBoost', 0) * .02; f = p['flash']; A = f[3] * c['flash']; hot = (f[0], f[1] * (1 - .46 * (1 - f[2])), f[2] ** 1.35) if f[0] > f[2] else f[:3]; s.fm.inputs[7].default_value = (*[1 + c['flash_x'] * A * v for v in f[:3]], 1); s.fg.inputs[7].default_value = (*[v * A * c['flash_g'] for v in hot], 1); s.x.inputs['Exposure'].default_value = math.log2(max(1. if c['nofade'] else p['fade'], 1e-4)); s.hs.inputs['Saturation'].default_value = c['sat']; g = s.c.inputs
        i = {k: [q for q in g if q.name == k and q.type == 'RGBA'][0] for k in ('Lift', 'Gamma', 'Gain')}; i['Lift'].default_value = (*c['lift'], 1); i['Gamma'].default_value = (*c['gamma'], 1); i['Gain'].default_value = (*c['gain'], 1)
DEF = dict(nofade=0, shutter=.5, faceK=1.3, eyeK=0., sky=.10, dust=1.8, disc=.35, cirrus=.8, cir_warm=(9., 4.6, 1.9), cir_cool=(2.6, 2.3, 2.9), sunK=1., sun_ang=.8, heroK=1., keyK=1., rimK=1., rim2K=1., fillK=.25, jin=1, jin_free=0, jin_len=0, jin_r=.80, jin_px=2.3, jin_dens=13., jin_glow=.36, jin_add=0., jin_lit=(2.0, 1.44, .68), jin_mid=(1.0, .47, .10), jin_shade=(.17, .050, .012), jin_shadow=.55, jin_fill=.30, jin_rel=.45, jin_var=1., jin_soft=.55, jin_bend=.8, jin_streak=2., jin_age=1., jin_wisp=.42, jin_amp=.86, jin_per=4.4, jin_stretch=1., jin_n=1100, embers=1., petals=1., glow=1., puff=.5, ring=1., bolt=1., bolt_light=1., bloom=.10, streak=.05, vignette=.45, fringe=.002, flash=1.5, flash_x=2.6, flash_g=1.9, sat=1., lift=(1, 1, 1), gamma=(1, 1, 1), gain=(1, 1, 1), ev=0., wb=6500)
EMB = ('motes', 'slipE', 'burE', 'spark', 'spark2', 'breath', 'rain'); PET = ('petals', 'slipP', 'burP'); MIST = ('slipM', 'burM', 'breathM')
