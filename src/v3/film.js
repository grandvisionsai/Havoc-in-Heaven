// HAVOC IN HEAVEN – shot direction. Everything is a function of film time t (seconds).
import * as THREE from 'three';
import { LOOKS, mixLook, look } from '/src/looks.js';
import { Particles, Sprites, ShockRing, Bolts, rng } from '/src/fx.js';
import { V, clamp, lerp, lin, smooth, E, kf, spl, n1, wob, hit, bump, arr } from '/src/util.js';
import { stubs } from '/src/stubs.js';

const V3 = THREE.Vector3, Q = THREE.Quaternion, M4 = THREE.Matrix4, TAU = Math.PI * 2;
const tryImport = async (p, name) => { try { const m = await import(p); if (m[name]) return m; } catch (e) { if (!/Failed to fetch|404/.test(e.message)) console.error('module', p, e); } return null; };

import { DUR, tauOf, Tof } from '/src/v3/timeline.js'; import { takes, loadTrack } from '/src/v3/take.js';
export const DURATION = DUR, NSP = 300, HARD = [12, 43];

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
  const puffs = Array.from({ length: 44 }, () => new THREE.Vector4()), vq = new THREE.Vector4(), PAD = { uPadL: new THREE.Vector4(), uPadR: new THREE.Vector4(), uPadN: V(0, 1, 0), uWay: V(0, 0, 1), uCurl: 1 }; for (const k in PAD) eng.mJin.uniforms[k] = { value: PAD[k]?.clone ? PAD[k].clone() : PAD[k] };
  // It carries his weight: cloud.json holds, for every moment of the film, how far it lags, leans and is pressed flat (computed from his real path and the push of his legs).
  // Its middle always lies under the middle of his two feet (last three numbers: that point, seen from his place on the path); lag and lean move only its tail and its front curl. fit() then closes it round both soles.
  // Its form never boils: the puffs keep their places, only the vapour on them streams slowly backwards.
  const RIDE = await fetch('/src/v3/cloud.json', { cache: 'no-store' }).then(r => r.ok ? r.json() : null).catch(() => null), RN = 10, R0 = new Array(RN).fill(0), rd = new Array(RN).fill(0);
  function ride(t) { if (!RIDE || globalThis.BAKECLOUD) return R0; const x = clamp((Tof(t) - RIDE.t0) / RIDE.dt, 0, RIDE.n - 1.001), i = Math.floor(x), k = x - i, D = RIDE.d; for (let o = 0; o < RN; o++) rd[o] = D[i * RN + o] + (D[(i + 1) * RN + o] - D[i * RN + o]) * k; return rd; }
  // Form after the Chinese auspicious cloud (xiangyun): one curl leads on his left, the shoulders differ in height and size, everything is drawn out backwards. No two lobes alike, or it turns into a teddy bear. [along the flight, up, side, radius]; the same numbers are FORM in blender/jincloud.py.
  const JF = [[.70, -.54, .02, .62], [.02, -.56, -.30, .60], [-.04, -.56, .34, .56], [-.68, -.55, .04, .68], [-1.34, -.55, -.12, .54], [-1.98, -.55, .04, .38]], JC = [-122, -72, -24, 24, 72, 120, 172, 236].map((a, i) => { a *= Math.PI / 180; const q = [.50, .57, .60, .59, .55, .47, .34, .16][i]; return [1.24 + Math.cos(a) * q, -.36 + Math.sin(a) * q * Math.cos(Math.PI / 6), .34 + Math.sin(a) * q * .5, [.48, .46, .44, .41, .37, .33, .28, .23][i]]; }); /* thicker than in jincloud.py, which draws the curl with three times as many balls: here they must overlap or they look like soap bubbles */
  const JS = [[-.40, -.30, -.60, .44], [-.94, -.38, -.68, .35], [-1.46, -.52, -.62, .27], [.44, -.66, .50, .40], [-.38, -.74, .66, .23], [-1.04, -.60, .46, .37]];
  function jindou(st, p, f, n, { trail = 1, size = 1, curl = 1, spread = 1, dens = 9, tail = 1, sink = 0, way, sun, glow } = {}) { // way: where he really flies, when the cloud does not point there (he stands on it and shoots straight up): the tail bends round into it
    jindou.last = { p: p.toArray(), f: f.toArray(), n: n.toArray(), size };
    const [la, lb, lc, q, ro, pi, ya, ma, mb, mc] = ride(ctx.tau ?? 0);
    const s = vc.crossVectors(n, f).normalize(); p = p.clone().addScaledVector(f, ma).addScaledVector(n, mb).addScaledVector(s, mc); let k = 0;
    const wf = way ? clamp(way.dot(f), -1, 1) : 1, th = wf < .995 ? Math.acos(wf) : 0, wu = th ? f.clone().multiplyScalar(wf).sub(way).normalize() : null, wx = th ? f.clone().negate().cross(wu) : null, wR = th ? 1.5 / th : 0; // the bend: a quarter circle of 1.5 m, then straight on
    const put = (a, b, c, r, far = 0, ka = a, kc = c) => { if (k >= 44) return; const w = smooth(Math.hypot(ka * .8, kc * 1.1), .36, 1.25) + far * .55, wa = Math.min(w, 1), cr = Math.cos(ro * wa), sr = Math.sin(ro * wa), cp = Math.cos(pi * wa), sp_ = Math.sin(pi * wa), cy = Math.cos(ya * wa), sy = Math.sin(ya * wa); // the middle stays under his feet; what hangs further from them is left behind further
      a = a * (1 + .26 * q) + la * w; c = c + .30 * q * clamp(c, -.5, .5) + lc * w; b = b * (1 - .42 * Math.max(q, q * .45)) + lb * w; if (k) r *= 1 + .05 * q;
      let x = a * cy - c * sy; c = c * cy + a * sy; a = x; x = a * cp + b * sp_; b = b * cp - a * sp_; a = x; x = b * cr + c * sr; c = c * cr - b * sr; b = x; // right-handed turns about n, s, f
      if (th && a < -.3) { const h = -a - .3, g = Math.min(h / 1.5, 1) * th, l = Math.max(h - 1.5, 0), e = va.copy(n).multiplyScalar(b).addScaledVector(s, c).applyAxisAngle(wx, g).addScaledVector(f, -.3 - wR * Math.sin(g)).addScaledVector(wu, wR * (1 - Math.cos(g))).addScaledVector(f, -l * Math.cos(th)).addScaledVector(wu, l * Math.sin(th)); puffs[k++].copy(vq.set(p.x + e.x * size, p.y + e.y * size, p.z + e.z * size, r * size)); return; }
      puffs[k++].set(p.x + (f.x * a + n.x * b + s.x * c) * size, p.y + (f.y * a + n.y * b + s.y * c) * size, p.z + (f.z * a + n.z * b + s.z * c) * size, r * size); };
    const w = (i, a) => Math.sin(st * (.9 + i * .07) + i * 2.4) * a * .35;
    JF.forEach((q, i) => put(q[0], q[1] + w(i, .03), q[2], q[3])); JC.forEach((q, i) => put(q[0], q[1], q[2] + w(i, .015), q[3], 0, 1.0, .34)); JS.forEach((q, i) => put(q[0] + w(i + 5, .02), q[1], q[2], q[3], 0, -.7, i < 3 ? -.62 : .56));
    // the wake: one long wisp, thinner and thinner, that waves slowly. sink: how far it sinks behind him, so that it does not lie in front of him when the lens follows (Blender finds that by itself)
    const mf = 42 - k, m = mf, sq = Math.min(tail, 1) * 24 / 22; /* two places are kept for the pads under his soles */ /* always all puffs, closer together when the tail is short: no loose balls at its end */ let far = 6; for (let j = 0; j < m; j++) { const i = j * sq, tq = smooth(tail, .15, .62) /* hovering: the tail has caught up and lies close behind him */, tt = clamp((tail - .2) / .4), D = (x) => lerp(1.55, 1.75, tt) + x * lerp(.09, lerp(.40, .60, tt), tq) + x * x * .010 * tq, d = D(i), q = j / mf, sh = lerp(.25, 1, clamp((tail - .15) / .8)); far = d * trail * size; const u = (d * trail * 1.0 - 9 * st) * .43, x = Math.max(d - .9, 0);
      put(-d * trail, -.56 + .20 * q + (Math.sin(u * .86 + 2) + .5 * Math.sin(u * 1.93)) * .30 * smooth(d, 1.5, 8) * spread * sh - sink * x * x / (x + 1.2), (Math.sin(u) + .5 * Math.sin(u * 2.26 + 1.3)) * .34 * smooth(d, 1.5, 8) * spread * sh, Math.max((.56 + .30 * smooth(d, 2, 9)) * (1 - q) ** .62, .60 * trail * (D(i + sq) - d) * (1 - .15 * q)), Math.min(3, d * .4)); }
    PAD.uPadN.copy(n).normalize(); PAD.uWay.copy(way || f); PAD.uCurl = curl; PAD.size = size; for (const c of ['uPadL', 'uPadR']) PAD[c].set(p.x, p.y, p.z, 0); puffs[42].set(p.x - n.x * .5 * size, p.y - n.y * .5 * size, p.z - n.z * .5 * size, .3 * size); puffs[43].copy(puffs[42]); jindou.on = true;
    const gl = glow ?? eng.L.jinGlow ?? 1; eng.setPuffs(puffs, { ...PADU(), uHead: vd.copy(p), uHF: f, uHLen: Math.max(5, far * .92), uFlow: va.copy(p).multiplyScalar(-1).addScaledVector(f, 9 * st), uNScale: .30 / size, uHDens: dens / size, uHSun: sun ?? eng.L.jinSun ?? 1, uHGlow: vb.set(1.0 * gl, .47 * gl, .10 * gl) });
  }
  const PADU = () => ({ uPadL: PAD.uPadL, uPadR: PAD.uPadR, uPadN: PAD.uPadN, uWay: PAD.uWay, uCurl: PAD.uCurl });
  /** the point of a foot that presses on the cloud: heel, ball and toe, whatever is lowest along n */
  const PT = [[-.055, .30], [.05, .40], [.145, .30]], tread = (c, n, o) => { const b = wk.rig?.B?.['foot' + c]; if (!b) return null; let w = 0, lo = 1e9; const X = PT.map(([z]) => { const v = V(0, -.085, z).applyQuaternion(b.rq).add(b.rp).applyMatrix4(wk.root.matrixWorld); lo = Math.min(lo, v.dot(n)); return v; }); o.set(0, 0, 0); X.forEach((v, i) => { const k = PT[i][1] * Math.exp(-(v.dot(n) - lo) / .03); w += k; o.addScaledVector(v, k); }); return o.multiplyScalar(1 / w); };
  jindou.tread = tread;
  /** after his body is solved: a soft pad under every sole that is on the cloud, so that the surface closes round it (pads: xyz = the sole, w = how firmly it stands) */
  function fit() { if (!jindou.on) return; jindou.on = false; if (!wk.root.visible || !wk.rig) return; wk.root.updateMatrixWorld(true); const n = PAD.uPadN, z = PAD.size; ['L', 'R'].forEach((c, i) => { const q = tread(c, n, V()); if (!q) return; const d = q.clone().sub(vb.set(PAD['uPad' + c].x, PAD['uPad' + c].y, PAD['uPad' + c].z)), h = d.dot(n), side = Math.sqrt(Math.max(d.lengthSq() - h * h, 0)), w = (1 - smooth(h, .10 * z, .30 * z)) * smooth(h, -.55 * z, -.30 * z) * (1 - smooth(side, .75 * z, 1.05 * z)), r = .34 * z; vq.copy(puffs[42 + i]); PAD['uPad' + c].set(q.x, q.y, q.z, w); puffs[42 + i].set(q.x - n.x * (r - .05 * z), q.y - n.y * (r - .05 * z), q.z - n.z * (r - .05 * z), r).lerp(vq, 1 - w); }); eng.setPuffs(puffs, PADU()); }
  /** long golden slipstream in sprites for wide shots: pos(st) path */
  function trail(path, st, { n = 90, dt = .03, s0 = 1.2, s1 = 9, k = 1, core = 1, warm = [1.6, .86, .32] } = {}) {
    for (let i = 0; i < n; i++) { const a = i / n, p = path(st - i * dt); const j = 1 + a * s1 * .22; sp.add(0, p.x + n1(i * 1.7, 1) * j, p.y - .6 + n1(i * 1.3, 2) * j, p.z + n1(i * 1.9, 3) * j, s0 + a * s1, warm[0] * (1.1 - a * .5), warm[1] * (1.1 - a * .5), warm[2] * (1.1 - a * .4), k * .55 * (1 - a) ** 1.3, { seed: (i * 13 % 97) / 97, rot: i * 1.7 }); }
    for (let i = 0; i < n * .6; i++) { const a = i / (n * .6), p = path(st - i * dt * .5); sp.add(1, p.x, p.y - .4, p.z, (s0 + a * s1 * .4) * 1.1, 3 * core, 1.5 * core, .4 * core, .16 * (1 - a) ** 2); }
  }
  const wake = (p, f, depth, w, grow, len) => { const m = eng.mSea.uniforms; m.uWake.value.set(p.x, p.z, -f.x, -f.z); m.uWakeP.value.set(depth, w, grow, len); };

  const hold = (o) => ({ rel: null, ...o });
  const shake = (t, amp, f = 9, s = 0) => V(wob(t, s + 1, f), wob(t, s + 2, f), wob(t, s + 3, f) * .5).multiplyScalar(amp);
  const cam = (pos, target, o = {}) => { ctx.staged = { roll: 0, aperture: 0, focus: pos.distanceTo(target), fov: 40, ...o, pos: pos.clone(), target: target.clone() }; }; // the staged cameras of the cut version are only written down; take.js films
  const defaultsPost = () => { const Z = eng.P; Z.flash.set(1, .85, .5, 0); Z.fade = 1; Z.zoomBlur = 0; Z.zoomC.set(.5, .5); Z.caBoost = 0; Z.bloomBoost = 1; };

  const ctx = { eng, wk, pal, giant, realm, peach, spears, bigStaff, clones, sp, spFar, ringA, ringB, ringC, bolts, P, PALL, H, POSES, mixPose, mixP, setHero, L, sock, faceQ, jindou, trail, wake, shake, cam, story, rate, puffs, now: { p: V(), d: V(0, 0, -1) }, staged: null, rail: V() };
  const mods = await Promise.all([1, 2, 3, 4].map(i => need(i, i === 4 ? 5 : i) ? import(`/src/v3/act${i}.js`).catch(e => { if (!/Failed to fetch/.test(e.message)) console.error('act' + i, e); return null; }) : null));
  const shots = mods.flatMap(m => m ? m.shots(ctx) : []).sort((a, b) => a.t0 - b.t0);

  let cur = null, lastT = -1;
  function resetWorld() { // neutral state before a shot sets what it needs
    for (const p of PALL) p.show(false); ringA.set({ R: 1, H: 1, alpha: 0 }); ringB.set({ R: 1, H: 1, alpha: 0 }); ringC.set({ R: 1, H: 1, alpha: 0 }); bolts.hideAll(); eng.clearCloudLights(); wk.showStaff && wk.showStaff(true);
    pal.cauldron?.fall?.(-1); /* upright until the kick */ pal.show(false); giant.show(false); realm.show(false); peach.group.visible = false; bigStaff.group.visible = false; wk.root.visible = true; for (let i = 0; i < NSP; i++) spears.hide(i); spears.flush(); if (clones.setCount) clones.setCount(0); else if (clones.mesh) clones.mesh.visible = false;
    const m = eng.mSea.uniforms; m.uHole.value.set(0, 0, -1, 100); m.uRim.value.set(0, 0, 0, 0); m.uWakeP.value.set(0, 0, 0, 0); m.uClear.value.set(0, 0, 0, 0); m.uSkirt.value.set(0, 0, 1000, 0); m.uLane.value.set(0, 0, 400, 0); m.uMinStep.value = 9; m.uSlope.value = .18; m.uDrift.value.set(0, 0, 0); eng.seaOn = true; eng.shadow.heroKey = null; eng.shadow.heroRim = null; eng.setPuffs([]);
    wk.face({ grin: .3, smirk: .3, jaw: 0, blow: 0, lidL: 0, lidR: 0, squint: .15, browUpL: 0, browUpR: 0, browAngry: .1, gaze: [0, 0], eyeGlow: 1, cheek: 0 });
  }
  const shotAt = (t) => { let s = shots[0]; for (const x of shots) if (t >= x.t0) s = x; return s; };
  // the joins at 29.5 and 43: the lens flies into a bank of mist that closes completely (about six frames) and opens again. The puffs hang on the lens and always come towards it: the same mist, light and motion on both sides
  const VR = rng(77), MIST = Array.from({ length: 54 }, (_, i) => ({ f: (i * .618034) % 1, a: i * 2.399963, r: Math.sqrt(VR()), s: VR(), b: .78 + .5 * VR() })), VEIL = [{ at: 29.5, a: 29.15, b: 29.49, c: 29.51, d: 29.87, v: 2.2, col: V(.40, .385, .52) }, { at: 43, a: 42.64, b: 42.965, c: 43.01, d: 43.43, v: 1.6, col: V(.40, .385, .52) }];
  function veil(t) { for (const q of VEIL) { if (t <= q.a || t >= q.d) continue; const k = Math.min(smooth(t, q.a, q.b), 1 - smooth(t, q.c, q.d)), p = ctx.now.p, d = ctx.now.d, rt = d.clone().cross(V(0, 1, 0)).normalize(), u = rt.clone().cross(d), g = 1 / (eng.L.exposure || 1), full = smooth(k, .30, .98), core = 1 - (1 - .9995 * full) ** (1 / 11);
      const put = (z, x, y, r, b, al, o) => sp.add(0, p.x + d.x * z + rt.x * x + u.x * y, p.y + d.y * z + rt.y * x + u.y * y, p.z + d.z * z + rt.z * x + u.z * y, r, q.col.x * b * g, q.col.y * b * g, q.col.z * b * g, al, o);
      const puff = (m, over) => { const z = .75 + 15 * (1 - (((m.f + (t - q.at) * q.v) % 1) + 1) % 1), R = z * (over ? .9 : .25 + .75 * m.r); put(z, Math.cos(m.a) * R * 1.5, Math.sin(m.a) * R, 1.0 + z * .52, over ? .62 + .95 * m.s : m.b, smooth(z, .75, 2) * (1 - smooth(z, 11, 15.7)) * (over ? .55 * full : .52 * smooth(k, m.s * .7, m.s * .7 + .3)), { seed: m.s, rot: m.a }); };
      for (const m of MIST) puff(m); for (let i = 0; i < 14; i++) put(1.5 - i * .06, .1 * Math.sin(i * 2.4), .1 * Math.cos(i * 2.4), 5.5, 1, core, { seed: .03 + i * .07, rot: i }); for (let i = 0; i < 54; i += 2) puff(MIST[i], 1); } }
  const EDGE = {}, SEA = ['uLane', 'uSkirt'];
  const snap = () => ({ L: { ...eng.L }, sea: Object.fromEntries(SEA.map(k => [k, eng.mSea.uniforms[k].value.clone()])) });
  function pose(t) {
    const s = shotAt(t); if (!s) return; const st = story(t); ctx.tau = t;
    const fresh = s !== cur; if (fresh) { resetWorld(); cur = s; s.enter && s.enter(t, st); }
    defaultsPost(); sp.begin(); spFar.begin(); const cut = lastT < 0 || HARD.some(h => (t >= h) !== (lastT >= h)) || t < lastT - .05 || t > lastT + .2; wk.clock && wk.clock(t, st, cut);
    s.update(t, st, t - s.t0); ctx.eyes && ctx.eyes(t);
    for (const b in EDGE) { const d = t - b; if (Math.abs(d) < .4) { const o = EDGE[b][d < 0 ? 1 : 0], w = .5 * (1 - smooth(Math.abs(d), 0, .4)); eng.setLook(mixLook(eng.L, o.L, w)); for (const k of SEA) eng.mSea.uniforms[k].value.lerp(o.sea[k], w); } }
    if (pal.group && pal.group.visible && pal.update) pal.update(st);
    if (wk.root.visible) { if (cut) wk.reset(st); wk.update(st); fit(); }
    if (s.late) s.late(t, st, t - s.t0);
    veil(t); sp.end(); spFar.end(); lastT = t;
  }
  for (const x of shots) { const b = x.t0; if (HARD.includes(b) || !shots.some(y => y.t0 < b)) continue; const pr = shots.filter(y => y.t0 < b).pop(); if (!shots.includes(pr)) continue; pose(b - 1e-4); const A = snap(); pose(b + 1e-4); EDGE[b] = [A, snap()]; }
  cur = null; lastT = -1; const track = globalThis.BAKE ? null : await loadTrack(), tk = takes({ eng, wk, pose, ctx, track }); ctx.solved = tk.solved;
  function update(T) { tk.update(T); if (T > DUR - .5) eng.P.fade *= 1 - smooth(T, DUR - .5, DUR - .03); }
  return { update, pose, shots, shotAt, ctx, solved: tk.solved, samples: () => 8, shutter: (T, fps) => .55 / fps, seaSteps: (T) => shotAt(tauOf(T)).seaSteps || 72, reset() { cur = null; lastT = -1; } };
}
