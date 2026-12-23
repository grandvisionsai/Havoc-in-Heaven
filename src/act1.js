// ACT 1 – the thief above the golden sea of clouds.
import * as THREE from 'three';
import { LOOKS, look, dir as DIR } from './looks.js';
import { rng } from './fx.js';
import { V, clamp, lerp, lin, smooth, E, kf, spl, n1, wob, hit, bump, arr } from './util.js';

export function shots(c) {
  const { eng, wk, peach, spears, sp, P, POSES, mixPose, mixP, setHero, L, sock, faceQ, jindou, trail, wake, shake, cam, story, ringA, ringB } = c;
  const V3 = (a) => V(a[0], a[1], a[2]);
  const F = V(0, 0, -1), UP = V(0, 1, 0), SPEED = 170, Y0 = 262; // travels toward −Z (into the sun), faces +Z = surfing backwards
  const path = (s) => V(7 * Math.sin(s * .8) + 3 * Math.sin(s * 1.9 + 1), Y0 + 4 * Math.sin(s * 1.1) + 1.4 * Math.sin(s * 2.7), -SPEED * s);
  // cloud mountains on the horizon, deep violet shadows in the billows, gold on their sunward flanks
  const MASSIF = { cWallH: 2300, cWallR0: 2600, cWallR1: 9000, cAmbT: V(.30, .30, .58), cAmbB: V(.10, .065, .20), cSun: .78, contrast: 1.28, sat: 1.16, fogDen: .000024 };
  const golden = (o = {}) => look('dawn', { ...MASSIF, ...o });
  const massif = (st) => { const m = eng.mSea.uniforms; m.cWall.value.set(0, -SPEED * st, eng.L.cWallR0, eng.L.cWallR1); };
  const lane = (dy = 30, k = .82) => { const m = eng.mSea.uniforms; m.uLane.value.set(0, Y0 - dy, 7000, k); m.uMinStep.value = 5; m.uSlope.value = .75; };
  const bank = (s) => (path(s + .05).x - 2 * path(s).x + path(s - .05).x) / .0025 * .010;

  // --- peach juggling (film time) ---------------------------------------------------------------
  const toss = [[.70, 2.00, .62, 1], [2.50, 3.50, .50, 1]]; // release, catch, apex height, spins
  const handAt = () => sock('handL').add(V(0, .085, .02));
  function peachPos(t) { const h = handAt(); for (const [a, b, ht] of toss) if (t > a && t < b) { const k = (t - a) / (b - a); return h.add(V(-.05 * Math.sin(k * Math.PI), 4 * ht * k * (1 - k), .05 * Math.sin(k * Math.PI))); } return h; }
  const air = (t) => { for (const [a, b] of toss) if (t > a && t < b) return (t - a) / (b - a); return -1; };
  function doPeach(t, glow = 1) { const p = peachPos(t); peach.group.visible = true; peach.group.position.copy(p); const k = air(t); peach.group.rotation.set(.25 + (k > 0 ? k * 5.2 : 0), t * 1.4 + (k > 0 ? k * 4 : 0), -.18 + (k > 0 ? k * 1.5 : 0)); peach.set({ glow }); return p; }

  function hero(t, st, pose, o = {}) {
    const p = path(st), tw = o.twist || 0; const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(o.pitch || 0, tw, (o.roll ?? 1) * bank(st) + (o.addRoll || 0), 'YXZ')); // identity = facing +Z
    if (o.pitch) p.add(V(0, 1.0, 0)).sub(V(0, 1.0, 0).applyQuaternion(q)); // somersaults turn about the waist, not the feet
    if (o.dy) p.y += o.dy; if (o.dz) p.z += o.dz; setHero(p, q); wk.setPose(pose); wk.wind = { dir: V(.10, .06, 1).normalize(), speed: o.wind ?? 19, turb: o.turb ?? 1 };
    const cp = path(st); if (o.dz) cp.z += o.dz; if (o.cloud !== false) jindou(st, cp, F, UP.clone().applyAxisAngle(F, -bank(st)), o.jin || {});
    return p;
  }
  const air1 = (p, st, on = 1) => { // rushing particles around the camera
    const w = V(0, 0, 60 + SPEED * .0); P.dust.show(true).set({ T: st, origin: p, vel: w, alpha: .11 * on }); P.motes.show(true).set({ T: st, origin: p, vel: V(1, .4, 26) }); };

  // --- spears -----------------------------------------------------------------------------------
  const R = rng(77), bursts = [7.0, 7.25, 7.5, 7.75, 8.0, 8.5], SP = [];
  bursts.forEach((b, bi) => { for (let i = 0; i < 38; i++) { const side = (R() - .5) * 2; SP.push({ t: b + R() * .16, b: bi, x: side * (10 + 34 * R()) + (bi % 2 ? 34 : 4), d: 42 + 66 * R(), vy: 40 + 34 * R(), aim: V((R() - .5) * 13, -1.5 + 8 * R(), 0), fly: 1.25 + .55 * R(), sc: 1.5 + 1.1 * R() }); } });
  // relative frame: everything lives in the hero's moving frame (z>0 = behind his travel, toward camera)
  const since = (t, t0) => story(t) - story(t0); // spears obey the slow-motion clock
  function spearAt(s, t) { const k = since(t, s.t) / s.fly; if (k < 0 || k > 1.35) return null; const a = V(s.x, -40, -s.d), m = V(s.x * .8, s.vy, -s.d * .62), e = V(s.aim.x, s.aim.y, 16); const q = (k) => { const u = 1 - k; return V(a.x * u * u + 2 * m.x * u * k + e.x * k * k, a.y * u * u + 2 * m.y * u * k + e.y * k * k, a.z * u * u + 2 * m.z * u * k + e.z * k * k); }; return { p: q(k), d: q(k + .012).sub(q(k)).normalize(), k }; }
  const near = [ // close passes in 1D: [time at closest, x, y, dir]
    [9.22, .85, 1.62, V(.02, -.04, 1)], [9.45, -.75, 1.35, V(-.03, 0, 1)], [9.70, .30, 2.12, V(.02, -.06, 1)], [9.84, -1.3, .95, V(.06, .02, 1)], [10.28, 2.3, 1.7, V(-.02, .03, 1)], [10.72, -.95, 1.75, V(.05, -.02, 1)], [10.9, .62, .60, V(0, .05, 1)], [11.12, 1.5, 1.9, V(-.08, -.04, 1)], [11.3, -.5, 2.3, V(0, -.08, 1)]];
  for (let i = 0; i < 26; i++) { const a = R() * Math.PI * 2, r = 1.25 + 4.2 * R(); near.push([9.98 + .44 * R(), Math.cos(a) * r, 1.15 + Math.sin(a) * r * .72, V((R() - .5) * .10, (R() - .5) * .10, 1)]); } // the ones that hang around him while time stands still
  const batted = [[10.0, V(-1.19, 1.72, .39), V(-.8, .75, .35)], [10.5, V(1.15, .82, .75), V(.9, .55, .25)]];
  function doSpears(t, h) {
    for (let i = 0; i < spears.count; i++) spears.hide(i); let n = 0; const top = spears.count - 1;
    SP.forEach((s) => { const r = spearAt(s, t); if (r && n < 240) spears.set(n++, r.p.add(h), r.d, 1.6, 22, { scale: lerp(s.sc, 1, smooth(r.k, .5, .95)) }); });
    near.forEach(([t0, x, y, d]) => { const dt = since(t, t0); if (Math.abs(dt) < .55 && n < top - 3) { const dd = d.clone().normalize(); spears.set(n++, V(x, y, .2).addScaledVector(dd, dt * 95).add(h), dd, 1.4, 14); } });
    batted.forEach(([t0, at, out]) => { const dt = since(t, t0); if (dt < -.5 || dt > .9 || n > top) return; if (dt < 0) { const dd = V(at.x * .02, -.02, 1).normalize(); spears.set(n++, at.clone().addScaledVector(dd, dt * 90 - 2.4).add(h), dd, 1.4, 14); } else { const a = dt * 24, o = out.clone().normalize(); const dd = V(Math.cos(a), Math.sin(a), .4).normalize(); spears.set(n++, at.clone().addScaledVector(o, dt * 46).add(V(0, -8 * dt * dt, 20 * dt)).add(h), dd, 1.4, 5); } });
    spears.flush();
    bursts.forEach((b, i) => spears.eruption(i, V((i % 2 ? 36 : -2) + (i - 2.5) * 5, -30, -62 - i * 9).add(h), lin(t, b, b + 1.3), 1.5));
    bursts.forEach((b, i) => { const d = t - b; if (d < 0 || d > .9) return; const q = V((i % 2 ? 36 : -2) + (i - 2.5) * 5, -26, -62 - i * 9).add(h), e = Math.exp(-d * 5); sp.add(1, q.x, q.y + 8 + d * 20, q.z, 26 + 40 * d, 6, 2.9, .8, .9 * e); sp.add(2, q.x, q.y + 6, q.z, 46, 9, 5.4, 1.8, e * e); for (let k = 0; k < 9; k++) { const a = k * 2.4 + i, u = 1 - Math.exp(-d * (3 + k % 3)); sp.add(4, q.x + Math.cos(a) * 13 * u, q.y + (6 + 5 * (k % 5)) * u * 1.7, q.z + Math.sin(a) * 10 * u, 5 + 13 * u, 3.4, 1.5, .36, .55 * (1 - d / .9), { seed: (k * 17 + i * 5) % 23 / 23, rot: a }); } });
  }

  return [
    // 1A ------------------------------------------------------------------------------------------ ECU: peach, eyes, grin
    { t0: 0, samples: 20, shutter: .55, enter() { eng.setLook(golden({ rays: .30, hKey: V(3.6, 2.75, 1.95), hFill: V(.34, .32, .42), hRim2: V(1.7, 2.8, 5.0) })); lane(44, .6); },
      update(t, st) { massif(st);
        const pose = mixP([[0, 'toss'], [.62, 'toss'], [.86, 'surfBack', 'out3'], [1.75, 'surfBack'], [2.02, 'toss'], [2.42, 'toss'], [2.66, 'surfBack', 'out3'], [3.25, 'surfBack'], [3.5, 'toss'], [4, 'surfBack']], t);
        const h = hero(t, st, pose, { roll: .4, wind: 17 });
        const pk = air(t); const pp = doPeach(t, 1 + .5 * hit(t, 2.0, 3)); const eye = L(0, 1.62, .16); const g = pp.clone().sub(eye); const up = clamp(g.y * 1.9, -.6, 1);
        const watch = Math.max(bump(t, .55, .8, 1.85, 2.15), .75 * bump(t, 2.5, 2.7, 3.2, 3.45));
        wk.face({ grin: kf([[0, .25], [.7, .35], [1.9, .45], [2.25, 1, 'out3'], [4, .95]], t), smirk: kf([[0, .5], [2.3, .8]], t), jaw: .10 * bump(t, 2.1, 2.4, 3.2, 3.8), squint: kf([[0, .25], [1.0, .05], [2.2, .42]], t), lidL: .12 * smooth(t, 2.1, 2.5), lidR: hit(t, 2.95, 9) * 0, browUpL: .5 * smooth(t, 2.05, 2.3) + .25 * watch, browUpR: .15 + .25 * watch, browAngry: .25, gaze: [lerp(.05, clamp(g.x * 1.2, -1, 1), watch), lerp(.02, up, watch)], eyeGlow: 1 + .8 * hit(t, 2.1, 2) + .2 * Math.sin(t * 5), cheek: smooth(t, 2.0, 2.4) });
        air1(h, st, .7);
        // starts tight on the peach, slides up with the toss, racks to the grin, then eases out
        const f = kf([[0, 0], [.72, 0], [1.12, .9, 'io2'], [1.9, 1], [4, 1]], t); const face = L(.02, 1.57, .05);
        const tg = pp.clone().lerp(face, f).add(V(lerp(0, .10, f), 0, 0)); const back = kf([[0, .62], [.7, .66], [1.4, 1.12, 'io2'], [2.4, .98], [3.2, 1.10], [4, 2.6, 'in3']], t);
        const dir = V(kf([[0, .62], [1.4, .30], [4, -.12]], t), kf([[0, .10], [1.4, -.12], [4, .02]], t), 1).normalize(); const pos = tg.clone().addScaledVector(dir, back * 1.25).add(shake(t, .012, 3.2));
        cam(pos, tg, { fov: kf([[0, 30], [1.4, 31], [3.4, 31], [4, 40, 'in2']], t), roll: .06 * Math.sin(t * .9), focus: lerp(pos.distanceTo(pp), pos.distanceTo(L(0, 1.58, .14)), smooth(t, .95, 1.4)), aperture: kf([[0, .013], [1.2, .010], [4, .006]], t) });
      } },
    // 1B ------------------------------------------------------------------------------------------ he drops onto the sea and carves it open
    { t0: 4, samples: 24, shutter: .7, seaSteps: 120, enter() { eng.setLook(golden({ rays: .30 })); lane(15, .80); eng.mSea.uniforms.uMinStep.value = 2.2; },
      update(t, st, u) { massif(st);
        const s4 = story(4), tOf = (s) => 4 + (s - s4); const off = (x) => V(kf([[4, 2.5], [4.45, 4.5, 'io2'], [5.02, -1.6, 'io2'], [5.6, 2.2, 'io2'], [6.3, .2, 'io2'], [7, 2.0, 'io2']], x), kf([[4, -5.0], [4.86, -12.3, 'io2'], [5.12, -12.1], [5.72, -8.0, 'io2'], [6.34, -12.0, 'io2'], [7, -9.0, 'io2']], x), kf([[4, -3], [5.05, .8, 'io2'], [5.7, -1.0, 'io2'], [7, 0, 'io2']], x));
        const pathB = (s) => path(s).add(off(tOf(s))); const e = .03, ax = (off(t + e).x - 2 * off(t).x + off(t - e).x) / (e * e); const o = off(t);
        const p = path(st).add(o); const rl = clamp(-ax * .0065, -.85, .85); const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(.10 * Math.sin(t * 3), 0, rl, 'YXZ')); setHero(p, q);
        wk.setPose(mixP([[4, 'surfBack'], [4.5, 'leanR', 'io2'], [4.95, 'leanR'], [5.25, 'leanL', 'io3'], [5.7, 'surfBack', 'io2'], [6.4, 'leanR', 'io2'], [7, 'surfBack', 'io2']], t)); wk.wind = { dir: V(.10, .06, 1).normalize(), speed: 21, turb: 1.1 };
        jindou(st, p, F, UP.clone().applyAxisAngle(F, -rl), { trail: 1.1, tail: .62 }); trail(pathB, st, { n: 90, dt: .016, s0: .9, s1: 6, k: .40, core: 1.2 });
        wk.face({ grin: 1, jaw: .25 * bump(t, 4.8, 5, 5.3, 5.6), smirk: .7, squint: .35, browUpL: .4, browAngry: .25, gaze: [0, 0], eyeGlow: 1.3, cheek: .8 }); doPeach(3.9);
        wake(p, F, 22 * bump(t, 4.4, 4.9, 6.9, 7.4), 6, .10, 520); eng.mSea.uniforms.uClear.value.set(p.x - 2.2, p.y + 4.6, p.z + .6, 6.2);
        // sheets of cloud thrown up by the carve: born at his feet, left behind in the air, so they fly at the lens
        const G = (x) => bump(x, 4.62, 4.92, 5.22, 5.5) + .8 * bump(x, 6.18, 6.34, 6.5, 6.72);
        for (let i = 0; i < 420; i++) { const n0 = Math.floor(st / .0016) - i, age = st - n0 * .0016, x = t - age, g = G(x); if (g < .03) continue; const b = p.clone().add(V(0, 0, (30 + 26 * ((n0 * .4142) % 1)) * age)); const j = n0; const h1 = (j * .618034) % 1, h2 = (j * .754877) % 1, h3 = (j * .56984) % 1; const side = h1 < .28 ? -(.25 + .5 * h2) : .35 + 1.1 * h1; const v = 1 - Math.exp(-age * 4.5);
          sp.add(0, b.x + side * (.5 + 5.0 * h3) * v, b.y - .9 + (1.0 + 10 * h2 * h2) * v * g - 7 * age * age, b.z + (h1 - .5) * 1.2, .16 + 1.75 * v * (.25 + h3), 2.1, 1.56, 1.10, .80 * g * Math.exp(-age * 3.4), { seed: h2, rot: j }); }
        const base = path(st); const pos = base.clone().add(V3(spl([[4, [-1.4, -7.0, 5.2]], [4.55, [-1.6, -10.6, 5.4]], [5.05, [-5.4, -11.6, 3.6]], [5.6, [-5.6, -10.2, 1.2]], [6.3, [-6.6, -10.9, 2.2]], [7, [-8.2, -8.2, 5.0]]], t))).add(shake(t, .03 + .12 * bump(t, 4.8, 5.05, 5.2, 5.6), 8));
        const lead = V(0, kf([[4, .9], [5.5, 1.15], [7, 1.5]], t), kf([[4, 0], [5.2, .7], [7, .2]], t)); cam(pos, p.clone().add(lead), { fov: kf([[4, 40], [5, 46, 'io2'], [5.6, 42, 'io2'], [7, 40]], t), roll: kf([[4, -.08], [4.8, .14, 'io2'], [5.4, -.16, 'io2'], [6.2, .08, 'io2'], [7, -.04]], t), focus: Math.max(1.5, pos.distanceTo(p.clone().add(V(0, 1.2, 0)))), aperture: .010 });
        air1(eng.cam.pos, st, .8); eng.P.flash.set(1, .80, .52, .30 * hit(t, 5.06, 9)); eng.P.zoomBlur = .035 * bump(t, 4.85, 5.05, 5.12, 5.4);
      } },
    // 1C ------------------------------------------------------------------------------------------ the sky behind him fills with spears
    { t0: 7, samples: 20, shutter: .7, seaSteps: 100, enter() { eng.setLook(golden({ rays: .34, sunDir: DIR(128, 13), hKey: V(4.6, 3.5, 2.4) })); lane(26); },
      update(t, st, u) { massif(st);
        const h = hero(t, st, mixP([[7, 'surfBack'], [7.6, 'surfBack'], [8.1, 'leanR'], [8.7, 'surfBack'], [9, 'leanL']], t), { wind: 20, jin: { tail: .06 } }); doPeach(3.9);
        wk.face({ grin: kf([[7, .55], [7.7, .3], [8.3, 1]], t), smirk: .8, squint: .35, browUpL: .7 * smooth(t, 7.2, 7.5), browUpR: 0, browAngry: .3, gaze: [kf([[7, 0], [7.25, .85, 'out3'], [7.9, .85], [8.15, 0]], t), 0], eyeGlow: 1.3, cheek: .7 });
        doSpears(t, h); air1(eng.cam.pos, st, .8);
        // from his eyes, down and away until the whole volley towers over him
        const pos = h.clone().add(V3(spl([[7, [-.62, 1.42, 1.55]], [7.7, [-.95, 1.05, 2.2]], [8.4, [-1.5, .25, 3.6]], [9, [-1.9, -.35, 4.6]]], t))).add(shake(t, .016 + .06 * bursts.reduce((a, b) => a + hit(t, b, 7), 0), 8));
        cam(pos, h.clone().add(V3(spl([[7, [.20, 1.60, 0]], [7.7, [.75, 1.75, 0]], [8.4, [1.5, 2.6, -1]], [9, [1.9, 3.3, -1.5]]], t))), { fov: kf([[7, 34], [8, 42, 'io2'], [9, 56]], t), roll: kf([[7, .04], [8.2, -.10, 'io2'], [9, -.16]], t), focus: Math.max(1.2, pos.distanceTo(h.clone().add(V(0, 1.5, .1)))), aperture: .008 });
      } },
    // 1D ------------------------------------------------------------------------------------------ slalom; time stops for the first clang; second clang; flip
    { t0: 9, samples: 36, shutter: .75, seaSteps: 80, enter() { eng.setLook(golden({ rays: .34, sunDir: DIR(166, 13) })); lane(26); },
      update(t, st, u) { massif(st);
        const BR = POSES.batR ? 'batR' : 'leanL', BL = POSES.batL ? 'batL' : 'leanR';
        const flip = E.io2(lin(t, 11.26, 11.76)); const pose = mixP([[9, 'leanL'], [9.4, 'leanR', 'io3'], [9.72, 'leanL', 'io3'], [9.985, BR, 'in3'], [10.38, BR], [10.5, BL, 'in2'], [10.68, BL], [11.0, 'surfBack', 'io2'], [11.18, 'toss'], [11.36, 'flipTuck', 'out3'], [11.62, 'flipTuck'], [11.78, 'surfFwd', 'out2']], t);
        const dash = 70 * E.in3(lin(t, 11.62, 12.04)); const h = hero(t, st, pose, { dz: -dash, twist: flip * Math.PI, pitch: -flip * Math.PI * 2, dy: 1.9 * Math.sin(flip * Math.PI), wind: 21, jin: { tail: .4 }, addRoll: .10 * Math.sin((st - story(9)) * 7) });
        const slow = bump(t, 9.97, 10.06, 10.34, 10.48);
        wk.face({ grin: kf([[9, 1], [9.7, .5], [10.05, 1]], t), smirk: .9, squint: .4 - .15 * slow, lidL: .9 * bump(t, 9.45, 9.55, 9.86, 9.96), lidR: .9 * bump(t, 9.45, 9.55, 9.86, 9.96), browUpL: .6 + .3 * slow, browUpR: .3, browAngry: .3, gaze: [0, .5 * bump(t, 10.9, 11.1, 11.4, 11.5)], eyeGlow: 1.4 + .5 * slow, cheek: .9 });
        if (t < 11.1) doPeach(3.9); else { const a = t - 11.1; peach.group.visible = a < .8; peach.group.position.copy(h).add(V(.45 + a * .6, 1.5 + 5.2 * a - 4.6 * a * a, .35 - a * 1.8)); peach.group.rotation.set(a * 9, a * 5, 0); peach.set({ glow: 1.6 }); }
        const hb = h.clone().add(V(0, 0, dash)); doSpears(t, hb);
        [[10.0, P.spark, ringA, batted[0][1]], [10.5, P.spark2, ringB, batted[1][1]]].forEach(([t0, pt, rg, at], i) => { const k = since(t, t0), kt = t - t0; if (k > 0 && k < .7) { const w = at.clone().add(h); pt.show(true).set({ T: st, T0: story(t0), origin: w, dir: V(at.x * 1.4, .7, i ? -.9 : .5), vel: V(0, 0, 0), spread: .62, speed: i ? 9 : 17, size: i ? .007 : .006, life: .6, swirl: .22, swirlF: .5 }); sp.add(2, w.x, w.y, w.z, .55 * (1 - k), 12, 7, 2.8, Math.exp(-kt * 9), { rot: .3 }); sp.add(1, w.x, w.y, w.z, .35 + k * 2, 5, 2.4, .7, .4 * Math.exp(-kt * 9)); eng.P.flash.w = Math.max(eng.P.flash.w, .12 * Math.exp(-kt * 20)); } });
        air1(eng.cam.pos, st, .8);
        // low front, a glide round him while the world hangs still, then profile and a whip to −Z
        const a = kf([[9, -.62], [9.95, -.30, 'io2'], [10.42, .48, 'io2'], [10.62, .70], [11.3, 1.10, 'io2'], [11.8, 1.5]], t), r = kf([[9, 3.3], [9.95, 2.45, 'io2'], [10.4, 2.25], [10.7, 3.0, 'io2'], [11.3, 3.2], [12, 4.4]], t); const pos = hb.clone().add(V(Math.sin(a) * r, kf([[9, .5], [10, 1.25, 'io2'], [10.4, 1.45], [11.2, .75, 'io2'], [12, 1.7]], t), Math.cos(a) * r)).add(shake(t, .025 * (1 - slow) + .10 * (hit(t, 10, 8) + hit(t, 10.5, 8)), 9));
        const wh = E.in3(lin(t, 11.64, 11.98)); const tg = L(0, lerp(1.12, 1.36, slow), 0).add(V(kf([[9, 0], [10, -.12], [10.6, .12], [11.2, 0]], t), 0, 0));
        cam(pos, tg, { fov: lerp(kf([[9, 48], [10, 42, 'io2'], [10.4, 40], [10.7, 46]], t), 60, wh), roll: kf([[9, .12], [10, -.10, 'io2'], [10.42, .06], [11.3, .05], [12, .35]], t), focus: Math.max(1, pos.distanceTo(h.clone().add(V(0, 1.5, .1)))), aperture: lerp(.005, .013, slow) });
        eng.P.zoomBlur = .12 * wh; eng.P.caBoost = .0016 * slow; eng.P.flash.set(1, .93, .8, Math.max(eng.P.flash.w, 1.6 * E.in3(lin(t, 11.72, 12))));
      } },
  ];
}
