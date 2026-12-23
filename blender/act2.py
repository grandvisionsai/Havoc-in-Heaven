"""Heavenly Palace: film 12 - 29.5 s"""
from fx import *
import palace_mats as PM, palace_set as PS, palace_fx as PF, v3
# low sun per shot, (azimuth, elevation) in film axes: 0 = along the flight (-z), 90 = right (+x), 180 = behind; each was checked against every tower so that it reaches the subject
SUNS = {0: (114, 16), 1: (205, 17), 2: (75, 20), 3: (112, 18), 4: (32, 20), 5: (143, 16), 6: (58, 19)}
# shift of the cloud pattern per shot: searched so that no cumulus head stands in the flight path, before the sun or across the view, and no rock foot shows
SEA = {0: (3300., -1500.), 1: (-3450., -3600.), 2: (3300., -1600.), 3: (-2990., 2800.), 4: (-2990., -3400.), 5: (-2990., -1600.), 6: (-3450., 1600.)}
ONE = dict(sun=(90, 19), sea=(2080., -3600.))          # long take: one sun and one cloud sea for the whole flight
if v3.ON: SUNS = {k: ONE['sun'] for k in SUNS}; SEA = {k: ONE['sea'] for k in SEA}
def mixed(sh, D, d=0.):
    """value of a per-shot table; melts across the former cuts of the long take"""
    if not v3.ON: return D.get(shot(sh), d)
    return sum(float(D.get(6 if a == 3 else k, d)) * w for a, k, w in v3.seam(sh.act, sh.k, sh.fr['t']))
def sunv(k): a, e = (math.radians(q) for q in SUNS[k]); return np.array([math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)])
def material(sh, i, H): return PS.material(sh, i)
def skip(sh, r): return bool(sh.view) or PS.skip(sh, r)
def shot(sh): return 6 if sh.act == 3 else sh.k
AIRC = dict(dens=.00105, dens0=.000048, H=125., y0=80., gain=.92, max=.96, cool=(.27, .38, .58), mid=(.66, .58, .54), warm=(1.35, .74, .32), core=(1.6, 1.05, .55), low=(.34, .46, .74))      # low: at the foot the fog on the rocks has the colour of the shaded cloud sea, or its edge there looks torn off
AIRS = {0: dict(), 1: dict(dens=.0009), 2: dict(dens=.0016), 3: dict(), 4: dict(dens=.0012), 5: dict(dens=.0014), 6: dict(dens=.0009)}
LOOK = dict(sky=.165, dust=3.0, sky_el=math.radians(8.), sunK=1.45, sun_ang=.9, cirrus=.7, ev=.12, bloom=.12, streak=.03, vignette=.38, jin_glow=.20, jin_lit=(2.2, 1.40, .50), jin_mid=(1.12, .61, .15), jin_shade=(.32, .128, .030), gain=(1.03, 1., .95), lift=(1.0, .995, 1.01))
LOOKS = {1: dict(ev=.0, rimK=1.6, rim2K=1.5), 2: dict(ev=.08, rimK=1.35, rim2K=1.6), 3: dict(flash=.5), 4: dict(puff=0., flash=.7, ev=-.22, jin_lit=(2.2, 1.22, .34), jin_mid=(1.15, .56, .105)), 5: dict(puff=0., ev=-.05, jin_lit=(2.2, 1.24, .36), jin_mid=(1.15, .56, .105)), 6: dict(puff=0., flash=.35, glow=.45 if v3.ON else 1.)}                                                              # mist cards of the hurricane are replaced by palace_fx volumes
def setup(sh, H, opt):
    c = bpy.context.scene.cycles; c.transparent_max_bounces = 256; c.volume_biased = True; c.volume_step_rate = float(opt.get('vs', 2.2 if shot(sh) == 5 else 1.)); c.volume_max_steps = 128
    if float(opt.get('fast', 1)): c.volume_bounces = 1; c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 3; c.adaptive_threshold = float(opt.get('at', .035)); c.adaptive_min_samples = 12
    sh.view = opt.get('view'); PS.setup(sh, opt); sh.feet = feet() if sh.act == 2 and sh.k == 0 and 'low0' in opt and float(opt.get('foot', 1)) and not sh.view else {}; sh.smk = PF.Smoke(sh); sh.parts.thin = lambda k, a: sparks(sh, k, a)
    sh.sea = Sea(sh, opt.get('seaf', 'sea3'), n=int(opt.get('nsea', 1)), detail=float(opt.get('det', .45)), haze=(.50, .48, .50), hz=(1400, 13000), tight=True, lens=v3.ON) if float(opt.get('sea', 1)) and not sh.view else None; sh.sea and ambient(sh.sea)
    if sh.sea and v3.ON and not float(opt.get('heap', 0)): heap(sh.sea)      # the whole flight, so that nothing changes at a join
