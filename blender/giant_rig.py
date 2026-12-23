"""Assembles the sculpted giant on the exported skeleton and animates face, hands, hair and silk"""
from fx import *; import giant_head as GH, giant_mats as GM, giant_pose as GP
from giant_gen import hand_bones
HS = 2.40; SH = 1.08; PIV = np.array((0, -2.95, -1.15))
FB = {-1: [60, 62, 63, 64, 65, 66, 68, 69, 70, 72, 73, 74, 75, 76, 77, 78], 1: [92, 94, 95, 96, 97, 98, 100, 101, 102, 104, 105, 106, 107, 108, 109, 110]}
def T4(v): M = np.eye(4); M[:3, 3] = v; return M
def S4(a, b=None, c=None): return np.diag([a, a if b is None else b, a if c is None else c, 1.])
def normed(M, s=100.): M = M.copy(); M[:3, :3] *= s / np.linalg.norm(M[:3, :3], axis=0); return M
def dat(nm): return dict(np.load(f'{ROOT}/out/bl/gia_{nm}.npz'))
def ob(nm, P, Q, mat, d=None, rest=None): me = poly(nm, P, Q); me.materials.append(mat); d is not None and GM.attrs(me, d, rest); return link(bpy.data.objects.new(nm, me))
# ---------------------------------------------------------------- hair
class Hair:
    """locks: p root, d direction, n normal, len, r radius, m strands, curl amplitude / frequency, wind and gravity weight; all in the space of one bone"""
    def __init__(s, nm, L, mat, K=22, seed=1, rad=.0042, tip=.25, fly=.05):
        g = np.random.default_rng(seed); s.nm, s.K = nm, K; n = len(L); A = lambda k: np.array([l[k] for l in L], F4); s.p, s.d = A('p'), A('d'); s.len, s.r, s.ca, s.cf, s.w, s.g = [A(k)[:, None] for k in ('len', 'r', 'ca', 'cf', 'w', 'g')]; m = np.array([l['m'] for l in L]); s.i = np.repeat(np.arange(n), m); N = len(s.i); s.ph = g.uniform(0, 6.28, (n, 1)).astype(F4); s.hand = np.where(g.random((n, 1)) < .5, -1, 1); a = g.uniform(0, 6.283, N); q = np.sqrt(g.random(N)); s.o = np.stack([q * np.cos(a), q * np.sin(a)], 1).astype(F4); s.lv = g.uniform(.62, 1.02, N).astype(F4) ** .7; s.fly = np.where(g.random(N) < fly, g.uniform(1.3, 2.6, N), 1.).astype(F4); s.wo = g.normal(0, 1, (N, 4)).astype(F4); s.roots = None; nw = 13; s.wi = wi = np.minimum((g.random(N) ** 1.25 * nw).astype(int), nw - 1); wk = s.i * nw + wi; a = g.uniform(0, 6.283, n * nw); q = np.sqrt(g.random(n * nw)); s.wc = np.stack([q * np.cos(a), q * np.sin(a)], 1).astype(F4)[wk]; s.wl = (g.uniform(.50, 1.08, n * nw).astype(F4) ** .8)[wk]; s.wr = g.uniform(.17, .40, n * nw).astype(F4)[wk]; s.wp = g.uniform(0, 6.28, (n * nw, 4)).astype(F4)[wk]; s.ws = g.uniform(.5, 1.9, n * nw).astype(F4)[wk]; wv_ = g.random(n * nw)[wk]; hc = bpy.data.hair_curves.new(nm); hc.add_curves([K] * N); t = np.linspace(0, 1, K); hc.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', (np.tile(rad * (1 - (1 - tip) * t ** 2), N) * np.repeat(g.uniform(.6, 1.3, N), K)).astype(F4)); hc.attributes.new('hr', 'FLOAT', 'CURVE').data.foreach_set('value', np.clip(g.random(N) * .42 + .42 * wv_ + .16 * g.random(n)[s.i], 0, 1).astype(F4)); hc.materials.append(mat); s.hc = hc; s.o_ = link(bpy.data.objects.new(nm, hc))
    def pose(s, wind, t, root=None, down=(0, -1, 0)):
        """wind and down: vectors in bone space"""
        K = s.K; u = np.linspace(0, 1, K, dtype=F4)[None]; p = (s.p if root is None else root)[:, None] + 0.; dn = np.asarray(down, F4); wn = np.asarray(wind, F4); W = np.linalg.norm(wn); gust = 1 + .35 * np.sin(t * .9 + s.ph * 1.) + .2 * np.sin(t * 2.1 + s.ph * 2.3 - u * 3); f = 1 - np.exp(-3.2 * u); d = s.d[:, None] * (np.exp(-2.6 * u) * 1.15)[..., None] + dn * (s.g * f)[..., None] + wn * (s.w * f * gust)[..., None]; d /= np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-6); up = np.where(np.abs(d[..., 1:2]) < .92, np.array([0, 1, 0], F4), np.array([1, 0, 0], F4)); e1 = np.cross(up, d); e1 /= np.maximum(np.linalg.norm(e1, axis=-1, keepdims=True), 1e-6); e2 = np.cross(d, e1); a = s.hand * (s.cf * 6.283 * u) + s.ph - t * .8 * np.minimum(W, 1.2); am = s.ca * u ** .6 * 6.283 * s.cf / 1.; d2 = d + e1 * (am * np.cos(a))[..., None] + e2 * (am * .65 * np.sin(a))[..., None]; d2 /= np.linalg.norm(d2, axis=-1, keepdims=True); st = d2 * (s.len / (K - 1))[..., None]; C = np.concatenate([p, p + np.cumsum(st[:, :-1], 1)], 1); D = np.gradient(C, axis=1); D /= np.maximum(np.linalg.norm(D, axis=-1, keepdims=True), 1e-6); up = np.where(np.abs(D[..., 1:2]) < .92, np.array([0, 1, 0], F4), np.array([1, 0, 0], F4)); e1 = np.cross(up, D); e1 /= np.maximum(np.linalg.norm(e1, axis=-1, keepdims=True), 1e-6); e2 = np.cross(D, e1)
        i = s.i; wide = getattr(s, 'wide', False); q = u * (s.lv if wide else s.wl * (.86 + .14 * s.lv))[:, None]; x = q * (K - 1); j = np.minimum(x.astype(np.int32), K - 2); fr = (x - j)[..., None]; I = i[:, None]; c = C[I, j] * (1 - fr) + C[I, j + 1] * fr; f1 = e1[I, j]; f2 = e2[I, j]; pr = s.r[i] * ((.45 + 2.1 * q) if getattr(s, 'wide', False) else (1 - q ** 1.4 * .93) * (1 + .55 * np.sin(np.pi * np.minimum(q * 1.5, 1))) * .9) * (1 + (s.fly[:, None] - 1) * q); wv = (.30 * np.sin(q * 11 + s.wo[:, :1] * 3) + .16 * np.sin(q * 27 + s.wo[:, 3:4] * 5)) * q; tw = q * 1.6 * s.hand[i]; ox, oy = s.o[:, :1] + wv * s.wo[:, 1:2], s.o[:, 1:] + wv * s.wo[:, 2:3]
        if not wide:
            v = u; rr = s.r[i]; op = (.62 + (.55 + .95 * s.ws[:, None]) * v ** 1.3) * (1 - .25 * v ** 3); wy = .55 * v ** 1.2; gx, gy = np.sin(v * (5.5 + 2 * s.ws[:, None]) + s.wp[:, :1] - t * 1.7), np.sin(v * (4.6 + 2 * s.ws[:, None]) + s.wp[:, 1:2] - t * 1.4); tp = s.wr[:, None] * (1.15 - v ** 1.8 * 1.02) * (1 + (s.fly[:, None] - 1) * 1.7 * v); hx, hy = s.o[:, :1] + 1.5 * wv * s.wo[:, 1:2], s.o[:, 1:] + 1.5 * wv * s.wo[:, 2:3]; ox = s.wc[:, :1] * op + gx * wy * .55 + hx * tp; oy = s.wc[:, 1:] * op + gy * wy * .55 + hy * tp; pr = rr * np.minimum(1, .55 + 3 * v)
        P = c + f1 * ((ox * np.cos(tw) - oy * np.sin(tw)) * pr)[..., None] + f2 * ((ox * np.sin(tw) + oy * np.cos(tw)) * pr)[..., None]; s.hc.position_data.foreach_set('vector', P.astype(F4).ravel()); s.hc.update_tag(); return P
