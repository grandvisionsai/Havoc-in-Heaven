// Assembles Sun Wukong: head + crown + armour on the rig, soft parts on the sim, staff in hand.
import * as THREE from 'three';
import { buildHead } from './head.js';
import { buildCrown } from './crown.js';
import { buildBody } from './body.js';
import { buildRig, POSES, mixPose, HEAD_UP, HEAD_S, STAFF_R } from './rig.js';
import { buildCloth } from './cloth.js';
import { createStaff } from './staff.js';
import { rng, sat } from './sdf.js';
import { acting } from './acting.js';

export { POSES, mixPose };
export const shared = { wk: null };
export async function createWukong(engine) {
  const V = (x, y, z) => new THREE.Vector3(x, y, z), root = new THREE.Group(); root.name = 'wukong'; const T = [performance.now()], lap = () => T.push(performance.now());
  const rig = buildRig(root), B = rig.B;
  const head = buildHead(engine), crown = buildCrown(head.sdf, .1), hg = new THREE.Group(); hg.position.y = HEAD_UP; hg.scale.setScalar(HEAD_S); hg.add(head.group, crown.group); B.head.add(hg); lap();
  const body = buildBody(B, rig.bones); for (const m of body.skins) { root.add(m); m.bindMode = THREE.DetachedBindMode; m.bind(rig.skeleton, new THREE.Matrix4()); } lap();
  const cl = buildCloth(B, B.head, crown.sockets.map(s => s.clone().multiplyScalar(HEAD_S)), rng(991)), sim = cl.sim; root.add(cl.group);
  sim.eye = engine.cam; // read only: the plumes are staged for the lens (cloth.js, plumeStep)
  const staff = createStaff(engine); root.add(staff.group); lap();
  // sockets
  const soc = {}, S = (n, par, x, y, z) => { const o = new THREE.Object3D(); o.position.set(x, y, z); par.add(o); soc[n] = o; };
  S('handL', B.handL, .002, -.070, .062); S('handR', B.handR, -.002, -.070, .062); S('staffTip', staff.group, 0, 1.05, 0); S('head', hg, 0, 0, 0); S('eyes', hg, 0, .0115, .095); S('mouth', hg, 0, -.066, .150); S('templeR', hg, -.098, .045, .035); S('chest', B.chest, 0, .1, .12);
  const hairs = [...head.hairs, ...body.hairs, cl.tail.hair]; const qi = new THREE.Quaternion(), qw = new THREE.Quaternion(), wl = V(0, 0, 0);
  let pose = POSES.stand, time = 0, film = 0, act = null, showS = true, asked = false; const glow = { staff: 1, circlet: 1 };
  const apply = (t) => {
    const s = rig.solve(pose, t, act || undefined); staff.group.position.copy(s.p); staff.group.quaternion.copy(s.q); staff.group.visible = showS && s.k > .02; const L = s.len * s.k; staff.set({ length: Math.max(L, .3), radius: STAFF_R * Math.min(1, .4 + .6 * s.k), glow: glow.staff }); soc.staffTip.position.y = L / 2;
    Object.assign(sim.tailPose, pose.tail); if (act) { sim.tailPose.side += act.tl * .8; sim.tailPose.curl += act.tc; } Object.assign(sim.hint, pose.cape); };
  const soft = (t, reset) => {
    const q = root.quaternion; sim.setWind(wk.wind); reset ? (sim.reset(t, q), sim.output(t)) : sim.update(t, q); cl.group.quaternion.copy(q).invert(); head.uTimeE.value = t; head.live(t); crown.uGlow.value = glow.circlet;
    const w = sim.wind, amp = sat(w.s / 24) * 1.15 * (1 + .22 * Math.sin(t * 2.3) * Math.sin(t * .9)); // hair wind in each groom's own space
    for (const h of hairs) { const U = h.material.userData.uniforms; h.updateWorldMatrix(true, false); h.getWorldQuaternion(qw); wl.copy(w.d).applyQuaternion(qi.copy(qw).invert()); U.uWindL.value.copy(wl).multiplyScalar(amp); U.uWindT.value = .55 * w.t * sat(w.s / 14); U.uHT.value = t * 1.6; }
  };
  const wk = {
    root, rig, sim, head, crown, body, cloth: cl, staff, glow, getPose: () => pose, mix: mixPose, wind: { dir: V(0, 0, 1), speed: 8, turb: 1 }, POSES,
    /** film moment about to be posed (seconds, story seconds, is it a cut?) – drives springs and body acting */
    clock(t, st, cut) { film = t; time = st; act = acting(t, st); rig.clock(t, !!cut); },
    setPose(p) { pose = typeof p === 'string' ? POSES[p] : mixPose(p || POSES.stand, p || POSES.stand, 0); apply(time); },
    /** also micro: 0..1 – automatic blinks, eye darts, ear twitches and brow drift */
    face(o) { const f = { ...o }; for (const k in f) if (f[k] === undefined) delete f[k]; head.setFace(f); },
    /** hide / show the hand-held staff. reset() shows it again, unless showStaff() was called since the last update (so a shot may call it before its first reset). */
    showStaff(b = true) { showS = !!b; asked = true; staff.group.visible = showS && rig.staff.k > .02; },
    socket: (n) => soc[n],
    update(t) { asked = false; time = t; apply(t); soft(t, false); }, reset(t) { if (!asked) showS = true; asked = false; time = t; apply(t); soft(t, true); },
  };
  wk.setPose(POSES.stand); shared.wk = wk; console.log('wukong ms head/body/soft', T.slice(1).map((x, i) => (x - T[i]).toFixed(0)).join(' '));
  return wk;
}