FEET = {'n1': (-195., -20., 60.), 'ar2': (-120., 40., 40.)}          # tower: rock gone below / whole above (film height), height of the waves of that border
def feet():
    """palace reveal (2:0, part of low0=1): the rock meshes end 211 m below the road, and in a trough of the cloud sea the sawn-off foot of the slim pillar hung in the open. For camera rays only the rock thins out towards its foot, so that the cloud behind takes over in its own colour; walls seen edge-on go first, the hollow inside is never seen, light and shadow stay. foot=0 switches it off"""
    R = {}
    for nm, (y0, y1, amp) in FEET.items():
        o = bpy.data.objects.get('R_' + nm)
        if o is None: continue
        m = o.data.materials[0].copy(); o.data.materials[0] = m; m.cycles.emission_sampling = 'NONE'; t = NT.__new__(NT); t.m, t.t = m, m.node_tree; M = t.math; t.out = [q for q in t.t.nodes if q.type == 'OUTPUT_MATERIAL'][0]; rock = t.out.inputs[0].links[0].from_socket; g = t.n('NewGeometry').outputs; P = t.n('TexCoord').outputs['Object']; w = t.n('Value'); w.outputs[0].default_value = 1.
        v = t.ramp(M('ADD', t.n('SeparateXYZ', {0: P}).outputs[1], M('MULTIPLY', M('SUBTRACT', t.noise(P, .013, 2., .5), .5), amp)), y0, y1); c = M('ABSOLUTE', t.n('VectorMath', {0: g['Normal'], 1: g['Incoming']}, operation='DOT_PRODUCT').outputs['Value']); v = M('MULTIPLY', M('MULTIPLY', v, M('SUBTRACT', 1., M('MULTIPLY', t.ramp(c, .55, 0.), M('SUBTRACT', 1., v)))), M('SUBTRACT', 1., g['Backfacing']))
        t.done(t.n('MixShader', {0: M('MULTIPLY', M('MULTIPLY', t.n('LightPath').outputs['Is Camera Ray'], w.outputs[0]), M('SUBTRACT', 1., v)), 1: rock, 2: t.n('BsdfTransparent').outputs[0]}).outputs[0]); R[nm] = w.outputs[0]
    return R
def sparks(sh, k, a):
    """gate (3:0): 30000 equal dots lay over hero and gate like pepper. From tau 28.15 on most of them burn out one after the other and the rest spreads over many brightnesses: a few bright ones before many faint ones give depth"""
    if k != 'burE' or shot(sh) != 6 or float(sh.opt.get('thin', 1)) <= 0: return 1.
    g = float(ss(28.15, 28.65, sh.fr['t'])); return ss(0, .1, a[:, 8] * .618 % 1 - .76 * g + .1) * (1 + g * (1.9 * (a[:, 8] * .7549 % 1) ** 4 - .75))
def ambient(sea, col=(.050, .066, .105)):
    """skylight gathered inside the cloud sea: two volume bounces leave its shaded side black"""
    t = sea.t; v = [n for n in t.t.nodes if n.type == 'PRINCIPLED_VOLUME'][0]; k = v.inputs['Emission Color']; e = k.links[0].from_socket; t.t.links.new(t.mix(1., e, col, 'ADD'), k)
def heap(sea, c=(-850., -1870.), r=(800., 1600.), y=(-80., 120.)):
    """plunge (2:0): three cumulus towers of the sea stood behind the cliffs left of the palace, in its shadow and so evenly grey that they read as a white hole. Inside an ellipse (film x, z; fades out to 1.3 r) everything above the deck (film y) is taken away, the cloud sea itself stays. heap=1 brings them back"""
    t = sea.t; a = [n for n in t.t.nodes if n.type == 'ATTRIBUTE' and n.attribute_name == 'density'][0].outputs['Fac']; to = [l.to_socket for l in a.links]; w = sea.off.outputs[0]      # w = film x, -z, y
    q = t.n('VectorMath', {0: t.n('VectorMath', {0: w, 1: (c[0], -c[1], 0.)}, operation='SUBTRACT').outputs[0], 1: (1 / r[0], 1 / r[1], 0.)}, operation='MULTIPLY').outputs[0]; m = t.ramp(t.n('VectorMath', {0: q}, operation='LENGTH').outputs['Value'], 1.3, 1.)
    h = t.n('MapRange', {'Value': t.n('SeparateXYZ', {0: w}).outputs[2], 'From Min': y[0], 'From Max': y[1]}).outputs[0]; d = t.math('SUBTRACT', a, t.math('MULTIPLY', m, h), clamp=True); [t.t.links.new(d, s) for s in to]