def lock(p, d, ln, r, m, ca=.05, cf=1., w=.5, g=.6): d = np.asarray(d, float); return dict(p=np.asarray(p, float), d=d / np.linalg.norm(d), len=ln, r=r, m=int(m), ca=ca, cf=cf, w=w, g=g)
def headhair(hd, dens=1.):
    """guide locks rooted on the sculpted skin (head units); returns dict name -> (locks, root vertex ids)"""
    P, N = hd['P'], hd['N']; g = np.random.default_rng(12); x, y, z = P.T; ax = np.abs(x); dl, up, c = GH.lipline(np.minimum(ax, .8), y); near = lambda q: int(np.argmin(((P - np.asarray(q)) ** 2).sum(1))); out = {}
    def scatter(m, n, sep): I = np.nonzero(m)[0]; J = []; [J.append(i) for i in g.permutation(I)[:40000] if len(J) < n and (not J or ((P[J] - P[i]) ** 2).sum(1).min() > sep * sep)]; return J
    ok = N[:, 2] > -.35; chin = ok & (y < -.985) & (y > -1.40) & (z > .30) & (ax < .55) & (dl > .13); jw = ok & (y < -.62) & (y > -1.25) & (ax > .50) & (z > -.02) & (z < .72); L, R = [], []
    for i in scatter(chin, 34, .115): q = P[i]; k = np.exp(-(q[0] / .24) ** 2); L.append(lock(q - N[i] * .02, N[i] * .8 + (q[0] * .5, -.75, .35), g.uniform(1.55, 2.3) + 1.15 * k, .105, 330 * dens, g.uniform(.030, .055), g.uniform(1.1, 2.2), g.uniform(.45, .8), g.uniform(.55, .85))); R.append(i)
    for i in scatter(jw, 40, .125): q = P[i]; s_ = np.sign(q[0]); L.append(lock(q - N[i] * .02, N[i] * .7 + (s_ * .35, -.6, .10), g.uniform(1.0, 1.9), .095, 270 * dens, g.uniform(.035, .065), g.uniform(1.2, 2.2), g.uniform(.4, .75), g.uniform(.45, .7))); R.append(i)
    out['beard'] = (L, R); L, R = [], []
    for sg in (1, -1):
        for (qx, qy, qz), ln, r, ca in (((.10, -.415, 1.30), 2.7, .070, .030), ((.17, -.42, 1.27), 2.5, .075, .035), ((.25, -.425, 1.22), 2.1, .070, .045), ((.33, -.45, 1.17), 1.6, .062, .055), ((.41, -.52, 1.10), 1.2, .055, .06)): i = near((sg * qx, qy, qz)); L.append(lock(P[i] - N[i] * .02, N[i] * .55 + (sg * .95, -.12, .25), ln, r, 420 * dens, ca, 1.15, .55, .42)); R.append(i)
    out['stache'] = (L, R); L, R = [], []
    for sg in (1, -1):
        for f in np.linspace(0, 1, 13):
            q = np.array([np.interp(f, (0, .3, .6, 1), v) for v in ((.115, .30, .52, .76), (.245, .345, .500, .650), (1.17, 1.14, .98, .62))]); q[0] *= sg
            for dy, ln, r in ((-.02, .50, .040), (.065, .62, .046), (.14, .46, .036)): i = near(q + (0, dy, 0) + g.normal(0, .012, 3)); L.append(lock(P[i] - N[i] * .01, N[i] * .45 + (sg * (.55 + .5 * f), .55 + .5 * f - .5 * dy, .05), ln * (.62 + .75 * f), r, 170 * dens, .028, .9, .16, -.28)); R.append(i)
    out['brow'] = (L, R); L, R = [], []
    for j in range(64): a = g.uniform(1.35, 2 * np.pi - 1.35); r = 1.02 + .1 * g.random(); q = np.array((r * np.sin(a), g.uniform(-.75, .15), r * np.cos(a) - .05)); L.append(lock(q, (np.sin(a) * .8, -.35, np.cos(a) * .6 - .3), g.uniform(2.6, 4.6), .15, 380 * dens, g.uniform(.03, .06), g.uniform(1.0, 2.), g.uniform(.8, 1.3), g.uniform(.35, .65))); R.append(-1)
    out['mane'] = (L, R); return out
