// ACT 2 – through the Heavenly Palace.
import * as THREE from 'three';
import { LOOKS, look, mixLook, dir as DIR } from '/src/looks.js';
import { V, clamp, lerp, lin, smooth, E, kf, spl, n1, wob, hit, bump, arr } from '/src/util.js';
import { body } from '/src/wukong/acting.js';
import { Tof, tauOf } from '/src/v3/timeline.js';

export function shots(c) {
  const { eng, wk, pal, sp, P, mixP, setHero, L, sock, faceQ, jindou, trail, shake, cam, story, ringA, ringB, ringC } = c;
  const UP = V(0, 1, 0), TAU = Math.PI * 2; const S0 = story(12);
  const dist = (o) => pal.setDistricts && pal.setDistricts({ city: true, colonnade: true, rings: true, cauldron: true, avenue: true, gate: true });
  const sh = (cx, cy, cz, r) => { eng.shadow.center.set(cx, cy, cz); eng.shadow.radius = r; };
  const V3 = (a) => V(a[0], a[1], a[2]);
  // How he lies in the air, one unbroken line from the clouds to the gate: nose along the flight, banked into the turn. Both are averaged over a fifth of a beat on each side, so he leans into a turn just before it comes,
  // rolls through it and out again. (Taken from the exact moment, the seams of the flight line and its curvature turned his whole body 20-50 degrees within single frames.)
  const line = (x) => x < 15.5 ? path2A(x) : x < 18 ? colPath(x) : x < 21.5 ? c25(x) : x < 23.4 ? c45(x) : c.gatePath ? c56(x).lerp(c.gatePath(x), smooth(x, 26.9, 27.95)) : c56(x);
  const BK = [[12, .0010], [15.2, .0010], [15.9, .006], [17.6, .006], [18.3, .0030], [22.2, .0030], [22.6, 0], [24.8, 0], [25.3, .004]], KICK = V(-.10, .06, -1).normalize();
  const att = (t) => { const f = V(0, 0, 0), e = .02, W = .20, N = 5; let bk = 0; for (let i = -N; i <= N; i++) { const x = t + W * i / (N + 1), w = (N + 1 - Math.abs(i)) / (N + 1) ** 2, p = line(x), a = line(x - e), b = line(x + e), d = b.clone().sub(a).normalize(), side = UP.clone().cross(d).normalize(), k = kf(BK, x); f.addScaledVector(d, w); if (k) bk += w * clamp(b.add(a).addScaledVector(p, -2).dot(side) / (e * e) * k, -1.1, 1.1); } f.normalize(); return { f: f.lerp(KICK, smooth(t, 23.02, 23.36) * (1 - smooth(t, 24.72, 25.14))).normalize(), bk }; };
  c.att = att;
  /** fly along path(t): faces travel, banks into turns. returns {p,f,up} */
  function fly(path, t, st, o = {}) {
    const e = .02, p = path(t), a = path(t - e), b = path(t + e), f = o.dir || b.clone().sub(a).normalize(); const side = UP.clone().cross(f).normalize(); const at = att(t), g = at.f;
    const up = UP.clone().applyAxisAngle(g, at.bk + (o.roll || 0)); if (o.lean) up.addScaledVector(g, o.lean).normalize(); const q = faceQ(g.clone().addScaledVector(up, -g.dot(up)), up); if (o.spin) q.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(o.spin, 0, 0)));
    const pp = p.clone().addScaledVector(up, o.dy || 0); setHero(o.hold ? pp.clone().add(o.hold) : pp, q); wk.setPose(body(t)); wk.wind = { dir: f.clone().negate().addScaledVector(UP, .08).normalize().addScaledVector(UP, .4 * smooth(t, 24.4, 24.9) * (1 - smooth(t, 25.7, 26.2))).normalize(), speed: (o.wind ?? 21) * (o.dir ? 1 : (.5 + .7 * Math.min(1.1, Math.log1p((b.distanceTo(a) / Math.max(story(t + e) - story(t - e), 1e-4)) / 10) / 5.3))), turb: o.turb ?? 1.1 };
    if (o.cloud !== false) jindou(st, p, g, up, o.jin || {}); return { p: pp, f, up, side };
  }
  const slip = (p, v, st, o = {}) => { // embers / petals / mist hurricane behind him
    const k = o.k ?? 1; P.slipE.show(k > 0).set({ T: st, T0: o.T0 ?? -99, head: p, hv: v, life: o.life ?? 2.6, r0: .5, r1: o.r1 ?? 26, rk: o.rk ?? .9, grow: o.grow ?? 0, omega: 3.4, swirl: 5, swirlF: .07, follow: .35, size: o.es ?? .16, arms: o.arms ?? 5, alpha: 1.0 * k, near: .8, colA: V(12, 3.7, .55), colB: V(5, .8, .05) });
    P.slipP.show(k > 0).set({ T: st, T0: o.T0 ?? -99, head: p, hv: v, life: o.life ?? 2.6, r0: .8, r1: (o.r1 ?? 26) * 1.05, rk: o.rk ?? .8, grow: o.grow ?? 0, omega: 2.7, swirl: 7, swirlF: .06, follow: .3, size: o.ps ?? .20, arms: o.arms ?? 5, alpha: 1, near: .8, lit: V(.55, .5, .55) });
    P.slipM.show(k > 0).set({ T: st, T0: o.T0 ?? -99, head: p, hv: v, life: o.life ?? 2.6, r0: 1, r1: (o.r1 ?? 26) * .9, rk: o.rk ?? .8, grow: 1.6 + (o.grow ?? 0), omega: 2, swirl: 5, swirlF: .05, follow: .3, size: o.ms ?? 6, arms: o.arms ?? 5, alpha: (o.ma ?? .17) * k, near: 3 });
  };
  const faceRun = (t, o = {}) => wk.face({ grin: .85, smirk: .7, squint: .35, browUpL: .3, browUpR: .1, browAngry: .35, gaze: [0, 0], eyeGlow: 1.3, cheek: .7, ...o });

  // --- colonnade slalom: crosses the pillar row x=15 exactly in mid-gap every 0.5 s ---
  const COL = { sp: 24, v: 96, x: 15, z0: 1964 };
  const pz = (pal.colonnade?.pillars || []).filter(p => Math.abs(p.x - 15) < 1.5).map(p => p.z); if (pz.length) { const near = pz.reduce((a, b) => Math.abs(b - COL.z0) < Math.abs(a - COL.z0) ? b : a); COL.z0 = near + COL.sp / 2; }
  const colPath = (t) => { const u = t - 15.5; const w = smooth(t, 16.5, 17.3); const x1 = 9.4 + 1.5 * Math.sin(u * 2.4), x2 = COL.x + 5.4 * Math.sin(TAU * (t - 18)); return V(-lerp(lerp(x1, x2, w), 6, smooth(t, 18.55, 18.95)), 309.2 + 1.3 * Math.sin(u * 3.1) + .5 * Math.sin(u * 7), COL.z0 - COL.v * (t - 15.5)); };
  // --- one unbroken line of flight through the palace ---
  const c25 = (x) => colPath(x).lerp(ringPath(x), smooth(x, 19.25, 20.25)), c45 = (x) => ringPath(x).lerp(cauPath(x), smooth(x, 21.9, 22.95)), c56 = (x) => cauPath(x).lerp(avePath(x), smooth(x, 24.6, 25.35));
  // --- rings ---
  const RC = V(0, 430, 500); const ringPath = (t) => V3(spl([[19.2, [-6, 312, 1420]], [19.7, [-5, 313, 1170]], [20.1, [-4, 324, 925]], [20.4, [-9, 356, 800]], [20.8, [-18, 418, 660]], [21.4, [6, 436, 480]], [22, [10, 424, 300]], [22.6, [0, 380, 130]], [23, [0, 360, 30]]], t));
  // --- cauldron: contact at story(23.5) on the rim ---
  const CB = pal.cauldron?.pos || V(0, 335, 0); const RIM = pal.cauldron?.kick || V(CB.x, CB.y + 13.5, CB.z + 17.2);
  const kickS = story(23.5); const cauPath = (t) => { const s = story(t) - kickS; return V3(spl([[-1.0, [RIM.x + 26, RIM.y - 24, RIM.z + 150]], [-.45, [RIM.x + 34, RIM.y - 9, RIM.z + 38]], [0, [RIM.x + .4, RIM.y - .75, RIM.z + 1.05]], [.05, [RIM.x + .35, RIM.y - .73, RIM.z + 1.0]], [.12, [RIM.x + .25, RIM.y - .62, RIM.z + .92]], [.20, [RIM.x + .1, RIM.y + .35, RIM.z + .8]], [.5, [RIM.x - 6, RIM.y + 16, RIM.z - 22]], [1.2, [RIM.x - 6, RIM.y + 14, RIM.z - 130]]], s)); };
