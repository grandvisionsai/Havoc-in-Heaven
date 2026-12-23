// ACT 4 – the mile-high staff parts the sea of clouds.  ACT 5 – the smirk.
import * as THREE from 'three';
import { LOOKS, look, mixLook } from './looks.js';
import { REALM_LOOK, REALM_HERO, realmFlight } from './realm/index.js';
import { V, clamp, lerp, lin, smooth, E, kf, spl, n1, wob, hit, bump, arr } from './util.js';

export function shots(c) {
  const { eng, wk, realm, bigStaff, sp, P, POSES, mixPose, mixP, setHero, L, sock, faceQ, jindou, trail, shake, cam, story, ringA, ringB, ringC, bolts } = c;
  const UP = V(0, 1, 0), TAU = Math.PI * 2, V3 = (a) => V(a[0], a[1], a[2]);
  const storm = look('storm', { deck: 0, cWallH: 0, cTop: 420 }), sunset = look('sunset'), realmL = { ...REALM_LOOK };
  const impact = (s) => realm.setImpact ? realm.setImpact(s) : 0; const rsh = () => { if (realm.shadow) { eng.shadow.center.copy(realm.shadow.center); eng.shadow.radius = realm.shadow.radius; } else { eng.shadow.center.set(0, -2400, -3500); eng.shadow.radius = 5200; } };
  const TIP = 1900, FOOT = -3000; const m = eng.mSea.uniforms;
  const staffAt = (top, len, rad, gl = 1) => { bigStaff.group.visible = true; bigStaff.set({ length: len, radius: rad, glow: gl }); bigStaff.group.quaternion.identity(); bigStaff.group.position.set(0, top - len / 2, 0); };
  const wind = (d, s, tb = 1.2, rod = 1) => { wk.wind = { dir: d.normalize(), speed: s, turb: tb, rod }; };

  // growth of the staff: four surges on the beat, then the slam
  const LEN = [[47.45, 1.7], [47.5, 1.9], [47.72, 26, 'out3'], [48.0, 34], [48.22, 220, 'out3'], [48.5, 280], [48.72, 760, 'out3'], [49.0, 900], [49.38, 1470, 'in2'], [49.5, TIP - FOOT, 'in2']];
  const RAD = [[47.5, .05], [47.72, .17, 'out3'], [48.0, .19], [48.22, .30, 'out3'], [48.5, .36], [48.72, .8, 'out3'], [49.0, 1.3], [49.5, 4, 'in2']];
  // cloud hole
  const HOLE = (t) => t < 49.5 ? -1 : 60 + 9600 * (1 - Math.exp(-(t - 49.5) * .85)) * smooth(t, 49.45, 49.9) + (t - 49.5) * 260;
  const hole = (t) => { const R = HOLE(t); if (R > 0) { const w = lerp(260, 900, smooth(t, 49.5, 52)); m.uHole.value.set(0, 0, R, w); m.uRim.value.set(lerp(300, 620, smooth(t, 49.5, 50.6)) * Math.exp(-Math.max(0, t - 51) * .25), .17 + 2.6 * Math.exp(-(t - 49.5) * .8), 0, 0); m.uRimCol.value.set(5.2, 2.7, .8); } else m.uHole.value.set(0, 0, -1, 100); return R; };

  const RKT = POSES.climb || { ...POSES.rocket, aim: [.12, .42, 0] };
  // 4A path: straight up out of the storm
  const up4 = (t) => { const y = kf([[43, -330], [45.0, 380, 'lin'], [45.5, 830, 'lin'], [46.0, 1240, 'out2']], t); return V(5 * Math.sin(t * 5), y, 5 * Math.cos(t * 4.1)); };
  const leap = (t) => { const s = story(t) - story(45.75); return V(0, TIP - 60 + (t < 45.75 ? -90 * (45.75 - t) : 0) + 60 * (1 - Math.exp(-Math.max(0, s) * 1.9)) * 1.04, 0); };

  return [
    // 4A ------------------------------------------------------------------------------------------ up the throat of the storm: he climbs at the lens, passes it, and breaks into the sunset
    { t0: 43, samples: 26, shutter: .75, seaSteps: 110, enter() { m.uMinStep.value = 3; },
      update(t, st, u) {
        const k = smooth(t, 44.72, 45.02); const lk = mixLook(storm, sunset, k); lk.exposure *= kf([[43, .8], [43.5, 1.1]], t); lk.contrast = 1.2; lk.cScale = lerp(560, sunset.cScale, k); lk.cErode = lerp(.97, sunset.cErode, k); lk.cAmbT = V(.16, .20, .42).lerp(sunset.cAmbT, k); eng.setLook(lk); const p = up4(t), f = up4(t + .02).sub(up4(t - .02)).normalize(); const a = kf([[43, .5], [44.2, 1.7], [45.5, 5.0, 'io2']], t); const face = V(Math.sin(a), 0, Math.cos(a));
        face.applyAxisAngle(UP, kf([[43, .5], [43.95, .30, 'io2'], [44.22, .42], [45.0, -.5], [45.5, -.7]], t)); const q = faceQ(face.addScaledVector(f, -face.dot(f)), f); const spin = -TAU * (1 - E.out3(lin(t, 43, 43.74))); setHero(p, spin ? new THREE.Quaternion().setFromAxisAngle(f, spin).multiply(q) : q); wk.setPose(mixP([[43, 'rocket'], [43.52, 'rocket'], [43.78, 'salute', 'io2'], [44.02, 'salute'], [44.13, 'flick', 'out3'], [44.34, 'flick'], [44.68, 'coil', 'io2'], [44.79, 'coil'], [44.94, 'burstMid', 'in2'], [45.09, 'burst', 'out2'], [45.26, 'burst'], [45.5, 'surfFwd', 'io2']], t)); wind(f.clone().negate(), 24, 1.2, lerp(3.2, 1, smooth(t, 45.05, 45.5))); wk.face({ grin: .9, smirk: .7, squint: .5, browAngry: .6, eyeGlow: 1.9, gaze: [0, .3], cheek: .7, jaw: .4 * bump(t, 44.0, 44.2, 44.5, 44.7) });
        jindou(st, p.clone().addScaledVector(f, -1.75).addScaledVector(face.clone().normalize(), .35), f, face.clone().normalize(), { trail: 1.5 }); trail(up4, t, { n: 100, dt: .012, s0: 1.2, s1: 8, k: .55, core: 2.2 }); m.uClear.value.set(p.x, p.y + 4, p.z, 34);
        if (t < 45.3) m.uHole.value.set(0, 0, lerp(80, 230, smooth(t, 44.6, 45.2)), 34); // the shaft
        for (let i = 0; i < 40; i++) { const ph = (i * .381966 + t * 2.6) % 1, an = i * 2.399, r = 9 + 22 * ((i * 7) % 11) / 11; const br = .25 + 1.5 * ((i * 13) % 7) / 7; sp.add(0, p.x + Math.cos(an) * r, p.y + 60 - 130 * ph, p.z + Math.sin(an) * r, 6, lerp(.17 * br, 1.1, k), lerp(.14 * br, .55, k), lerp(.19 * br, .42, k), .42 * Math.sin(ph * Math.PI) * (1 - smooth(t, 44.7, 44.95)), { seed: (i * 31 % 97) / 97, rot: an }); }
        eng.setCloudLight(4, p.clone().addScaledVector(f, -14), 150, V(3.4, 1.55, .42).multiplyScalar(1 - .8 * k)); // his own gold on the walls of the shaft
        for (const [j, [t0, x, z]] of [[43.12, 150, -90], [43.62, -170, -60], [44.05, 60, 170], [44.5, 150, 110]].entries()) { const d = t - t0; if (d > 0 && d < .45) { const fl = Math.exp(-d * 10) + .7 * Math.exp(-Math.abs(d - .12) * 30); const y0 = up4(t0 + .15).y; eng.setCloudLight(j, V(x, y0 - 30, z), 210, V(1.5, 2.0, 3.9).multiplyScalar(fl)); if (j % 2 === 0) bolts.strike(j, V(x * .8, y0 + 170, z * .8), V(x * .55 + 25, y0 - 260, z * .6), 1.3, fl * .8, j + 40); eng.P.flash.set(.55, .72, 1.25, Math.max(eng.P.flash.w, .012 * fl)); } }
        const hh = kf([[43, 34], [43.45, 12, 'out2'], [43.86, 2.75, 'io2'], [44.16, 2.0, 'lin'], [44.32, .5, 'in2'], [44.6, -3.0, 'out2'], [45.0, -4.2], [45.5, 1.2, 'io2']], t), r = kf([[43, 8.5], [43.45, 4.2, 'out2'], [43.86, 1.72, 'io2'], [44.16, 1.45, 'lin'], [44.32, 1.75, 'in2'], [44.6, 2.9, 'out2'], [45.0, 4.4], [45.5, 11, 'in2']], t); const pos = p.clone().add(V(Math.sin(a) * r, hh, Math.cos(a) * r)).add(shake(t, .05 + .10 * bump(t, 44, 44.2, 44.3, 44.6) + .35 * hit(t, 45, 5), 8));
        cam(pos, p.clone().add(V(0, kf([[43, .8], [43.86, 1.48, 'io2'], [44.16, 1.56], [44.32, 1.9], [45.0, 2.4], [45.5, 1.0]], t), 0)), { fov: kf([[43, 60], [43.86, 44, 'io2'], [44.16, 42], [44.4, 58, 'io2'], [45.5, 54]], t), roll: kf([[43, -.9], [43.86, -.14, 'io2'], [44.16, .06], [45.0, .30, 'io2'], [45.5, .04]], t), focus: Math.max(1.2, pos.distanceTo(sock('head'))), aperture: .005 * bump(t, 43.5, 43.85, 44.18, 44.4) });
        eng.P.flash.set(eng.P.flash.x, eng.P.flash.y, eng.P.flash.z, eng.P.flash.w); if (t > 44.98) eng.P.flash.set(1, .50, .13, .34 * hit(t, 45.0, 7)); eng.P.zoomBlur = .07 * hit(t, 45, 5) + .04 * bump(t, 43, 43.2, 43.8, 44.2);
        P.motes.show(true).set({ T: st, origin: pos, vel: V(0, -46, 0), box: V(26, 34, 26) });
      } },
    // 4B ------------------------------------------------------------------------------------------ the leap, sun behind him
    { t0: 45.5, samples: 20, shutter: .6, seaSteps: 80, enter() { eng.setLook(look('sunset', { rays: .34, sunSize: .05, streak: .16, contrast: 1.20, cirrus: .52, hKey: V(5.4, 3.5, 2.2), hFill: V(.46, .34, .48) })); },
      update(t, st, u) {
        const p = leap(t); const sp0 = E.io2(lin(t, 45.8, 46.9)); const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(-TAU * sp0, .5 + .25 * u, .06 * Math.sin(st * 2), 'YXZ')); const pc = p.clone().add(V(0, 0, 0)); setHero(pc.add(V(0, .95, 0)).sub(V(0, .95, 0).applyQuaternion(q)), q);
        wk.setPose(mixP([[45.5, 'surfFwd'], [45.8, 'flipTuck', 'out3'], [46.55, 'flipTuck'], [46.95, 'leap', 'io3'], [47.42, 'leap'], [47.5, 'slam', 'in3']], t)); wind(V(.4, -.55, .5), 11, 1.4); wk.face({ grin: 1, jaw: .35 * smooth(t, 46.7, 47.2), squint: .3, browAngry: .55, eyeGlow: 2.2, gaze: [0, -.3], cheek: .8 });
        const cp = V(0, leap(45.75).y - 2 - 40 * (st - story(45.75)), 0); if (t < 46.6) { const jf = V(.35, .22, .91).normalize(); jindou(st, t < 45.75 ? p : cp, jf, UP.clone().addScaledVector(jf, -jf.y).normalize(), { trail: 1.1, size: .85 }); }
        const pos = p.clone().add(V3(spl([[45.5, [1.9, -1.0, 4.3]], [46.5, [.62, .15, 3.5]], [47.5, [.16, .45, 2.95]]], t))).add(shake(t, .01, 2)); cam(pos, p.clone().add(V(kf([[45.5, .3], [47.5, -.05]], t), kf([[45.5, .95], [46.4, 1.05], [47.5, 1.25]], t), 0)), { fov: kf([[45.5, 50], [47.5, 42]], t), roll: kf([[45.5, .12], [47.5, -.06]], t), focus: 4.8, aperture: .004 });
        const g = smooth(t, 46.7, 47.5); const tip = sock('staffTip'); sp.add(2, tip.x, tip.y, tip.z, .9 * g, 9, 6, 2.4, g, { rot: t }); P.motes.show(true).set({ T: st, origin: pos, vel: V(.5, -2.2, 1), box: V(14, 10, 14), size: .012 });
        ringC.set({ R: 1, H: 1, alpha: 0 }); eng.P.bloomBoost = 1 + .8 * g;
      } },
    // 4C ------------------------------------------------------------------------------------------ the staff grows
    { t0: 47.5, samples: 24, shutter: .7, seaSteps: 100, enter() { realm.show(false); },
      update(t, st, u) {
        eng.setLook(mixLook(sunset, realmL, .25 * smooth(t, 48.5, 49.5))); const len = kf(LEN, t), rad = kf(RAD, t); const top = TIP; staffAt(top, len, rad, .75 + .55 * Math.max(...[47.5, 48, 48.5, 49].map(x => hit(t, x, 6))));
        const p = V(0, top - .0, 0); const a = kf([[47.5, .35], [48.5, .70], [49.5, 2.3, 'in2']], t); const q = faceQ(V(Math.sin(a - .28), 0, Math.cos(a - .28))); setHero(p.clone().add(V(0, .02, 0)), q); wk.showStaff && wk.showStaff(false); wk.setPose(mixP([[47.5, 'slam'], [48.6, 'slam'], [49.4, 'perch']], t)); wind(V(-.45, .55, -.5), 20, 1.5); wk.face({ grin: 1, jaw: .4, browAngry: .6, squint: .3, eyeGlow: 2.2, gaze: [0, .55], cheek: .8 });
        const bot = top - len; for (const [i, t0] of [47.5, 48.0, 48.5, 49.0].entries()) { const k = t - t0; if (k > 0 && k < .7) { const r = [ringA, ringB, ringC, ringA][i]; r.set({ pos: V(0, bot + len * .04, 0), R: rad * 2 + (4 + len * .13) * (1 - Math.exp(-k * 5)), H: 2 + len * .06, alpha: 1.5 * Math.exp(-k * 6), col: V(8, 4.4, 1.3), nf: 30 }); } }
        sp.add(2, 0, bot, 0, rad * 6 + len * .05, 11, 7, 2.8, .9); sp.add(1, 0, bot, 0, rad * 4 + len * .03, 9, 5, 1.6, .7);
        // vertigo: over his shoulder and straight down the staff as it leaps away towards the clouds
        const drop = kf([[48.42, 0], [48.72, 80, 'in2'], [49.0, 430, 'lin'], [49.5, 1150, 'lin']], t); const D = kf([[47.5, 2.5], [47.95, 2.3], [48.42, 2.4, 'io2'], [48.8, 5.5, 'io2'], [49.5, 17]], t), HH = kf([[47.5, .9], [47.95, 3.3, 'io2'], [48.5, 4.4, 'io2'], [49.1, 5.4], [49.5, 6.6]], t), dn = kf([[47.5, -.80], [47.95, .8, 'io2'], [48.5, 1.5, 'io2'], [49.1, 2.2], [49.5, 4.4, 'in2']], t);
        const pos = V(Math.sin(a) * D, top + HH - drop, Math.cos(a) * D).add(shake(t, .035 * (1 + 3 * hit(t, 48, 6) + 3.5 * hit(t, 48.5, 6) + 4.5 * hit(t, 49, 6)), 9)); cam(pos, V(0, lerp(top - dn, pos.y - 52, smooth(t, 48.40, 48.70)), 0), { fov: kf([[47.5, 50], [48.0, 58], [48.5, 62], [49.0, 80, 'io2'], [49.5, 88]], t), roll: kf([[47.5, .16], [48.5, -.10, 'io2'], [49.5, .75, 'in2']], t), focus: Math.max(1.5, pos.distanceTo(p) - .3) });
        eng.P.zoomBlur = .07 * smooth(t, 48.5, 48.8); eng.P.flash.set(1, .78, .4, .11 * Math.max(...[47.5, 48, 48.5, 49].map(x => hit(t, x, 11)))); eng.P.caBoost = .003 * Math.max(...[48, 48.5, 49].map(x => hit(t, x, 8)));
      } },
    // 4D ------------------------------------------------------------------------------------------ DROP: the sea of clouds parts
    { t0: 49.5, samples: 16, shutter: .6, seaSteps: 130, enter() { realm.show(true); rsh(); wk.root.visible = false; },
      update(t, st, u) {
        wk.root.visible = false; { const l4 = mixLook(sunset, realmL, .25 + .75 * smooth(t, 49.6, 51.8)); l4.contrast = 1.24; l4.fogDen *= .7; eng.setLook(l4); } staffAt(TIP, TIP - FOOT, 20, 1.6 + 2.2 * hit(t, 49.5, 1.4)); const R = hole(t); realm.update && realm.update(t); impact(t - 49.5);
        ringA.set({ pos: V(0, 60, 0), R: R * 1.02, H: 900 * Math.exp(-u * .5) + 200, alpha: 1.25 * Math.exp(-u * 1.05), col: V(6.4, 3.3, .95), nf: 90 }); ringB.set({ pos: V(0, 120, 0), R: R * .72, H: 420, alpha: .7 * Math.exp(-u * 1.5), col: V(8, 5, 2), nf: 70 });
        sp.add(1, 0, 60, 0, 2200 + 1800 * u, 5, 2.6, .8, .55 * Math.exp(-u * 3.0)); sp.add(2, 0, 150, 0, 3600, 9, 5.4, 1.9, Math.exp(-u * 4)); eng.setCloudLight(0, V(0, 200, 0), 1500 + 3200 * u, V(9, 4.6, 1.4).multiplyScalar(Math.exp(-u * 1.1)));
        const w = TIP; sp.add(2, 0, w + 6, 0, 90, 7, 4.6, 1.8, .7, { rot: .2 });
        const pos = V3(spl([[49.5, [2300, 1900, 3600]], [50.6, [1500, 2850, 5000]], [52.5, [500, 3500, 5600]]], t)).add(shake(t, 34 * hit(t, 49.5, 2.0) + 4, 7)); cam(pos, V3(spl([[49.5, [0, 900, 0]], [50.6, [0, 100, -300]], [52.5, [0, -700, -1300]]], t)), { fov: kf([[49.5, 62], [50.2, 56], [52.5, 50]], t), roll: kf([[49.5, -.12], [52.5, .03]], t), focus: 6000 });
        eng.P.flash.set(1, .80, .46, 1.5 * Math.exp(-u * 9)); eng.P.caBoost = .006 * Math.exp(-u * 3); eng.P.zoomBlur = .09 * Math.exp(-u * 3.2);
      } },
    // 4E ------------------------------------------------------------------------------------------ the endless Heavenly Realm
    { t0: 52.5, samples: 16, shutter: .6, seaSteps: 110, enter() { realm.show(true); const fs = realm.flightShadow; if (fs) { eng.shadow.center.copy(fs.center); eng.shadow.radius = fs.radius; } else rsh(); eng.setLook(realmL); wk.root.visible = false; },
      update(t, st, u) {
        wk.root.visible = false; staffAt(TIP, TIP - FOOT, 20, 1.5); hole(t); m.uHole.value.set(0, 0, 17000, 1500); m.uRim.value.set(520, .10, 0, 0); realm.update && realm.update(t); impact(t - 49.5);
        // low flight: over the lotus lake, down the river between the peaks, then up to the mountain palace
      const U = (q) => kf([[52.5, .02], [53.0, .17, 'lin'], [54.2, .66, 'lin'], [55, .90, 'out2']], q), fu = U(t), ah = .15; const pos = realmFlight(fu).add(shake(t, 1.6, 3)); const H0 = V(REALM_HERO.x - 60, -2060, REALM_HERO.z), a1 = realmFlight(Math.min(1, fu + ah)), look1 = a1.lerp(H0, smooth(t, 53.7, 54.7));
      const d0 = realmFlight(Math.min(1, fu + .03)).sub(realmFlight(fu)), d1 = realmFlight(Math.min(1, fu + .16)).sub(realmFlight(Math.min(.97, fu + .13))); const turn = (d0.x * d1.z - d0.z * d1.x) / Math.max(1, d0.length() * d1.length());
      cam(pos, look1, { fov: kf([[52.5, 64], [54.0, 60], [55, 46]], t), roll: clamp(-turn * .55, -.34, .34) * (1 - smooth(t, 54.0, 54.8)), focus: 1500 });
        eng.P.flash.set(1, .9, .62, .35 * Math.exp(-u * 5));
      } },
    // 5 ------------------------------------------------------------------------------------------- perched on the tip of the world
    { t0: 55, samples: 20, shutter: .5, seaSteps: 100, enter() { realm.show(true); rsh(); eng.setLook(look('realm', { ...REALM_LOOK, hKeyDir: V(.55, .42, .72).normalize(), rays: .34, hKey: V(4.6, 3.4, 2.2) })); },
      update(t, st, u) {
        hole(56.5); m.uHole.value.set(-400, -900, 11500, 2600); m.uRim.value.set(520, .03, 0, 0); impact(-1); realm.update && realm.update(t); const top = TIP, rad = .60; bigStaff.group.visible = true; bigStaff.set({ length: 3000, radius: rad, glow: 1.0 }); bigStaff.group.position.set(0, top - 1500, 0); bigStaff.group.quaternion.identity();
        const tn = smooth(t, 57.35, 58.0); const p = V(0, top, 0); setHero(p, faceQ(V(-.92, 0, -.39).normalize())); wk.showStaff && wk.showStaff(false); wk.setPose(mixPose(POSES.perch, POSES.perchGlance, tn)); wind(V(.85, .10, .35), kf([[55, 15], [58, 11], [60, 13]], t), 1.0);
        const wkk = bump(t, 58.72, 58.80, 58.92, 59.05); wk.face({ grin: kf([[57.4, .15], [58.3, .2], [58.62, .72, 'out3'], [60, .8]], t), smirk: kf([[57.4, .5], [58.4, .6], [58.6, 1, 'out3']], t), squint: .2 + .2 * smooth(t, 58.3, 58.7), lidL: .06, lidR: .06 + 0 * wkk, browUpL: .15 + .7 * smooth(t, 58.35, 58.6), browUpR: -.05, browAngry: .2, gaze: [kf([[55, 0], [57.2, 0], [57.45, .7], [58.1, .1]], t), .02], eyeGlow: 1.3 + 1.4 * hit(t, 58.5, 2.2), cheek: smooth(t, 58.4, 58.7) });
        const a = kf([[55, 1.75], [57.4, .55, 'io2'], [60, .12, 'out2']], t); const r = kf([[55, 11], [57.3, 4.4, 'io2'], [58.4, 1.95, 'io2'], [60, 1.55]], t), hgt = kf([[55, 13.5], [55.6, 12.3], [57.3, 1.5, 'io2'], [58.4, 1.18], [60, 1.14]], t); const hd = sock('head'); const pos = V(p.x + Math.sin(a) * r, top + hgt, p.z + Math.cos(a) * r).add(shake(t, .012, 1.6)); const tg = p.clone().add(V(0, -1.2, 0)).lerp(hd.clone().add(V(kf([[57, .3], [60, .10]], t), .03, 0)), smooth(t, 55.6, 57.6));
        cam(pos, tg, { fov: kf([[55, 50], [57.5, 40], [60, 33]], t), roll: kf([[55, -.06], [58, .02]], t), focus: Math.max(1, pos.distanceTo(hd) - .12), aperture: .006 });
        const ey = sock('eyes'); const tw = t - 58.72; if (tw > 0 && tw < .5) { const d = pos.clone().sub(ey).normalize(), rt = d.clone().cross(UP).normalize(); ey.addScaledVector(d, .12).addScaledVector(rt, -.047); sp.add(2, ey.x, ey.y + .004, ey.z, .075 * Math.sin(tw / .5 * Math.PI), 8, 5.4, 2.4, 1, { rot: tw * 1.4 }); }
        P.petals.show(true).set({ T: st, origin: pos, vel: V(5, -.8, 2.4), size: .04, lit: V(.5, .45, .5), box: V(26, 16, 30) }); P.motes.show(true).set({ T: st, origin: pos, vel: V(3, .4, 1.4), box: V(16, 9, 16), size: .012 });
      } },
  ];
}