# ---------------------------------------------------------------- the giant
class Giant:
    dt = .5 / 24
    def __init__(s, sh, H, opt):
        T0 = time.time(); s.sh = sh; hq = float(opt.get('hair', 1.9)); s.m = m = dict(metal=GM.armour(), jade=GM.jade(s=100 * HS * SH, scale=1.), hand=GM.jade('gia_jadeH', s=125., scale=.75), eye=GM.eye(), ivory=GM.ivory(s=192.), gum=GM.gum(s=192.), hair=GM.hair(), brow=GM.hair('gia_brow', (.022, .010, .006), (.17, .046, .014)), horse=GM.hair('gia_tassel', (.10, .008, .006), (.36, .030, .014), .4)); s.st = []; s.sway = float(opt.get('cloak', 1)) > 0; s.cl = None
        for nm, bone, mir, nrm in (('torso', 5, 0, 0), ('belt', 5, 0, 0), ('cloak', 5, 0, 0), ('skirt', 0, 0, 0), ('halo', 42, 0, 0), ('halberd', 111, 0, 0), ('pauldron', 79, 0, 0), ('pauldron', 47, 1, 0), ('upperarm', 86, 0, 1), ('upperarm', 54, 1, 1), ('forearm', 88, 0, 1), ('forearm', 56, 1, 1), ('temples', 79, 0, 0), ('temples', 47, 1, 0)):
            q = bpy.data.meshes.get('gia_' + nm)
            if q is None: d = dat(nm); o = ob('gia_' + nm, d['P'], d['Q'], m['metal'], d)
            else: o = link(bpy.data.objects.new('gia_' + nm + 'R', q))
            s.st.append((o, bone, mir, nrm))
        d = dat('helm'); s.helm = ob('gia_helm', d['P'], d['Q'], m['metal'], dict(d, P=d['P'] * HS * SH)); hd = s.hd = dat('head'); s.skinP = hd['P'] + hd['N'] * hd['dt'][:, None]; s.skin = ob('gia_skin', s.skinP, hd['Q'], m['jade'], hd); s.bits = {}
        for k in ('teethU', 'teethL', 'gumU', 'gumL', 'tongue', 'throat'): s.bits[k] = ob('gia_' + k, hd[k + 'P'], hd[k + 'Q'], m['ivory' if 'teeth' in k else 'gum'], dict(P=hd[k + 'P']))
        u, v = np.meshgrid(np.linspace(0, np.pi, 48), np.arange(96) / 96 * 2 * np.pi, indexing='ij'); S = np.stack([np.sin(u) * np.cos(v), np.sin(u) * np.sin(v), np.cos(u)], -1).reshape(-1, 3); i = np.arange(47)[:, None] * 96 + np.arange(96)[None]; j = np.arange(47)[:, None] * 96 + (np.arange(96)[None] + 1) % 96; q = np.stack([i, i + 96, j + 96, j], -1).reshape(-1, 4); s.eyes = [ob('gia_eye', S * GH.ER, q, m['eye'], dict(P=S)) for _ in (0, 1)]
        h = dat('hand'); s.h = h; s.hands = {}
        for sd in (1, -1): P = h['P'] * (sd, 1, 1); s.hands[sd] = (ob(f'gia_hand{sd}', P, h['Q'] if sd > 0 else h['Q'][:, ::-1], m['hand'], h), P.astype(np.float64), np.array([a for a, b, r in hand_bones(sd)], float))
        s.hair = {}
        if hq > 0:
            for nm, (L, R) in headhair(hd, hq * float(opt.get('hdens', 2.3))).items(): s.hair[nm] = (Hair('gia_' + nm, L, m['brow' if nm == 'brow' else 'hair'], K=26 if nm != 'brow' else 14, seed=len(nm), rad=.0017 if nm != 'mane' else .0028, fly=.34), np.array(R))
            g = np.random.default_rng(5); L = [lock((.42 * np.sin(a), 11.9, .42 * np.cos(a)), (np.sin(a) * .8, -.2, np.cos(a) * .8), g.uniform(3.4, 5.2), .30, 420 * hq, .03, g.uniform(.8, 1.6), g.uniform(.7, 1.1), g.uniform(.6, .9)) for a in np.linspace(0, 6.28, 17)[:-1]]; s.tassel = Hair('gia_tassel', L, m['horse'], K=22, seed=9, rad=.012)
        s.rib = None; s.posek = None; print('giant assets', round(time.time() - T0, 1), 's', flush=True)
    def objs(s): return [o for o, *_ in s.st] + [s.helm, s.skin, *s.bits.values(), *s.eyes, *[h[0] for h in s.hands.values()], *[h[0].o_ for h in s.hair.values()], *([s.tassel.o_] if s.hair else []), *([s.rib] if s.rib else [])]
    def bones(s):
        sh = s.sh; A, B = sh.fr['sub']; MA, MB = [sh.sa(q['M']).reshape(-1, 4, 4).transpose(0, 2, 1) for q in (A, B)]; ia, ib = [{i: k for k, i in enumerate(q['ob'])} for q in (A, B)]; t = sh.fr['t']; a = GP.edit(lambda i: np.array(MA[ia[i]], np.float64), t, sh.k); b = GP.edit(lambda i: np.array(MB[ib[i]], np.float64), t + s.dt, sh.k); return lambda i: (a(i), b(i))
    # his face, keys on film time (tau). asleep in the cloud, wakes (32.2), "halt!" (32.7), bored by the little one (33.7), annoyed (34.7), winds up (35.3), the blow lands (39.40), "what?" as the monkeys burst out of the cut (39.72), roars (40.25), strains at the glaive the clones sit on (40.7), looks up at the drummer on his crown with raised brows (41.2), swats (41.5), a tickle on the nose: brows up, eyes crossed and round (42.14), breath in with the eyes pressed shut (42.32-42.47), sneezes (42.51), helpless (42.7)
    FACE = dict(
        browIn=[[32.4, .030], [32.75, -.045], [33.3, -.040], [33.7, .075], [34.3, .080], [34.75, -.042], [35.3, -.055], [39.2, -.050], [39.40, -.060], [39.52, -.055], [39.74, .200], [39.95, .185], [40.25, -.055], [41.10, -.055], [41.20, .095], [41.36, .080], [41.50, -.050], [41.9, -.030], [42.05, -.02], [42.16, .170], [42.28, .185], [42.42, .215], [42.50, -.060], [42.62, -.050], [42.78, .200], [43., .190]],
        browL=[[32.4, 0.], [32.7, .025], [33.3, .030], [33.75, .180], [34.3, .170], [34.8, .030], [35.4, .035], [39.5, .035], [39.74, .160], [39.95, .150], [40.25, .045], [41.10, .045], [41.20, .150], [41.36, .130], [41.50, .045], [41.9, .035], [42.16, .120], [42.42, .165], [42.51, -.035], [42.62, -.02], [42.78, .160]],
        browR=[[32.4, 0.], [32.7, .025], [33.3, .020], [33.75, -.045], [34.3, -.040], [34.8, .024], [35.4, .035], [39.5, .035], [39.78, .150], [39.95, .145], [40.25, .045], [41.10, .045], [41.22, .110], [41.36, .100], [41.50, .045], [41.9, .035], [42.18, .020], [42.42, .150], [42.51, -.035], [42.62, -.02], [42.80, .165]],
        snarl=[[32.45, .03], [32.72, .60], [33.3, .50], [33.7, .10], [34.35, .14], [35.0, .55], [35.45, .75], [39.1, .75], [39.36, 1.], [39.52, .90], [39.74, .18], [39.95, .20], [40.25, .95], [40.7, 1.], [40.95, .85], [41.20, .35], [41.38, .40], [41.55, .75], [41.85, .60], [42.12, .15], [42.28, .30], [42.44, .95], [42.52, 1.], [42.65, .60], [42.8, .20], [43., .28]],
        wide=[[32.5, 0.], [32.75, .32], [33.3, .28], [33.65, 0.], [35.0, 0.], [35.35, .12], [39.5, .12], [39.72, .85], [39.95, .75], [40.25, .35], [40.58, .30], [40.72, .05], [40.88, .30], [41.10, .30], [41.20, .70], [41.36, .60], [41.50, .32], [41.8, .30], [42.02, .20], [42.14, .95], [42.30, .90], [42.38, .20], [42.46, 0.], [42.62, .1], [42.78, .90], [43., .95]],
        squint=[[32.4, .15], [33.5, .12], [34.2, .22], [34.8, .60], [35.35, .34], [39.1, .34], [39.38, .70], [39.52, .60], [39.72, 0.], [40.0, 0.], [40.3, .30], [40.56, .30], [40.72, .70], [40.86, .30], [41.10, .28], [41.20, .05], [41.36, .05], [41.50, .30], [41.85, .25], [42.12, 0.], [42.30, 0.], [42.44, .85], [42.56, .9], [42.76, 0.]],
        lids=[[32.12, 1.], [32.45, .46], [32.72, .02], [33.3, .06], [33.66, .36], [34.3, .38], [34.7, .14], [35.1, 0.]],
        cheek=[[32.4, .10], [32.75, .50], [33.3, .45], [33.7, .10], [34.4, .16], [35.2, .60], [39.2, .60], [39.40, .95], [39.55, .80], [39.76, .10], [40.25, .80], [41.8, .65], [42.12, .20], [42.30, .35], [42.46, 1.], [42.58, 1.], [42.8, .10]],
        corner=[[32.4, .45], [32.75, .05], [33.3, .10], [33.75, .90], [34.35, .95], [35.1, .35], [39.2, .35], [39.40, -.45], [39.55, -.40], [39.76, .15], [40.25, -.50], [41.3, -.40], [42.12, .35], [42.44, -.20], [42.8, .32]],
        shut=[[32.4, .085], [32.65, 0.], [33.3, 0.], [33.65, .085], [34.4, .085], [34.8, 0.], [42.02, 0.], [42.14, .05], [42.28, .03], [42.36, 0.]],
        wideM=[[39.2, 0.], [39.40, .55], [39.55, .45], [39.76, -.10], [40.25, .60], [41.3, .50], [42.12, -.15], [42.30, -.05], [42.46, .50], [42.53, -.20], [42.8, -.22]])
    # blinks: moment, how long until shut, until open again (a head that size blinks slowly), left, right
    BLINK = ((33.95, .12, .30, 1, 1), (37.3, .14, .30, 1, 1), (39.62, .05, .10, 1, 1), (40.78, .05, .11, 1, 1), (41.52, .05, .10, 1, 1), (42.06, .04, .06, 1, 1), (42.47, .09, .24, 1, 1), (42.86, .04, .08, 1, 1))
    def face(s, t, k):
        """film time -> pose"""
        def q(n):
            K = Giant.FACE[n]; X = np.array([a[0] for a in K]); V = np.array([a[1] for a in K])
            if t <= X[0]: return float(V[0])
            if t >= X[-1]: return float(V[-1])
            d = np.diff(V) / np.diff(X); m = np.r_[0, [0. if a * b <= 0 else np.sign(a) * min(abs(a + b) / 2, 3 * min(abs(a), abs(b))) for a, b in zip(d[:-1], d[1:])], 0]; i = int(np.searchsorted(X, t, 'right')) - 1; h = X[i + 1] - X[i]; u = (t - X[i]) / h
            return float((2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h * m[i] + (3 * u * u - 2 * u ** 3) * V[i + 1] + (u ** 3 - u * u) * h * m[i + 1])
        lid = q('lids'); bl = [lid, lid]
        for a, c, o, l, r in Giant.BLINK:
            w = float(ss(a - c, a, t) * (1 - ss(a, a + o, t)))
            for j, x in enumerate((l, r)): bl[j] = max(bl[j], lid + (1 - lid) * w * x)
        tw = lambda f, p: np.sin(t * f + p); roar = float(ss(32.35, 32.6, t) * ss(33.5, 33.2, t)); bi = q('browIn'); wd = q('wide'); f2 = float(ss(42.55, 42.75, t)); f1 = max(float(ss(39.28, 39.38, t) * ss(39.66, 39.54, t)), float(ss(40.0, 40.25, t) * ss(42.10, 41.95, t)), float(ss(42.34, 42.45, t) * ss(42.52, 42.49, t)))
        return dict(jaw=.42 * k - q('shut') + .05 * roar + .22 * f1 * min(1., k * 1.6) + .10 * f2 + .012 * tw(2.1, 0), snarl=q('snarl'), browIn=(bi + .004 * tw(1.3, 1), bi - .004 + .004 * tw(1.7, 2)), browOut=(q('browL'), q('browR')), wide=wd, squint=q('squint'), blinkL=bl[0], blinkR=bl[1], cheek=q('cheek'), corner=q('corner'), wideM=q('wideM'))
    def cloak(s, o, t, X, Y, wind):
        """hangs, trails and ripples (giant_pose.drape); cloak=0 leaves it stiff"""
        if s.cl is None: s.cl = np.empty(len(o.data.vertices) * 3, F4); o.data.vertices.foreach_get('co', s.cl); s.cl = s.cl.reshape(-1, 3).astype(float)
        h = np.array((0, -3., -5., 1.)); sh = s.sh; now = sh.fr['sub'][0]
        if getattr(s, 'hem', None) is None:                                 # path of the hem's hinge through the whole shot
            q = [r['sub'][0] for r in sh.frames]; T = np.array([a['story'] for a in q]); H = np.array([(np.array(sh.sa(a['M']).reshape(-1, 4, 4)[a['ob'].index(5)].T, float) @ h)[:3] for a in q]); i = np.argsort(T, kind='stable'); s.hem = T[i], H[i]
        m = float(np.linalg.norm(X[:3, 0])); R = X[:3, :3] / np.linalg.norm(X[:3, :3], axis=0); lag = R.T @ (GP.trail(*s.hem, now['story']) - (X @ h)[:3]) / m
        p = GP.drape(s.cl, R, lag, R.T @ np.asarray(wind, float), t); s.clp = p; o.data.vertices.foreach_set('co', p.astype(F4).ravel()); o.data.update()
    def frame(s, t, wind=(.75, .10, -.30), c=None):
        """t: film seconds; wind in film axes"""
        sh = s.sh; b = s.bones(); W, W2 = sh.W, sh.W2; wind = np.asarray(wind, float); T = [time.time()]; tick = lambda: T.append(time.time())
        for o, bone, mir, nrm in s.st:
            X, Y = b(bone); X, Y = (normed(X), normed(Y)) if nrm else (X, Y); D = S4(-1, 1, 1) if mir else np.eye(4); key(o, W @ X @ D, W2 @ Y @ D)
            if bone == 111: s.halM = X
            if o.name == 'gia_cloak' and s.sway: s.cloak(o, t, X, Y, wind)
        tick(); X, Y = b(32); HL = T4(PIV) @ S4(SH) @ T4(-PIV) @ S4(HS); hm = (X @ HL, Y @ HL); s.hm = hm; J = b(29)[0]; R = np.linalg.inv(X) @ J; R = R[:3, :3] / np.linalg.norm(R[:3, :3], axis=0); ja = float(np.arctan2(R[2, 1], R[1, 1])); s.ja = ja; f = s.face(t, np.clip(abs(ja) / .42, 0, 1.2)); s.f = f; q = str(f); P = GH.pose(s.skinP, f); s.skin.data.vertices.foreach_set('co', P.ravel()); s.skin.data.update()
        for k, o in s.bits.items():
            if k in ('teethL', 'gumL', 'tongue'): p = GH.jaw(s.hd[k + 'P'], f['jaw']).astype(F4); o.data.vertices.foreach_set('co', p.ravel()); o.data.update()
            key(o, W @ hm[0], W2 @ hm[1])
        key(s.skin, W @ hm[0], W2 @ hm[1]); key(s.helm, W @ hm[0], W2 @ hm[1])
        for o, i, sg in zip(s.eyes, (38, 39), (-1, 1) if sh.k == 4 and __import__('giant_air').NEW34 else (1, -1)):      # bone 38 is the eye at -x: exchanged, the eyes drifted apart instead of crossing on his nose
            G = [np.linalg.inv(X0) @ b(i)[k] for k, X0 in enumerate((X, Y))]; E = []
            for k in (0, 1): r = G[k][:3, :3] / np.linalg.norm(G[k][:3, :3], axis=0); M = np.eye(4); M[:3, :3] = r; M[:3, 3] = (sg * GH.E[0], GH.E[1], GH.E[2]); E.append(hm[k] @ M)
            key(o, W @ E[0], W2 @ E[1])
        tick()
        for sd, (o, P0, J) in s.hands.items():
            ids = FB[sd]; M0 = b(ids[0]); inv = np.linalg.inv(M0[0]); out = np.zeros_like(P0); w = s.h['W']; s.chk = inv @ b(ids[1])[0]
            for k, i in enumerate(ids): Rl = np.eye(4) if k == 0 else inv @ b(i)[0]; p = P0 if k == 0 else (P0 - J[k]) @ Rl[:3, :3].T + Rl[:3, 3]; out += p * w[:, k:k + 1]
            o.data.vertices.foreach_set('co', out.astype(F4).ravel()); o.data.update(); key(o, W @ M0[0], W2 @ M0[1])
        tick()
        if s.hair:
            Ri = np.linalg.inv(hm[0][:3, :3]); un = lambda v: (lambda q: q / np.linalg.norm(q) * np.linalg.norm(v))(Ri @ v); wi, dn = un(wind), un(np.array((0, -1., 0)))
            for nm, (h, R) in s.hair.items(): root = None if R[0] < 0 else P[R] - s.hd['N'][R] * .02; h.pose(wi, t, root, dn); key(h.o_, W @ hm[0], W2 @ hm[1])
            X, Y = b(111); Ri = np.linalg.inv(X[:3, :3]); s.tassel.pose(un(wind), t, None, un(np.array((0, -1., 0)))); key(s.tassel.o_, W @ X, W2 @ Y)
        tick(); s.ribbons(t, b); tick(); print('note giant frame: keys %.1f face %.1f hands %.1f hair %.1f silk %.1f' % tuple(np.diff(T)), flush=True); return s
    def ribbons(s, t, b):
        """heavenly silk: an arch behind the halo, over both forearms, long tails in the wind (torso space)"""
        X, Y = b(5); Xi = np.linalg.inv(X); lo = lambda i, p: (Xi @ b(i)[0] @ np.array([*p, 1.]))[:3]; eL, eR = lo(88, (0, -.5, 0)), lo(56, (0, -.5, 0)); a = t * .55
        L = np.array([eL + (15, 9.5 + 1.2 * np.sin(a), -9), eL + (11.5, 3.5 + np.sin(a + .7), -7.5), eL + (7.5, -3.2 + .8 * np.sin(a + 1.4), -5), eL + (3.6, -5.2, -1.6), eL + (1.2, -1.6, .8), eL + (-.4, 1.9, .3), (7.2, 17.5, -4.6), (8.8, 24.5, -7.2), (5.2, 30.5, -8.2), (0, 32.4 + .5 * np.sin(a), -8.6), (-5.2, 30.5, -8.2), (-8.8, 24.5, -7.2), (-7.2, 17.5, -4.6), eR + (.4, 1.9, .3), eR + (-1.2, -1.6, .8), eR + (-2.4, -5.4, -1.6), eR + (-3.4, -10.2 + .8 * np.sin(a + 2), -4), eR + (-1.8, -15 + np.sin(a + 3), -6.5), eR + (1.5, -18.5, -8)], float)
        n, m = 900, 28; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1) ** .6)]; q = np.linspace(0, d[-1], n); i = np.clip(np.searchsorted(d, q, 'right') - 1, 0, len(L) - 2); G = np.gradient(L, d, axis=0, edge_order=1); h = (d[i + 1] - d[i])[:, None]; u = ((q - d[i])[:, None] / h); C = (2 * u ** 3 - 3 * u ** 2 + 1) * L[i] + (u ** 3 - 2 * u ** 2 + u) * h * G[i] + (-2 * u ** 3 + 3 * u ** 2) * L[i + 1] + (u ** 3 - u ** 2) * h * G[i + 1]
        D = np.gradient(C, axis=0); ar = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; D /= np.linalg.norm(D, axis=1, keepdims=True); B = np.cross(D, (0, .25, 1.)); B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-6); N = np.cross(B, D); tw = .75 * np.sin(ar * .16 + a * .6) + .35 * np.sin(ar * .41 - a); B2 = B * np.cos(tw)[:, None] + N * np.sin(tw)[:, None]; N2 = np.cross(B2, D); f = q / d[-1]; free = np.maximum(ss(.30, .0, f), ss(.70, 1., f)); C = C + N * (np.sin(ar * .55 - a * 2.2) * .8 * free + .25 * np.sin(ar * 1.1 - a * 3))[:, None] + B * (np.sin(ar * .36 - a * 1.7 + 1) * .5 * free)[:, None]; w = 1.05 * (.75 + .25 * np.sin(ar * .3 + 1)) * np.minimum(ss(0, .05, f), ss(1, .95, f)) ** .3; U = np.linspace(-1, 1, m); rip = .20 * np.sin(U[None] * 4.5 + ar[:, None] * .9 - a) + .12 * np.sin(U[None] * 9 + ar[:, None] * .5); V = C[:, None] + B2[:, None] * (U[None] * w[:, None])[..., None] + N2[:, None] * (rip * (.5 + .5 * free[:, None]))[..., None]
        if s.rib is None:
            i = np.arange(n * m).reshape(n, m); Q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); e = np.abs(U)[None] + 0 * ar[:, None]; import ornament as O; o = O.sample('scroll', ar[:, None] / 2.4 + 0 * e, U[None] * .5 + 0 * e); k = np.where((e > .90) | ((e > .60) & (e < .66)), 8, np.where((e < .60) & (o > .3), 8, 9)); s.rib = ob('gia_silk', V.reshape(-1, 3), Q, s.m['metal'], dict(P=np.stack([ar[:, None] + 0 * e, U[None] * w[:, None], 0 * e], -1).reshape(-1, 3), k=k.ravel(), cav=np.zeros(n * m)))
        else: s.rib.data.vertices.foreach_set('co', V.astype(F4).ravel()); s.rib.data.update()
        key(s.rib, s.sh.W @ X, s.sh.W2 @ Y)
