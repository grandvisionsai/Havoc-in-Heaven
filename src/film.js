// HAVOC IN HEAVEN – shot direction. Everything is a function of film time t (seconds).
import * as THREE from 'three';
import { LOOKS, mixLook, look } from './looks.js';
import { Particles, Sprites, ShockRing, Bolts, rng } from './fx.js';
import { V, clamp, lerp, lin, smooth, E, kf, spl, n1, wob, hit, bump, arr } from './util.js';
import { stubs } from './stubs.js';

const V3 = THREE.Vector3, Q = THREE.Quaternion, M4 = THREE.Matrix4, TAU = Math.PI * 2;
const tryImport = async (p, name) => { try { const m = await import(p); if (m[name]) return m; } catch (e) { if (!/Failed to fetch|404/.test(e.message)) console.error('module', p, e); } return null; };

export const DURATION = 60, NSP = 300;

// ---- slow-motion clock ---------------------------------------------------------------------------------
const RATE = [[0, .55], [3.4, .6], [4.0, 1, 'in3'], [9.95, 1], [10.03, .09, 'out3'], [10.36, .12], [10.5, 1, 'in3'], [23.40, 1], [23.52, .10, 'out3'], [24.25, .13], [24.62, 1, 'in3'], [35.4, 1], [35.7, .30, 'out3'], [38.7, .30], [39.05, 1, 'in3'], [45.7, 1], [46.0, .32, 'out3'], [47.35, .22], [47.55, 1, 'in3'], [55, 1], [57.3, 1], [58.6, .62], [60, .5]];
const DT = 1 / 480, TAB = new Float64Array(Math.ceil(62 / DT) + 2); for (let i = 1; i < TAB.length; i++) TAB[i] = TAB[i - 1] + DT * kf(RATE, (i - .5) * DT);
export const story = (t) => { if (t <= 0) return t * RATE[0][1]; const x = t / DT, i = Math.min(Math.floor(x), TAB.length - 2); return lerp(TAB[i], TAB[i + 1], x - i); };
export const rate = (t) => kf(RATE, t);