// his right sole on the metal: tau 23.50 to 23.83, then he leaves it. The rim tips away under it (same turn as cauldron.js fall(), without the shiver)
const SOLE = V(RIM.x + .20, RIM.y + .053, RIM.z - .061), TIPV = V(CB.x, CB.y - 21.9, CB.z - 17), kickSole = c.kickSole = (t) => SOLE.clone().sub(TIPV).applyAxisAngle(V(1, 0, 0), -9.8 * Math.sinh(1.6 * Math.max(0, story(t) - kickS)) * Math.PI / 180).add(TIPV);
// he stops dead on the metal and rides on it; pushing off he drifts back onto his path. Only his body, not the lens and not the cloud
const kickHold = (t) => t <= 23.5 || t >= 24.45 ? null : kickSole(t).sub(SOLE).sub(cauPath(t)).add(cauPath(23.5)).multiplyScalar(1 - smooth(t, 23.80, 24.45));
  // --- avenue ---
  const avePath = (t) => V3(spl([[25.0, [-6, 354, -60]], [25.5, [-9, 340, -170]], [26.1, [12, 331, -330]], [26.6, [-3, 327, -490]], [27.0, [3.4, 325.2, -660]], [27.5, [0, 330, -950]], [28, [0, 335, -1300]]], t)); c.slip = slip; c.avePath = avePath; // the whirl thins out in the next shot (act3.js 3A)

  const cam2A = (x) => V3(spl([[11.6, [-226, 680, 5200]], [12, [-215, 660, 5110]], [12.6, [-196, 628, 4960]], [13.2, [-140, 545, 4560]], [13.8, [-56, 452, 3980]], [14.5, [-9, 376, 3290]], [15.1, [3, 345, 2740]], [15.6, [4, 331, 2330]]], x));
  const off2A = (x) => V3(spl([[12.0, [-30, 10, 62]], [12.3, [-14, 5, 20]], [12.48, [-5.4, 1.6, -2]], [12.7, [1.5, -1.5, -12]], [13.1, [5.0, -3.4, -15]], [13.6, [1.0, -4.2, -15]], [14.1, [-4.5, -2.6, -14]], [14.7, [-1.5, -2.4, -12]], [15.2, [-1.2, -2.6, -11]], [15.6, [-1.8, -3.0, -11]]], x));
  const path2A = (x) => cam2A(x).add(off2A(x)).lerp(colPath(x), smooth(x, 14.35, 15.5));
  // T 18.33 to 18.83: just before the gate the lens drops back three metres within two frames, and he twitched in the picture. The lens stays as it is; he and his cloud keep one smooth line in front of it (at 70 m a frame nobody can see that against the road)
  const steady = (t) => { const S = c.solved, T = Tof(t), a = 440 / 24, b = 452 / 24, e = 1 / 24, l = 12; if (!S || T <= a || T >= b) return V(); const rel = (x) => path2A(tauOf(x)).sub(S(x).p), A = rel(a), B = rel(b), k = (T - a) / (b - a), k2 = k * k, k3 = k2 * k;
    return rel(a).sub(rel(a - e)).multiplyScalar(l * (k3 - 2 * k2 + k)).addScaledVector(A, 2 * k3 - 3 * k2 + 1).addScaledVector(B, 3 * k2 - 2 * k3).add(rel(b + e).sub(B).multiplyScalar(l * (k3 - k2))).sub(rel(T)); };

  return [
    // 2A ------------------------------------------------------------------------------------------ the city opens below us; he tears past the lens and we fall after him
    { t0: 12, samples: 26, shutter: .6, seaSteps: 100, enter() { pal.show(true); dist({ city: true, colonnade: true, rings: true, cauldron: true, avenue: true, gate: true }); const h = pal.shadowHints?.act2wide; h ? sh(h.center.x, h.center.y, h.center.z, h.radius) : sh(0, 600, 500, 3000); eng.setLook(look('heaven', { rays: .34, sunDir: DIR(102, 27), key: V(9.4, 6.4, 3.4), env: .95, fogDen: .000052, fogCol: V(.22, .36, .60), contrast: 1.22 })); },
      update(t, st, u) {
        const camP = cam2A, off = steady(t), path = (x) => path2A(x).add(off); c.rail = camP(t); const h = fly(path, t, st, { roll: TAU * E.io2(lin(t, 13.5, 14.25)), jin: { trail: 1.6 } }); faceRun(t);
        trail(path, t, { n: 120, dt: .0065, s0: 1.2, s1: 9, k: .30 * smooth(t, 12.42, 12.6), core: 2.4 });
        const far = bump(t, 12.7, 13.0, 14.0, 14.5); sp.add(1, h.p.x, h.p.y + 1, h.p.z, 2, 8, 4.2, 1.2, .10 * far); sp.add(2, h.p.x, h.p.y + 1, h.p.z, 5, 7, 4.4, 1.7, .05 * far, { rot: .2 });
        const pos = camP(t).add(shake(t, .10 + .5 * hit(t, 12.47, 5) + .22 * smooth(t, 13, 14.4), 8)); const k = smooth(t, 12.5, 13.05);
        const tg = V3(spl([[12, [40, 585, 1400]], [13, [10, 470, 1500]], [15.5, [0, 380, 1200]]], t)); const dA = tg.sub(pos).normalize(), dB = h.p.clone().add(V(0, 1.1, 0)).sub(pos).normalize(); const d = dA.lerp(dB, k * kf([[12.5, .35], [13.2, .55], [14.6, .75], [15.5, .82]], t)).normalize();
        cam(pos, pos.clone().addScaledVector(d, 60), { fov: kf([[12, 46], [12.45, 48], [13.1, 62, 'io2'], [14.5, 58], [15.5, 50]], t), roll: kf([[12, -.05], [12.5, -.02], [13.0, -.30, 'io2'], [13.9, .24, 'io2'], [15.0, -.06, 'io2'], [15.5, -.02]], t), focus: Math.max(20, lerp(900, pos.distanceTo(h.p), smooth(t, 14, 14.7))) });
        // torn cloud wall rushing past
        for (let i = 0; i < 46; i++) { const a = i * 2.399, kk = lin(u, i * .001 - .14, .12 + i * .0035); const f = c.now.d, s = f.clone().cross(UP).normalize(), up = s.clone().cross(f); const r = lerp(4, 26, kk) * (.5 + (i % 7) / 7), dd = lerp(46, 5, kk); const p = c.now.p.clone().addScaledVector(f, dd).addScaledVector(s, Math.cos(a) * r).addScaledVector(up, Math.sin(a) * r); sp.add(0, p.x, p.y, p.z, 13, 1.15, 1.08, 1.0, .85 * (1 - kk) ** .8, { seed: (i * 37 % 101) / 101, rot: a }); }
        eng.P.flash.set(1, .95, .86, 1.3 * Math.exp(-u * 14)); eng.P.zoomBlur = .12 * Math.exp(-u * 6) + .05 * bump(t, 12.45, 12.6, 13.0, 13.4) + .02 * smooth(t, 13.4, 14.4);
        P.petals.show(true).set({ T: st, origin: pos, vel: V(3, -1.2, 9), lit: V(.5, .5, .55) });
      } },
    // 2B ------------------------------------------------------------------------------------------ side tracking
    { t0: 15.5, samples: 40, shutter: .7, seaSteps: 60, enter() { pal.show(true); dist({ city: true, colonnade: true, rings: true }); eng.setLook(look('heaven', { rays: .34 })); },
      update(t, st, u) {
        const h = fly(colPath, t, st); faceRun(t, { gaze: [.3, 0] }); sh(h.p.x, 330, h.p.z, 90);
        trail(colPath, t, { n: 46, dt: .012, s0: .9, s1: 3.4, k: .5, core: 1.4 });
        const lead = kf([[15.5, 5.5], [18, -7.5]], t); const pos = V(kf([[15.5, 1.5], [17, -1.2], [18, .4]], t), kf([[15.5, 307.6], [18, 310.4]], t), h.p.z + lead).add(shake(t, .035, 7));
        cam(pos, V(kf([[15.5, 9.6], [18, 12]], t), h.p.y + kf([[15.5, 1.5], [18, 1.1]], t), h.p.z + kf([[15.5, -1.0], [18, .8]], t)), { fov: kf([[15.5, 40], [16.6, 29], [18, 31]], t), roll: kf([[15.5, .06], [18, -.07]], t), focus: pos.distanceTo(h.p), aperture: .02 });
        P.petals.show(true).set({ T: st, origin: pos, vel: V(0, -1.5, 14), lit: V(.42, .42, .48) }); P.motes.show(true).set({ T: st, origin: pos, vel: V(0, .2, 10), box: V(30, 14, 40) });
      } },
    // 2C ------------------------------------------------------------------------------------------ face to face with the slalom
    { t0: 18, samples: 40, shutter: .7, seaSteps: 60, enter() { pal.show(true); dist({ city: true, colonnade: true }); eng.setLook(look('heaven', { rays: .34, hKeyDir: V(.45, .55, .7).normalize() })); },
      update(t, st, u) {
        const lean = Math.sin(TAU * (t - 18) + .9); const h = fly(c25, t, st, { roll: .25 * Math.cos(TAU * (t - 18)) * smooth(t, 18, 18.4) * (1 - smooth(t, 19.4, 19.95)) }); sh(h.p.x, 330, h.p.z - 10, 80);
        const w = bump(t, 18.88, 18.97, 19.18, 19.32); faceRun(t, { lidL: w, squint: .3 + .3 * w, grin: .8 + .2 * w, browUpR: .7 * w, browUpL: .2 - .3 * w, jaw: .12 * bump(t, 19.2, 19.4, 19.8, 20), gaze: [clamp(-.35 * lean, -.4, .4) * (1 - w), .05], eyeGlow: 1.5 });
        trail(c25, t, { n: 40, dt: .01, s0: .9, s1: 3, k: .45, core: 1.2 });
        const ahead = kf([[18, .050], [19.0, .026, 'io2'], [20, .036]], t); const cp = colPath(t + ahead); const s = V(1, 0, 0); const pos = cp.clone().addScaledVector(s, kf([[18, -1.3], [19, .55], [20, 1.2]], t)).add(V(0, kf([[18, .7], [19, 1.42], [20, .8]], t), 0)).add(shake(t, .03, 8));
        cam(pos, sock('head').lerp(L(0, 1.0, .1), kf([[18, .5], [19, .12], [20, .4]], t)), { fov: kf([[18, 48], [19, 36], [20, 46]], t), roll: .16 * Math.cos(TAU * (t - 18)) * .7, focus: pos.distanceTo(L(0, 1.55, .12)), aperture: .010 });
        P.petals.show(true).set({ T: st, origin: pos, vel: V(0, -1.5, 34), lit: V(.42, .42, .48) }); P.motes.show(true).set({ T: st, origin: pos, vel: V(0, .2, 30) });
      } },
    // 2D ------------------------------------------------------------------------------------------ the celestial rings
    { t0: 20, samples: 22, shutter: .7, seaSteps: 70, enter() { pal.show(true); dist({ city: true, rings: true, avenue: true, cauldron: true }); sh(0, 430, 500, 420); eng.setLook(look('heaven', { rays: .34 })); },
      update(t, st, u) {
        const h = fly((x) => x < 21.5 ? c25(x) : c45(x), t, st, { roll: TAU * E.io2(lin(t, 20.9, 21.7)), jin: { trail: lerp(1.4, 1, smooth(t, 20.7, 21.2)), tail: lerp(1, .12, smooth(t, 20.6, 21.1)), spread: lerp(1, .15, smooth(t, 20.4, 20.8)) } }); faceRun(t);
        trail((x) => x < 21.5 ? c25(x) : c45(x), t, { n: 110, dt: .010, s0: 1.0, s1: lerp(12, 3.2, smooth(t, 20.3, 21.2)), k: lerp(.7, .32, smooth(t, 20.3, 21.0)) * (1 - .8 * smooth(t, 20.9, 21.3)), core: 1.6 });
        const a = kf([[20, 2.6], [21.3, .95, 'lin'], [22.5, .42, 'out2']], t), r = kf([[20, 9], [20.7, 3.6, 'io2'], [21.8, 3.4], [22.5, 5]], t), bk = kf([[20, 24], [20.7, 6.2, 'io2'], [22.5, 6.5]], t); const pos = h.p.clone().addScaledVector(h.f, -bk).add(V(Math.cos(a) * r, Math.sin(a) * r * .8 + 1.5, 0)).add(shake(t, .06, 6));
        cam(pos, h.p.clone().addScaledVector(h.f, lerp(30, 4, smooth(t, 20, 20.55))).add(V(0, kf([[20, 13], [20.55, 2.0], [22.5, .8]], t), 0)), { fov: kf([[20, 66], [21.2, 58], [22.5, 48]], t), roll: kf([[20, -.35], [21.2, .55], [22.5, .05]], t), focus: 20 });
        for (const tp of [20.75, 21.25, 21.75]) { const k = t - tp; if (k > 0 && k < .5) eng.P.flash.w = Math.max(eng.P.flash.w, .16 * Math.exp(-k * 12)); }
        P.petals.show(true).set({ T: st, origin: pos, vel: V(2, -1, 60), lit: V(.5, .5, .55) });
      } },
    // 2E ------------------------------------------------------------------------------------------ the KICK
    { t0: 22.5, samples: 22, shutter: .7, seaSteps: 60, enter() { pal.show(true); dist({ city: true, cauldron: true, avenue: true, rings: true }); sh(CB.x, CB.y, CB.z, 70); eng.setLook(look('heaven', { rays: .34, hKeyDir: V(.5, .5, .7).normalize() })); },
      update(t, st, u) {
        const s = st - kickS; const h = fly((x) => x < 23.4 ? c45(x) : c56(x), t, st, { roll: kf([[22.5, 0], [22.9, .2], [23.4, -.12], [24.6, -.12], [25, 0]], t), jin: { trail: 1.1, tail: lerp(.12, 1, smooth(t, 22.75, 23.3)), spread: lerp(.15, 1, smooth(t, 22.9, 23.4)) }, wind: 20, hold: kickHold(t), dir: t > 23.35 && t < 24.95 ? V(-.10, .06, -1).normalize() : null });
        const slow = bump(t, 23.45, 23.6, 24.3, 24.6); faceRun(t, { grin: 1, jaw: .35 * slow, eyeGlow: 1.6, gaze: [0, -.2 * slow] });
        const ks = clamp(s / 1.5); pal.cauldron?.fall?.(s);
        const hit0 = RIM.clone().add(V(0, 0, .4)); if (s > 0) { const b = t - 23.5, KS = c.kickSole || ((x) => V(.20, lerp(347.25, 347.57, lin(x, 23.5, 23.83)), lerp(17.66, 17.34, lin(x, 23.5, 23.83)))), mark = KS(t);   // light and sparks belong to the sole on the metal, not to his path
          const rq = new THREE.Quaternion().setFromUnitVectors(UP, V(0, .12, 1).normalize()); ringA.set({ pos: hit0, quat: rq, R: .3 + 26 * (1 - Math.exp(-s * 5)), H: .5 + s * 3, alpha: 0, col: V(8, 4, 1.1), nf: 26 });
          const e = Math.exp(-b * 20), to = c.now.p.clone().sub(mark).normalize(), hot = mark.clone().addScaledVector(to, .22), gl = mark.clone().lerp(c.now.p, .5); /* a small hot core at the sole and two thin rays along the metal, so that the foot stays visible; the soft glow hangs half way to the lens (half as large, looks the same), or the cauldron would cut it off */ sp.add(2, hot.x, hot.y, hot.z, .34 + b, 12, 7, 2.8, e, { rot: .4 }); sp.add(1, hot.x, hot.y, hot.z, .030, 14, 8, 3, e, { rot: Math.PI / 2 - .10, stretch: 9 + 40 * b }); sp.add(1, hot.x, hot.y, hot.z, .024, 14, 8, 3, .8 * e, { rot: -.12, stretch: 8 + 30 * b }); sp.add(1, gl.x, gl.y, gl.z, .42 + b * 2, 12, 6.4, 2.2, .17 * e); sp.add(1, hot.x, hot.y, hot.z, .26, 10, 4.2, .9, .40 * Math.exp(-b * 6)); // brightest on the frame of the contact, gone after four; only the struck metal still glows a little
          { const o = { T: st, T0: kickS, origin: KS(Math.min(t, 23.83)).add(V(0, 0, .03)) /* rides on the sole */, spread: .40, speed: 105, drag: 17, life: .046, fadeIn: .0008, size: .012 }; P.spark.show(b < .75).set({ ...o, dir: V(.42, .86, .28) }); P.spark2.show(b < .75).set({ ...o, dir: V(.46, -.80, .34), speed: 76 }); } // two fans along the metal, up and down, and back over his foot: there at once, gone after half a second
          const mouth = pal.cauldron?.mouth ? pal.cauldron.mouth() : CB.clone().add(V(0, 17, -4)); const e0 = kickS + .05; const bd = V(0, .8, -.55 - .5 * ks).normalize();
          P.burE.show(true).set({ T: st, T0: e0, origin: mouth, dir: bd, spread: .55, jets: 26, speed: 130, drag: 1.7, grav: -6, life: 3.4, swirl: 26, swirlF: .045, size: .15, fadeIn: .06, colA: V(13, 4.4, .7), colB: V(5, .9, .06), near: 1, alpha: 1 });
          P.burM.show(true).set({ T: st, T0: e0, origin: mouth, dir: bd, spread: .55, jets: 26, speed: 70, drag: 1.6, grav: 1, life: 2.8, swirl: 8, swirlF: .04, size: 7, alpha: .34, near: 5 }); P.burP.show(true).set({ T: st, T0: e0 + .02, origin: mouth, dir: bd, spread: .7, jets: 34, speed: 90, drag: 1.4, grav: -3, life: 3.6, swirl: 12, swirlF: .05, size: .22, lit: V(.5, .48, .55), near: 1, alpha: 1 });
          eng.P.flash.set(1, .8, .42, .15 * Math.exp(-(t - 23.5) * 22));
        }
        // approach wide → snap in for the slow-motion contact → blast back out
        const wide = V(kf([[22.5, 98], [23.4, 44, 'io2']], t), kf([[22.5, CB.y - 17], [23.4, CB.y - 5, 'io2']], t), kf([[22.5, 20], [23.4, 46, 'io2']], t)); const close = RIM.clone().add(V3(spl([[23.4, [5.6, .1, 1.5]], [24.3, [4.3, .9, 2.3]], [24.6, [8, 3, 7.5]], [25, [26, 9, 30]]], t))); const k = E.io5(lin(t, 23.18, 23.50)); const pos = wide.lerp(close, k).add(shake(t, .03 + 1.1 * hit(t, 23.5, 9) * .3 + .5 * hit(t, 24.55, 4), 10));
        const tgW = CB.clone().add(V(0, 5, 18)), tgC = h.p.clone().add(V(-.2, 1.0, -.7)).lerp(CB.clone().add(V(0, 14, -14)), smooth(t, 24.5, 25)); cam(pos, tgW.lerp(tgC, k), { fov: kf([[22.5, 40], [23.3, 44], [23.5, 42], [24.4, 39], [25, 62, 'in2']], t), roll: kf([[22.5, .06], [23.5, -.12, 'in2'], [24.4, -.05], [25, .1]], t), focus: Math.max(3, pos.distanceTo(h.p)), aperture: .012 * slow });
        P.petals.show(true).set({ T: st, origin: pos, vel: V(2, -1, 12), lit: V(.5, .5, .55) });
      } },
    // 2F ------------------------------------------------------------------------------------------ hurricane of embers & petals
    { t0: 25, samples: 26, shutter: .75, seaSteps: 60, enter() { pal.show(true); dist({ city: true, cauldron: true, avenue: true, gate: true }); sh(0, 340, -560, 260); eng.setLook(look('heaven', { rays: .34 })); },
      update(t, st, u) {
        const h = fly((x) => c56(x).lerp(c.gatePath(x), smooth(x, 26.9, 27.95)), t, st, { jin: { trail: 1.3 } }); faceRun(t, { grin: 1, jaw: .25 * bump(t, 25.8, 26.2, 26.9, 27.2) });
        const v = avePath(t + .02).sub(avePath(t - .02)).multiplyScalar(25); slip(h.p, v, st, { r1: 190, rk: .85, grow: 3.2, arms: 3, life: 2.6, T0: story(24.4), es: .13, ps: .36, ms: 9, ma: .06 }); { const kt = smooth(t, 25, 25.3); trail((x) => c56(x).lerp(c.gatePath(x), smooth(x, 26.9, 27.95)), t, { n: 60, dt: .012, s0: 1.2, s1: 6, k: .32 * kt, core: 1.2 * kt }); } /* along his own line: avePath only begins with this shot, everything older lay on one point and made a loose glowing ball */
        { const bk = 1 - smooth(t, 25, 25.35), ks = clamp((st - kickS) / 1.5); /* the blast of the kick runs on over the former cut and thins out, it used to switch off between two frames */ if (bk > .004) { pal.cauldron?.fall?.(st - kickS); const mouth = pal.cauldron?.mouth ? pal.cauldron.mouth() : CB.clone().add(V(0, 17, -4)); const e0 = kickS + .05; const bd = V(0, .8, -.55 - .5 * ks).normalize(); P.burE.show(true).set({ T: st, T0: e0, origin: mouth, dir: bd, spread: .55, jets: 26, speed: 130, drag: 1.7, grav: -6, life: 3.4, swirl: 26, swirlF: .045, size: .15, fadeIn: .06, colA: V(13, 4.4, .7), colB: V(5, .9, .06), near: 1, alpha: bk }); P.burM.show(true).set({ T: st, T0: e0, origin: mouth, dir: bd, spread: .55, jets: 26, speed: 70, drag: 1.6, grav: 1, life: 2.8, swirl: 8, swirlF: .04, size: 7, alpha: .34 * bk, near: 5 }); P.burP.show(true).set({ T: st, T0: e0 + .02, origin: mouth, dir: bd, spread: .7, jets: 34, speed: 90, drag: 1.4, grav: -3, life: 3.6, swirl: 12, swirlF: .05, size: .22, lit: V(.5, .48, .55), near: 1, alpha: bk }); } else { P.burE.show(false); P.burM.show(false); P.burP.show(false); } }
        if (pal.cauldron?.fall) { const s = st - kickS, u = s - pal.cauldron.HIT; pal.cauldron.fall(s); // it topples over far behind him and slams down on the altar: dust and embers fly out on arcs
          if (u > 0 && u < 1.6) for (let i = 0; i < 26; i++) { const a = i * 2.4, r = 10 + 24 * (1 - Math.exp(-u * (2.2 + i % 3))), e = Math.exp(-u * 1.7), f = 1 - Math.exp(-u * 30), x = CB.x + Math.cos(a) * r * 1.1, z = CB.z - 40 + Math.sin(a) * r - 20 * u, v = 26 + 9 * (i % 5); sp.add(4, x, CB.y - 20 + 6 * (1 - e), z, 7 + 16 * (1 - e), 1.5, 1.0, .62, .5 * e * f, { seed: i % 26 / 26, rot: a }); sp.add(1, CB.x + Math.cos(a * 1.7) * (8 + v * u), CB.y - 18 + v * u - 22 * u * u, CB.z - 50 + Math.sin(a * 1.7) * (6 + v * u * .8), 1.6 * e, 7, 2.6, .5, e * f); } }
        // the lens races ahead of him down the avenue, he closes in, overtakes, and it whips round after him
        const TC = 26.96, lead = (x) => avePath(x + kf([[25, .34], [25.75, .042, 'io2'], [26.45, .025], [TC, .018]], x)).add(V(kf([[25, -4], [25.8, -1.6], [26.5, 1.9], [TC, 1.5]], x), kf([[25, 13], [25.8, .3, 'io2'], [26.4, .1], [TC, 1.0]], x), 0)); const run = Math.max(0, t - TC);
        P.slipE.set({ alpha: .8 }); const pos = lead(Math.min(t, TC)); if (run > 0) { const v0 = lead(TC).sub(lead(TC - .02)).multiplyScalar(50); pos.addScaledVector(v0, .10 * (1 - Math.exp(-run / .10))); } pos.add(shake(t, .035 + .4 * hit(t, 26.92, 5) + .06 * smooth(t, 26, 27), 9));
        const dirTo = (x, q) => avePath(x).add(V(0, 1.25, 0)).sub(q).normalize(); const wh = E.io3(lin(t, TC + .02, TC + .34)), dirA = dirTo(Math.min(t, TC), t < TC ? pos : lead(TC)); const yaw = lerp(Math.atan2(dirA.x, dirA.z), Math.PI, wh), pit = lerp(Math.asin(clamp(dirA.y, -1, 1)), .10, wh); const d = V(Math.sin(yaw) * Math.cos(pit), Math.sin(pit), Math.cos(yaw) * Math.cos(pit));
        cam(pos, pos.clone().addScaledVector(d, 30), { fov: kf([[25, 52], [25.8, 40, 'io2'], [26.5, 42], [27, 58, 'in2'], [27.5, 46]], t), roll: kf([[25, -.20], [25.9, .10], [26.6, -.10], [27.0, .25], [27.5, .02]], t), focus: Math.max(4, pos.distanceTo(h.p)), aperture: t < TC ? .008 : 0 });
        eng.P.zoomBlur = .05 * bump(t, 26.7, 27, 27.1, 27.4);
      } },
  ];
}
