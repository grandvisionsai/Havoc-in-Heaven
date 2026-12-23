// ACT 1 – the thief above the golden sea of clouds.
import * as THREE from 'three';
import { LOOKS, look, dir as DIR } from '/src/looks.js';
import { rng } from '/src/fx.js';
import { V, clamp, lerp, lin, smooth, E, kf, spl, n1, wob, hit, bump, arr } from '/src/util.js';
import { body } from '/src/wukong/acting.js';
import { Tof, tauOf } from '/src/v3/timeline.js';

export function shots(c) {
  const { eng, wk, peach, spears, sp, P, POSES, mixPose, mixP, setHero, L, sock, faceQ, jindou, trail, wake, shake, cam, story, ringA, ringB } = c;
  const V3 = (a) => V(a[0], a[1], a[2]);
  const F = V(0, 0, -1), UP = V(0, 1, 0), SPEED = 170, Y0 = 262; // travels toward −Z (into the sun), faces +Z = surfing backwards
  const sA = story(3.62), sB = story(4.98); const path = (s) => V(7 * Math.sin(s * .8) + 3 * Math.sin(s * 1.9 + 1), Y0 + 4 * Math.sin(s * 1.1) + 1.4 * Math.sin(s * 2.7) + 45 * (1 - smooth(s, sA, sB)), -SPEED * s);
  // cloud mountains on the horizon, deep violet shadows in the billows, gold on their sunward flanks
  const MASSIF = { cWallH: 2300, cWallR0: 2600, cWallR1: 9000, cAmbT: V(.30, .30, .58), cAmbB: V(.10, .065, .20), cSun: .78, contrast: 1.28, sat: 1.16, fogDen: .000024 };
  const golden = (o = {}) => look('dawn', { ...MASSIF, ...o });
  const massif = (st) => { const m = eng.mSea.uniforms; m.cWall.value.set(0, -SPEED * st, eng.L.cWallR0, eng.L.cWallR1); };
  const lane = (dy = 30, k = .82) => { const m = eng.mSea.uniforms; m.uLane.value.set(0, Y0 - dy, 7000, k); m.uMinStep.value = 5; m.uSlope.value = .75; };
  const bank = (s) => (path(s + .05).x - 2 * path(s).x + path(s - .05).x) / .0025 * .010;

  // the carves of the second shot. His weight goes into every turn a moment before it comes and rolls through it; it used to snap from edge to edge in two frames
  const carve = (x) => V(kf([[4, 0], [4.45, 4.5, 'io2'], [5.02, -1.6, 'io2'], [5.6, 2.2, 'io2'], [6.3, .2, 'io2'], [7, 0, 'io2']], x), kf([[4, 0], [4.86, -12.3, 'io2'], [5.12, -12.1], [5.72, -8.0, 'io2'], [6.05, -10.6, 'io2'], [7, 0, 'io2']], x) + kf([[5.53, 0], [5.81, -.28], [5.93, .17], [6.13, 0]], x) + kf([[6.21, 0], [6.46, .22], [6.58, -.15], [6.86, 0]], x) /* he hopped in the picture: the lag of the lens changed sides within three frames */, kf([[4, 0], [5.05, .8, 'io2'], [5.7, -1.0, 'io2'], [7, 0, 'io2']], x));
  const lean = (t) => { if (t < 3.7 || t > 7.3) return 0; let r = 0; for (let i = -6; i <= 6; i++) { const x = t + i * .034, e = .03; r += (7 - Math.abs(i)) / 49 * clamp(-(carve(x + e).x - 2 * carve(x).x + carve(x - e).x) / (e * e) * .0065, -.85, .85); } return r; };
  // --- peach juggling (film time) ---------------------------------------------------------------
  const toss = [[.70, 2.00, .62, 1], [2.50, 3.50, .50, 1]]; // release, catch, apex height, spins
  const handAt = () => sock('handL').add(V(0, .085, .02));
  // in the air it follows its own arc from the point where the hand lets go to the point where it comes back, whatever the hand does meanwhile
  const REL = [[[.378, 1.555, .44], [.354, 1.66, .398]], [[.374, 1.44, .457], [.354, 1.606, .428]]];
  function peachPos(t) { const h = handAt().add(V(0, -.05, .03).multiplyScalar(bump(t, 1.90, 1.93, 2.17, 2.33) + bump(t, 3.40, 3.43, 3.64, 3.80))) /* after a catch the hand is turned: it hovered 4 cm above it */; for (let i = 0; i < toss.length; i++) { const [a, b, ht] = toss[i]; if (t > a && t < b) { const k = (t - a) / (b - a), A = L(...REL[i][0]), D = L(...REL[i][1]), fly = smooth(t, a, a + .05) * (1 - smooth(t, b - .07, b)); return h.lerp(A.lerp(D, k).add(V(0, 4 * ht * k * (1 - k), 0)), fly); } } return h; }
  const UP1 = [.405, 1.74, .30]; // where the hand is when it lets go for the big throw
  const air = (t) => { for (const [a, b] of toss) if (t > a && t < b) return (t - a) / (b - a); return -1; };
  function doPeach(t, glow = 1) { const p = peachPos(t); peach.group.visible = true; peach.group.position.copy(p); const k = air(t); const k1 = k > 0 ? k * Math.PI * 2 : 0; peach.group.rotation.set(.25 + k1, t * 1.4 + k1, -.18); peach.set({ glow }); return p; }

  function hero(t, st, o = {}) {
    const p = path(st), tw = o.twist || 0; const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(o.pitch || 0, tw, (o.roll ?? 1) * bank(st) + (o.addRoll || 0), 'YXZ')); // identity = facing +Z
    if (o.pitch) p.add(V(0, 1.0, 0)).sub(V(0, 1.0, 0).applyQuaternion(q)); // somersaults turn about the waist, not the feet
    if (o.dy) p.y += o.dy; if (o.dz) p.z += o.dz; setHero(p, q); wk.setPose(body(t)); wk.wind = { dir: V(.10, .06, 1).normalize(), speed: o.wind ?? 19, turb: o.turb ?? 1 };
    const cp = path(st); if (o.dz) cp.z += o.dz; if (o.cloud !== false) jindou(st, cp, F, UP.clone().applyAxisAngle(F, -bank(st)), { tail: TAIL(t) });
    return p;
  }
  const TAIL = (t) => kf([[0, .8], [4, .62], [6.4, .62], [7.4, .12], [8.8, .12], [9.6, .3], [12, .45]], t);
  const air1 = (p, st, on = 1) => { // rushing particles around the camera
    const w = V(0, 0, 60 + SPEED * .0); P.dust.show(true).set({ T: st, origin: p, vel: w, alpha: .11 * on }); P.motes.show(true).set({ T: st, origin: p, vel: V(1, .4, 26) }); };

  // --- spears -----------------------------------------------------------------------------------
  const R = rng(77), bursts = [7.0, 7.25, 7.5, 7.75, 8.0, 8.5], SP = [];
  bursts.forEach((b, bi) => { for (let i = 0; i < 26; i++) { const side = (R() - .5) * 2; SP.push({ t: b + R() * .16, b: bi, x: side * (10 + 34 * R()) + (bi % 2 ? 34 : 4), d: 42 + 66 * R(), vy: 88 + 46 * R(), aim: V((R() - .5) * 13, -1.5 + 8 * R(), 0), fly: 1.5 + .6 * R(), sc: 1.5 + 1.1 * R() }); } });
  // relative frame: everything lives in the hero's moving frame (z>0 = behind his travel, toward camera)
  const since = (t, t0) => story(t) - story(t0); // spears obey the slow-motion clock
  const pathOf = (s) => { const a = V(s.x * 1.5, -40, -s.d * 1.9), m = V(s.x * .9, s.vy, -s.d * .85), e = V(s.aim.x, s.aim.y - 6, 7); return (k) => { const u = 1 - k; return V(a.x * u * u + 2 * m.x * u * k + e.x * k * k, a.y * u * u + 2 * m.y * u * k + e.y * k * k, a.z * u * u + 2 * m.z * u * k + e.z * k * k); }; };
  SP.forEach((s, i) => { const p = pathOf(s); let k = 1; while (k > .4 && p(k).z > 0) k -= .004; const c = p(k), r = Math.hypot(c.x, Math.max(0, c.y - 1.7, -c.y)); if (r < 1.5) s.aim.x += (c.x < 0 ? -1 : 1) * (Math.sqrt(2.25 - (r * r - c.x * c.x)) - Math.abs(c.x)) / (k * k); let far = 0; for (let k = .6; k < 1.35; k += .004) { const w = p(k); if (w.z > -1.1 && w.z < 1.4 && w.y > -.2 && w.y < 2.3 && w.x > -.3 && w.x < 2.3) far = Math.max(far, (2.3 - w.x) / (k * k)); } s.aim.x += far; /* nor through the cape at his side */ s.roll = i * 2.4; }); // the volley itself never goes through him; the close ones are aimed by hand below
  function spearAt(s, t) { const k = (s.b ? .44 : .30) + (since(t, s.t) + .25) / s.fly; if (k < (s.b ? .44 : .30) || k > 1.35) return null; const q = pathOf(s); return { p: q(k), d: q(k + .012).sub(q(k)).normalize(), k }; }
  const near = [ // close passes in 1D: [time at closest, x, y, dir]
    [9.22, .52, 1.52, V(.02, -.02, 1)], [9.59, -.46, 1.44, V(-.03, 0, 1)], [9.72, .40, 1.84, V(.02, -.03, 1)], [9.92, .56, 1.58, V(.03, .01, 1)], /* each goes where his head was a moment ago */ [10.28, 2.3, 1.7, V(-.02, .03, 1)], [10.72, -.95, 1.75, V(.05, -.02, 1)], [10.9, .71, .46, V(0, .05, 1)], [11.12, 1.5, 1.9, V(-.08, -.04, 1)], [11.3, -.5, 2.3, V(0, -.08, 1)]];
  for (let i = 0; i < 26; i++) { const a = R() * Math.PI * 2, r = 1.25 + 4.2 * R(); near.push([9.98 + .44 * R(), Math.cos(a) * r, 1.15 + Math.sin(a) * r * .72, V((R() - .5) * .10, (R() - .5) * .10, 1)]); } // the ones that hang around him while time stands still
  const batted = [[10.0, V(-.76, 1.94, 1.09), V(-.92, .27, -.05), 1.7, 24, .25, 19, .48, .55, .018], [10.503, V(.16, 2.05, .52), V(.80, -.55, -.35), 2.1, 42, .12, 20, .6, .6, .014],
    [8.888, V(-.455, .88, .485), V(-.86, .46, .22), 1.0, 24, .10, 8, .35, .30, .012, V(.30, -.70, .65)]]; // the first one, T 10.71: comes down out of the volley at his right side, the end of the staff catches it on the way up (last number: where it flies) // time, where staff and spear meet, which way the staff sweeps, how far ahead of the spear's middle it is struck, speed it is thrown with, share of its own flight that is left, tumbling (rad per second); then the shove of the staff itself, which outruns the slow motion: metres, turn, how fast (tau)
  function doSpears(t, h) {
    for (let i = 0; i < spears.count; i++) spears.hide(i); let n = 0; const top = spears.count - 1;
    SP.forEach((s, i) => { if (i === 123) return; /* went through his forearm at T 10.58; the one he bats away now comes instead */ const r = spearAt(s, t); if (r && n < 240) spears.set(n++, r.p.add(h), r.d, 1.6, 22, { scale: lerp(s.sc, 1, smooth(r.k, .5, .95)) * smooth(r.k, s.b ? .44 : .30, s.b ? .55 : .42), spin: s.roll + 5 * since(t, s.t) }); });
    near.forEach(([t0, x, y, d], i) => { const dt = since(t, t0); if (Math.abs(dt) < .55 && n < top - 3) { const dd = d.clone().normalize(); spears.set(n++, V(x, y, .2).addScaledVector(dd, dt * 95).add(h), dd, 1.4, 14, { scale: smooth(dt, -.55, -.42), spin: i * 2.4 + 5 * dt }); } });
    batted.forEach(([t0, at, out, arm, v, keep, w, shove, turn, tk, way], i) => { const dt = since(t, t0); if (dt < -.5 || dt > 1.5 || n > top) return; const dd = (way ? way.clone() : V(at.x * .02, -.02, 1)).normalize(), c0 = at.clone().addScaledVector(dd, -arm); if (dt < 0) { spears.set(n++, c0.addScaledVector(dd, dt * 90).add(h), dd, 1.4, 14, { scale: smooth(dt, -.5, -.38), spin: 1 + i }); return; } // struck near the point: the point goes with the staff, the butt swings the other way, and it tumbles off about its own middle
      const o = out.clone().addScaledVector(dd, -out.dot(dd)).normalize(), q = 1 - Math.exp(-(t - t0) / tk), a = w * dt + turn * q, d2 = dd.clone().multiplyScalar(Math.cos(a)).addScaledVector(o, Math.sin(a)); spears.set(n++, c0.addScaledVector(dd, 90 * keep * dt).addScaledVector(out.clone().normalize(), v * dt + shove * q).add(V(0, -5 * dt * dt, 0)).add(h), d2, lerp(1.4, .5, smooth(dt, 0, .03)), 14 * (1 - smooth(dt, 0, .02)), { scale: 1 - smooth(dt, 1.1, 1.5), spin: 1 + i }); });
    spears.flush();
    bursts.forEach((b, i) => spears.eruption(i, V((i % 2 ? 36 : -2) + (i - 2.5) * 5, -30, -62 - i * 9).add(h), lin(t, b, b + 1.3), 1.5));
    bursts.forEach((b, i) => { const d = t - b; if (d < 0 || d > .9) return; const q = V((i % 2 ? 36 : -2) + (i - 2.5) * 5, -26, -62 - i * 9).add(h), e = Math.exp(-d * 5); sp.add(1, q.x, q.y + 8 + d * 20, q.z, 26 + 40 * d, 6, 2.9, .8, .9 * e); sp.add(2, q.x, q.y + 6, q.z, 46, 9, 5.4, 1.8, e * e); for (let k = 0; k < 9; k++) { const a = k * 2.4 + i, u = 1 - Math.exp(-d * (3 + k % 3)); sp.add(4, q.x + Math.cos(a) * 13 * u, q.y + (6 + 5 * (k % 5)) * u * 1.7, q.z + Math.sin(a) * 10 * u, 5 + 13 * u, 3.4, 1.5, .36, .55 * (1 - d / .9), { seed: (k * 17 + i * 5) % 23 / 23, rot: a }); } });
  }

  // the somersault after the Peach (T 14.54 to 15.08). The lens is tied to his feet and swings round with them, so in the picture he used to drop out at the bottom while he was upside down.
  // The lens stays as it is; his waist now runs on one clean arc in front of it: up, over the top, down onto the cloud. He turns fast, hangs head down for a moment, turns fast again
  const FA = 349 / 24, FB = 361 / 24, FE = 362 / 24, flip0 = (t) => E.io2(lin(t, 11.26, 11.76)), dash0 = (t) => 70 * E.in3(lin(t, 11.62, 12.04));
  const TURN = (() => { const N = 200, a = [0]; for (let i = 1; i <= N; i++) { const k = (i - .5) / N; a.push(a[i - 1] + smooth(k, 0, .30) * (1 - smooth(k, .62, 1)) * (1 - .40 * Math.exp(-(((k - .46) / .11) ** 2)))); } return (k) => { const x = clamp(k) * N, i = Math.min(N - 1, Math.floor(x)); return lerp(a[i], a[i + 1], x - i) / a[N]; }; })();
  // a small shower of sparks for the first clang: five frames, half as big as the next one
  function clang(t, st, h) { const [t0, at] = batted[2], k = since(t, t0), w = at.clone().add(h); if (k <= 0 || k > .26) return; P.spark2.show(true).set({ T: st, T0: story(t0), origin: w, dir: V(-.9, .6, .35), vel: V(0, 0, 0), spread: .60, speed: 13, size: .0055, life: .24, swirl: .22, swirlF: .5 }); const e = Math.exp(-k * 22); sp.add(2, w.x, w.y, w.z, .34 * (1 - k), 12, 7, 2.8, e, { rot: .5 }); sp.add(1, w.x, w.y, w.z, .20 + k * 1.6, 5, 2.4, .7, .35 * e); eng.P.flash.w = Math.max(eng.P.flash.w, .05 * e); }
  const waist = (T) => { const t = tauOf(T); return path(story(t)).add(V(0, 1 + 1.9 * Math.sin(flip0(t) * Math.PI), -dash0(t))); };
  function somersault(t, roll) { const S = c.solved, T = Tof(t); if (!S || T <= FA || T >= FE) return; const f = lerp(TURN((T - FA) / (FE - FA)), 1, flip0(tauOf(FA))), q = new THREE.Quaternion().setFromEuler(new THREE.Euler(-f * Math.PI * 2, f * Math.PI, roll, 'YXZ')), w = waist(T);
    if (T < FB) { const rel = (x) => waist(x).sub(S(x).p), e = 1 / 24, l = 12, k = (T - FA) / (FB - FA), k2 = k * k, k3 = k2 * k, A = rel(FA), B = rel(FB); w.copy(A).sub(rel(FA - e)).multiplyScalar(l * (k3 - 2 * k2 + k)).addScaledVector(A, 2 * k3 - 3 * k2 + 1).addScaledVector(B, 3 * k2 - 2 * k3).add(rel(FB + e).sub(B).multiplyScalar(l * (k3 - k2))).add(S(T).p); w.y += .45 * Math.sin(k * Math.PI) ** 2; }
    setHero(w.sub(V(0, 1, 0).applyQuaternion(q)), q); }

  const wide = (t) => lerp(.39, 1, smooth(t, 4.6, 5.1)) * (1 - smooth(t, 9.2, 9.8)); // cape: the wind is behind him, let it stream forward past his left side (side > 1, see cloth.js)
  return [
    // 1A ------------------------------------------------------------------------------------------ ECU: peach, eyes, grin
    { t0: 0, samples: 20, shutter: .55, enter() { eng.setLook(golden({ rays: .30, hKey: V(3.6, 2.75, 1.95), hFill: V(.34, .32, .42), hRim2: V(1.7, 2.8, 5.0) })); lane(44, .6); },
      update(t, st) { massif(st);
        const h = hero(t, st, { roll: lerp(.4, 1, smooth(t, 3.4, 4)), addRoll: lean(t), wind: 17 }); wk.wind.side = 1 + .9 * wide(t); wk.wind.lift = .15 * wide(t); wk.wind.loose = smooth(t, 3.42, 3.52) * (1 - smooth(t, 3.88, 3.98));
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
        const s4 = story(4), tOf = (s) => 4 + (s - s4); const off = carve;
        const pathB = (s) => path(s).add(off(tOf(s))); const o = off(t);
        const p = path(st).add(o); const rl = lean(t) + bank(st); const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(.10 * Math.sin(t * 3) * bump(t, 4, 4.3, 6.6, 7), 0, rl, 'YXZ')); setHero(p, q);
        wk.setPose(body(t)); wk.wind = { dir: V(.10, .06, 1).normalize(), speed: 21, turb: 1.1 }; wk.wind.side = 1 + .9 * wide(t); wk.wind.lift = .15 * wide(t); wk.wind.flat = smooth(t, 6.60, 6.70); /* belt strips do not whip up in front of chest and Peach when he drops or rises */
        jindou(st, p, F, UP.clone().applyAxisAngle(F, -rl), { tail: TAIL(t) }); trail(pathB, st, { n: 90, dt: .016, s0: .9, s1: 6, k: .40, core: 1.2 });
        wk.face({ grin: 1, jaw: .25 * bump(t, 4.8, 5, 5.3, 5.6), smirk: .7, squint: .35, browUpL: .4, browAngry: .25, gaze: [0, 0], eyeGlow: 1.3, cheek: .8 }); doPeach(t); if (t > 6.3) doSpears(t, p);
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
    { t0: 7, samples: 20, shutter: .7, seaSteps: 100, enter() { eng.setLook(golden({ rays: .34, hKey: V(4.6, 3.5, 2.4) })); lane(26); },
      update(t, st, u) { massif(st);
        const h = hero(t, st, { wind: 20, addRoll: lean(t), jin: { tail: .06 } }); wk.wind.side = 1 + .9 * wide(t); wk.wind.lift = .15 * wide(t); wk.wind.flat = 1 - smooth(t, 7.10, 7.30) + smooth(t, 8.0, 8.1) * (1 - smooth(t, 8.46, 8.58)); doPeach(t);
        wk.face({ grin: kf([[7, .55], [7.7, .3], [8.3, 1]], t), smirk: .8, squint: .35, browUpL: .7 * smooth(t, 7.2, 7.5), browUpR: 0, browAngry: .3, gaze: [kf([[7, 0], [7.25, .85, 'out3'], [7.9, .85], [8.15, 0]], t), 0], eyeGlow: 1.3, cheek: .7 });
        doSpears(t, h); clang(t, st, h); air1(eng.cam.pos, st, .8);
        // from his eyes, down and away until the whole volley towers over him
        const pos = h.clone().add(V3(spl([[7, [-.62, 1.42, 1.55]], [7.7, [-.95, 1.05, 2.2]], [8.4, [-1.5, .25, 3.6]], [9, [-1.9, -.35, 4.6]]], t))).add(shake(t, .016 + .06 * bursts.reduce((a, b) => a + hit(t, b, 7), 0), 8));
        cam(pos, h.clone().add(V3(spl([[7, [.20, 1.60, 0]], [7.7, [.75, 1.75, 0]], [8.4, [1.5, 2.6, -1]], [9, [1.9, 3.3, -1.5]]], t))), { fov: kf([[7, 34], [8, 42, 'io2'], [9, 56]], t), roll: kf([[7, .04], [8.2, -.10, 'io2'], [9, -.16]], t), focus: Math.max(1.2, pos.distanceTo(h.clone().add(V(0, 1.5, .1)))), aperture: .008 });
      } },
    // 1D ------------------------------------------------------------------------------------------ slalom; time stops for the first clang; second clang; flip
    { t0: 9, samples: 36, shutter: .75, seaSteps: 80, enter() { eng.setLook(golden({ rays: .34 })); lane(26); },
      update(t, st, u) { massif(st);
        const flip = flip0(t);
        const dash = dash0(t); const h = hero(t, st, { dz: -dash, twist: flip * Math.PI, pitch: -flip * Math.PI * 2, dy: 1.9 * Math.sin(flip * Math.PI), wind: 21, jin: { tail: .4 }, addRoll: .10 * Math.sin((st - story(9)) * 7) }); somersault(t, bank(st) + .10 * Math.sin((st - story(9)) * 7)); wk.wind.side = .6 + 1.3 * wide(t); wk.wind.lift = .15 * wide(t); wk.wind.loose = smooth(t, 9.5, 9.7) * (1 - smooth(t, 10.8, 10.95)); // in the frozen fight the belt strips would swing up over his chest
        const slow = bump(t, 9.97, 10.06, 10.34, 10.48);
        wk.face({ grin: kf([[9, 1], [9.7, .5], [10.05, 1]], t), smirk: .9, squint: .4 - .15 * slow, lidL: .9 * bump(t, 9.45, 9.55, 9.86, 9.96), lidR: .9 * bump(t, 9.45, 9.55, 9.86, 9.96), browUpL: .6 + .3 * slow, browUpR: .3, browAngry: .3, gaze: [0, .5 * bump(t, 10.9, 11.1, 11.4, 11.5)], eyeGlow: 1.4 + .5 * slow, cheek: .9 });
        if (t < 11.12) doPeach(t); else { const a = Math.min(t, 11.79) - 11.12, k = a / .67; peach.group.visible = t < 12; /* up, over him, and back into his raised hand at 11.79 */ peach.group.position.copy(h).add(V(0, 0, dash)).add(V(...UP1)).lerp(h.clone().add(V(-.30, 1.55, .04)), k).add(V(0, 5.6 * k * (1 - k), 0)).addScaledVector(V(.15, 0, -.36), smooth(k, .68, .785) * (1 - smooth(k, .83, .97))) /* a little out of the way of the staff that swings past */.lerp(handAt(), Math.max(1 - smooth(a, 0, .05), smooth(t, 11.70, 11.79))); peach.group.rotation.set(a * 9, a * 9.7, 0); peach.set({ glow: 1.6 }); }
        const hb = h.clone().add(V(0, 0, dash)); doSpears(t, hb); clang(t, st, hb);
        [[10.0, P.spark, ringA, batted[0][1]], [batted[1][0], P.spark2, ringB, batted[1][1]]].forEach(([t0, pt, rg, at], i) => { const k = since(t, t0), kt = t - t0; if (k > 0 && k < .7) { const w = at.clone().add(h); pt.show(true).set({ T: st, T0: story(t0) - (i ? 0 : .03), fadeIn: i ? .03 : .002, origin: w, dir: i ? V(1.2, -.55, -.7) : V(at.x * 1.4, .7, .5), vel: V(0, 0, 0), spread: i ? .45 : .62, speed: i ? 13 : 17, size: i ? .0045 : .006, life: i ? .36 : .6, swirl: .22, swirlF: .5 }); const z = i ? .4 : 1; /* the second one is a step from the lens */ sp.add(2, w.x, w.y, w.z, .55 * z * (1 - k), 12, 7, 2.8, Math.exp(-kt * (i ? 14 : 9)), { rot: .3 }); sp.add(1, w.x, w.y, w.z, z * (.35 + k * 2), 5, 2.4, .7, .4 * z * Math.exp(-kt * (i ? 14 : 9))); eng.P.flash.w = Math.max(eng.P.flash.w, .12 * Math.exp(-kt * 20)); } });
        air1(eng.cam.pos, st, .8);
        // low front, a glide round him while the world hangs still, then profile and a whip to −Z
        const a = kf([[9, -.62], [9.95, -.30, 'io2'], [10.42, .48, 'io2'], [10.62, .70], [11.3, 1.10, 'io2'], [11.8, 1.5]], t), r = kf([[9, 3.3], [9.95, 2.45, 'io2'], [10.4, 2.25], [10.7, 3.0, 'io2'], [11.3, 3.2], [12, 4.4]], t); const pos = hb.clone().add(V(Math.sin(a) * r, kf([[9, .5], [10, 1.25, 'io2'], [10.4, 1.45], [11.2, .75, 'io2'], [12, 1.7]], t), Math.cos(a) * r)).add(shake(t, .025 * (1 - slow) + .10 * (hit(t, 10, 8) + hit(t, 10.5, 8)), 9));
        const wh = E.in3(lin(t, 11.64, 11.98)); const tg = L(0, lerp(1.12, 1.36, slow), 0).add(V(kf([[9, 0], [10, -.12], [10.6, .12], [11.2, 0]], t), 0, 0));
        cam(pos, tg, { fov: lerp(kf([[9, 48], [10, 42, 'io2'], [10.4, 40], [10.7, 46]], t), 60, wh), roll: kf([[9, .12], [10, -.10, 'io2'], [10.42, .06], [11.3, .05], [12, .35]], t), focus: Math.max(1, pos.distanceTo(h.clone().add(V(0, 1.5, .1)))), aperture: lerp(.005, .013, slow) });
        eng.P.zoomBlur = .12 * wh; eng.P.caBoost = .0016 * slow; eng.P.flash.set(1, .93, .8, Math.max(eng.P.flash.w, 1.6 * E.in3(lin(t, 11.72, 12))));
      } },
  ];
}
