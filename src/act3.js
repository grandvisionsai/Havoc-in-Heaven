// ACT 3 – the Southern Gate, the Giant, the thousand monkeys.
import * as THREE from 'three';
import { LOOKS, look, mixLook } from './looks.js';
import { rng } from './fx.js';
import { V, clamp, lerp, lin, smooth, E, kf, spl, n1, wob, hit, bump, arr } from './util.js';

export function shots(c) {
  const { eng, wk, pal, giant, clones, sp, spFar, P, POSES, mixPose, mixP, setHero, L, sock, faceQ, jindou, trail, shake, cam, story, ringA, ringB, bolts } = c;
  const UP = V(0, 1, 0), TAU = Math.PI * 2, V3 = (a) => V(a[0], a[1], a[2]);
  const dist = (o) => pal.setDistricts && pal.setDistricts({ city: false, colonnade: false, rings: false, cauldron: false, avenue: false, gate: false, ...o });
  const HOV = V(0, 420, -2700); // where he stops to look up
  const heaven = look('heaven'), storm = look('storm');
  const stormy = (k, over = {}) => { const l = mixLook(heaven, storm, k); l.cWallH = storm.cWallH * k; l.deck = storm.deck * smooth(k, .1, .8); Object.assign(l, over); eng.setLook(l); };

  // lightning schedule: [time, x, z, strength]
  const LT = [[29.75, -1700, -5200, 1.1], [30.45, 2300, -7600, .7], [31.0, 900, -4900, 1.5], [31.12, -2600, -6800, .9], [31.9, -900, -7600, .8], [32.5, 1900, -5600, 1.3], [33.3, -2300, -5000, .9], [34.4, 2600, -6200, 1.0], [35.0, -1500, -6800, 1.2], [36.2, 1700, -6400, .8], [37.4, -2100, -6100, .7], [38.4, 900, -7600, .8], [39.6, -1700, -6500, .9], [40.6, 2300, -6900, .9], [41.4, -1400, -4700, 1.2], [42.3, 1900, -5200, 1.1]];
  function lightning(t, k = 1) {
    eng.clearCloudLights(); bolts.hideAll(); let n = 0; for (const [i, [t0, x, z, s]] of LT.entries()) { const d = t - t0; if (d < 0 || d > .55 || n > 4) continue; const f = (Math.exp(-d * 13) + .75 * Math.exp(-Math.abs(d - .13) * 34) + .35 * Math.exp(-Math.abs(d - .27) * 30)) * s * k; eng.setCloudLight(n, V(x, 1500, z), 1500, V(3.2, 4.2, 8).multiplyScalar(f)); bolts.strike(n, V(x, 3900, z), V(x + 260 * Math.sin(i * 7), 120, z + 240 * Math.cos(i * 5)), 34, f * .9, i + 1); n++; eng.P.flash.set(.55, .72, 1.25, Math.max(eng.P.flash.w, .028 * f)); }
    return n;
  }
  function giantAt(t, o) { giant.show(true); giant.pose({ rise: 1, headYaw: 0, headPitch: .12, jaw: 0, eyes: 1, lean: 0, swing: 0, swat: 0, haloSpin: t * .12, crack: .6, ...o }); giant.update && giant.update(t); }
  const gsock = (n, fb) => { const o = giant.socket && giant.socket(n); return !o ? fb : o.isVector3 ? o.clone() : o.getWorldPosition ? o.getWorldPosition(V()) : V(o.x, o.y, o.z); };
  const giantSh = () => { eng.shadow.center.set(0, 1300, -5600); eng.shadow.radius = 2300; };

  // ---- clones ----
  const N = 112, R = rng(4242), CL = Array.from({ length: N }, (_, i) => ({ t: 39 + (i < 24 ? Math.floor(i / 3) * .125 : .95 + (i - 24) * .0095), a: R() * TAU, b: (R() - .5) * 2, r: .5 + R(), w: .6 + R() * .8, s: R(), pose: i % 4, dir: R() < .5 ? 1 : -1 }));
  const M = new THREE.Matrix4(), QQ = new THREE.Quaternion(), SS = V();
  function placeClone(i, p, f, up, scale, glow) { const q = faceQ(f.clone().addScaledVector(up, -f.dot(up)), up); clones.setClone(i, M.compose(p, q, SS.setScalar(scale)), CL[i].pose, glow); }
  const showClones = (n) => { if (clones.setCount) clones.setCount(n); };

  const WATCH = { ...(POSES.cockyL || POSES.cocky), aim: [.62, .34, -.06] }, GRIN = { ...(POSES.cockyL || POSES.cocky), aim: [-.30, -.10, .11] };
  const ARC = { ...POSES.pluck, handR: { space: 'head', p: [-.27, .02, .40], f: [.58, .30, .50], n: [.40, .50, -.30] } }; // the hand swings round in front of the face, not through it
  const skirt = (h, r = 1500) => eng.mSea.uniforms.uSkirt.value.set(0, -5600, r, h);
  /** torn storm scud between us and the Giant: gives him air and scale */
  const WR = rng(909), WISP = Array.from({ length: 26 }, () => [WR() * 2 - 1, WR(), WR(), WR(), WR()]);
  const scud = (t, k = 1, z0 = -3300, z1 = -4900) => { for (const [a, b, d, s, r] of WISP) { const z = lerp(z0, z1, d), x = ((a * 1900 + t * (40 + 60 * s) + 5700) % 3800) - 1900, y = lerp(250, 1750, b ** 1.4), w = 1 - Math.abs(x) / 1900, warm = 1 - b * .6; spFar.add(0, x, y, z, 260 + 420 * s, .10 + .30 * warm, .085 + .13 * warm, .13 + .06 * warm, .50 * k * smooth(w, 0, .3) * (1 - .5 * b), { seed: r, rot: a * 3 + t * .03, stretch: 1.9 }); } };
  const hero = (p, q, pose, wind, st, f, o = {}) => { setHero(p, q); wk.setPose(pose); wk.wind = wind; jindou(st, o.lift ? p.clone().add(V(0, o.lift, 0)) : p, f, o.up || UP, o.jin || {}); };

  return [
    // 3A ------------------------------------------------------------------------------------------ out of the Southern Gate
    { t0: 27.5, samples: 24, shutter: .7, seaSteps: 90, enter() { pal.show(true); dist({ gate: true, avenue: true, city: true }); eng.shadow.center.set(0, 330, -1700); eng.shadow.radius = 420; },
      update(t, st, u) {
        stormy(smooth(t, 28.6, 29.9) * .8, { fogDen: lerp(.00005, storm.fogDen, smooth(t, 28.6, 29.9)) }); const path = (x) => V3(spl([[27.4, [0, 330, -1290]], [28.0, [0, 331, -1520]], [28.45, [4, 332, -1720]], [28.75, [-12, 324, -1880]], [29.0, [-26, 316, -2010]], [29.45, [-10, 360, -2330]], [29.9, [0, 415, -2640]]], x));
        const e = .02, p = path(t), f = path(t + e).sub(path(t - e)); const v = f.clone().multiplyScalar(1 / (2 * e)); f.normalize(); const up = UP.clone().addScaledVector(V(1, 0, 0), .35 * Math.sin((t - 28.6) * 6)).normalize(); hero(p, faceQ(f, up), mixP([[27.5, 'rocket'], [28.5, 'rocket'], [28.75, 'surfFwd'], [29.05, 'leanR'], [29.45, 'surfFwd']], t), { dir: f.clone().negate(), speed: 22, turb: 1.2 }, st, f, { up, jin: { trail: 1.3 } });
        wk.face({ grin: 1, jaw: .4 * bump(t, 28.5, 28.7, 29.05, 29.25), smirk: .7, squint: .3, browAngry: .3, browUpL: .3, eyeGlow: 1.5, gaze: [0, 0], cheek: .8 });
        trail(path, t, { n: 90, dt: .010, s0: 1.3, s1: 8, k: .42, core: 2 });
        // breath: embers and petals pour from the arch before the blast, then the hurricane kicks it open
        const s1 = story(27.0); P.slipE.show(t < 28.9).set({ T: st, T0: s1, head: t < 28.2 ? V(0, 334, -1690) : p, hv: t < 28.2 ? V(0, 0, -150) : v, life: 1.5, r0: .6, r1: t < 28.2 ? 60 : 110, rk: .9, grow: 0, omega: 3.4, swirl: 9, swirlF: .07, follow: .35, size: .15, arms: 3, alpha: (t < 28.2 ? .7 : .35) * (1 - smooth(t, 28.95, 29.0)), near: .8, colA: V(12, 3.7, .55), colB: V(5, .8, .05) });
        const lead = 27.40, s0L = story(lead), s0 = story(27.96); const big = t > 27.96, o0 = big ? s0 : s0L, spd = big ? 1 : .34;
        P.burP.show(true).set({ T: st, T0: o0, origin: V(0, 335, -1700), dir: V(0, .10, -1), spread: .60, jets: 30, speed: 760 * spd, drag: 2.0, grav: -7, life: 3.4, swirl: 60 * spd, swirlF: .018, size: 1.15, lit: V(.45, .45, .5), near: 1 });
        P.burE.show(true).set({ T: st, T0: o0, origin: V(0, 335, -1695), dir: V(0, .08, -1), spread: .58, jets: 34, speed: 980 * spd, drag: 2.2, grav: -4, life: 2.8, swirl: 70 * spd, swirlF: .016, size: .62, near: 1, colA: V(13, 4.2, .6), colB: V(5, .9, .06) });
        P.burM.show(big).set({ T: st, T0: s0, origin: V(0, 322, -1700), dir: V(0, .15, -1), spread: .62, jets: 30, speed: 420, drag: 2.0, grav: 2, life: 2.4, swirl: 14, swirlF: .02, size: 20, alpha: .13, near: 9 });
        if (t > 29.05) dist({}); const gl = 1 - smooth(t, 28.8, 28.95); sp.add(2, p.x, p.y + 1, p.z, 13, 8, 4.6, 1.5, .7 * gl * (1 - .75 * smooth(t, 28.2, 28.6)), { rot: .15 }); sp.add(1, p.x, p.y + 1, p.z, 8, 8, 4, 1.1, .35 * gl * (1 - smooth(t, 28.2, 28.7))); sp.add(1, 0, 340, -1705, 60 + 90 * hit(t, 28, 3), 7, 3.2, .8, .22 * smooth(t, 27.5, 27.95) * (1 - smooth(t, 28, 28.5)) + .5 * hit(t, 28, 5));
        // the lens stands in the storm wind below the gate, tilts up its face, then is run over
        const pos = V3(spl([[27.5, [-118, 258, -2190]], [28.1, [-84, 280, -2120]], [28.6, [-40, 306, -2062]], [29.0, [-29.6, 314.6, -2016]], [29.7, [-25, 322, -2070]]], t)).lerp(p.clone().addScaledVector(f, -13).add(V(-9, 3.0, 0)), smooth(t, 29.0, 29.26)).add(shake(t, .12 + 1.8 * hit(t, 28, 4) + .9 * bump(t, 28.8, 29.0, 29.05, 29.3), 8));
        const k = smooth(t, 28.25, 28.7); const tg = V(0, kf([[27.5, 455], [28.0, 372, 'io2'], [28.3, 366]], t), -1690).lerp(p.clone().add(V(0, 1.2, 0)), k); cam(pos, tg, { fov: kf([[27.5, 52], [28.0, 44, 'in2'], [28.12, 58, 'out3'], [28.95, 56], [29.5, 46]], t), roll: kf([[27.5, -.14], [28.0, -.04], [29.0, .26, 'in2'], [29.5, .04]], t), focus: Math.max(4, pos.distanceTo(p)) });
        eng.P.flash.set(1, .84, .55, .22 * hit(t, 28.0, 9)); eng.P.zoomBlur = .06 * hit(t, 28, 5);
      } },
    // 3B ------------------------------------------------------------------------------------------ the Giant rises
    { t0: 29.5, samples: 16, shutter: .6, seaSteps: 120, enter() { giantSh(); },
      update(t, st, u) {
        stormy(lerp(.8, 1, smooth(t, 29.5, 30.6)), { fogDen: .000078, contrast: 1.22, env: storm.env * lerp(1, 1.5, smooth(t, 31, 32.8)) }); skirt(kf([[29.5, 2500], [30.6, 2300], [33.0, 620, 'io2'], [33.5, 560]], t), kf([[29.5, 1300], [33.5, 1900]], t)); scud(t, smooth(t, 30.6, 32.6)); const p = HOV.clone().add(V(1.2 * Math.sin(t * .9), .6 * Math.sin(t * 1.7), 0)); const f = V(0, 0, -1); hero(p, faceQ(f), mixPose(POSES.surfFwd, POSES.cocky, smooth(t, 29.8, 30.8)), { dir: V(.35, .15, 1).normalize(), speed: 14 + 8 * hit(t, 31, 1), turb: 1.6 }, st, V(-.93, 0, -.36), { jin: { trail: .8, tail: .22 } });
        wk.face({ grin: .6, smirk: .9, eyeGlow: 1.4, squint: .2, browUpL: .5, gaze: [0, .4], browAngry: .2 });
        giantAt(t, { rise: E.io2(lin(t, 29.3, 33.3)), eyes: 5 * smooth(t, 32.45, 32.6) + 6 * hit(t, 32.5, 2.5), headPitch: kf([[29.5, .5], [32.3, .30], [33.4, .16]], t), headYaw: .1 * Math.sin(t * .6), jaw: .5 * bump(t, 32.4, 32.7, 33.2, 33.5), crack: .3 + 1.2 * smooth(t, 32.2, 32.8) });
        lightning(t); { const g = bump(t, 29.75, 30.35, 31.0, 31.5) * (.75 + .25 * Math.sin(t * 9)); if (g > 0) { const hp = gsock('head', V(0, 1500, -5080)); eng.setCloudLight(5, V(hp.x, Math.max(700, hp.y), hp.z + 420), 620, V(4.2, 1.7, .42).multiplyScalar(g)); } } const shk = .05 + .22 * hit(t, 31, 2) + .28 * hit(t, 32.5, 2.2) + .10 * smooth(t, 29.8, 31);
        const pos = p.clone().add(V3(spl([[29.5, [-3.6, 1.9, 5.4]], [30.6, [-2.6, .4, 8.5]], [32.0, [-1.2, -2.2, 14]], [33.5, [.4, -3.8, 21]]], t))).add(shake(t, shk, 7));
        const el = kf([[29.5, .02], [30.6, .10, 'io2'], [32.5, .27, 'io2'], [33.5, .30]], t); const tg = pos.clone().add(V(kf([[29.5, .22], [31, .03, 'io2'], [33.5, .0]], t), Math.tan(el), -1)); cam(pos, tg, { fov: kf([[29.5, 42], [31.0, 44], [33.5, 50]], t), roll: kf([[29.5, .05], [33.5, -.02]], t), focus: 60 });
        P.rain.show(true).set({ T: st, origin: pos, vel: V(8, -2, 46), alpha: .12 });
      } },
    // 3C ------------------------------------------------------------------------------------------ the halberd comes down across the whole sky
    { t0: 33.5, samples: 26, shutter: .7, seaSteps: 100, enter() { giantSh(); stormy(1, { fogDen: .000075, contrast: 1.22, env: storm.env * 1.6 }); },
      update(t, st, u) {
        skirt(560, 1900); scud(t, .7); const p = HOV.clone().add(V(0, .5 * Math.sin(t * 2), 0)); const f = V(0, 0, -1); hero(p, faceQ(V(.30, 0, -1).normalize()), mixPose(POSES.cocky, WATCH, smooth(t, 34.2, 34.9)), { dir: V(-.6, .1, 1).normalize(), speed: 22 + 16 * smooth(t, 34.6, 35.4), turb: 1.8 }, st, V(-.94, 0, .10).normalize(), { jin: { trail: .7, tail: .16, size: .85 } }); wk.face({ smirk: 1, grin: .7, eyeGlow: 1.6, gaze: [.2, .4] });
        const sw = kf([[33.5, .0], [34.35, .27, 'io2'], [34.6, .30], [35.5, .64, 'in2']], t); giantAt(t, { swing: sw, eyes: 6, crack: 1.3, headPitch: .22, headYaw: .10 * Math.sin(t), lean: .7 * smooth(t, 34.3, 35.5), jaw: .7 * bump(t, 34.2, 34.5, 35.2, 35.6) }); lightning(t);
        const wnd = smooth(t, 34.7, 35.45), pos = p.clone().add(V3(spl([[33.5, [3.4, -2.3, 13.5]], [34.4, [2.2, -1.6, 10.2]], [35.0, [.9, -.7, 6.6]], [35.5, [.1, .1, 3.6]]], t))).add(shake(t, .03 + .30 * wnd, 9));
        const bl = gsock('halberdBlade', V(0, 2150, -5080)), hd = V(0, 2050, -5080); const look2 = hd.clone().lerp(bl, kf([[33.5, .15], [34.4, .45, 'io2'], [35.1, .42], [35.5, .75, 'in2']], t)); const dir = look2.sub(pos).normalize().lerp(L(0, 1.7, 0).sub(pos).normalize(), kf([[33.5, .55], [34.4, .42], [35.1, .40], [35.5, .55]], t)).normalize();
        cam(pos, pos.clone().addScaledVector(dir, 60), { fov: kf([[33.5, 38], [34.4, 43], [35.0, 52], [35.5, 68, 'in2']], t), roll: kf([[33.5, -.04], [34.4, -.14], [35.5, .22, 'in2']], t), focus: 40 }); eng.P.caBoost = .002 * wnd; eng.P.zoomBlur = .05 * smooth(t, 35.1, 35.5);
        for (let i = 0; i < 34; i++) { const ph = (i * .618 + t * 3.2) % 1; const x = lerp(16, -16, ph), y = -4 + 11 * ((i * 7) % 13) / 13, z = -14 + 15 * ((i * 5) % 11) / 11; sp.add(0, p.x + x, p.y + y, p.z + z, 2.2, .14, .13, .20, .32 * wnd * Math.sin(ph * Math.PI), { seed: (i * 31 % 97) / 97, rot: i, stretch: 2.4 }); } // the air it pushes ahead of it
        P.rain.show(true).set({ T: st, origin: pos, vel: V(lerp(20, -90, wnd), -30, 30), alpha: .15 });
      } },
    // 3D ------------------------------------------------------------------------------------------ time bends around his grin
    { t0: 35.5, samples: 22, shutter: .6, seaSteps: 100, enter() { giantSh(); stormy(1, { hKey: V(4.0, 2.9, 1.9), hRim: V(13, 6.4, 2.2), hRim2: V(1.5, 6.0, 6.2), vignette: .5, exposure: 1.15, contrast: 1.20, fogDen: .00008 }); },
      update(t, st, u) {
        skirt(560, 1900); const p = HOV.clone().add(V(0, .08 * Math.sin(st * 2), 0)); const f = V(0, 0, 1); const q = faceQ(V(kf([[35.5, -.10], [36.2, -.22], [37.2, 0], [39, .02]], t), 0, 1), V(.03 * Math.sin(st), 1, 0).normalize());
        // he watches the blade fall, then snaps round to us with the grin
        const turn = mixPose(WATCH, GRIN, E.io3(lin(t, 35.80, 36.08))); hero(p, q, t < 36.2 ? turn : t < 36.8 ? mixPose(turn, POSES.pluck, E.io3(lin(t, 36.2, 36.5))) : mixPose(mixPose(POSES.pluck, ARC, E.io2(lin(t, 36.76, 37.06))), POSES.blow, E.io3(lin(t, 36.94, 37.38))), { dir: V(-.75, .12, -.5).normalize(), speed: 15, turb: 1.4 }, st, f, { jin: { trail: .7 } });
        const bl = bump(t, 37.42, 37.6, 38.55, 38.75); const pk = hit(t, 36.5, 5); wk.face({ smirk: kf([[35.5, .4], [35.8, .3], [36.08, 1], [37.2, .6], [38.9, 1]], t), grin: kf([[35.5, .10], [35.82, .10], [36.1, .85], [36.9, .55], [37.35, .1], [38.6, .1], [38.95, 1]], t), blow: bl, jaw: .08 * bl, squint: .3 + .35 * bl, lidL: .10 + .55 * bump(t, 36.42, 36.5, 36.56, 36.7), lidR: .05 + .35 * bump(t, 36.42, 36.5, 36.56, 36.7), browUpL: .8 * smooth(t, 35.8, 36.1) * (1 - .4 * bl), browUpR: -.1 + .3 * bl, browAngry: .25, gaze: [kf([[35.5, .45], [35.78, .45], [35.98, -.08, 'out3'], [36.35, -.05], [36.6, -.55], [36.9, -.35], [37.3, .02], [38.6, .02]], t), kf([[36.3, 0], [36.45, .2], [37.3, -.15], [38.6, 0]], t)], eyeGlow: 1.6 + .6 * pk, cheek: .5 + .5 * bl });
        giantAt(t, { swing: kf([[35.5, .64], [39, .675]], t), eyes: 6, crack: 1.3, headPitch: .2, jaw: .5, lean: .3 }); lightning(t, .8);
        // the hair
        const hp = sock('handR'); if (t > 36.5 && t < 37.75) { const k = lin(t, 36.5, 36.62) * (1 - smooth(t, 37.45, 37.75)); sp.add(2, hp.x, hp.y + .03, hp.z + .02, .10 + .22 * pk, 12, 7, 2.2, 1.1 * k, { rot: t }); sp.add(1, hp.x, hp.y + .03, hp.z + .02, .06 + .10 * pk, 10, 5.5, 1.6, k); for (let i = 0; i < 9; i++) { const a = i / 8; sp.add(1, hp.x + .012 * Math.sin(a * 5 + st * 3) + a * .02, hp.y + .015 + a * .10, hp.z + .02 + .01 * Math.cos(a * 6), .008, 16, 9, 3, k * (1 - a * .5)); } }
        const m = sock('mouth'); const T0 = story(37.5); if (t > 37.5) { const dr = V(.62, .10, 1).normalize(); P.breath.show(true).set({ T: st, T0, origin: m, dir: dr, fadeIn: .09, life: 1.4, speed: 2.8, spread: .20 }); P.breathM.show(true).set({ T: st, T0, origin: m, dir: dr, fadeIn: .09, life: 1.4, speed: 2.4, spread: .16 }); }
        eng.P.flash.set(1, .75, .35, Math.max(eng.P.flash.w, .10 * pk + 1.1 * E.in5(lin(t, 38.55, 39))));
        const e = L(0, 1.56, .05); const pos = e.clone().add(V3(spl([[35.5, [.62, -.52, 1.62]], [36.1, [.20, -.34, 1.34]], [36.7, [-.22, -.24, 1.16]], [37.5, [-.14, -.24, 1.22]], [38.6, [.08, -.22, 1.42]], [39, [.14, -.16, 1.9]]], t))).add(shake(t, .006, 2));
        cam(pos, e.clone().add(V(kf([[35.5, .02], [36.5, -.08], [39, -.04]], t), kf([[35.5, .18], [37, .08], [39, .04]], t), 0)), { fov: kf([[35.5, 40], [36.5, 36], [38.6, 37], [39, 46, 'in2']], t), roll: kf([[35.5, -.10], [37, .03], [39, .05]], t), focus: pos.distanceTo(L(0, 1.58, .13)), aperture: .009 });
        P.motes.show(true).set({ T: st, origin: pos, vel: V(-5, .5, -4), box: V(12, 7, 16), size: .008, near: .25 });
      } },
    // 3E ------------------------------------------------------------------------------------------ a thousand monkeys
    { t0: 39, samples: 18, shutter: .7, seaSteps: 90, enter() { giantSh(); stormy(1); showClones(N); },
      update(t, st, u) {
        skirt(520, 1900); if (t < 41) scud(t, .6); const wide = t >= 41; wk.root.visible = !wide; const p = HOV.clone(); const G = V(0, 2150, -5600);
        giantAt(t, { swing: kf([[39, .675], [39.8, .82, 'io2'], [40.4, .97, 'out2'], [40.99, 1], [41, .52], [42.2, .30], [43, .12]], t), swat: smooth(t, 41, 41.5) * (.5 + .5 * Math.sin((t - 41) * 3.0)), headYaw: t < 41 ? .3 * Math.sin((t - 39) * 2.6) : kf([[41, .62], [41.7, .20, 'io2'], [42.3, .30, 'io2'], [43, -.32, 'io2']], t), headPitch: .06 + .08 * Math.sin(t * 2.3), eyes: 6, jaw: .55 + .3 * Math.sin(t * 5), mood: t < 41 ? 0 : kf([[41, 0], [41.35, 1], [42.15, 1], [42.5, 2], [43, 2]], t), crack: 1.2, lean: .10 * Math.sin(t * 1.9) }); lightning(t, .8);
        const f = V(0, .02, 1); hero(p, faceQ(f), mixP([[39, 'blow'], [39.3, POSES.cockyL ? 'cockyL' : 'cocky', 'out3'], [40.4, POSES.cockyL ? 'cockyL' : 'cocky'], [41, 'surfFwd']], t), { dir: V(-.5, .2, -.7).normalize(), speed: 18, turb: 1.6 }, st, f, { lift: .30, jin: { size: 1.12 } }); wk.face({ grin: 1, smirk: .9, jaw: .3, eyeGlow: 1.6, browUpL: .7, squint: .3, cheek: 1 });
        const wa = kf([[41, .75], [43, -.35]], t), wr = kf([[41, 1750], [43, 1350]], t), wpos = V(G.x + Math.sin(wa) * wr, G.y + kf([[41, -260], [43, 60]], t), G.z + Math.cos(wa) * wr), wf = G.clone().sub(wpos).normalize(), wx = wf.clone().cross(UP).normalize();
        if (wide) for (let i = 0; i < 18; i++) { const h0 = 41.05 + i * .11, d = t - h0; if (d < 0 || d > .45) continue; const q = CL[(i * 7) % N]; const hp = G.clone().addScaledVector(wf, -330 - 60 * q.s).addScaledVector(wx, q.b * 420).add(V(0, -260 + 520 * q.r - 120, 0)); const e = Math.exp(-d * 9); sp.add(2, hp.x, hp.y, hp.z, 230 * (1 - d), 10, 6, 2, e, { rot: q.a }); sp.add(4, hp.x, hp.y, hp.z, 60 + 160 * d, 3, 1.4, .35, .6 * e, { seed: q.s }); }
        for (let i = 0; i < N; i++) { const q = CL[i], a = t - q.t; if (a < 0) { placeClone(i, V(0, -9999, 0), V(0, 0, 1), UP, .001, 0); continue; }
          let cp, cf, sc; if (!wide) { // pop out around him, wobble, then dart past the camera/away to the giant
            const fg = i % 3 === 2, ang = i * 2.399 + .4 + 1.15 * a, rr = fg ? 3.7 + 2.4 * q.r + 1.2 * a : 4.6 + 7.6 * Math.sqrt(i / N) + .9 * a; const go = E.in3(lin(a, .40 + q.s * .45, 1.55 + q.s * .5)); const at = (x) => { const w = x * 4.2 * q.w; return V(Math.cos(ang) * rr * (1 + .08 * Math.sin(w)) + .3 * Math.sin(w * 1.3), 1.0 + Math.sin(ang) * rr * .62 + .35 * Math.sin(w * 1.7), (fg ? .8 + 3.4 * q.s : -2.6 - rr * .95) + .4 * Math.cos(w)); }; const b = p.clone().add(at(a)); const tgt = V(G.x + 260 * q.b, G.y - 300 * q.s, G.z + 500); cp = b.clone().lerp(tgt, go * .9); cf = V(Math.sin(a * 5 + i) * .8, 0, 1).lerp(tgt.clone().sub(b).normalize(), smooth(go, 0, .05)).normalize(); sc = E.back(clamp(a / .16)); const pf = Math.exp(-a * 5); if (a < 1.2) { sp.add(4, b.x, b.y + .9, b.z, .9 + 1.3 * (1 - pf), 2.0, .85, .19, .5 * pf, { seed: q.s, rot: q.a }); sp.add(2, b.x, b.y + .9, b.z, 1.5, 7, 3.8, 1.2, .8 * pf ** 3); }
            for (let k = 0; k < 4; k++) sp.add(4, cp.x + (k - 1.5) * .32 - cf.x * k * .3, cp.y - .25 - .06 * k, cp.z - cf.z * k * .35, .34, 1.0, .50, .16, .30, { seed: (i * 7 + k * 13) % 31 / 31, rot: k + i });
          } else if (i < 11) { // true-scale clones streak past the lens, then away into the swarm
            const t0 = 40.85 + i * .19, at = (x) => { const k = (x - t0) / 1.15; const z = -9 + 26 * k + 620 * Math.max(0, k - .25) ** 2.2, sx = q.dir * (2.2 + 5.5 * q.s) * (1 + 2.5 * k * k), y = (q.b * 2.4 - .4) * (1 + 3 * k) + .5 * Math.sin(x * 7 + i); return wpos.clone().addScaledVector(wf, z).addScaledVector(wx, sx).add(V(0, y, 0)); };
            const k = (t - t0) / 1.15; cp = at(t); cf = at(t + .02).sub(at(t - .02)).normalize(); sc = k < 0 || k > 1.15 ? .001 : 1.25 + 9 * Math.max(0, k - .35) ** 1.5; if (sc > .01) for (let j = 0; j < 9; j++) { const tp = at(t - j * .012); sp.add(4, tp.x, tp.y - .28 * sc, tp.z, sc * (.62 + .10 * j), 2.2, 1.15, .36, .6 * (1 - j / 9), { seed: (i * 7 + j * 13) % 31 / 31, rot: j + i }); }
          } else { const at = (x) => { const th = q.a + (x - 41) * (.62 * q.w + .34) * q.dir, rr = 430 + 420 * q.r + 90 * Math.sin(x * 3 + i); return V(G.x + Math.cos(th) * rr, G.y - 120 + 520 * q.b + 110 * Math.sin(x * 2.7 * q.w + i * 1.3), G.z + Math.sin(th) * rr * .95 + 60); }; cp = at(t); cf = at(t + .03).sub(at(t - .03)).normalize(); sc = i > 78 ? .001 : 36 + 20 * q.s; if (sc > 1) for (let k = 0; k < 9; k++) { const tp = at(t - k * .020); sp.add(4, tp.x, tp.y - .26 * sc, tp.z, sc * (.52 - k * .035), 1.7, .74, .17, .42 * (1 - k / 9), { seed: (i * 7 + k * 13) % 31 / 31, rot: k + i }); } }
          placeClone(i, cp, cf, UP, Math.max(.001, sc), wide ? .42 : .10 + 1.3 * Math.exp(-a * 4.5)); }
        if (!wide) { const s0 = story(39); P.burM.show(true).set({ T: st, T0: s0, origin: p.clone().add(V(0, 1.4, -.6)), dir: V(0, .1, -1), spread: .72, jets: 18, speed: 17, drag: 2.4, life: 1.1, size: 1.9, alpha: .014, swirl: 3, swirlF: .3, near: 1.6, colA: V(2.4, 1.2, .36), colB: V(1.2, .6, .2) }); P.burE.show(true).set({ T: st, T0: s0, origin: p.clone().add(V(0, 1.4, -.4)), dir: V(0, .2, -1), spread: .72, jets: 24, speed: 26, drag: 1.9, life: 1.5, size: .020, swirl: 5, swirlF: .22, near: 1.4, alpha: .06, colA: V(12, 4.6, .9), colB: V(5, 1.2, .1) }); eng.P.flash.set(1, .70, .28, .7 * Math.exp(-u * 18));
          for (let i = 0; i < 14; i++) { const a = i * 2.399 + st * .5, r = .5 + 2.6 * Math.sqrt(i / 14) * (1 + 1.4 * u); sp.add(4, p.x + Math.cos(a) * r, p.y + 1.1 + Math.sin(a) * r * .75, p.z - 2.6 - 1.2 * u - .12 * i, 2.6 + 1.6 * u, 1.75, .88, .27, .22 * smooth(u, 0, .06) * Math.exp(-u * 4.2), { seed: (i * 7 % 14) / 14, rot: a }); } // the mist closes behind him
          for (let i = 0; i < 16; i++) { const a = i * 2.399, r = 1.25 * Math.sqrt((i + .5) / 16); sp.add(4, p.x + Math.cos(a) * r * 1.25 + .05 * Math.sin(st * 2 + i), p.y - .34 - .10 * Math.sin(i * 1.7), p.z + Math.sin(a) * r + .15, .60 + .20 * Math.sin(i * 2.3) ** 2, 1.55, .78, .22, .55 * smooth(u, .15, .5), { seed: (i * 13 % 31) / 31, rot: i + st * .3 }); }
          const pos = p.clone().add(V3(spl([[39, [.36, 1.6, 1.95]], [39.6, [1.3, .9, 3.9]], [40.4, [2.4, .25, 5.7]], [41, [3.0, -.05, 7.0]]], t))).add(shake(t, .03, 6)); cam(pos, p.clone().add(V3(spl([[39, [0, 1.56, 0]], [39.7, [0, 1.6, -.6]], [41, [-.5, 2.9, -5]]], t))), { fov: kf([[39, 42], [40, 50], [41, 54]], t), roll: kf([[39, .05], [41, -.08]], t), focus: Math.max(1.5, pos.distanceTo(p) - .1), aperture: .004 });
        } else { P.burM.show(false); P.burE.show(false); wk.root.visible = false; eng.setPuffs([]); const pos = wpos.clone().add(shake(t, .12, 5)); cam(pos, G.clone().add(V(0, kf([[41, -160], [43, -60]], t), 0)), { fov: 52, roll: kf([[41, .12], [43, -.10]], t), focus: wr }); }
      } },
  ];
}