FACE = {1: (.75, .6), 2: (.55, .55), 3: (1., 1.3), 4: (1.15, 1.7), 5: (.5, .7), 6: (1.1, 1.4)}; LAMP = {1: 1700., 2: 1000., 3: 500., 4: 300., 5: 2100., 6: 1500.} if v3.ON else {1: 1700., 2: 390., 4: 140., 5: 2100.}                                            # hero key and face light per shot
def portrait(sh, fr, k):
    """whenever the face turns to the lens the soft key follows the head: three quarters from the sunny side, a little above the eyes (catch light), and nearly neutral, because the skin is red enough already"""
    A = fr['sub'][0]; fr['L']['hKey'] = [4.35, 4.0, 3.45]; d = dict(keyK=FACE.get(k, (1., 1.3))[0], faceK=FACE.get(k, (1., 1.3))[1]); sh.lampw, sh.lampd = 0., np.array([0, 1., 0])
    if not A.get('face'): return d
    M = np.array(A['headM'], np.float64).reshape(4, 4).T; f = unit(M[:3, 2]); v = np.array(A['cam']['pos'], np.float64) - M[:3, 3]; v = unit(v); w = float(ss(-.35, .15, f @ v))
    if w <= 0: return d
    s = np.cross([0, 1., 0], v); s = s * np.sign(s @ f if abs(s @ f) > .35 else s @ sunv(k) or 1.); key = unit(f * .62 + v * .42 + s * .50 + np.array([0, .46, 0])); fil = unit(f * .55 + v * .60 - s * .22 + np.array([0, .24, 0])); L0 = unit(np.array(fr['L']['hKeyDir'], np.float64))
    d['key_dir'] = unit(sh.dirv(unit(L0 * (1 - w) + key * w)))
    sh.lampw, sh.lampd = w, key
    if w > .5: d['face_dir'] = unit(sh.dirv(fil))
    return d
def look(sh, fr, opt):
    k = shot(sh)
    if k == 6 and not v3.ON: SUNS[6] = (160, 14) if fr['t'] > 28.98 else (58, 19)          # behind the whip-pan the sun moves: it rakes along the cliff that he shoots past
    if 'az' in opt: SUNS[k] = (float(opt['az']), float(opt.get('el', SUNS[k][1])))
    d = dict(LOOK, sun_dir=unit(sh.dirv(sunv(k)))); d.update(LOOKS.get(k, {})); d.update(portrait(sh, fr, k))
    if k == 4: d['glow'] = .8          # flash of the kick: it sits at the sole and dies within four frames by itself (src/v3/act2.js, shot 2E)
    if k == 0: d['jin_glow'] += .34 * math.exp(-((fr['t'] - 12.56) / .20) ** 2)                                                # the cloud sweeps over the lens: let it flare instead of browning out
    return d
def lens(sh, fr, opt):
    """palace reveal: a cumulus head about 1.2 km away stood like a grey boulder before the rocks at the left edge (tau 12.0 - 12.6)"""
    if not sh.sea or sh.sea.lens is None: return
    w = (1 - float(ss(12.9, 13.9, fr['t']))) if shot(sh) == 0 else float(opt.get('nw', ss(26.95, 27.25, fr['t']))) if shot(sh) == 5 else float(opt.get('nw', 1 - ss(27.62, 27.74, fr['t']))) if shot(sh) == 6 else 0.; a, b = float(opt.get('nf0', 1350)), float(opt.get('nf1', 1850)); n = sh.sea.lens.inputs; n['From Min'].default_value = -2 + (a + 2) * w; n['From Max'].default_value = -1 + (b + 1) * w
def frame(sh, H, fr, c, opt):
    a = dict(AIRC); a.update(AIRS[shot(sh)]); past = shot(sh) == 6 and fr['t'] > 28.98 and not v3.ON; past and a.update(dens=.0004); v3.ON and a.update(dens=mixed(sh, {q: v.get('dens', AIRC['dens']) for q, v in AIRS.items()}, AIRC['dens']));
    if shot(sh) == 0 and 'low0' in opt: u = float(ss(12.55, 13.95, fr['t'])); a['low'] = tuple(p * (1 - u) + q * u for p, q in zip((.98, .97, 1.), a['low']))      # the first wide view: feet stand before sunlit cumulus, there pale fog is right
    if 'ar2' in getattr(sh, 'feet', {}): sh.feet['ar2'].default_value = 1 - u      # the arch behind: only while its fog is pale; the slim pillar has left the picture before frame 60
    if 'seax' in opt: SEA[shot(sh)] = (float(opt['seax']), float(opt['seaz']))
    a.update({k: float(v) for k, v in opt.items() if k in AIRC and ',' not in v}); PM.air(sh, sh.rig.d, a); PM.set_time(fr['t']); lens(sh, fr, opt); sh.sea and sh.sea.frame(float(opt.get('sy', -760 if past else -225)), x0=SEA[shot(sh)][0], z0=SEA[shot(sh)][1], near=1); PS.frame(sh, fr, opt); sh.view or sh.smk.frame(shot(sh), fr, opt)
    if not sh.view: k = shot(sh); PF.Lights(sh.rig).point('face', sh.pts((sh.org + sh.lampd * 3.0)[None])[0], mixed(sh, LAMP) * sh.lampw * float(opt.get('lamp', 1)), (1., .92, .80), .42, hero=True)          # soft lamp close to his face: the roof of the colonnade and the smoke shut out the far lights