export async function createFilm(eng, { only } = {}) {
  const need = (...a) => !only || a.some(x => only.includes(x));
  const [mW, mP, mG, mR] = await Promise.all([tryImport('/src/wukong/index.js', 'createWukong'), need(2, 3) ? tryImport('/src/palace/index.js', 'createPalace') : null, need(3) ? tryImport('/src/giant/index.js', 'createGiant') : null, tryImport('/src/realm/index.js', 'createPeach')]);
  const T0 = performance.now(); const tick = (n) => console.log('built', n, ((performance.now() - T0) / 1000).toFixed(1) + 's');
  const S = stubs(eng);
  const mk = async (m, fn, stub, ...a) => { try { return (m && m[fn] ? await m[fn](eng, ...a) : null) || stub(...a); } catch (e) { console.error(fn, e); return stub(...a); } };
  const wk = await mk(mW, 'createWukong', S.wukong); tick('wukong');
  const POSES = mW?.POSES || S.POSES, mixPose = mW?.mixPose || S.mixPose;
  const pal = need(2, 3) ? await mk(mP, 'createPalace', S.palace) : S.palace(); tick('palace');
  const giant = need(3) ? await mk(mG, 'createGiant', S.giant) : S.giant(); tick('giant');
  const realm = need(4, 5) ? await mk(mR, 'createRealm', S.realm) : S.realm(); tick('realm');
  const peach = await mk(mR, 'createPeach', S.peach), spears = await mk(mR, 'createSpears', S.spears, NSP);
  const bigStaff = need(4, 5) ? await mk(mW, 'createStaff', S.staff) : S.staff();
  const clones = need(3) ? await mk(mW, 'createClones', S.clones, 128) : S.clones(128); tick('props');
  eng.hero.add(wk.root); eng.hero.add(peach.group); if (!bigStaff.group.parent) eng.world.add(bigStaff.group);
  if (clones.mesh && !clones.mesh.parent) eng.hero.add(clones.mesh); if (clones.group && !clones.group.parent) eng.hero.add(clones.group);

  // ---- effects pool ----
  const spFar = new Sprites(eng, 200); eng.fxFar.add(spFar.mesh); const sp = new Sprites(eng, 3200), ringA = new ShockRing(eng), ringB = new ShockRing(eng), ringC = new ShockRing(eng), bolts = new Bolts(eng, 6); for (const b of bolts.items) eng.fxFar.add(b.m);
  const P = {
    dust: new Particles(eng, { count: 900, mode: 'ambient', shape: 'mist', seed: 3, size: 1.2, sizeVar: .7, colA: V(.9, .62, .34), colB: V(.9, .62, .34), alpha: .10, box: V(70, 34, 90), near: 1.2 }),
    motes: new Particles(eng, { count: 2600, mode: 'ambient', shape: 'ember', seed: 5, size: .022, box: V(26, 14, 30), colA: V(5, 2.6, .8), colB: V(5, 2.6, .8), swirl: .6, near: .3 }),
    petals: new Particles(eng, { count: 5200, mode: 'ambient', shape: 'petal', seed: 7, size: .055, colA: V(.95, .42, .50), colB: V(1, .72, .76), box: V(44, 24, 60), swirl: 1.4, near: .35 }),
    slipE: new Particles(eng, { count: 26000, mode: 'slip', shape: 'ember', seed: 11, size: .10 }),
    slipP: new Particles(eng, { count: 9000, mode: 'slip', shape: 'petal', seed: 13, size: .16, colA: V(.95, .36, .46), colB: V(1, .68, .74) }),
    slipM: new Particles(eng, { count: 520, mode: 'slip', shape: 'mist', seed: 17, size: 5, colA: V(1.2, .66, .26), colB: V(.9, .55, .42), alpha: .16, grow: 1.6 }),
    burE: new Particles(eng, { count: 30000, mode: 'burst', shape: 'ember', seed: 19, size: .16 }),
    burM: new Particles(eng, { count: 420, mode: 'burst', shape: 'mist', seed: 23, size: 6, colA: V(2.4, 1.1, .32), colB: V(.8, .5, .34), alpha: .28, grow: 2 }),
    burP: new Particles(eng, { count: 7000, mode: 'burst', shape: 'petal', seed: 29, size: .2, colA: V(.95, .36, .46), colB: V(1, .68, .74) }),
    spark: new Particles(eng, { count: 2400, mode: 'burst', shape: 'ember', seed: 31, size: .010, life: .5, speed: 14, drag: 3, grav: -6, colA: V(46, 21, 5), colB: V(16, 4, .4) }),
    spark2: new Particles(eng, { count: 2400, mode: 'burst', shape: 'ember', seed: 37, size: .010, life: .5, speed: 14, drag: 3, grav: -6, colA: V(46, 21, 5), colB: V(16, 4, .4) }),
    breath: new Particles(eng, { count: 5200, mode: 'burst', shape: 'ember', seed: 41, size: .008, life: 3, speed: 1.6, drag: 1.1, grav: .05, spread: .25, swirl: .32, swirlF: 2.6, colA: V(12, 6.2, 1.7), colB: V(5, 1.8, .3) }),
    breathM: new Particles(eng, { count: 130, mode: 'burst', shape: 'mist', seed: 43, size: .11, life: 2.6, speed: 1.4, drag: 1.2, grav: .05, spread: .22, swirl: .2, swirlF: 1.6, colA: V(2.6, 1.35, .40), colB: V(1.2, .6, .2), alpha: .20, grow: 3.2, near: .05 }),
    rain: new Particles(eng, { count: 1500, mode: 'ambient', shape: 'streak', seed: 47, size: .05, box: V(60, 40, 90), colA: V(.9, .75, .6), colB: V(.9, .75, .6), alpha: .25, near: 1 }),
  };
  const PALL = Object.values(P);

  // ---- hero state ----
  const H = { p: V(), v: V(0, 0, -1), f: V(0, 0, -1), up: V(0, 1, 0), speed: 160, onCloud: 1 };
  const qa = new Q(), qb = new Q(), m4 = new M4(), va = V(), vb = V(), vc = V(), vd = V();
  /** orient: facing vector + up → quaternion with +Z facing */
  const faceQ = (f, up = V(0, 1, 0)) => { const z = f.clone().normalize(), x = up.clone().cross(z).normalize(), y = z.clone().cross(x); return new Q().setFromRotationMatrix(m4.makeBasis(x, y, z)); };
  const setHero = (p, q, scale = 1) => { wk.root.position.copy(p); wk.root.quaternion.copy(q); wk.root.scale.setScalar(scale); wk.root.updateMatrixWorld(true); eng.shadow.heroCenter.copy(p).add(va.set(0, .95 * scale, 0).applyQuaternion(q)); eng.shadow.heroRadius = 1.9 * scale; };
  const L = (x, y, z) => V(x, y, z).applyQuaternion(wk.root.quaternion).multiplyScalar(wk.root.scale.x).add(wk.root.position); // hero-local → world
  const sock = (n) => { const o = wk.socket(n); return o ? o.getWorldPosition(V()) : L(0, 1.5, 0); };
  const mixP = (list, t) => { if (t <= list[0][0]) return POSES[list[0][1]] || POSES.surfFwd; for (let i = 1; i < list.length; i++) if (t < list[i][0]) { const a = list[i - 1], b = list[i], k = (E[b[2]] || E.sm)((t - a[0]) / (b[0] - a[0])); return mixPose(POSES[a[1]], POSES[b[1]], k); } return POSES[list[list.length - 1][1]]; };

  // ---- Jindouyun: puffs around the feet + trail. f = travel dir, s = side, n = up ----
  const puffs = Array.from({ length: 44 }, () => new THREE.Vector4());
  function jindou(st, p, f, n, { trail = 1, size = 1, curl = 1, spread = 1, dens = 9, tail = 1, sun, glow } = {}) {
    const s = vc.crossVectors(n, f).normalize(); let k = 0; const put = (a, b, c, r) => { if (k < 44) puffs[k++].set(p.x + (f.x * a + n.x * b + s.x * c) * size, p.y + (f.y * a + n.y * b + s.y * c) * size, p.z + (f.z * a + n.z * b + s.z * c) * size, r * size); };
    const w = (i, a) => Math.sin(st * (2.1 + i * .37) + i * 2.4) * a;
    put(.75, -.52 + w(0, .03), .02, .62); put(.1, -.55 + w(1, .03), -.30, .66); put(.05, -.55 + w(2, .03), .34, .64); put(-.65, -.56 + w(3, .03), .05, .74); put(-1.35, -.55 + w(4, .04), -.32, .70); put(-1.4, -.52 + w(5, .04), .38, .68);
    // ruyi curls: front and both flanks
    for (let i = 0; i < 8; i++) { const a = 2.75 - i * .74 + Math.sin(st * 1.3) * .08, r = .60 - i * .062; put(1.12 + Math.cos(a) * r * curl, -.36 + Math.sin(a) * r * .86 * curl, w(i, .02), .36 - i * .026); }
    for (const sg of [-1, 1]) for (let i = 0; i < 3; i++) { const a = -.2 + i * 1.0, r = .38 - i * .08; put(-.25 - i * .14 + w(i + 5, .03), -.44 + Math.sin(a) * r, sg * (.82 + Math.cos(a) * r), .38 - i * .05); }
    const m = Math.round((44 - k) * tail); let far = 6; for (let i = 0; i < m; i++) { const d = 1.75 + i * .60 + i * i * .030, q = i / m; far = d * trail * size; const fork = (i % 3 - 1) * q * .9; put(-d * trail, -.50 + (n1(i * .7 - st * 3.1, 3) * (.16 + q * 1.0) + fork * .35) * spread, (n1(i * .6 - st * 2.7, 8) * (.25 + q * 1.3) + fork) * spread, (.66 + q * .55) * (1 - .62 * q * q) * (.80 + .45 * n1(i * 3.3, 5)) * Math.max(1, Math.sqrt(trail) * 1.1)); }
    const gl = glow ?? eng.L.jinGlow ?? 1; eng.setPuffs(k + m < 44 ? puffs.slice(0, k + m) : puffs, { uHead: vd.copy(p), uHF: f, uHLen: Math.max(5, far * .92), uFlow: va.copy(p).multiplyScalar(-1).addScaledVector(f, 9 * st), uNScale: .30 / size, uHDens: dens / size, uHSun: sun ?? eng.L.jinSun ?? 1, uHGlow: vb.set(1.0 * gl, .47 * gl, .10 * gl) });
  }
  /** long golden slipstream in sprites for wide shots: pos(st) path */
  function trail(path, st, { n = 90, dt = .03, s0 = 1.2, s1 = 9, k = 1, core = 1, warm = [1.6, .86, .32] } = {}) {
    for (let i = 0; i < n; i++) { const a = i / n, p = path(st - i * dt); const j = 1 + a * s1 * .22; sp.add(0, p.x + n1(i * 1.7, 1) * j, p.y - .6 + n1(i * 1.3, 2) * j, p.z + n1(i * 1.9, 3) * j, s0 + a * s1, warm[0] * (1.1 - a * .5), warm[1] * (1.1 - a * .5), warm[2] * (1.1 - a * .4), k * .55 * (1 - a) ** 1.3, { seed: (i * 13 % 97) / 97, rot: i * 1.7 }); }
    for (let i = 0; i < n * .6; i++) { const a = i / (n * .6), p = path(st - i * dt * .5); sp.add(1, p.x, p.y - .4, p.z, (s0 + a * s1 * .4) * 1.1, 3 * core, 1.5 * core, .4 * core, .16 * (1 - a) ** 2); }
  }
  const wake = (p, f, depth, w, grow, len) => { const m = eng.mSea.uniforms; m.uWake.value.set(p.x, p.z, -f.x, -f.z); m.uWakeP.value.set(depth, w, grow, len); };

  const hold = (o) => ({ rel: null, ...o });
  const shake = (t, amp, f = 9, s = 0) => V(wob(t, s + 1, f), wob(t, s + 2, f), wob(t, s + 3, f) * .5).multiplyScalar(amp);
  const cam = (pos, target, o = {}) => eng.setCam({ roll: 0, aperture: 0, focus: pos.distanceTo(target), fov: 40, ...o, pos, target });
  const defaultsPost = () => { const Z = eng.P; Z.flash.set(1, .85, .5, 0); Z.fade = 1; Z.zoomBlur = 0; Z.zoomC.set(.5, .5); Z.caBoost = 0; Z.bloomBoost = 1; };

  const ctx = { eng, wk, pal, giant, realm, peach, spears, bigStaff, clones, sp, spFar, ringA, ringB, ringC, bolts, P, PALL, H, POSES, mixPose, mixP, setHero, L, sock, faceQ, jindou, trail, wake, shake, cam, story, rate, puffs };
  const mods = await Promise.all([1, 2, 3, 4].map(i => need(i, i === 4 ? 5 : i) ? import(`/src/act${i}.js`).catch(e => { if (!/Failed to fetch/.test(e.message)) console.error('act' + i, e); return null; }) : null));
  const shots = mods.flatMap(m => m ? m.shots(ctx) : []).sort((a, b) => a.t0 - b.t0);

  let cur = null, lastT = -1;
  function resetWorld() { // neutral state before a shot sets what it needs
    for (const p of PALL) p.show(false); ringA.set({ R: 1, H: 1, alpha: 0 }); ringB.set({ R: 1, H: 1, alpha: 0 }); ringC.set({ R: 1, H: 1, alpha: 0 }); bolts.hideAll(); eng.clearCloudLights(); wk.showStaff && wk.showStaff(true);
    pal.show(false); giant.show(false); realm.show(false); peach.group.visible = false; bigStaff.group.visible = false; wk.root.visible = true; for (let i = 0; i < NSP; i++) spears.hide(i); spears.flush(); if (clones.setCount) clones.setCount(0); else if (clones.mesh) clones.mesh.visible = false;
    const m = eng.mSea.uniforms; m.uHole.value.set(0, 0, -1, 100); m.uRim.value.set(0, 0, 0, 0); m.uWakeP.value.set(0, 0, 0, 0); m.uClear.value.set(0, 0, 0, 0); m.uSkirt.value.set(0, 0, 1000, 0); m.uLane.value.set(0, 0, 400, 0); m.uMinStep.value = 9; m.uSlope.value = .18; m.uDrift.value.set(0, 0, 0); eng.seaOn = true; eng.shadow.heroKey = null; eng.shadow.heroRim = null; eng.setPuffs([]);
    wk.face({ grin: .3, smirk: .3, jaw: 0, blow: 0, lidL: 0, lidR: 0, squint: .15, browUpL: 0, browUpR: 0, browAngry: .1, gaze: [0, 0], eyeGlow: 1, cheek: 0 });
  }
  const shotAt = (t) => { let s = shots[0]; for (const x of shots) if (t >= x.t0) s = x; return s; };
  function update(t) {
    const s = shotAt(t); if (!s) return; const st = story(t);
    const fresh = s !== cur; if (fresh) { resetWorld(); cur = s; s.enter && s.enter(t, st); }
    defaultsPost(); sp.begin(); spFar.begin(); const cut = fresh || t < lastT - 1e-6 || t > lastT + .2; wk.clock && wk.clock(t, st, cut);
    s.update(t, st, t - s.t0); if (pal.group && pal.group.visible && pal.update) pal.update(st);
    if (wk.root.visible) { if (cut) wk.reset(st); wk.update(st); }
    if (s.late) s.late(t, st, t - s.t0);
    sp.end(); spFar.end(); lastT = t;
    if (t < .5) eng.P.fade *= smooth(t, 0, .45); if (t > 59.45) eng.P.fade *= 1 - smooth(t, 59.45, 59.97);
  }
  const WHIP = [[11.62, 12.0, 56], [26.96, 27.34, 64], [28.94, 29.14, 72], [41.0, 41.05, 30]]; // whip-pans need many more sub-frames
  return { update, shots, shotAt, ctx, samples: (t) => WHIP.reduce((n, [a, b, k]) => t >= a && t < b ? Math.max(n, k) : n, shotAt(t).samples || 16), shutter: (t, fps) => (t >= 41 && t < 43 ? .42 : shotAt(t).shutter || .6) / fps, seaSteps: (t) => shotAt(t).seaSteps || 72, reset() { cur = null; lastT = -1; } };
}
