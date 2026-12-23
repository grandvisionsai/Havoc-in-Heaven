// Skeleton, limb solver, blendable poses. Everything is solved in root space (doubles), so huge world coordinates never cost precision.
// How a pose becomes a body: pose keys (POSES, blended per body part) + acting beats + the push of the flight -> springs with real mass -> joints that stay inside a human range.
import * as THREE from 'three';
import { REST, LEN, FING, fingerJoints } from './body.js';
import { clamp, mix, sat, sstep } from './sdf.js';
import { E as EASE } from '/src/util.js';
import { Tof } from '/src/v3/timeline.js';
/** the story clock of the moment being posed (written by acting.js): tells how fast he really flies while the film is in slow motion */
export const NOW = { st: 0, top: .3 }; // top = radius of the mile-long staff he stands on (written by act4.js): contacts with space 'top' ride on its flat lotus tip

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion();
export const HEAD_UP = .160, HEAD_S = 1.10;        // head sculpt origin above the head pivot, head scale (slightly larger than life)
export const GRIP = V(0, -.086, .030);             // centre of a closed fist, hand space
export const STAFF_LEN = 2.10, STAFF_R = .0185;
const RAD = Math.PI / 180;

// ---------------------------------------------------------------- pose data
// fingers: curl [thumb,index,middle,ring,pinky] + spread
export const FINGERS = { open: [.05, .02, .0, .03, .06, 1], relax: [.22, .20, .27, .34, .40, .3], fist: [.80, 1, 1, 1, 1, 0], grip: [.78, .80, .82, .84, .86, 0], pinch: [.62, .60, .42, .30, .18, .5], hair: [.55, .52, .16, .04, 0, 1], point: [.7, .02, .95, 1, 1, 0], cup: [.30, .30, .30, .33, .38, .7], claw: [.30, .42, .40, .42, .46, 1], offer: [.34, .22, .20, .24, .30, .5] };
// hands: p = centre of the fist. Holding the staff: dir = where the thumb end of the staff points (the solver finds the roll of the hand and keeps the wrist sane).
// Free: f = where the fingers point, n = palm normal. on = distance along a free staff. stick = 1: stays exactly there (touches something), no spring.
const DEF = {
  hips: { p: [0, 0, 0], r: [0, 0, 0] }, spine: [0, 0, 0], chest: [0, 0, 0], neck: [0, 0, 0], head: [0, 0, 0],
  footL: { p: [.13, 0, .02], r: [0, .25, 0] }, footR: { p: [-.13, 0, .02], r: [0, -.25, 0] },
  handL: { p: [.36, .88, .10], f: [.1, -1, .15], n: [-1, 0, .1] }, handR: { p: [-.36, .88, .10], f: [-.1, -1, .15], n: [1, 0, .1] },
  elbowL: [.55, -.35, -.75], elbowR: [-.55, -.35, -.75], kneeL: [.28, .05, 1], kneeR: [-.28, .05, 1],
  fingersL: 'relax', fingersR: 'relax', tail: { lift: .7, curl: 1.6, side: .2 }, staff: null, life: 1,
  cape: { side: 1, lift: 0, open: 1, back: 0, roll: 0, pull: 0 }, // art direction of the cape: side it takes when the wind comes from behind (+1 his left), extra lift (rad), how wide it opens, back 1 = ignore the wind's direction and stream straight off his back, roll = turn its broad side (rad), pull = least wind speed it feels
};
const curls = (f) => (typeof f === 'string' ? FINGERS[f] || FINGERS.relax : f.length === 6 ? f : [...f, .3]);
const cache = new WeakMap();
const norm = (p) => { if (p.isMix) return p; let n = cache.get(p); if (n) return n; n = { ...DEF, ...p, hips: { ...DEF.hips, ...(p.hips || {}) }, tail: { ...DEF.tail, ...(p.tail || {}) }, cape: { ...DEF.cape, ...(p.cape || {}) }, isPose: true }; n.fingersL = curls(n.fingersL); n.fingersR = curls(n.fingersR); cache.set(p, n); cache.set(n, n); return n; };
const lerpA = (a, b, k) => a.map((v, i) => v + ((b[i] ?? v) - v) * k);
const hold = (p) => p.isMix ? p.staffHand : p.staff && (p.staff.hand === 'L' || p.staff.hand === 'R') ? p.staff.hand : null, offs = (p) => p.isMix ? p.staffOff : p.staff?.offset || 0;
export const PARTS = ['hips', 'legL', 'legR', 'spine', 'chest', 'head', 'armL', 'armR', 'fingL', 'fingR', 'staff', 'tail'];
/** Blend two poses. k = one number, or one number per body part (PARTS): that is how hips lead and hands follow. Limb and staff targets stay symbolic and are blended after each side is resolved on the blended torso. */
export function mixPose(a, b, k) {
  a = norm(a); b = norm(b); if (a === b) return a; const K = {}; let lo = 1, hi = 0; for (const p of PARTS) { const v = sat(typeof k === 'number' ? k : k[p] ?? k.all ?? 0); K[p] = v; lo = Math.min(lo, v); hi = Math.max(hi, v); } if (hi <= 0) return a; if (lo >= 1) return b; const o = { isPose: true, isMix: true, a, b, K, k: K.hips };
  o.hips = { p: lerpA(a.hips.p, b.hips.p, K.hips), r: lerpA(a.hips.r, b.hips.r, K.hips) }; for (const [c, p] of [['spine', 'spine'], ['chest', 'chest'], ['neck', 'head'], ['head', 'head'], ['elbowL', 'armL'], ['elbowR', 'armR'], ['kneeL', 'legL'], ['kneeR', 'legR'], ['fingersL', 'fingL'], ['fingersR', 'fingR']]) o[c] = lerpA(a[c], b[c], K[p]);
  o.staffHand = hold(a) === hold(b) ? hold(a) : null; const ks = o.staffHand ? K['arm' + o.staffHand] : K.staff; o.staffOff = mix(offs(a), offs(b), ks); o.tail = { lift: mix(a.tail.lift, b.tail.lift, K.tail), curl: mix(a.tail.curl, b.tail.curl, K.tail), side: mix(a.tail.side, b.tail.side, K.tail) }; o.cape = {}; for (const c in DEF.cape) o.cape[c] = mix(a.cape[c], b.cape[c], K.hips); o.life = mix(a.life, b.life, K.hips); return o;
}
/** film seconds by which each part starts after (+) or before (-) the key: hips lead, then ribs, head, arms, fingers, tail */
export const LAG = { hips: -.05, legL: -.04, legR: 0, spine: 0, chest: .035, head: .02, armL: .07, armR: .05, fingL: .11, fingR: .09, staff: .05, tail: .16 };
/** Poses in time. keys = [[tau, pose or name, ease into this key, { part: lag in film seconds }, tau where the move starts (else: the key before)], ...]; every part runs through the same keys with its own delay. */
export function seq(keys, tau, base = {}) {
  const T = Tof(tau), P = (k) => typeof k[1] === 'string' ? POSES[k[1]] : k[1]; let o = P(keys[0]);
  for (let i = 1; i < keys.length; i++) { const a = keys[i - 1], b = keys[i], Ta = Tof(b[4] ?? a[0]), Tb = Tof(b[0]); if (T < Ta - .5) break; if (a[1] === b[1] && T > Tb + .5) { o = P(b); continue; } const f = EASE[b[2]] || EASE.sm, K = {}; for (const p of PARTS) { const d = b[3]?.[p] ?? b[3]?.all ?? base[p] ?? base.all ?? LAG[p]; K[p] = f(sat((T - d - Ta) / Math.max(Tb - Ta, 1e-4))); } o = mixPose(o, P(b), K); }
  return o;
}
/** a pose made from another one */
export const pose = (base, over = {}) => norm({ ...(typeof base === 'string' ? POSES[base] : base), ...over, isPose: undefined });
// one stance for everything that happens standing on the cloud: the feet stay where they are, only hips and arms change
const SURF = { footL: { p: [.17, 0, .31], r: [0, .42, 0] }, footR: { p: [-.19, 0, -.32], r: [0, -.92, 0] }, kneeL: [.45, 0, 1], kneeR: [-.80, 0, .75] };
const RIDE = { footL: { p: [.17, 0, .25], r: [0, .42, 0] }, footR: { p: [-.19, 0, -.22], r: [0, -.92, 0] }, kneeL: [.55, .1, 1], kneeR: [-.80, .1, .8] }; // SURF, a little narrower
const edge = (z) => ({ ...SURF, footL: { p: SURF.footL.p, r: [0, .42, z] }, footR: { p: SURF.footR.p, r: [0, -.92, z] } }); // carving: the soles stand on edge with the cloud
const STAND = { footL: { p: [.18, 0, .15], r: [0, .62, 0] }, footR: { p: [-.15, 0, -.07], r: [0, -.40, 0] }, kneeL: [.45, .1, 1], kneeR: [-.22, 0, 1] };
export const POSES = {
  stand: { staff: { hand: 'R', offset: .10 }, handR: { p: [-.40, 1.08, .20], dir: [-.05, 1, .05] }, fingersR: 'grip' },
  // relaxed, weight low on the back leg, peach in the left palm, staff upright in the right
  surfBack: { ...SURF, hips: { p: [-.01, -.17, -.01], r: [.06, .18, -.05] }, spine: [.07, .02, .03], chest: [-.03, -.13, .06], neck: [.02, -.03, -.02], head: [-.02, -.05, -.06],
    handL: { p: [.38, 1.33, .38], f: [.34, .30, .90], n: [-.10, 1, -.20] }, elbowL: [.70, -.9, -.25], fingersL: 'cup', handR: { p: [-.58, .94, .22], dir: [-.16, .97, .14] }, elbowR: [-.7, -.5, -.6], fingersR: 'grip', staff: { hand: 'R', offset: .14 }, tail: { lift: .6, curl: 2.0, side: .35 } },
  toss: { ...SURF, hips: { p: [.01, -.155, .01], r: [-.02, .14, -.02] }, spine: [0, .04, .02], chest: [-.05, -.10, .05], neck: [.04, .04, 0], head: [.08, .14, -.04],
    handL: { p: [.36, 1.51, .42], f: [.26, .54, .80], n: [-.05, .86, -.50] }, elbowL: [.75, -.9, -.2], fingersL: 'open', handR: { p: [-.60, .91, .15], dir: [-.20, .96, .16] }, elbowR: [-.7, -.4, -.6], fingersR: 'grip', staff: { hand: 'R', offset: .14 }, tail: { lift: .8, curl: 1.7, side: .2 } },
  // aggressive crouch, chest over the front knee, staff swept back: one diagonal from the reaching left hand to the far end of the staff
  surfFwd: { ...SURF, kneeL: [.35, 0, 1], kneeR: [-.6, 0, .85], hips: { p: [0, -.31, -.04], r: [.42, .22, 0] }, spine: [.20, .02, 0], chest: [.14, -.12, .02], neck: [-.26, -.04, 0], head: [-.40, -.06, 0],
    handL: { p: [.45, .92, .55], f: [.40, -.05, .90], n: [.25, -1, .1] }, elbowL: [.9, -.25, -.4], fingersL: 'claw', handR: { p: [-.57, .73, -.04], dir: [.25, -.40, .88] }, elbowR: [-.7, .35, -.7], fingersR: 'grip', staff: { hand: 'R', offset: .45 }, tail: { lift: .9, curl: 1.1, side: -.2 } },
  // carving to his left: hand feels for the cloud, staff thrown up behind as a counterweight
  leanL: { ...edge(-.12), kneeL: [.55, 0, 1], kneeR: [-.4, 0, .9], hips: { p: [.13, -.32, -.02], r: [.28, .18, -.38] }, spine: [.12, .05, -.08], chest: [.08, -.02, -.02], neck: [-.14, -.04, .14], head: [-.24, -.04, .24],
    handL: { p: [.76, .56, .24], f: [.74, -.52, .40], n: [.30, -.85, .1] }, elbowL: [.6, .5, -.6], fingersL: 'open', handR: { p: [-.52, 1.40, -.02], dir: [.42, .12, .90] }, elbowR: [-.75, -.3, -.55], fingersR: 'grip', staff: { hand: 'R', offset: .30 }, tail: { lift: 1.0, curl: 1.0, side: -.8 } },
  // carving to his right: staff skims the cloud, free arm flies up
  leanR: { ...edge(.12), kneeL: [.3, 0, 1], kneeR: [-.75, 0, .9], hips: { p: [-.13, -.32, -.02], r: [.28, .12, .38] }, spine: [.12, -.05, .08], chest: [.08, -.08, .02], neck: [-.14, .02, -.14], head: [-.24, .04, -.24],
    handL: { p: [.68, 1.51, .12], f: [.80, .55, .22], n: [.30, -.75, .55] }, elbowL: [.75, -.6, -.55], fingersL: 'open', handR: { p: [-.70, .66, .08], dir: [.10, -.24, .96] }, elbowR: [-.6, .3, -.75], fingersR: 'grip', staff: { hand: 'R', offset: .40 }, tail: { lift: 1.0, curl: 1.0, side: .8 } },
  flipTuck: { hips: { p: [0, .02, 0], r: [.25, 0, 0] }, spine: [.50, 0, 0], chest: [.42, 0, 0], neck: [.28, 0, 0], head: [.12, 0, 0], footL: { space: 'hips', p: [.13, -.34, .17], r: [.55, .1, 0] }, footR: { space: 'hips', p: [-.13, -.28, .23], r: [.70, -.1, 0] }, kneeL: [.3, .8, 1], kneeR: [-.3, .8, 1],
    handL: { space: 'hips', p: [.23, .00, .42], f: [-.60, -.70, .25], n: [-.70, .30, -.60] }, elbowL: [.9, .1, -.3], fingersL: 'relax', handR: { space: 'hips', p: [-.34, .10, .34], dir: [.78, .55, .30] }, elbowR: [-.9, .1, -.4], fingersR: 'grip', staff: { hand: 'R', offset: .10 }, tail: { lift: .80, curl: -2.7, side: -.32 }, cape: { back: 1, lift: .22, roll: 1.05, open: 2.3, pull: 21 }, life: 0 },
  // flying forward heel kick: right heel lands on local (0, .75, 1.05), grin turned to his right
  kick: { hips: { p: [.03, -.02, .16], r: [-.58, -.12, .06] }, spine: [-.06, -.06, 0], chest: [-.02, -.08, -.05], aim: [-.87, -.02, .10], footR: { p: [0, .807, 1.069], r: [-1.25, 0, 0] }, footL: { space: 'hips', p: [.17, -.36, -.06], r: [.95, .25, 0] }, kneeL: [.75, .45, 1], kneeR: [-.25, 1, .2],
    handR: { p: [-.66, 1.36, -.02], f: [-.80, .60, .10], n: [.35, .45, .80] }, elbowR: [-.6, -.8, -.5], fingersR: 'open', handL: { p: [.58, 1.16, -.40], dir: [.28, .88, .38] }, elbowL: [.6, -.6, -.6], fingersL: 'grip', staff: { hand: 'L', offset: .02 }, tail: { lift: 1.1, curl: .8, side: -.5 }, life: 0 },
  // body streamlined along +Y (root up = travel), left fist leading, right arm swept back, staff streaming along his flank
  rocket: { hips: { p: [0, .06, 0], r: [-.06, .10, 0] }, spine: [-.05, .04, 0], chest: [-.10, .12, -.10], neck: [-.18, 0, 0], head: [-.40, -.05, .04], footL: { p: [.07, .10, -.06], r: [1.05, .05, 0] }, footR: { p: [-.08, .28, -.19], r: [1.20, -.05, 0] }, kneeL: [.15, 0, 1], kneeR: [-.2, .1, 1],
    handL: { p: [.20, 2.00, .14], f: [-.10, 1, .10], n: [-.55, -.05, .85] }, elbowL: [1, -.1, .1], fingersL: 'fist', air: 1, handR: { p: [-.46, 1.01, .01], dir: [-.18, -.93, -.30] }, elbowR: [-.55, .25, -1], fingersR: 'grip', staff: { hand: 'R', offset: -.42 }, tail: { lift: -.7, curl: .5, side: .1 }, life: .3 },
  // contrapposto: all weight on the right leg, staff planted like a gatepost, left fist on the hip
  cocky: { ...STAND, hips: { p: [-.05, -.05, 0], r: [-.03, .30, -.10] }, spine: [-.03, -.05, .09], chest: [-.10, -.16, .08], neck: [-.05, -.06, -.02], head: [-.15, -.14, -.10],
    handL: { space: 'hips', p: [.205, -.005, .035], f: [-.75, -.55, -.10], n: [-.35, .15, -.90] }, elbowL: [1, -.1, -.55], fingersL: 'fist', handR: { p: [-.47, 1.20, .24], dir: [-.08, 1, .05] }, elbowR: [-.70, -.70, -.30], fingersR: 'grip', staff: { hand: 'R', offset: .18 }, tail: { lift: .9, curl: 2.0, side: -.6 } },
  // right hand pinches a hair at the temple, staff in the left
  pluck: { ...STAND, hips: { p: [-.03, -.06, 0], r: [-.01, .16, -.06] }, spine: [-.02, -.03, .05], chest: [-.06, -.06, .02], neck: [-.02, -.04, -.04], head: [-.07, -.08, -.14],
    handR: { space: 'head', p: [-.1467, .2171, .0631], f: [.62, .62, -.48], n: [.70, -.40, .50] }, elbowR: [-1, -.55, .25], fingersR: 'hair', handL: { p: [.45, 1.10, .22], dir: [.10, 1, .04] }, elbowL: [.75, -.7, -.35], fingersL: 'grip', staff: { hand: 'L', offset: .10 }, tail: { lift: .9, curl: 2.0, side: -.6 } },
  // right palm just below the lips
  blow: { ...STAND, hips: { p: [-.02, -.07, -.01], r: [.05, .10, -.04] }, spine: [.04, 0, .04], chest: [.03, -.02, .01], neck: [.04, -.02, 0], head: [.02, -.03, -.04],
    handR: { p: [-.036, 1.350, .378], f: [.66, .14, .73], n: [.0, .97, -.24] }, elbowR: [-1, -.40, .0], fingersR: 'offer', handL: { p: [.45, 1.10, .22], dir: [.10, 1, .04] }, elbowL: [.75, -.7, -.35], fingersL: 'grip', staff: { hand: 'L', offset: .10 }, tail: { lift: .9, curl: 1.8, side: -.5 } },
  // leaping strike: far knee driven high, near leg trailing long and pointed, spine arched, staff cocked behind the head in both hands
  leap: { hips: { p: [0, .10, .04], r: [.18, -.10, .10] }, spine: [-.24, -.10, -.06], chest: [-.32, -.20, -.10], neck: [.14, -.02, .04], head: [.10, -.12, .08],
    footL: { space: 'hips', p: [.27, -.24, .27], r: [1.05, .35, .15] }, footR: { space: 'hips', p: [-.21, -.56, -.50], r: [1.95, -.10, 0] }, kneeL: [.75, .8, .9], kneeR: [-.30, 0, 1],
    staff: { hand: 'free', space: 'chest', p: [-.23, .70, -.03], dir: [.95, -.20, .12], len: 2.1 }, handL: { on: .46 }, handR: { on: .02 }, elbowL: [1, .1, .35], elbowR: [-1, .1, .2], fingersL: 'grip', fingersR: 'grip', tail: { lift: .80, curl: -2.7, side: -.32 }, cape: { back: 1, lift: .22, roll: 1.05, open: 2.3, pull: 21 }, life: 0 },
  // driving straight up (root up = travel): one coiled diagonal from the trailing right toe to the reaching left hand, staff swept back along it
  climb: { hips: { p: [-.02, .08, -.02], r: [.10, -.30, -.40] }, spine: [-.05, .16, .02], chest: [-.10, .30, .10], neck: [-.12, 0, .06], aim: [.12, .50, -.12],
    footL: { space: 'hips', p: [.20, -.40, .10], r: [1.05, .45, .25] }, footR: { space: 'hips', p: [-.12, -.80, -.16], r: [1.40, -.10, 0] }, kneeL: [.95, .5, .8], kneeR: [-.3, 0, 1],
    handL: { p: [.60, 1.96, .28], f: [.42, .88, .22], n: [-.35, -.10, .93] }, elbowL: [1, -.4, -.1], fingersL: 'open', handR: { p: [-.40, 1.06, -.02], dir: [-.30, -.88, -.36] }, elbowR: [-.55, .25, -1], fingersR: 'grip', staff: { hand: 'R', offset: -.42 }, tail: { lift: -.7, curl: 1.0, side: -.5 }, life: .3 },
  // two fingers off the brow, straight at the lens, while he climbs past it
  salute: { hips: { p: [-.03, .04, .02], r: [.06, -.20, -.16] }, spine: [-.04, .12, .06], chest: [-.06, .22, .12], neck: [-.10, 0, .06], aim: [.10, .34, .16],
    footL: { space: 'hips', p: [.20, -.44, .16], r: [.95, .40, .20] }, footR: { space: 'hips', p: [-.12, -.80, -.12], r: [1.40, -.10, 0] }, kneeL: [.85, .45, .9], kneeR: [-.3, 0, 1],
    handL: { space: 'head', p: [.240, .112, .130], f: [-.88, .44, -.02], n: [.10, .30, .90] }, elbowL: [1, .40, .05], fingersL: [.70, .02, .03, 1, 1, .2], handR: { p: [-.42, 1.00, .02], dir: [-.26, -.88, -.40] }, elbowR: [-.55, .25, -1], fingersR: 'grip', staff: { hand: 'R', offset: -.42 }, tail: { lift: .5, curl: 1.9, side: -.7 }, life: .3 },
  // … flicked away: catch me if you can
  flick: { hips: { p: [-.02, .08, .02], r: [.02, -.26, -.24] }, spine: [-.06, .16, .04], chest: [-.12, .30, .10], neck: [-.12, 0, .04], aim: [.14, .30, -.14],
    footL: { space: 'hips', p: [.20, -.40, .12], r: [1.05, .45, .25] }, footR: { space: 'hips', p: [-.12, -.82, -.16], r: [1.45, -.10, 0] }, kneeL: [.95, .5, .8], kneeR: [-.3, 0, 1],
    handL: { p: [.53, 1.66, .37], f: [.62, .56, .54], n: [-.10, -.50, .84] }, elbowL: [1, -.5, -.1], fingersL: [.45, .0, .0, .80, .90, .5], handR: { p: [-.41, 1.03, -.02], dir: [-.28, -.88, -.38] }, elbowR: [-.55, .25, -1], fingersR: 'grip', staff: { hand: 'R', offset: -.42 }, tail: { lift: -.3, curl: 1.0, side: -.5 }, life: .3 },
  // wound up like a spring, still climbing
  coil: { hips: { p: [0, -.20, -.10], r: [.52, .14, .04] }, spine: [.34, .06, 0], chest: [.30, .12, .02], neck: [.02, 0, 0], head: [-.30, .04, 0],
    footL: { space: 'hips', p: [.15, -.34, .12], r: [.90, .20, 0] }, footR: { space: 'hips', p: [-.14, -.40, .02], r: [1.10, -.15, 0] }, kneeL: [.45, .5, 1], kneeR: [-.40, .35, 1],
    handL: { p: [.24, .98, .42], f: [-.60, .55, .55], n: [-.70, -.40, -.45] }, elbowL: [.8, -.6, -.3], fingersL: 'fist', handR: { p: [-.55, .80, .07], dir: [-.50, -.24, -.83] }, elbowR: [-.75, .25, -.9], fingersR: 'grip', staff: { hand: 'R', offset: -.36 }, tail: { lift: .9, curl: 2.4, side: .2 }, life: .2 },
  // half way: both arms sweep out wide, the straight line up would pass the shoulder and whip the forearm round
  burstMid: { hips: { p: [0, -.02, -.02], r: [.14, .02, 0] }, spine: [.05, .04, 0], chest: [-.06, .09, 0], neck: [-.05, 0, 0], aim: [.05, .08, .16],
    footL: { space: 'hips', p: [.19, -.48, -.08], r: [1.25, .22, 0] }, footR: { space: 'hips', p: [-.17, -.62, -.06], r: [1.25, -.15, 0] }, kneeL: [.48, .35, 1], kneeR: [-.38, .22, 1],
    handL: { p: [.66, 1.16, .30], f: [.70, .40, .50], n: [-.30, -.10, .80] }, elbowL: [.75, -.7, -.45], fingersL: 'open', handR: { p: [-.66, 1.36, .14], dir: [-.88, .02, .36] }, elbowR: [-.7, -.55, -.6], fingersR: 'grip', staff: { hand: 'R', offset: -.10 }, tail: { lift: .3, curl: 1.5, side: .3 }, life: .2 },
  // out of the storm: everything thrown open at once
  burst: { hips: { p: [0, .12, .05], r: [-.12, -.10, -.05] }, spine: [-.20, .02, 0], chest: [-.36, .06, -.02], neck: [-.10, 0, 0], aim: [.05, .62, -.08],
    footL: { space: 'hips', p: [.20, -.58, -.26], r: [1.55, .25, 0] }, footR: { space: 'hips', p: [-.18, -.80, -.12], r: [1.40, -.15, 0] }, kneeL: [.5, .2, 1], kneeR: [-.35, .1, 1],
    handL: { p: [.62, 1.46, .14], f: [.90, .30, .22], n: [.10, -.15, 1] }, elbowL: [.6, -.8, -.5], fingersL: 'open', handR: { p: [-.48, 1.85, .05], dir: [-.42, .60, .68] }, elbowR: [-.6, -.7, -.5], fingersR: 'grip', staff: { hand: 'R', offset: -.10 }, tail: { lift: -.4, curl: .7, side: .4 }, life: .2 },
  // surfing backwards, knocking spears away without looking: up and out to his right …
  batR: { ...SURF, kneeL: [.45, 0, 1], kneeR: [-.85, 0, .7], hips: { p: [-.10, -.21, -.07], r: [-.04, .10, .10] }, spine: [-.05, -.12, .06], chest: [-.06, -.26, .08], aim: [.05, -.02, .12],
    handR: { p: [-.74, 1.24, .26], dir: [-.66, .70, .28] }, elbowR: [-.6, -.8, -.4], fingersR: 'grip', staff: { hand: 'R', offset: -.46 }, handL: { p: [.62, 1.19, .38], f: [.66, .30, .68], n: [-.20, .92, -.25] }, elbowL: [.55, -.95, -.3], fingersL: 'cup', tail: { lift: .9, curl: 1.8, side: .7 }, life: .4 },
  // … and swept low across the body to his left
  batL: { ...SURF, kneeL: [.70, 0, 1], kneeR: [-.75, 0, .85], hips: { p: [.05, -.33, -.04], r: [.10, -.06, -.08] }, spine: [.04, .16, -.06], chest: [.02, .34, -.12], aim: [-.06, .0, -.12],
    handR: { p: [.02, .92, .50], dir: [.965, -.09, .24] }, elbowR: [-.85, -.40, .05], fingersR: 'grip', staff: { hand: 'R', offset: -.60 }, handL: { p: [.55, 1.55, .12], f: [.80, .30, .40], n: [-.25, .94, -.20] }, elbowL: [1, -.45, .1], fingersL: 'cup', tail: { lift: 1.0, curl: 1.4, side: -.8 }, life: .4 },
  // both hands drive the staff straight down between the feet
  slam: { footL: { p: [.24, 0, .26], r: [0, .45, 0] }, footR: { p: [-.24, .03, -.30], r: [.55, -.55, 0] }, kneeL: [.55, .3, 1], kneeR: [-.85, -.25, .7], hips: { p: [.02, -.52, -.10], r: [.52, .10, .05] }, spine: [.22, -.06, .05], chest: [.18, -.16, .10], neck: [-.30, .05, -.06], head: [-.48, .06, -.08],
    staff: { hand: 'free', p: [-.07, .62, .42], dir: [0, 1, 0], len: 1.7 }, handR: { p: [-.07, .085, .42], f: [.05, -1, .12], n: [.2, -.1, -1], stick: 1 }, elbowR: [-1, .3, -.3], fingersR: 'fist', handL: { p: [.58, .98, -.36], f: [.60, .30, -.74], n: [.3, -.85, -.2] }, elbowL: [.6, .3, -.5], fingersL: 'open', tail: { lift: 1.3, curl: .8, side: .3 } },
  perch: { footL: { p: [.16, 0, .12], r: [0, .50, 0] }, footR: { p: [-.15, .03, .04], r: [.38, -.45, 0] }, kneeL: [.55, .7, 1], kneeR: [-.6, .5, 1], hips: { p: [0, -.62, -.16], r: [.20, .04, 0] }, spine: [.30, .02, 0], chest: [.16, .04, .02], neck: [-.10, 0, 0], head: [-.14, 0, 0],
    handL: { p: [.37, .46, .49], f: [-.04, -.80, .55], n: [-.35, -.5, -.6] }, elbowL: [.9, .3, .1], fingersL: 'relax', handR: { p: [-.10, .115, .36], f: [.10, -.80, .55], n: [.1, -.55, -.80], stick: 1 }, elbowR: [-.9, .1, -.2], fingersR: 'claw', staff: null, tail: { lift: .3, curl: 2.2, side: .5 } },
};
// last image of the film: the face looks into a camera at azimuth +120 deg, near (left) shoulder dropped
POSES.perchGlance = { ...POSES.perch, hips: { p: [0, -.62, -.16], r: [.16, .14, -.04] }, spine: [.20, .22, -.08], chest: [.04, .36, -.16], aim: [2.094, .10, -.12] };
// cocky with the staff planted in the left hand exactly as in pluck / blow
POSES.cockyL = { ...POSES.cocky, handL: POSES.pluck.handL, elbowL: POSES.pluck.elbowL, fingersL: 'grip', staff: POSES.pluck.staff, handR: { space: 'hips', p: [-.205, -.005, .035], f: [.75, -.55, -.10], n: [.35, .15, -.90] }, elbowR: [-1, -.1, -.55], fingersR: 'fist' };
// ---- acting poses built from the ones above
const sb = POSES.surfBack, OPN = [.05, .02, 0, .03, .06, 1];
Object.assign(POSES, {
  // the Peach: dip, throw, wait for it, take it soft, lean in to the lens and do it again without looking
  load: { ...sb, hips: { p: [-.01, -.20, -.01], r: [.055, .18, -.05] }, spine: [.065, .02, .03], handL: { p: [.38, 1.21, .42], f: [.34, .36, .87], n: [-.10, 1, -.25] } },
  wait: { ...POSES.toss, hips: { p: [.01, -.185, .01], r: [.01, .14, -.03] }, spine: [.03, .04, .02], chest: [-.01, -.10, .05], neck: [.06, .04, .02], head: [.11, .14, .03], handL: { p: [.42, 1.25, .41], f: [.42, .34, .84], n: [-.06, 1, -.25] }, elbowL: [.70, -.9, -.30], fingersL: 'open' },
  tossUp: { ...sb, handL: { p: [.37, 1.48, .43], f: [.28, .52, .80], n: [-.06, .88, -.46] }, fingersL: 'open' },
  tease: { ...sb, hips: { p: [.03, -.165, .03], r: [.09, .10, -.03] }, spine: [.10, .02, -.01], chest: [.05, -.08, -.03], head: [-.10, -.02, -.02], handL: { p: [.42, 1.30, .40], f: [.42, .34, .84], n: [-.06, 1, -.25] }, fingersL: 'open', handR: { p: [-.60, .96, .16], dir: [-.24, .95, .18] } },
  // waits, and rocks over to the other hip as if he hummed a tune
  tease2: { ...sb, hips: { p: [-.015, -.150, .03], r: [.07, .06, .05] }, spine: [.08, .02, -.03], chest: [.03, -.06, -.05], head: [-.08, -.02, .07], handL: { p: [.42, 1.32, .41], f: [.42, .34, .84], n: [-.06, 1, -.25] }, fingersL: 'open', handR: { p: [-.60, .96, .16], dir: [-.24, .95, .18] } },
  // is that all?
  shrug: { ...sb, hips: { p: [-.06, -.15, 0], r: [.02, .12, -.08] }, spine: [.0, .02, .05], chest: [-.05, -.10, .06], neck: [.02, -.02, .05], head: [-.03, -.04, .14], handL: { p: [.58, 1.21, .28], f: [.80, .22, .56], n: [-.10, 1, -.05] }, elbowL: [.45, -1, -.4], handR: { p: [-.64, 1.13, .24], dir: [-.16, .97, .17] }, elbowR: [-.4, -1, -.4] },
  // the two parries: wind-up on the other side first, and the staff runs on after the clang
  windR: { ...SURF, kneeL: [.6, 0, 1], kneeR: [-.7, 0, .85], hips: { p: [.08, -.27, -.03], r: [.06, -.10, -.08] }, spine: [.05, .14, -.05], chest: [.04, .28, -.08], aim: [.12, .06, -.10], handR: { p: [-.06, 1.00, .47], dir: [.90, .02, .43] }, elbowR: [-.85, -.45, .1], fingersR: 'grip', staff: { hand: 'R', offset: -.46 }, handL: { p: [.62, 1.19, .38], f: [.66, .30, .68], n: [-.20, .92, -.25] }, elbowL: [.55, -.95, -.3], fingersL: 'cup', tail: { lift: 1.0, curl: 1.4, side: -.8 }, life: .4 },
  overR: { ...POSES.batR, hips: { p: [-.12, -.20, -.07], r: [-.05, .14, .11] }, chest: [-.07, -.32, .09], handR: { p: [-.76, 1.33, .16], dir: [-.58, .81, .06] } },
  windL: { ...POSES.batR, hips: { p: [-.12, -.17, -.06], r: [-.04, .20, .08] }, spine: [-.05, -.14, .06], chest: [-.08, -.34, .07], aim: [-.05, .02, .14], handR: { p: [-.64, 1.44, .10], dir: [-.42, .88, -.22] } },
  overL: { ...POSES.batL, hips: { p: [.07, -.34, -.03], r: [.12, -.12, -.08] }, chest: [.04, .42, -.14], handR: { p: [.10, .86, .46], dir: [.86, -.16, -.48] } },
  // the Peach goes up, he goes after it
  fling: { ...sb, hips: { p: [.02, -.03, .02], r: [-.06, .10, -.05] }, spine: [-.08, .02, -.02], chest: [-.16, -.06, -.06], neck: [-.08, 0, 0], aim: [.16, .42, -.06], handL: { p: [.50, 1.81, .24], f: [.24, .95, .20], n: [-.20, .15, .95] }, elbowL: [.9, -.6, -.1], fingersL: 'open', handR: { p: [-.52, .92, .06], dir: [-.20, .82, .52] }, tail: { lift: .2, curl: 1.2, side: -.2 } },
  // knees soft, everything gathered
  crouch: { ...SURF, kneeL: [.42, 0, 1], kneeR: [-.7, 0, .8], hips: { p: [0, -.40, -.05], r: [.46, .18, 0] }, spine: [.22, .02, 0], chest: [.16, -.10, .02], neck: [-.24, -.04, 0], head: [-.38, -.04, 0], handL: { p: [.42, .80, .46], f: [.40, -.35, .85], n: [.20, -.90, -.35] }, elbowL: [.95, -.1, -.4], fingersL: 'claw', handR: { p: [-.48, .66, .00], dir: [.16, -.40, .90] }, elbowR: [-.8, .25, -.7], fingersR: 'grip', staff: { hand: 'R', offset: .40 }, tail: { lift: .9, curl: 1.8, side: .2 } },
  // touches down on the cloud after the kick: one hand in the gold
  land: { ...SURF, kneeL: [.55, 0, 1], kneeR: [-.8, 0, .7], hips: { p: [.03, -.47, -.04], r: [.56, .12, -.08] }, spine: [.24, .04, -.04], chest: [.18, -.08, -.02], neck: [-.30, 0, 0], head: [-.46, 0, .06], handL: { p: [.44, .36, .52], f: [.30, -.62, .72], n: [.05, -.85, -.55] }, elbowL: [.95, .1, -.3], fingersL: 'open', handR: { p: [-.62, .92, -.10], dir: [.34, -.30, .89] }, elbowR: [-.7, .4, -.6], fingersR: 'grip', staff: { hand: 'R', offset: .34 }, tail: { lift: 1.2, curl: .9, side: .4 } },
  landL: { ...SURF, kneeL: [.55, 0, 1], kneeR: [-.8, 0, .7], hips: { p: [-.05, -.47, -.03], r: [.54, -.02, .10] }, spine: [.24, -.06, .05], chest: [.18, -.12, .04], neck: [-.30, .04, 0], head: [-.44, .06, -.06], handR: { p: [-.38, .34, .44], f: [-.22, -.64, .72], n: [-.05, -.85, -.55] }, elbowR: [-.95, .1, -.3], fingersR: 'open', handL: { p: [.66, .98, -.14], dir: [-.30, -.28, .91] }, elbowL: [.7, .4, -.6], fingersL: 'grip', staff: { hand: 'L', offset: .34 }, tail: { lift: 1.2, curl: .9, side: -.4 } },
  // brakes: heels in, hips far back, arms thrown forward for balance
  brake: { ...SURF, kneeL: [.40, 0, 1], kneeR: [-.7, .1, .8], hips: { p: [.02, -.36, -.20], r: [-.10, .34, .05] }, spine: [.14, .02, 0], chest: [.16, -.12, .02], neck: [-.06, -.04, 0], head: [-.12, -.10, .04], handL: { p: [.46, 1.12, .52], f: [.30, .80, .52], n: [.05, -.52, .85] }, elbowL: [.9, -.5, -.2], fingersL: 'open', handR: { p: [-.62, 1.16, .16], dir: [.14, .70, .70] }, elbowR: [-.75, -.4, -.5], fingersR: 'grip', staff: { hand: 'R', offset: .16 }, tail: { lift: 1.3, curl: .6, side: .3 } },
});
// the kick (his right heel into the rim of the cauldron). Coil: knee to the chest, trunk rolled up and turned away, arms gathered; he is a spring
const K0 = { ...POSES.kick, aim: [-1.22, .04, .10] };
Object.assign(POSES, {
  kick: K0,
  kickCoil: { ...K0, hips: { p: [.02, -.10, -.12], r: [.16, -.38, .08] }, spine: [.34, -.14, .02], chest: [.26, -.20, -.04], aim: [-.55, -.06, .04], footR: { space: 'hips', p: [-.10, -.24, .34], r: [.20, -.05, 0] }, kneeR: [-.30, .75, 1], footL: { space: 'hips', p: [.15, -.44, -.10], r: [.85, .2, 0] }, handR: { p: [-.30, 1.06, .44], f: [.30, .72, .55], n: [.30, -.45, .85] }, elbowR: [-.9, -.35, .1], fingersR: 'claw', handL: { p: [.47, .98, -.26], dir: [.10, .62, .78] }, tail: { lift: .5, curl: 2.1, side: .3 } },
  // T 65.3, seen from 45 degrees below: the joy sits in the open chest and the arms, the face stays in the picture and tips to the lens
  // both soles on the cloud that carries him: it catches him (knees deep), he rises to full reach, sinks into the crouch of the leap
  burstLow: { ...POSES.burst, ...RIDE, hips: { p: [.02, -.27, -.05], r: [.12, -.06, .05] }, spine: [.02, .02, -.03], chest: [-.14, .06, -.05], neck: [0, 0, .04], aim: [.08, .06, .30], handL: { p: [.64, 1.10, .22], f: [.86, .10, .40], n: [.10, -.60, .80] }, handR: { p: [-.52, 1.56, .10], dir: [-.42, .60, .68] } },
  burstLow2: { ...POSES.burst, ...RIDE, hips: { p: [-.05, -.085, .06], r: [-.16, -.18, -.11] }, spine: [-.17, .02, .03], chest: [-.27, .07, .04], neck: [0, 0, .02], aim: [.04, .16, .30], handL: { p: [.68, 1.30, -.02], f: [.88, -.10, -.20], n: [.10, -.55, .80] }, handR: { p: [-.40, 1.86, .06], dir: [-.30, .74, .60] } },
  // T 14.7: rolled up head down over the clouds, knees at the chest, the staff held out at arm's length along the axis he turns about: ball and bar, readable in one frame
  flipBall: { ...POSES.flipTuck, hips: { p: [0, .02, 0], r: [.30, 0, 0] }, spine: [.58, 0, 0], chest: [.48, 0, 0], neck: [.26, 0, 0], head: [.10, 0, 0], footL: { space: 'hips', p: [.12, -.27, .25], r: [.65, .1, 0] }, footR: { space: 'hips', p: [-.12, -.23, .29], r: [.80, -.1, 0] }, handR: { p: [-.62, 1.14, .24], dir: [.93, -.14, .32] }, elbowR: [-.5, -.8, -.4], staff: { hand: 'R', offset: .50 } },
  // T 15.1: the peach drops back into his raised hand like onto a waiter's tray; he does not even look
  catchP: { ...POSES.crouch, handL: { p: [.30, 1.40, -.04], f: [.30, .16, -.94], n: [-.05, 1, .14] }, elbowL: [1, .1, .35], fingersL: 'cup' },
  catchG: { ...POSES.crouch, hips: { p: [0, -.43, -.05], r: [.48, .18, 0] }, handL: { p: [.31, 1.27, -.01], f: [.30, .20, -.93], n: [-.05, 1, .18] }, elbowL: [1, -.1, .30], fingersL: 'cup' },
  // contact: the sole slams flat on the metal and stays there (plant). Trunk back, free arm low behind, the other leg trails long: one line from sole to toes
  kickHit: { ...K0, plant: 'R', footR: { p: [0, .807, 1.124], r: [-1.25, 0, 0] }, hips: { p: [.03, -.02, .225], r: [-.50, -.14, .06] }, spine: [-.08, -.06, 0], chest: [-.06, -.10, -.05], footL: { space: 'hips', p: [.16, -.42, -.52], r: [1.6, .2, 0] }, kneeL: [.35, .20, 1], handR: { p: [-.50, .96, -.40], f: [-.55, -.75, -.35], n: [.80, -.45, -.30] }, elbowR: [-.8, -.2, -.6], fingersR: 'open', tail: { lift: .9, curl: .9, side: -.4 } },
  // his whole weight runs into it, the knee gives a little, trunk and arm come after
  kickPress: { ...K0, plant: 'R', footR: { p: [0, .807, 1.124], r: [-1.25, 0, 0] }, hips: { p: [.03, .02, .295], r: [-.34, -.18, .07] }, spine: [.08, -.08, 0], chest: [.08, -.13, -.05], footL: { space: 'hips', p: [.17, -.40, -.50], r: [1.5, .2, 0] }, kneeL: [.35, .20, 1], handR: { p: [-.56, 1.10, .30], f: [-.55, -.25, .80], n: [.75, -.55, .35] }, elbowR: [-.8, -.5, -.3], fingersR: 'open', handL: { p: [.60, 1.06, -.16], dir: [.10, .96, .24] }, tail: { lift: 1.4, curl: .4, side: -.2 } },
  // push off out of the same contact: leg long, chest open, free arm flung up and back
  kickOpen: { ...K0, plant: 'R', footR: { p: [0, .807, 1.124], r: [-1.25, 0, 0] }, hips: { p: [.03, -.01, .185], r: [-.62, -.08, .05] }, spine: [-.16, -.03, 0], chest: [-.20, -.04, -.04], footL: { space: 'hips', p: [.17, -.46, -.55], r: [1.75, .2, 0] }, kneeL: [.35, .15, 1], handR: { p: [-.62, 1.66, -.16], f: [-.62, .76, -.10], n: [.35, .20, .90] }, elbowR: [-.6, -.7, -.5], fingersR: 'open', handL: { p: [.62, 1.22, -.46], dir: [.36, .80, .48] }, tail: { lift: .7, curl: 1.3, side: -.7 } },
  // recoil: the metal throws him back. Hips sail away first, the toes snap forward, the free arm is left behind and falls forward, his eyes follow the lid
  kickBack: { ...K0, hips: { p: [.02, .06, -.02], r: [-.88, -.02, .02] }, spine: [-.14, 0, 0], chest: [-.12, .04, -.02], aim: [-1.08, .16, .02], footR: { p: [-.04, .95, .80], r: [-.70, 0, 0] }, footL: { space: 'hips', p: [.17, -.52, -.38], r: [1.30, .2, 0] }, kneeL: [.35, .15, 1], handR: { p: [-.60, 1.40, .02], f: [-.72, .30, .62], n: [.25, -.85, .45] }, elbowR: [-.6, -.8, -.4], fingersR: 'open', handL: { p: [.60, 1.24, -.58], dir: [.50, .70, .50] }, tail: { lift: .5, curl: 1.9, side: -.9 } },
  // the knee folds, the arm comes down in a wide arc, the other leg feels for the cloud; he grins at us over his shoulder
  kickFold: { ...K0, hips: { p: [0, .0, -.04], r: [-.36, 0, .04] }, spine: [.04, 0, 0], chest: [.06, .02, -.02], aim: [-1.36, .0, .14], footR: { space: 'hips', p: [-.13, -.48, .34], r: [.15, -.1, 0] }, kneeR: [-.35, .30, 1], footL: { space: 'hips', p: [.16, -.72, -.08], r: [.50, .3, 0] }, kneeL: [.40, 0, 1], handR: { p: [-.70, 1.10, .04], f: [-.85, -.20, .45], n: [.10, -.95, -.25] }, elbowR: [-.7, -.6, -.5], fingersR: 'open', handL: { p: [.60, 1.18, -.40], dir: [.20, .50, .85] }, tail: { lift: .9, curl: 1.3, side: -.6 } },
  kickLand: { ...POSES.landL, hips: { p: [-.03, -.20, -.04], r: [.22, -.02, .06] }, spine: [.10, -.03, .02], chest: [.06, -.05, .02], aim: [-1.10, -.02, .10], handR: { p: [-.70, 1.20, .12], f: [-.85, .30, .40], n: [.25, -.95, -.10] }, elbowR: [-.8, -.5, -.5], fingersR: 'open', handL: { p: [.64, 1.12, -.24], dir: [-.05, .20, .97] }, tail: { lift: 1.3, curl: 1.0, side: -.4 } },
  kickLow: { ...POSES.landL, hips: { p: [-.05, -.50, -.03], r: [.52, -.02, .10] }, aim: [-.80, -.04, .06], handR: { p: [-.60, .60, .40], f: [-.55, -.35, .75], n: [.05, -.92, -.40] }, elbowR: [-.95, -.1, -.3], fingersR: 'open' },
  // and he hangs there, pleased with himself: the foot has left the metal, everything drifts on a little
  kickFloat: { ...K0, hips: { p: [.03, -.03, .13], r: [-.70, -.05, .03] }, spine: [-.18, -.02, 0], chest: [-.18, -.02, -.03], footR: { p: [-.02, .84, 1.04], r: [-1.02, 0, 0] }, footL: { space: 'hips', p: [.17, -.36, -.52], r: [1.65, .2, 0] }, kneeL: [.35, .20, 1], handR: { p: [-.70, 1.52, -.24], f: [-.80, .55, -.15], n: [.35, .30, .88] }, elbowR: [-.6, -.7, -.5], fingersR: 'open', handL: { p: [.64, 1.18, -.44], dir: [.42, .78, .46] }, tail: { lift: .9, curl: 1.7, side: -.9 } },
});
const cl0 = { ...POSES.cockyL };
Object.assign(POSES, {
  // the giant: arrives low, unfolds, plants the staff; weight goes from one leg to the other while the giant grows
  cockyUp: { ...POSES.cocky, hips: { p: [-.05, -.045, -.02], r: [-.06, .26, -.10] }, spine: [-.06, -.04, .08], chest: [-.16, -.14, .07], neck: [-.10, -.04, 0], head: [-.26, -.08, .02] },
  cocky2: { ...POSES.cocky, hips: { p: [.055, -.055, -.01], r: [-.04, .14, .10] }, spine: [-.04, -.02, -.08], chest: [-.12, -.08, -.08], neck: [-.08, -.02, .04], head: [-.22, -.06, .10], handR: { p: [-.44, 1.20, .27], dir: [-.03, 1, .06] } },
  // staff changes hands in front of the belt
  // how big IS he? bends back and back, hand over his eyes
  shade: { ...POSES.cocky, hips: { p: [-.04, -.07, .15], r: [-.21, .12, .02] }, spine: [-.16, -.01, .08], chest: [-.22, -.04, .08], neck: [-.04, 0, .05], head: [-.10, -.02, .10], handL: { space: 'head', p: [.200, .150, .225], f: [-.93, .06, .16], n: [.05, -.96, .20] }, elbowL: [.85, .72, -.12], fingersL: [.25, .03, .02, .05, .10, .15] },
  // the hand passes in front of the chest, palm to the face, on its way up and down
  shadeUp: { ...POSES.cocky, hips: { p: [-.04, -.075, .03], r: [-.06, .22, -.08] }, spine: [-.05, -.03, .07], chest: [-.10, -.10, .06], neck: [-.06, -.03, -.01], head: [-.16, -.08, -.03], handL: { p: [.37, 1.34, .36], f: [-.12, .94, .30], n: [-.86, -.16, -.40] }, elbowL: [1, -.40, .05], fingersL: 'relax' },
  // the staff changes hands in front of the chest, both fists on it
  passR: { ...POSES.surfFwd, staff: { hand: 'R', offset: .20 }, handR: { p: [-.09, .96, .56], dir: [.90, .08, .42] }, elbowR: [-.9, -.4, .1], fingersR: 'grip', handL: { p: [.108, .978, .652], dir: [.90, .08, .42] }, elbowL: [.9, -.45, .1], fingersL: 'grip' },
  passL: { ...POSES.surfFwd, hips: { p: [0, -.34, -.04], r: [.40, .10, 0] }, staff: { hand: 'L', offset: .42 }, handL: { p: [.108, .978, .652], dir: [.90, .08, .42] }, elbowL: [.9, -.45, .1], fingersL: 'grip', handR: { p: [-.09, .96, .56], dir: [.90, .08, .42] }, elbowR: [-.9, -.4, .1], fingersR: 'grip' },
  // not worth standing up straight for: ankles crossed, all his weight hung on the staff
  leanOn: { ...POSES.cocky, footR: { p: [.06, 0, -.03], r: [0, -.42, 0] }, footL: { p: [-.20, .045, .15], r: [.80, .30, 0] }, kneeR: [-.25, 0, 1], kneeL: [.15, 0, 1], hips: { p: [.125, -.060, .02], r: [-.05, .14, .23] }, spine: [-.05, -.02, .14], chest: [-.09, -.06, .12], neck: [-.08, -.02, -.10], head: [-.18, -.04, -.30], handR: { p: [-.50, 1.27, .20], dir: [.06, 1, .03] }, elbowR: [-.85, -.60, -.10], tail: { lift: .7, curl: 2.3, side: -.6 } },
  watch: { ...cl0, aim: [.62, .34, -.06] }, grin: { ...cl0, hips: { p: [-.005, -.05, .01], r: [0, .10, .07] }, spine: [.02, 0, -.05], chest: [-.04, -.06, -.05], aim: [-.30, -.10, .11] },
  // holds the hair up for us, then the hand opens and swings round under the chin, never across the face
  show: { ...POSES.pluck, head: [-.04, -.14, -.10], handR: { p: [-.250, 1.580, .235], f: [.10, .97, .16], n: [-.42, -.10, .90] }, elbowR: [-1, -.85, .05], fingersR: 'hair' },
  arc: { ...POSES.pluck, handR: { p: [-.27, 1.40, .36], f: [.46, .26, .84], n: [.10, .95, -.30] }, elbowR: [-1, -.70, .0], fingersR: 'offer' },
  proud: { ...cl0, hips: { p: [-.05, -.03, .02], r: [-.05, .20, -.10] }, spine: [-.06, -.02, .08], chest: [-.16, -.08, .06], neck: [-.04, 0, 0], head: [-.12, -.06, .04] },
  // the ride: nothing in his hands, all of it in his hips
  waveA: { ...sb, staff: null, footL: { p: [.17, .015, .05], r: [.05, .42, 0] }, hips: { p: [-.04, -.13, -.09], r: [.02, .16, -.08] }, spine: [.02, .02, .06], chest: [-.06, -.10, .08], handL: { p: [.53, 1.78, .06], f: [.55, .82, .12], n: [-.15, -.10, 1] }, elbowL: [1, -.25, -.1], fingersL: OPN, handR: { p: [-.74, .84, -.06], f: [-.80, -.60, -.05], n: [.30, -.85, -.35] }, elbowR: [-.6, .2, -.9], fingersR: 'open' },
  waveB: { ...sb, staff: null, footL: { p: [.17, .015, .05], r: [.05, .42, 0] }, hips: { p: [-.02, -.15, -.09], r: [.03, .14, -.05] }, spine: [.02, .02, .04], chest: [-.05, -.08, .03], handL: { p: [.17, 1.90, .16], f: [-.26, .95, .16], n: [-.05, -.15, 1] }, elbowL: [1, -.10, 0], fingersL: OPN, handR: { p: [-.74, .92, -.02], f: [-.86, -.48, .02], n: [.30, -.88, -.30] }, elbowR: [-.6, .2, -.9], fingersR: 'open' },
  rideF: { ...POSES.crouch, staff: null, hips: { p: [0, -.36, -.05], r: [.44, .20, 0] }, handL: { p: [.46, .86, .54], f: [.36, .05, .93], n: [.25, -1, .1] }, handR: { p: [-.54, .84, -.26], f: [-.50, -.35, -.78], n: [.55, -.75, -.1] }, elbowR: [-.75, .35, -.55], fingersR: 'open' },
  rideL: { ...POSES.leanL, staff: null, hips: { p: [.14, -.38, -.02], r: [.30, .20, -.40] }, handL: { p: [.86, .35, .16], f: [.66, -.70, .12], n: [.25, -.60, -.70] }, handR: { p: [-.56, 1.44, .04], f: [-.72, .64, .22], n: [-.30, -.60, .70] }, elbowR: [-.75, -.5, -.5], fingersR: OPN },
  rideR: { ...POSES.leanR, staff: null, hips: { p: [-.14, -.38, -.02], r: [.30, .10, .40] }, handR: { p: [-.87, .37, .10], f: [-.66, -.72, .04], n: [-.20, -.55, -.75] }, elbowR: [-.6, .4, -.7], fingersR: OPN, handL: { p: [.58, 1.46, .10], f: [.76, .60, .20], n: [.25, -.60, .72] } },
  // arms up, no hands: he is having the time of his life
  whoop: { ...SURF, kneeL: [.45, 0, 1], kneeR: [-.75, 0, .8], staff: null, hips: { p: [.02, -.20, -.05], r: [-.02, .24, .05] }, spine: [-.06, .02, -.03], chest: [-.16, -.08, -.04], neck: [-.08, -.02, 0], head: [-.22, -.04, .06], handL: { p: [.58, 1.72, .10], f: [.40, .90, .15], n: [-.25, -.15, .95] }, elbowL: [.95, -.5, -.2], fingersL: OPN, handR: { p: [-.70, 1.52, -.02], f: [-.68, .72, .10], n: [.20, -.10, .97] }, elbowR: [-.85, -.6, -.3], fingersR: 'claw', tail: { lift: 1.0, curl: 1.2, side: .6 } },
  perchLow: { ...POSES.perch, hips: { p: [0, -.70, -.14], r: [.34, .04, 0] }, spine: [.38, .02, 0], chest: [.24, .04, .02], neck: [.04, 0, 0], head: [.02, 0, 0], handL: { p: [.44, .44, .44], f: [.30, -.60, .72], n: [-.10, -.75, -.60] }, fingersL: 'open', handR: { ...POSES.perch.handR, stick: 0 } },
});
Object.assign(POSES, {
  // first picture of the film: the Peach held up to the lens, one eye behind it; a short dip, and up it goes
  showP: { ...POSES.load, handL: { p: [.37, 1.52, .54], f: [.30, .32, .90], n: [-.10, 1, -.28] } },
  dipL: { ...POSES.load, handL: { p: [.38, 1.36, .47], f: [.34, .36, .87], n: [-.10, 1, -.25] } },
  // leaves the storm: gathered, but the staff stays up (in `crouch` it points straight at the lens and vanishes)
  crouchUp: { ...POSES.crouch, handR: { p: [-.55, 1.10, .12], dir: [.20, .80, .56] } },
  // the same turns with the Peach riding on the open left palm like a waiter's tray
  leanLs: { ...POSES.leanL, handL: { p: [.70, .94, .30], f: [.80, .30, .50], n: [-.20, 1, -.15] }, elbowL: [.5, -.95, -.35], fingersL: 'cup', handR: { p: [-.52, 1.18, -.02], dir: [.42, .12, .90] } },
  leanLp: { ...POSES.leanL, handL: { p: [.70, .94, .30], f: [.80, .30, .50], n: [-.20, 1, -.15] }, elbowL: [.5, -.95, -.35], fingersL: 'cup' },
  leanRp: { ...POSES.leanR, handL: { p: [.50, 1.36, .28], f: [.60, .45, .65], n: [-.15, .95, -.35] }, elbowL: [.7, -.9, -.2], fingersL: 'cup' },
  // T 76.5: rideF with the front foot still where it stood while he waved (the edge of the cloud is close there)
  rideW: { ...POSES.rideF, footL: { p: [.17, .015, .05], r: [.05, .42, 0] } },
  // T 84.9, landing on the tip: legs reach for it, everything gives, up a little too far, settles
  tipReach: { ...POSES.whoop, footL: POSES.perch.footL, footR: POSES.perch.footR, kneeL: POSES.perch.kneeL, kneeR: POSES.perch.kneeR, hips: { p: [0, -.075, -.02], r: [.10, .06, .02] }, spine: [.05, .02, 0], chest: [-.03, 0, -.02], neck: [.06, 0, 0], head: [.20, 0, .03], handR: { p: [-.60, 1.22, .42], f: [-.42, .20, .88], n: [.10, -.96, .26] }, elbowR: [-.9, .05, -.2], fingersR: 'open', tail: { lift: 1.5, curl: .8, side: .3 } },
  perchUp: { ...POSES.perch, hips: { p: [0, -.48, -.12], r: [.12, .04, 0] }, spine: [.20, .02, 0], chest: [.08, .04, .02], neck: [-.08, 0, 0], head: [-.06, 0, 0] },
  crouchP: { ...POSES.crouch, hips: { p: [0, -.37, -.05], r: [.26, .18, 0] }, spine: [.16, .02, 0], chest: [.08, -.10, .02], neck: [-.12, -.04, 0], head: [-.22, -.04, 0], handL: { p: [.44, 1.02, .46], f: [.42, .32, .85], n: [-.10, 1, -.2] }, elbowL: [.75, -.9, -.25], fingersL: 'cup' },
  // full speed on the cloud: the trunk laid down on the wind, fist first, staff straight back: one line from the knuckles to the tail
  dash: { ...SURF, kneeL: [.40, 0, 1], kneeR: [-.55, 0, .9], hips: { p: [.01, -.33, .00], r: [.86, .16, .03] }, spine: [.16, .04, 0], chest: [.02, .10, -.06], neck: [-.42, -.04, .02], head: [-.62, -.10, .02], handL: { p: [.20, 1.08, .96], f: [-.06, .16, 1], n: [-.55, -.80, .10] }, elbowL: [1, -.3, -.1], fingersL: 'fist', handR: { p: [-.53, .86, -.03], dir: [.20, -.10, .97] }, elbowR: [-.75, .55, -.4], fingersR: 'grip', staff: { hand: 'R', offset: .52 }, tail: { lift: .75, curl: .55, side: .15 }, life: .8 },
  // gathers himself for the big throw, staff upright
  gather: { ...POSES.crouch, hips: { p: [0, -.40, -.05], r: [.24, .18, 0] }, spine: [.18, .02, 0], chest: [.10, -.10, .02], neck: [-.12, -.04, 0], head: [-.16, .02, 0], handL: { p: [.63, .84, .28], f: [.66, .20, .72], n: [-.12, 1, -.1] }, elbowL: [.8, -.8, -.45], fingersL: 'cup', handR: { p: [-.48, .90, .20], dir: [-.22, .92, .32] }, elbowR: [-.75, -.4, -.6], staff: { hand: 'R', offset: .14 } },
  // half way down: the staff swings upright, both hands drive it at the ground
  slamMid: { ...POSES.slam, footL: { space: 'hips', p: [.17, -.48, .20], r: [.55, .15, 0] }, footR: { space: 'hips', p: [-.16, -.62, -.24], r: [1.1, -.10, 0] }, hips: { p: [.01, -.10, .0], r: [.42, .02, .05] }, spine: [.10, -.06, 0], chest: [.10, -.16, .04], neck: [-.20, .02, 0], head: [-.30, 0, 0], staff: { hand: 'free', p: [-.03, 1.10, .42], dir: [-.06, .98, -.16], len: 2.0 }, handL: { on: .20 }, handR: { on: -.18 }, elbowL: [.8, -.6, .1], elbowR: [-.8, -.6, .1], fingersL: 'grip', fingersR: 'grip' },
  // over the top: the staff clears the head in front, arms long
  slamTop: { ...POSES.slam, footL: { space: 'hips', p: [.22, -.34, .25], r: [.80, .25, .08] }, footR: { space: 'hips', p: [-.19, -.58, -.40], r: [1.6, -.10, 0] }, hips: { p: [.01, .02, .02], r: [.26, -.04, .08] }, spine: [-.06, -.08, -.03], chest: [-.10, -.18, -.03], neck: [-.04, 0, .02], head: [-.10, -.06, .04], staff: { hand: 'free', p: [-.06, 1.70, .36], dir: [.66, .72, .20], len: 2.05 }, handL: { on: .30 }, handR: { on: -.06 }, elbowL: [.95, -.3, .2], elbowR: [-1, -.35, .1], fingersL: 'grip', fingersR: 'grip' },
  // the hit: both hands still drive the staff home, the left peels off afterwards as the counterweight
  slamHit: { ...POSES.slam, hips: { p: [.02, -.56, -.08], r: [.58, .06, .05] }, chest: [.24, -.10, .06], head: [-.42, .02, -.04], handL: { on: .02 }, elbowL: [1, .15, -.1], fingersL: 'grip' },
  slamHold: { ...POSES.slam, handL: { on: .02 }, elbowL: [1, .15, -.1], fingersL: 'grip' },
  // the staff is already in his left hand when he gathers himself for the kick
  crouchL: { ...POSES.crouch, staff: { hand: 'L', offset: .30 }, handL: { p: [.50, .74, .10], dir: [-.10, -.30, .95] }, elbowL: [.75, .3, -.7], fingersL: 'grip', handR: { p: [-.40, .74, .42], f: [-.25, -.45, .85], n: [-.10, -.90, -.40] }, elbowR: [-.9, .1, -.4], fingersR: 'claw' },
  // thumb over the shoulder: get him, boys
  thumb: { ...cl0, hips: { p: [.045, -.05, .02], r: [-.02, .04, .09] }, spine: [-.02, -.04, -.06], chest: [-.06, -.14, -.06], neck: [0, 0, .04], head: [-.04, .06, .12], handR: { p: [-.42, 1.46, .10], f: [-.10, .96, -.20], n: [.95, .10, .10] }, elbowR: [-.6, -1, -.1], fingersR: [.0, 1, 1, 1, 1, 0] },
  tuck: { ...POSES.flipTuck, staff: null, handR: { space: 'hips', p: [-.22, .05, .44], f: [.55, -.75, .25], n: [.65, .30, -.65] }, elbowR: [-.9, .1, -.3], fingersR: 'relax' },
});
POSES.lookBack = { ...POSES.rideF, hips: { p: [-.02, -.32, -.05], r: [.30, -.02, .06] }, spine: [.10, -.16, .02], chest: [.06, -.30, .02], aim: [-1.35, .10, .12], handR: { p: [-.66, 1.04, -.06], f: [-.80, .35, -.20], n: [.10, -.95, .20] } };
// ---- the leap, seen from in front and a little below: every shape is turned about 35 deg so that the lens sees arch, knee and trailing leg
const airT = { tail: POSES.flipTuck.tail, cape: POSES.flipTuck.cape };
Object.assign(POSES, {
  // off the cloud: right knee up, left leg stays behind long, staff out to the side, free arm thrown wide
  flipOff: { ...airT, hips: { p: [0, .06, .02], r: [.06, -.42, .10] }, spine: [.10, -.10, .02], chest: [0, -.10, .04], neck: [.06, .10, 0], head: [.02, .26, .02],
    footR: { space: 'hips', p: [-.17, -.34, .36], r: [.70, -.10, 0] }, footL: { space: 'hips', p: [.22, -.74, -.22], r: [1.55, .25, 0] }, kneeR: [-.30, .75, 1], kneeL: [.45, .10, 1],
    handR: { p: [-.71, 1.16, .22], dir: [.66, .58, .48] }, elbowR: [-.7, -.6, -.5], fingersR: 'grip', staff: { hand: 'R', offset: .34 }, handL: { p: [.66, 1.56, .04], f: [.84, .50, .12], n: [.20, -.40, .90] }, elbowL: [.6, -.8, -.5], fingersL: 'open', life: 0 },
  // head down: legs in a wide split against the sky
  flipOver: { ...airT, hips: { p: [0, .04, .02], r: [.10, -.40, .06] }, spine: [.22, -.08, 0], chest: [.14, -.08, .02], neck: [.10, .08, 0], head: [.04, .16, 0],
    footR: { space: 'hips', p: [-.20, -.46, .46], r: [.90, -.10, 0] }, footL: { space: 'hips', p: [.24, -.66, -.38], r: [1.70, .25, 0] }, kneeR: [-.35, .60, 1], kneeL: [.50, 0, 1],
    handR: { p: [-.74, 1.28, .30], dir: [.70, .52, .48] }, elbowR: [-.7, -.6, -.5], fingersR: 'grip', staff: { hand: 'R', offset: .12 }, handL: { p: [.64, 1.36, .20], f: [.86, .20, .46], n: [.20, -.70, .68] }, elbowL: [.6, -.8, -.5], fingersL: 'open', life: 0 },
  // coming round: the staff is fed across overhead, the free hand reaches up for it
  flipCatch: { ...airT, hips: { p: [-.01, .07, .05], r: [.05, -.40, .04] }, spine: [0, -.05, -.02], chest: [-.04, -.03, -.02], neck: [.08, .06, 0], aim: [.05, -.02, .06],
    footR: { space: 'hips', p: [-.22, -.36, .42], r: [.85, -.18, 0] }, footL: { space: 'hips', p: [.24, -.68, -.40], r: [1.75, .20, 0] }, kneeR: [-.45, .70, 1], kneeL: [.42, 0, 1],
    handR: { p: [-.56, 1.82, .22], dir: [.95, .24, .16] }, elbowR: [-1, -.05, .10], fingersR: 'grip', staff: { hand: 'R', offset: -.34 }, handL: { p: [.34, 1.94, .28], f: [-.10, .90, .30], n: [-.30, -.30, .90] }, elbowL: [1, -.1, .2], fingersL: 'open', life: 0 },
  // the wind-up: staff high over helmet and wings, right hand leading low and wide, left hand high; right knee driven up, left leg long behind, one bow from the toes to the staff
  leapUp: { ...airT, hips: { p: [-.02, .10, .07], r: [.02, -.40, .02] }, spine: [-.18, -.02, -.04], chest: [-.20, .02, -.06], neck: [.06, .04, 0], aim: [.06, .04, .10],
    footR: { space: 'hips', p: [-.24, -.31, .36], r: [.80, -.25, 0] }, footL: { space: 'hips', p: [.24, -.68, -.42], r: [1.80, .15, 0] }, kneeR: [-.50, .75, 1], kneeL: [.35, 0, 1],
    staff: { hand: 'free', p: [-.13, 2.10, .02], dir: [.97, .20, .10], len: 2.1 }, handL: { on: .44 }, handR: { on: -.40 }, elbowL: [1, .05, .35], elbowR: [-1, .05, .20], fingersL: 'grip', fingersR: 'grip', life: 0 },
  // over the top: the staff clears the head in front, arms long, the legs change
  whip: { ...POSES.slamTop, footL: { space: 'hips', p: [.20, -.54, -.06], r: [1.20, .20, .05] }, footR: { space: 'hips', p: [-.21, -.42, .14], r: [.90, -.15, 0] } },
  whipMid: { ...POSES.slamMid, footL: { space: 'hips', p: [.19, -.46, .20], r: [.50, .15, 0] }, footR: { space: 'hips', p: [-.18, -.56, -.18], r: [1.0, -.10, 0] } },
});
POSES.leapHang = { ...POSES.leapUp, hips: { p: [-.03, .13, .12], r: [-.02, -.46, .01] }, spine: [-.23, -.03, -.06], chest: [-.26, .01, -.08], neck: [.10, .05, 0], aim: [.06, .07, .14],
  footR: { space: 'hips', p: [-.25, -.26, .36], r: [.75, -.25, 0] }, footL: { space: 'hips', p: [.24, -.63, -.51], r: [1.95, .15, 0] }, staff: { hand: 'free', p: [-.12, 2.13, -.03], dir: [.95, .28, .08], len: 2.1 }, handR: { on: -.42 } };
// the somersault over the tip: one tight ball
POSES.tuckBall = { ...POSES.tuck, hips: { p: [0, -.02, -.12], r: [.62, 0, 0] }, spine: [.52, 0, 0], chest: [.44, 0, 0], neck: [.22, 0, 0], head: [.20, 0, 0], footL: { space: 'hips', p: [.12, -.40, .10], r: [.35, .05, 0] }, footR: { space: 'hips', p: [-.12, -.40, .10], r: [.35, -.05, 0] }, handL: { space: 'hips', p: [.17, -.06, .42], f: [-.55, -.75, .25], n: [-.65, .30, -.65] }, handR: { space: 'hips', p: [-.17, -.06, .42], f: [.55, -.75, .25], n: [.65, .30, -.65] } };
// ---- the blow. The staff comes down past his right side, never across his face, slides through both fists until its head sits in them, and goes on growing on the same line (act4.js: LEN, RAD)
const blow = (p, dir, L, R, o) => ({ ...airT, staff: { hand: 'free', p, dir, len: 2.1, tight: 1 }, handL: { on: L }, handR: { on: R }, elbowL: [1, -.1, .1], elbowR: [-1, -.1, .1], fingersL: 'grip', fingersR: 'grip', life: 0, ...o });
const TIPS = { plant: 'LR', footL: { space: 'top', p: [.42, 0, .10], o: [-.064, .042, -.090], r: [.36, .62, 0] }, footR: { space: 'top', p: [-.42, 0, -.06], o: [.058, .051, -.089], r: [.45, -.58, 0] }, kneeL: [.80, .5, 1], kneeR: [-.90, .4, 1], // the balls of both feet on the lotus tip, heels up
  handL: { space: 'top', p: [.26, .012, .40], o: [0, 0, .035], f: [-.12, -.45, .88], n: [.05, -.88, -.45], stick: 1 }, handR: { space: 'top', p: [-.20, .012, .44], o: [0, 0, .035], f: [.12, -.45, .88], n: [-.05, -.88, -.45], stick: 1 }, fingersL: 'claw', fingersR: 'claw', staff: null, tail: { lift: 1.3, curl: .8, side: .3 }, cape: airT.cape, life: .25 };
Object.assign(POSES, {
  // the wind-up: ribs open, right shoulder and right hand go back and up, the bright end dips, both heels come up to the seat
  leapWind: { ...POSES.leapHang, hips: { p: [-.02, .19, .10], r: [-.04, -.58, -.05] }, spine: [-.27, -.10, .02], chest: [-.32, -.16, .06], neck: [.12, .14, 0], aim: [.06, .10, .02],
    footR: { space: 'hips', p: [-.24, -.15, .33], r: [.95, -.25, 0] }, footL: { space: 'hips', p: [.24, -.44, -.50], r: [2.2, .15, 0] }, staff: { hand: 'free', p: [-.07, 2.10, -.06], dir: [.985, -.03, -.17], len: 2.1 }, handR: { on: -.36 }, elbowL: [1, -.25, .1], elbowR: [-1, -.25, .1] },
  blow1: blow([-.13, 2.10, .12], [.93, .32, .18], .43, -.40, { hips: { p: [0, .12, .13], r: [.10, -.40, 0] }, spine: [-.16, -.06, .02], chest: [-.26, -.12, .04], neck: [.08, .10, 0], aim: [.12, .06, .02], footR: { space: 'hips', p: [-.21, -.38, .26], r: [.95, -.15, 0] }, footL: { space: 'hips', p: [.22, -.60, -.34], r: [1.75, .15, 0] } }),
  blow2: blow([-.30, 1.78, .36], [.66, .74, .08], .40, -.24, { hips: { p: [0, .05, .08], r: [.20, -.26, .02] }, spine: [.02, -.04, .02], chest: [-.08, -.12, .02], neck: [.02, .10, 0], aim: [.18, .0, .06], footR: { space: 'hips', p: [-.18, -.62, .02], r: [1.2, -.12, 0] }, footL: { space: 'hips', p: [.20, -.72, -.26], r: [1.55, .15, 0] } }),
  blow3: blow([-.42, 1.30, .46], [.26, .96, -.06], .50, .16, { hips: { p: [0, -.06, .02], r: [.32, -.14, .04] }, spine: [.16, -.02, .02], chest: [.10, -.08, 0], neck: [-.10, .10, 0], aim: [.20, -.06, .08], footR: { space: 'hips', p: [-.18, -.70, -.14], r: [1.3, -.10, 0] }, footL: { space: 'hips', p: [.20, -.74, -.22], r: [1.4, .15, 0] } }),
  blow4: blow([-.38, .62, .46], [.05, .99, -.06], .74, .56, { hips: { p: [.01, -.16, -.08], r: [.44, -.04, .05] }, spine: [.26, 0, .02], chest: [.20, -.04, 0], neck: [-.16, .06, 0], aim: [.16, -.08, .08], footR: { space: 'hips', p: [-.18, -.62, -.16], r: [1.2, -.10, 0] }, footL: { space: 'hips', p: [.20, -.66, -.18], r: [1.3, .15, 0] } }),
  blow5: blow([-.22, -.22, .34], [-.02, 1, -.03], .93, .80, { hips: { p: [.01, -.32, -.20], r: [.58, .02, .05] }, spine: [.34, 0, .02], chest: [.26, -.04, .02], neck: [-.18, .04, 0], aim: [.10, -.08, .06], footR: { space: 'hips', p: [-.18, -.50, -.06], r: [1.0, -.15, 0] }, footL: { space: 'hips', p: [.19, -.54, -.06], r: [1.1, .20, 0] } }),
  blow6: blow([-.02, -1.05, .03], [0, 1, 0], .99, .91, { hips: { p: [.01, -.53, -.29], r: [.72, .04, .04] }, spine: [.42, 0, .02], chest: [.30, -.02, .02], neck: [-.22, .02, 0], aim: [.06, -.10, .04], footR: { space: 'hips', p: [-.17, -.40, .04], r: [.8, -.25, 0] }, footL: { space: 'hips', p: [.18, -.42, .06], r: [.8, .30, 0] } }),
  // the growing staff throws him up on stiff arms, he comes down on it with his whole weight, then hangs on and rides it
  topPush: { ...TIPS, hips: { p: [.01, -.56, -.25], r: [.62, .04, .03] }, spine: [.34, 0, .01], chest: [.16, -.02, .02], neck: [-.20, .02, 0], aim: [.05, .12, .03], elbowL: [1, .1, -.1], elbowR: [-1, .1, -.1] },
  topPress: { ...TIPS, hips: { p: [0, -.665, -.19], r: [.36, .04, .02] }, spine: [.42, .02, 0], chest: [.30, .02, .02], neck: [-.10, 0, 0], aim: [.05, -.22, .03], elbowL: [1, .45, .25], elbowR: [-1, .45, .25] },
  // the last crouch: weight over the metal, the palm of the right hand really on it
  perchHand: { ...POSES.perch, hips: { p: [-.015, -.655, -.13], r: [.30, .05, .06] }, spine: [.40, .02, .05], chest: [.22, .03, .05], neck: [-.18, 0, -.04], head: [-.24, 0, -.06], handR: { p: [-.09, .022, .27], f: [.02, -.45, .88], n: [.05, -.88, -.45], stick: 1 } },
  perchRise: { ...POSES.perch, handR: { p: [-.09, .022, .27], f: [.02, -.45, .88], n: [.05, -.88, -.45], stick: 1 } }, // up from the crouch, the palm still on the metal; leads into the last close-up
  topRide: { ...TIPS, hips: { p: [.01, -.655, -.21], r: [.40, .05, .03] }, spine: [.44, .02, 0], chest: [.30, .04, .02], neck: [-.10, 0, 0], aim: [.05, -.04, .05], elbowL: [1, .30, .15], elbowR: [-1, .30, .15] },
});
// ---- ta-da: his best trick, presented (feet and staff stay planted), then the troop is sent at the giant behind him
Object.assign(POSES, {
  tadaUp: { ...cl0, hips: { p: [.02, -.10, .02], r: [.08, .04, .05] }, spine: [.08, .02, -.03], chest: [.08, .06, -.04], neck: [.02, 0, 0], head: [.02, -.04, .06], handR: { p: [-.20, 1.22, .36], f: [.50, .30, .80], n: [.25, .90, -.30] }, elbowR: [-1, -.7, -.1], fingersR: 'relax' },
  tada: { ...cl0, hips: { p: [-.075, -.03, .03], r: [-.05, .16, -.13] }, spine: [-.07, -.03, .11], chest: [-.17, -.10, .10], neck: [.05, 0, -.02], head: [.05, .02, -.07], handR: { p: [-.73, 1.82, .06], f: [-.70, .68, .20], n: [.20, .35, .90] }, elbowR: [-.4, -1, -.45], fingersR: 'open' },
  tada2: { ...cl0, hips: { p: [-.090, -.045, .03], r: [-.05, .20, -.15] }, spine: [-.05, -.02, .12], chest: [-.14, -.14, .10], neck: [.04, 0, -.02], head: [.05, .06, -.10], handR: { p: [-.835, 1.56, .09], f: [-.93, .24, .24], n: [.05, .60, .80] }, elbowR: [-.4, -1, -.45], fingersR: 'open' },
  sendUp: { ...cl0, hips: { p: [-.03, -.05, .03], r: [-.02, -.06, -.04] }, spine: [-.05, -.06, .03], chest: [-.12, -.16, .02], neck: [.02, 0, 0], head: [.02, .10, .04], handL: { p: [.60, 1.50, .32], dir: [-.20, .95, .20] }, elbowL: [.8, -.7, -.2], staff: { hand: 'L', offset: .16 }, handR: { p: [-.64, 1.12, .10], f: [-.66, -.62, .42], n: [-.30, .70, .60] }, elbowR: [-.6, -.7, -.6], fingersR: 'relax' },
  send: { ...cl0, hips: { p: [.075, -.05, .00], r: [-.03, .34, .12] }, spine: [-.05, .20, -.06], chest: [-.08, .34, -.08], neck: [0, .10, 0], aim: [1.25, .26, .04], handL: { p: [.64, 1.50, -.14], dir: [.66, .43, -.62] }, elbowL: [.7, -.8, -.2], staff: { hand: 'L', offset: .30 }, handR: { p: [-.40, 1.00, .26], f: [.10, -.80, .58], n: [.80, .10, .55] }, elbowR: [-.9, -.3, -.5], fingersR: 'fist' },
});
for (const k in POSES) { const n = norm(POSES[k]); n.name = k; POSES[k] = n; }
// ---------------------------------------------------------------- skeleton
export function buildRig(root) {
  const B = {}, bones = []; const mk = (name, parent, rest) => { const b = new THREE.Bone(); b.name = name; b.userData.rest = V(...rest); b.rp = V(...rest); b.rq = Q(); b.position.copy(b.userData.rest); if (parent) b.position.sub(parent.userData.rest); (parent || root).add(b); b.up2 = parent; B[name] = b; bones.push(b); return b; };
  const R = REST; mk('hips', null, R.hips); mk('spine', B.hips, R.spine); mk('chest', B.spine, R.chest); mk('neck', B.chest, R.neck); mk('head', B.neck, R.head);
  const J = fingerJoints(); const fingerAxis = {};
  for (const s of [1, -1]) {
    const c = s > 0 ? 'L' : 'R', sh = [s * R.shoulder[0], R.shoulder[1], R.shoulder[2]], th = [s * R.thigh[0], R.thigh[1], R.thigh[2]];
    mk('uArm' + c, B.chest, sh); mk('fArm' + c, B['uArm' + c], [sh[0], sh[1] - LEN.upper, sh[2]]); const w = [sh[0], sh[1] - LEN.upper - LEN.fore, sh[2]]; mk('hand' + c, B['fArm' + c], w);
    const hb = [B['hand' + c]]; J.forEach((p, f) => { let par = B['hand' + c]; const dir = V(s * FING[f].d[0], FING[f].d[1], FING[f].d[2]).normalize(), tw = f ? V(0, 0, 1) : V(s * -.62, -.42, .9); fingerAxis[c + f] = dir.clone().cross(tw).normalize(); for (let k = 0; k < 3; k++) { par = mk(`f${c}${f}${k}`, par, [w[0] + s * p[k].x, w[1] + p[k].y, w[2] + p[k].z]); hb.push(par); } }); B['handBones' + c] = hb;
    mk('thigh' + c, B.hips, th); mk('shin' + c, B['thigh' + c], [th[0], th[1] - LEN.thigh, th[2]]); mk('foot' + c, B['shin' + c], [th[0], th[1] - LEN.thigh - LEN.shin, th[2]]);
    const pad = new THREE.Object3D(); B.chest.add(pad); B['pad' + c] = pad;
    for (const [n, x, z] of [['tas', .088, .096], ['tasB', .104, -.084]]) { const o = new THREE.Object3D(); o.position.set(s * x, .040, z); o.yaw = s * (z > 0 ? .62 : 2.35); B.hips.add(o); B[n + c] = o; }
  }
  // skeleton matrices are evaluated relative to the root
  const inv = bones.map(b => new THREE.Matrix4().makeTranslation(-b.userData.rest.x, -b.userData.rest.y, -b.userData.rest.z)); const sk = new THREE.Skeleton(bones, inv); const m0 = new THREE.Matrix4(), one = V(1, 1, 1);
  sk.update = function () { for (let i = 0; i < bones.length; i++) { m0.compose(bones[i].rp, bones[i].rq, one).multiply(inv[i]); m0.toArray(sk.boneMatrices, i * 16); } if (sk.boneTexture) sk.boneTexture.needsUpdate = true; };

  // ---------------------------------------------------------------- pose -> targets in root space
  const e = new THREE.Euler(), t1 = V(), t2 = V(), t3 = V(), X = V(), Y = V(), Z = V(), M = new THREE.Matrix4(), q1 = Q(), q2 = Q(), q3 = Q();
  const eul = (r, q) => q.setFromEuler(e.set(r[0], r[1], r[2], 'YXZ'));
  const basis = (x, y, z, q) => q.setFromRotationMatrix(M.makeBasis(x, y, z));
  const fk = (b, r, dp) => { const p = b.up2; eul(r, b.quaternion); if (p) { b.rq.copy(p.rq).multiply(b.quaternion); b.rp.copy(b.position).applyQuaternion(p.rq).add(p.rp); } else { b.position.copy(b.userData.rest); if (dp) b.position.add(t1.set(...dp)); b.rp.copy(b.position); b.rq.copy(b.quaternion); } };
  const place = (b, rp, rq) => { const p = b.up2; b.rp.copy(rp); b.rq.copy(rq); q3.copy(p.rq).invert(); b.quaternion.copy(q3).multiply(b.rq); b.position.copy(b.rp).sub(p.rp).applyQuaternion(q3); };
  /** a point on the lotus tip of the great staff: p = [x, height, z], x and z in staff radii (they travel outwards as it grows), o = the rest in metres */
  const onTop = (p, h) => { const R = NOW.top, k = Math.max(R, .13), d = h.o || [0, 0, 0]; return p.set(h.p[0] * k + d[0], h.p[1] - .15 * R + d[1], h.p[2] * k + d[2]); };
  const inSpace = (sp, p, isDir) => { if (sp && sp !== 'root' && sp !== 'top') { const b = B[sp]; p.applyQuaternion(b.rq); if (!isDir) p.add(b.rp); } return p; };
  /** hand frame from (fingers dir f, palm normal n) or (staff dir, f hint) */
  const handQ = (s, f, n, dir, q) => { if (dir) { X.copy(dir).normalize().multiplyScalar(s); Y.copy(f).negate(); Y.addScaledVector(X, -Y.dot(X)).normalize(); Z.crossVectors(X, Y); } else { Y.copy(f).normalize().negate(); Z.copy(n); Z.addScaledVector(Y, -Z.dot(Y)).normalize(); X.crossVectors(Y, Z); } return basis(X, Y, Z, q); };
  const shoulder = (c, o) => o.copy(B['uArm' + c].userData.rest).sub(B.chest.userData.rest).applyQuaternion(B.chest.rq).add(B.chest.rp);
  const slerpV = (a, b, k) => { const d = clamp(a.dot(b), -1, 1), w = Math.acos(d), s = Math.sin(w); if (s < 1e-3) return a.lerp(b, k).normalize(); return a.multiplyScalar(Math.sin((1 - k) * w) / s).addScaledVector(b, Math.sin(k * w) / s).normalize(); };
  const axis = (q) => V(0, 1, 0).applyQuaternion(q), ramp = (x, a, b) => sstep(a, b, x);
  /** hands swing round the shoulder, the long way outside and in front, instead of cutting straight through the air (or the ribs, or the shoulder itself) */
  function arc(c, a, b, k) { if (k <= 0) return a; if (k >= 1) return a.copy(b); const s = c === 'L' ? 1 : -1, S = shoulder(c, V()), A = a.clone().sub(S), D = b.clone().sub(S), la = A.length(), lb = D.length(); A.multiplyScalar(1 / Math.max(la, 1e-4)); D.multiplyScalar(1 / Math.max(lb, 1e-4)); const w = Math.acos(clamp(A.dot(D), -1, 1)), M1 = A.clone().add(D).multiplyScalar(.5).add(inSpace('chest', V(s * .45, -.05, .75), true).multiplyScalar(1.1 * ramp(w, .8, 2.4))); if (M1.lengthSq() < 1e-4) M1.copy(A); M1.normalize(); const A2 = slerpV(A, M1, k), D2 = slerpV(M1.clone(), D, k); slerpV(A2, D2, k); const L = mix(la, lb, k) + (.40 - Math.min(la, lb, .40)) * .7 * Math.sin(Math.PI * k) * ramp(w, .8, 2.0); return a.copy(A2.multiplyScalar(L).add(S)); }
  /** a hand never goes through his own ribs: it slides round the front of them */
  const clear = (p) => { t1.copy(p).sub(B.chest.rp).applyQuaternion(iq); const x = t1.x / .25, y = (t1.y + .03) / .36, z = t1.z / .23, r = Math.hypot(x, y, z); if (r < 1) { t1.set(x, y, z + (1 - r) * 1.2).normalize(); t1.set(t1.x * .25, t1.y * .36 - .03, t1.z * .23).applyQuaternion(B.chest.rq).add(B.chest.rp); p.copy(t1); } return p; };
  /** is this hand on the staff in this pose, and where: distance from the middle of the staff, which way the thumb points along it */
  const grips = (P, c) => { if (P.isMix) { const a = grips(P.a, c), b = grips(P.b, c); return !a && !b ? null : { off: a && b ? mix(a.off, b.off, P.K['arm' + c]) : (a || b).off, flip: (P.K['arm' + c] < .5 ? a || b : b || a).flip }; } if (hold(P) === c) return { off: P.staff.offset || 0, flip: 1 }; const h = P['hand' + c]; return h.on !== undefined && P.staff ? { off: h.on, flip: h.flip || 1 } : null; };
  // -> { p: centre of the fist, q: wanted hand frame, d: wanted direction of the thumb end of the staff (null = free hand), w: how much this hand holds the staff, ride: how much it hangs on a staff that is not led by this hand, off, flip, stick }
  function resolveHand(P, c) {
    if (P.isMix) { const k = P.K['arm' + c], a = resolveHand(P.a, c), b = resolveHand(P.b, c), o = { p: arc(c, a.p.clone(), b.p, k), q: a.q.clone().slerp(b.q, k), d: a.d && b.d ? slerpV(a.d.clone(), b.d, k) : a.d || b.d, w: mix(a.w, b.w, k), ride: 0, off: 0, flip: 1, stick: a.stick * (1 - ramp(k, 0, .25)) + b.stick * ramp(k, .75, 1) };
      if (P.staffHand === c) { o.w = 1; return o; } const ga = grips(P.a, c), gb = grips(P.b, c); if (!ga && !gb) { o.w = 0; return o; }
      const g = grips(P, c), ks = P.K.staff, near = P.staffHand || (!hold(P.a) && !hold(P.b)), w = ga && gb ? mix(a.w, b.w, ks) : near ? (ga ? a.w * (1 - ramp(k, .04, .50)) : b.w * ramp(k, .55, .98)) : ga ? a.w * (1 - ramp(ks, .62, 1)) : b.w * ramp(ks, 0, .38), st = resolveStaff(P); o.ride = P.staffHand ? 0 : w; if (P.staffHand) { o.w = w; if (w > 0) { o.ride = w; } } o.w = w; o.off = g.off; o.flip = g.flip; const ax = axis(st.q); o.d = ax.clone().multiplyScalar(g.flip); arc(c, o.p, V().copy(st.p).addScaledVector(ax, g.off), w); return o; }
    const h = P['hand' + c], s = c === 'L' ? 1 : -1, o = { p: V(), q: Q(), d: null, w: 0, ride: 0, off: 0, flip: 1, stick: h.stick || 0 };
    if (h.on !== undefined) { const st = resolveStaff(P), ax = axis(st.q); o.off = h.on; o.flip = h.flip || 1; o.w = o.ride = 1; o.p.copy(st.p).addScaledVector(ax, h.on); o.d = ax.clone().multiplyScalar(o.flip); handQ(s, h.f ? inSpace(h.space, V(...h.f), true) : shoulder(c, V()).sub(o.p).negate(), null, o.d, o.q); return o; }
    o.p.set(...h.p); if (h.space === 'top') onTop(o.p, h); if (h.space === 'head') { o.p.y -= .155; o.p.multiplyScalar(HEAD_S); o.p.y += HEAD_UP; } inSpace(h.space, o.p); if (h.dir) { o.d = inSpace(h.space, V(...h.dir), true).normalize(); o.w = hold(P) === c ? 1 : 0; const f = h.f ? inSpace(h.space, V(...h.f), true) : o.p.clone().sub(shoulder(c, V())).add(inSpace('chest', V(-s * .10, .06, .30), true)); handQ(s, f, null, o.d, o.q); if (!o.w) o.d = null; } else handQ(s, inSpace(h.space, V(...h.f), true), inSpace(h.space, V(...h.n), true), null, o.q); return o;
  }
  function resolveStaff(P) { // -> {p centre, q, k visible 0..1, len}
    if (P.isMix && P.staffHand) { const len = (p) => p.isMix ? mix(len(p.a), len(p.b), p.K['arm' + P.staffHand]) : p.staff.len || STAFF_LEN, h = resolveHand(P, P.staffHand); return { p: h.p.clone().addScaledVector(h.d, -P.staffOff), q: Q().setFromUnitVectors(V(0, 1, 0), h.d), k: 1, len: len(P) }; } // stays in the same fist
    if (P.isMix) { const k = P.K.staff, a = resolveStaff(P.a), b = resolveStaff(P.b); if (!a.k) { a.p.copy(b.p); a.q.copy(b.q); a.len = b.len; } if (!b.k) { b.p.copy(a.p); b.q.copy(a.q); b.len = a.len; } const swap = hold(P.a) && hold(P.b) ? clamp(a.p.distanceTo(b.p) / .5, 0, 1) ** 2 : 0, p = a.p.lerp(b.p, k); if (swap) p.add(inSpace('chest', V(0, -.06 * Math.sin(Math.PI * k), .30 * Math.sin(Math.PI * k)), true).multiplyScalar(swap)); return { p, q: Q().setFromUnitVectors(V(0, 1, 0), slerpV(axis(a.q), axis(b.q), k)), k: mix(a.k, b.k, k), len: mix(a.len, b.len, k), tight: mix(a.tight || 0, b.tight || 0, k) }; } // from one hand to the other it passes in front of the chest
    const S = P.staff, o = { p: V(), q: Q(), k: 1, len: S?.len || STAFF_LEN, tight: S?.tight || 0 }; if (!S || !S.hand) { o.k = 0; return o; }
    if (S.hand === 'free') { inSpace(S.space, o.p.set(...S.p)); o.q.setFromUnitVectors(V(0, 1, 0), inSpace(S.space, V(...S.dir), true).normalize()); return o; }
    const h = resolveHand(P, S.hand); o.q.setFromUnitVectors(V(0, 1, 0), h.d); o.p.copy(h.p).addScaledVector(h.d, -(S.offset || 0)); return o;
  }
  /** root-space neck and head orientation; pose.aim = [azimuth, elevation, roll] points the face in root space */
  function resolveHead(P, dn, dh) { if (P.isMix) { const a = resolveHead(P.a, dn, dh), b = resolveHead(P.b, dn, dh); return { n: a.n.slerp(b.n, P.K.head), h: a.h.slerp(b.h, P.K.head) }; }
    if (P.aim) { const h = eul([-P.aim[1] + dh[0], P.aim[0] + dh[1], P.aim[2] + dh[2]], Q()); return { n: B.chest.rq.clone().slerp(h, .45), h }; }
    const n = B.chest.rq.clone().multiply(eul([P.neck[0] + dn[0], P.neck[1], P.neck[2]], q2)); return { h: n.clone().multiply(eul([P.head[0] + dh[0], P.head[1] + dh[1], P.head[2] + dh[2]], q2)), n }; }
  /** feet: a foot that has to change its place on the cloud is lifted and set down, one after the other, it never slides */
  const flat = (P, c) => P.isMix ? flat(P.a, c) && flat(P.b, c) : (!P['foot' + c].space || P['foot' + c].space === 'root') && P['foot' + c].p[1] < .031 && !P.air;
  /** pose.plant = 'L' | 'R' | 'LR': this sole is on something hard, it stops dead there and stays exactly where the pose puts it */
const plantW = (P, c) => { if (!P.isMix) return P.plant && P.plant.includes(c) ? 1 : 0; const a = plantW(P.a, c), b = plantW(P.b, c), k = P.K['leg' + c]; return a && b ? a + (b - a) * k : a ? a * (1 - sstep(0, .3, k)) : b * sstep(.9, 1, k); };
/** a leg in the air swings round the hip like a pendulum */
  function swing(c, a, b, k) { if (k <= 0) return a; if (k >= 1) return a.copy(b); const S = t3.copy(B['thigh' + c].userData.rest).sub(B.hips.userData.rest).applyQuaternion(B.hips.rq).add(B.hips.rp).clone(), A = a.clone().sub(S), D = b.clone().sub(S), la = A.length(), lb = D.length(); A.multiplyScalar(1 / Math.max(la, 1e-4)); D.multiplyScalar(1 / Math.max(lb, 1e-4)); const w = Math.acos(clamp(A.dot(D), -1, 1)), M1 = A.clone().add(D).multiplyScalar(.5).add(inSpace('hips', V(0, -.6, .5), true).multiplyScalar(ramp(w, 1.4, 2.8))); if (M1.lengthSq() < 1e-4) M1.copy(A); M1.normalize(); const A2 = slerpV(A, M1, k), D2 = slerpV(M1.clone(), D, k); return a.copy(slerpV(A2, D2, k).multiplyScalar(mix(la, lb, k)).add(S)); }
  function resolveFoot(P, c) { if (P.isMix) { let k = P.K['leg' + c]; const a = resolveFoot(P.a, c), b = resolveFoot(P.b, c), fa = flat(P.a, c), fb = flat(P.b, c);
      if (fa && fb) { const d = Math.hypot(a.p.x - b.p.x, a.p.z - b.p.z); let up = 0; if (d > .012) { const late = P.stepR ? c === 'L' : c === 'R'; k = late ? ramp(k, .42, 1) : ramp(k, 0, .60); up = Math.min(.38 * d, .11) * Math.sin(Math.PI * k) ** .8; k = ramp(k, .10, .92); } const o = { p: a.p.lerp(b.p, k), q: a.q.slerp(b.q, k) }; if (up) { up *= ramp(t3.copy(B['thigh' + c].userData.rest).sub(B.hips.userData.rest).applyQuaternion(B.hips.rq).add(B.hips.rp).distanceTo(o.p), .33, .48); o.p.y += up; o.q.multiply(q2.setFromAxisAngle(t1.set(1, 0, 0), up * 2.6 * (1 - k))); } return o; }
      const j = fa ? ramp(k, .10, 1) : fb ? ramp(k, 0, .90) : k, up = fa || fb ? .07 * Math.sin(Math.PI * k) : 0, o = { p: swing(c, a.p, b.p, j), q: a.q.slerp(b.q, j) }; o.p.y += up; return o; }
    const f = P['foot' + c], o = { p: V(...f.p), q: eul(f.r || [0, 0, 0], Q()) }; if (f.space === 'top') onTop(o.p, f); inSpace(f.space, o.p); if (f.space && f.space !== 'root' && f.space !== 'top') o.q.premultiply(B[f.space].rq); o.p.add(V(0, .085, 0).applyQuaternion(o.q)); return o; }

  // ---------------------------------------------------------------- limbs
  const E1 = V(), E2 = V(), N1 = V(), PP = V(), XX = V(), Y1 = V(), Z1 = V();
  /** a limb never snaps straight: close to its full length it gives way softly */
  const soft = (L, a, b, w = .955) => { const top = (a + b) * .990, d = top * w; return L <= d ? (L < .30 && a + b < .7 ? .20 + .10 * Math.exp((L - .30) / .10) : L < .33 && a + b > .7 ? .285 + .045 * Math.exp((L - .33) / .045) : Math.max(L, Math.abs(a - b) + .03)) : d + (top - d) * (1 - Math.exp(-(L - d) / (top - d))); }; // an elbow never folds flat either
  /** two-bone solve. side=+1: joint points along +Z of the bone (knee), -1: along -Z (elbow). */
  function limb(b1, b2, A, T, a, b, pole, side) {
    N1.copy(T).sub(A); const L0 = N1.length() || 1e-4, L = soft(L0, a, b); N1.multiplyScalar(1 / L0); E2.copy(A).addScaledVector(N1, L); const ca = (a * a + L * L - b * b) / (2 * a * L), r = a * Math.sqrt(Math.max(1 - ca * ca, 0));
    PP.copy(pole).addScaledVector(N1, -pole.dot(N1)); if (PP.lengthSq() < 1e-6) PP.set(0, 0, side).addScaledVector(N1, -side * N1.z); PP.normalize(); E1.copy(A).addScaledVector(N1, a * ca).addScaledVector(PP, r);
    XX.crossVectors(N1, PP).normalize().multiplyScalar(-side); // common hinge axis
    Y1.copy(A).sub(E1).normalize(); Z1.crossVectors(XX, Y1); place(b1, A, basis(XX, Y1, Z1, q1)); Y1.copy(E1).sub(E2).normalize(); Z1.crossVectors(XX, Y1); place(b2, E1, basis(XX, Y1, Z1, q1)); return E2;
  }
  // ---- wrists. Angles in rad; beyond about 70 % of the range they resist, at the limit they stop.
  const LIM = { flex: 62 * RAD, ext: 58 * RAD, uln: 34 * RAD, radi: 20 * RAD, tilt: 26 * RAD, tiltB: 10 * RAD };
  const give = (x, l) => { const s = Math.sign(x), a = Math.abs(x), d = .62 * l; return a <= d ? x : s * (d + (l - d) * (1 - Math.exp(-(a - d) / (l - d)))); };
  const G1 = V(), G2 = V(), G3 = V(), qh = Q();
  /** fist round a staff: d = direction of its thumb end, F = forearm (elbow to wrist). The hand rolls round the staff until the wrist is easy; what is left goes into the edge of the hand, then into a slanted grip, and only then the staff itself turns (free = false: it does not). Returns the hand frame in q, the direction the staff really gets in d. */
  function fist(s, d, F, q, bind) {
    const c = clamp(F.dot(d), -1, 1), u = Math.asin(c), be = u > 0 ? give(u, LIM.uln) : -give(-u, LIM.radi), rest = u - be, ti = bind ? rest : rest > 0 ? give(rest, LIM.tilt) : -give(-rest, LIM.tiltB); G1.copy(d).addScaledVector(F, -c); if (dyn.on && !bind) { // the staff swings round the forearm with its own inertia, it cannot jump through it
      const k = 'gr' + (s > 0 ? 'L' : 'R'), p = dyn.snap ? null : dyn.prev[k], l = G1.length(); let w = 0; if (p && l > 1e-4) { G2.fromArray(p.g).applyQuaternion(B.chest.rq); G2.addScaledVector(F, -G2.dot(F)); if (G2.lengthSq() > 1e-4) { G2.normalize(); G1.multiplyScalar(1 / l); const g = Math.atan2(G3.crossVectors(G2, G1).dot(F), G2.dot(G1)) * Math.min(1, l / .30); let x = 0; w = p.w; const m = Math.max(1, Math.ceil(dyn.dt * 240)), hh = dyn.dt / m, W = 2 * Math.PI * 6; for (let i = 0; i < m; i++) { w = clamp(w + (W * W * (g - x) - 1.8 * W * w) * hh, -17, 17); x += w * hh; } G3.crossVectors(F, G2); G1.copy(G2).multiplyScalar(Math.cos(x)).addScaledVector(G3, Math.sin(x)); } }
      if (G1.lengthSq() > 1e-5) dyn.cur[k] = { g: G2.copy(G1).normalize().applyQuaternion(qh.copy(B.chest.rq).invert()).toArray(), w }; }if (G1.lengthSq() < 1e-5) G1.set(0, 1, 0).applyQuaternion(B.chest.rq).addScaledVector(F, -F.dot(G1)); G1.normalize();
    const cb = Math.cos(be), sb = Math.sin(be); G2.copy(F).multiplyScalar(cb).addScaledVector(G1, -sb); G3.copy(G1).multiplyScalar(cb).addScaledVector(F, sb); d.copy(G1).multiplyScalar(Math.cos(be + ti)).addScaledVector(F, Math.sin(be + ti)).normalize(); // G2 fingers, G3 thumb
    X.copy(G3).multiplyScalar(s); Y.copy(G2).negate(); Z.crossVectors(X, Y); basis(X, Y, Z, q); q.multiply(q2.setFromAxisAngle(t1.set(1, 0, 0), -.16)); return q; }
  /** free hand: turns as asked, as far as the wrist allows */
  function palm(s, F, q) { G1.copy(F).applyQuaternion(qh.copy(q).invert()); const fl = Math.atan2(-G1.z, -G1.y), rd = Math.asin(clamp(-G1.x * s, -1, 1)), f2 = fl > 0 ? give(fl, LIM.flex) : -give(-fl, LIM.ext), r2 = rd > 0 ? give(rd, LIM.radi) : -give(-rd, LIM.uln); if (Math.abs(f2 - fl) + Math.abs(r2 - rd) < 1e-5) return q;
    G2.set(-Math.sin(r2) * s, -Math.cos(r2) * Math.cos(f2), -Math.cos(r2) * Math.sin(f2)).applyQuaternion(q); return q.premultiply(q2.setFromUnitVectors(G2, F)); }
  /** turn of the forearm: 0 = palm forward with the arm hanging, 80 = thumb forward, 165 = palm back */
  const pron = (s, fq, hq) => { q2.copy(fq).invert().multiply(hq); let a = -s * 2 * Math.atan2(q2.y, q2.w); while (a > 260 * RAD) a -= 2 * Math.PI; while (a < -100 * RAD) a += 2 * Math.PI; return a; };
  // ---- elbows. Around the line shoulder - hand the elbow can be anywhere on a circle. Its place is chosen like a body does it: near where the pose points it, not higher than the hand asks for, wrist and forearm comfortable, clear of the ribs.
  const eN = V(), eA = V(), eB = V(), eU = V(), eF = V(), eE = V(), eD = V(), eP = V(), qe = Q(), qf = Q();
  const capOf = (H) => (42 + 32 * sstep(-.22, .10, H) + 80 * sstep(.06, .42, H)) * RAD;
  function swivel(c, s, d, h, pl, iq) { // d = shoulder -> wrist, pl = pole, both in chest space
    const a = LEN.upper, b = LEN.fore, L0 = d.length() || 1e-4, L = soft(L0, a, b), ca = (a * a + L * L - b * b) / (2 * a * L), sa = Math.sqrt(Math.max(1 - ca * ca, 0)), cap = capOf(d.y); eN.copy(d).multiplyScalar(1 / L0);
    eA.copy(pl).addScaledVector(eN, -pl.dot(eN)); const pw = Math.min(1, eA.length() / pl.length() * 1.6); if (eA.lengthSq() < 1e-8) eA.set(s, 0, 0).addScaledVector(eN, -s * eN.x); eA.normalize(); eB.crossVectors(eN, eA);
    if (h.d) eD.copy(h.d).applyQuaternion(iq); qe.copy(iq).multiply(h.q);
    const cost = (f) => { const cf = Math.cos(f), sf = Math.sin(f); eU.copy(eA).multiplyScalar(cf).addScaledVector(eB, sf); eE.copy(eN).multiplyScalar(a * ca).addScaledVector(eU, a * sa); eF.copy(eN).multiplyScalar(L).sub(eE).multiplyScalar(1 / b); let v = .55 * pw * (1 - cf);
      const raise = Math.acos(clamp(-eE.y / a, -1, 1)), over = Math.max(0, raise - cap); v += 3.2 * over * over;
      const ex = s * (eE.x + s * .192), ez = eE.z - .012; v += 26 * Math.max(0, .17 - ex) ** 2 * (ez < .10 ? 1 : .35) * 4; // through the ribs or behind the back
      if (h.w > 0) { const u = Math.asin(clamp(eF.dot(eD), -1, 1)), x = u > 0 ? Math.max(0, u - 44 * RAD) : Math.max(0, -u - 20 * RAD); v += h.w * 2.6 * x * x; }
      if (h.w < 1) { eP.copy(eF).applyQuaternion(qf.copy(qe).invert()); const fl = Math.abs(Math.atan2(-eP.z, -eP.y)), rd = Math.asin(clamp(-eP.x * s, -1, 1)), x = Math.max(0, fl - 42 * RAD), y = rd > 0 ? Math.max(0, rd - 14 * RAD) : Math.max(0, -rd - 24 * RAD); v += (1 - h.w) * (1.5 * x * x + 1.8 * y * y);
        // forearm turn this would need
        X.crossVectors(eN, eU).normalize(); Y.copy(eF).negate(); Z.crossVectors(X, Y); basis(X, Y, Z, qf); const p = pron(s, qf, qe) - 78 * RAD, z = Math.max(0, Math.abs(p) - 88 * RAD); v += (1 - h.w) * .9 * z * z; }
      return v; };
    let best = 1e9, bf = 0; const n = 40, st = 2 * Math.PI / n, C = []; for (let i = 0; i < n; i++) { const v = C[i] = cost(i * st); if (v < best) { best = v; bf = i; } } const y0 = C[(bf + n - 1) % n], y1 = C[bf], y2 = C[(bf + 1) % n], dd = y0 - 2 * y1 + y2, f = (bf + (dd > 1e-9 ? clamp(.5 * (y0 - y2) / dd, -.5, .5) : 0)) * st;
    eU.copy(eA).multiplyScalar(Math.cos(f)).addScaledVector(eB, Math.sin(f)).normalize(); // wanted side; from here it swings there with the inertia of an arm
    const key = 'sw' + c, p = dyn.prev[key]; if (!dyn.on || dyn.snap || !p) { if (dyn.on) dyn.cur[key] = { u: eU.toArray(), w: 0 }; return pl.copy(eU); }
    eP.set(...p.u).addScaledVector(eN, -(p.u[0] * eN.x + p.u[1] * eN.y + p.u[2] * eN.z)); if (eP.lengthSq() < 1e-4) eP.copy(eU); eP.normalize(); let g = Math.atan2(eF.crossVectors(eP, eU).dot(eN), eP.dot(eU)), w = p.w, x = 0; const m = Math.max(1, Math.ceil(dyn.dt * 240)), hh = dyn.dt / m, W = 2 * Math.PI * 3.4; for (let i = 0; i < m; i++) { w += (W * W * (g - x) - 2 * .92 * W * w) * hh; w = clamp(w, -11, 11); x += w * hh; }
    eB.crossVectors(eN, eP); eP.multiplyScalar(Math.cos(x)).addScaledVector(eB, Math.sin(x)).normalize(); dyn.cur[key] = { u: eP.toArray(), w }; return pl.copy(eP);
  }
  const st = { p: V(), q: Q(), k: 0, len: STAFF_LEN }; const pole = V(), wr = V(), A = V(), A1 = V(), dv = V(), W2 = V(), iq = Q(), F1 = V(), H1 = V(), BALL = V(0, -.085, .118);

  // ---------------------------------------------------------------- springs: every body part answers its target with its own mass (second-order system in film seconds), so hips lead, ribs and arms drag, everything settles with a little overshoot.
  // [frequency Hz, damping, initial response (2 = no lag)]
  const DY = { hips: [2.9, .74, 1.4], spine: [2.7, .66, 1.1], chest: [2.5, .62, 1.0], head: [3.0, .66, 1.3], hand: [2.6, .60, 1.25], tip: [2.2, .56, 1.1], foot: [5.2, .85, 1.6], fing: [3.8, .64, 1.0], pole: [2.6, .85, 1], push: [1.5, .62, .6] };
  // where time itself is slowed (hanging spears, the kick, the hair, the somersault) his mass moves in that slower time
  const SLOW = [[9.96, 10.06, 10.36, 10.52, .55], [23.46, 23.60, 24.30, 24.70, .55], [35.55, 35.8, 38.6, 38.95, .85], [45.75, 46.1, 47.14, 47.27, .62]];
  const pace = (t) => { let k = 1; for (const [a, b, c, d, v] of SLOW) k = Math.min(k, 1 - (1 - v) * sstep(a, b, t) * (1 - sstep(c, d, t))); return k; };
  const dyn = { prev: {}, cur: {}, t0: 0, t1: 0, dt: 0, snap: true, on: true };
  /** tell the rig which film moment is being posed; snap = no history (a cut) */
  function clock(t, snap) { if (snap) { dyn.prev = {}; dyn.cur = {}; dyn.snap = true; dyn.t0 = dyn.t1 = t; } else if (t !== dyn.t1) { dyn.prev = dyn.cur; dyn.cur = {}; dyn.t0 = dyn.t1; dyn.t1 = t; dyn.dt = Math.min(Math.max(Tof(dyn.t1) - Tof(dyn.t0), 1e-5), .06) * pace(t); dyn.snap = false; } }
  function spr(key, x, [f, z, r]) {
    const n = x.length, p = dyn.prev[key]; if (!dyn.on) return x; if (dyn.snap || !p) { dyn.cur[key] = { x: x.slice(), y: x.slice(), v: new Array(n).fill(0) }; return x.slice(); }
    const dt = dyn.dt, m = Math.max(1, Math.ceil(dt * 240)), h = dt / m, w = 2 * Math.PI * f, k1 = 2 * z / w, k2 = Math.max(1 / (w * w), 1.1 * (h * h / 4 + h * k1 / 2)), k3 = r * z / w, y = p.y.slice(), v = p.v.slice();
    for (let i = 0; i < n; i++) { const xd = (x[i] - p.x[i]) / dt; for (let j = 1; j <= m; j++) { const xi = p.x[i] + (x[i] - p.x[i]) * j / m; y[i] += h * v[i]; v[i] += h * (xi + k3 * xd - y[i] - k1 * v[i]) / k2; } }
    dyn.cur[key] = { x: x.slice(), y, v }; return y;
  }
  const sprV = (key, o, d) => o.fromArray(spr(key, o.toArray(), d));
  const sprQ = (key, q, d) => { const a = [q.x, q.y, q.z, q.w], p = dyn.prev[key]; if (p && !dyn.snap && a[0] * p.x[0] + a[1] * p.x[1] + a[2] * p.x[2] + a[3] * p.x[3] < 0) for (let i = 0; i < 4; i++) a[i] = -a[i]; const r = spr(key, a, d); return q.set(r[0], r[1], r[2], r[3]).normalize(); };
  /** the push of the flight: how hard the cloud throws him about, in his own axes, -1..1 (x to his left, y up, z forward), and how fast he is being rolled */
  const mot = { a: V(), r: 0 }, mq = Q();
  function push(life) {
    const k = 'mo', p = dyn.prev[k], now = { p: root.position.clone(), q: root.quaternion.clone(), st: NOW.st, v: null, l: V(), r: 0 }; if (!dyn.on || dyn.snap || !p) { dyn.cur[k] = now; mot.a.set(0, 0, 0); mot.r = 0; spr('ma', [0, 0, 0, 0], DY.push); return; }
    const dt = Math.max(now.st - p.st, 1e-5); now.v = now.p.clone().sub(p.p).multiplyScalar(1 / dt); const jump = now.v.length() > 2500 || p.v && now.v.distanceTo(p.v) / dt > 6000; if (jump) now.v = null; mq.copy(root.quaternion).invert(); if (now.v && p.v) now.l.copy(now.v).sub(p.v).multiplyScalar(1 / dt).applyQuaternion(mq); const g = now.l.length(), s = g / (g + 55) / Math.max(g, 1e-6);
    q1.copy(p.q).invert().multiply(root.quaternion); if (q1.w < 0) q1.set(-q1.x, -q1.y, -q1.z, -q1.w); const wx = 2 * Math.asin(clamp(q1.x, -1, 1)) / dt; now.r = clamp(2 * Math.asin(clamp(q1.z, -1, 1)) / dt, -4, 4) * (Math.abs(wx) > 3 ? 0 : 1); dyn.cur[k] = now;
    const y = spr('ma', [now.l.x * s * life, now.l.y * s * life, now.l.z * s * life, now.r * .25 * life], DY.push); mot.a.set(y[0], y[1], y[2]); mot.r = y[3];
  }
  const NO = { hp: [0, 0, 0], hr: [0, 0, 0], sp: [0, 0, 0], ch: [0, 0, 0], hd: [0, 0, 0], aL: [0, 0, 0], aR: [0, 0, 0], rL: [0, 0, 0], rR: [0, 0, 0], fL: [0, 0, 0], fR: [0, 0, 0], gL: 0, gR: 0, sL: 0, sR: 0 };
  function solve(P, time = 0, A0) {
    P = norm(P); A0 = A0 ? { ...NO, ...A0 } : NO; const li = P.life, ak = .35 + .65 * li, sum = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], air = flat(P, 'L') && flat(P, 'R') ? 1 : .35; push(sat(li * 1.6) * air); const a = mot.a, rr = mot.r;
    // torso
    fk(B.hips, sum(spr('hr', sum(P.hips.r, A0.hr, ak), DY.hips), [.10 * a.z, 0, -.10 * a.x]), sum(spr('hp', sum(P.hips.p, A0.hp, ak), DY.hips), [-.035 * a.x, -.085 * a.y, -.04 * a.z])); fk(B.spine, sum(spr('sp', sum(P.spine, A0.sp, ak), DY.spine), [.05 * a.y - .05 * a.z, 0, .06 * a.x - .05 * rr])); fk(B.chest, sum(spr('ch', sum(P.chest, A0.ch, ak), DY.chest), [.07 * a.y - .07 * a.z, 0, .09 * a.x - .09 * rr]));
    const shl = spr('sh', [A0.sL, A0.sR], DY.chest); iq.copy(B.chest.rq).invert();
    { const r = resolveHead(P, [0, 0, 0], A0.hd), i2 = iq.clone(); r.n.premultiply(i2); r.h.premultiply(i2); { t1.set(0, 0, 1).applyQuaternion(r.h); const yaw = Math.atan2(t1.x, t1.z), yl = give(yaw, 82 * RAD); if (Math.abs(yl - yaw) > 1e-4) r.h.premultiply(q1.setFromAxisAngle(t1.set(0, 1, 0), yl - yaw)); } sprQ('nq', r.n, DY.head).premultiply(B.chest.rq); sprQ('hq', r.h, DY.head).premultiply(B.chest.rq);
      for (const [b, q] of [[B.neck, r.n], [B.head, r.h]]) { const p = b.up2; b.position.copy(b.userData.rest).sub(p.userData.rest); b.rq.copy(q); b.rp.copy(b.position).applyQuaternion(p.rq).add(p.rp); b.quaternion.copy(q3.copy(p.rq).invert()).multiply(q); } }
    // a staff that no single hand leads moves first, the hands hang on to it
    const hc = hold(P), S = resolveStaff(P), sa = axis(S.q), sp1 = S.p.clone(), sa1 = sa.clone(); sprV('st', S.p, DY.hand); sprV('sa', sa, DY.tip).normalize(); if (S.tight) { S.p.lerp(sp1, S.tight); slerpV(sa, sa1, S.tight); } // tight = 1: exactly where the pose puts it
    // when a hand takes over or lets go of it, the staff keeps swinging from where it was
    const sp0 = dyn.on && !dyn.snap ? dyn.prev.sf : null, sf = { hc, r: [0, 0, 0], v: [0, 0, 0], o: [0, 0, 0], w: [0, 0, 0] }; if (sp0) { Object.assign(sf, { r: sp0.r.slice(), v: sp0.v.slice(), o: sp0.o.slice(), w: sp0.w.slice() }); if (sp0.hc !== hc && !hc) { sf.r = qrv(q3.setFromUnitVectors(sa, t3.set(...sp0.d))); sf.o = [sp0.p[0] - S.p.x, sp0.p[1] - S.p.y, sp0.p[2] - S.p.z]; sf.v = [0, 0, 0]; sf.w = [0, 0, 0]; } calm(sf.r, sf.v, 9); calm(sf.o, sf.w, 9); if (!hc) { sa.applyQuaternion(rvq(sf.r, q3)); S.p.add(t3.set(...sf.o)); } }
    for (const c of ['L', 'R']) {
      const s = c === 'L' ? 1 : -1;
      // legs: the knee gives, the heel comes up when the shin leans too far over the foot
      const f = resolveFoot(P, c), th = B['thigh' + c], fo = A0['f' + c]; f.p.add(t3.set(fo[0], fo[1], fo[2])); const pw = plantW(P, c), fp = pw && f.p.clone(), fq = pw && f.q.clone(); sprV('fp' + c, f.p, DY.foot); sprQ('fq' + c, f.q, DY.foot); if (pw) { f.p.lerp(fp, pw); f.q.slerp(fq, pw); } A.copy(th.userData.rest).sub(B.hips.userData.rest).applyQuaternion(B.hips.rq).add(B.hips.rp); pole.set(...spr('kn' + c, P['knee' + c], DY.pole)).applyQuaternion(B.hips.rq); W2.copy(limb(th, B['shin' + c], A, f.p, LEN.thigh, LEN.shin, pole, 1));
      { t1.copy(BALL).applyQuaternion(f.q).add(f.p); const ball = t1.clone(), q0 = f.q.clone(); let g = 0; for (let i = 0; i < 6; i++) { Y1.copy(W2).sub(B['shin' + c].rp).normalize(); Z1.set(0, 0, 1).applyQuaternion(f.q); const over = Math.acos(clamp(Y1.dot(Z1), -1, 1)) - Math.PI / 2, lift = over - 24 * RAD; const n = clamp(g + .75 * (lift > -12 * RAD ? 6 * RAD * Math.log(1 + Math.exp(lift / (6 * RAD))) - (g > 0 ? 0 : 0) : 0) - (g > 0 ? .75 * 6 * RAD * Math.log(2) : 0), 0, 58 * RAD); if (Math.abs(n - g) < 1e-4) break; g = n; f.q.copy(q0).multiply(q2.setFromAxisAngle(t2.set(1, 0, 0), g)); f.p.copy(ball).sub(t2.copy(BALL).applyQuaternion(f.q)); W2.copy(limb(th, B['shin' + c], A, f.p, LEN.thigh, LEN.shin, pole, 1)); } }
      place(B['foot' + c], W2, f.q);
      // arms: the girdle follows a raised / reaching arm
      const h = resolveHand(P, c), ua = B['uArm' + c], fa = B['fArm' + c]; { const w = A0['a' + c], lag = 1 - h.stick; h.p.add(t3.set(w[0], w[1], w[2]).multiplyScalar(ak)); const o = A0['r' + c]; if (o[0] || o[1] || o[2]) { q2.setFromEuler(e.set(o[0] * ak, o[1] * ak * s, o[2] * ak * s, 'XYZ')); h.q.multiply(q2); if (h.d) h.d.applyQuaternion(q1.copy(h.q).multiply(q3.copy(q2).invert()).multiply(q2).multiply(q1.copy(h.q).invert())); } t3.set(-.045 * a.x + (lag ? .02 * -rr : 0), -.05 * a.y + .035 * s * rr, -.05 * a.z).multiplyScalar(lag * (1 - .5 * h.w)); }
      const add3 = t3.clone(), aim = h.p.clone(); sprV('ap' + c, h.p, DY.hand); if (h.stick > 0) h.p.lerp(aim, h.stick); h.p.add(add3); if (!h.stick) clear(h.p); sprQ('aq' + c, h.q, DY.hand); if (h.d) sprV('ad' + c, h.d, DY.tip).normalize(); const bind = h.ride > 0 && hc !== c; if (bind) { h.p.lerp(t3.copy(S.p).addScaledVector(sa, h.off), h.ride); h.d = slerpV(h.d, t3.copy(sa).multiplyScalar(h.flip), h.ride); }
      shoulder(c, A1); A1.add(t3.set(0, shl[s > 0 ? 0 : 1], 0).applyQuaternion(B.chest.rq)); pole.set(...spr('el' + c, P['elbow' + c], DY.pole)); const qw = h.q.clone(), dw = h.d ? h.d.clone() : null, px = pole.clone();
      for (let it = 0; it < 4; it++) { // wrist, elbow and the roll of the hand depend on each other
        wr.copy(GRIP).applyQuaternion(h.q).negate().add(h.p); dv.copy(wr).sub(A1).normalize().applyQuaternion(iq); const up = sstep(-.35, 1, dv.y); A.copy(A1).add(t3.set(-s * .028 * up + s * .012 * Math.max(dv.x * s, 0), .050 * up, .030 * dv.z).applyQuaternion(B.chest.rq));
        if (it < 3) { pole.copy(px); h.q.copy(it ? h.q : qw); swivel(c, s, W2.copy(wr).sub(A).applyQuaternion(iq), { q: qw, d: dw, w: h.w }, pole, iq); pole.applyQuaternion(B.chest.rq); }
        W2.copy(limb(ua, fa, A, wr, LEN.upper, LEN.fore, pole, -1)); F1.set(0, -1, 0).applyQuaternion(fa.rq);
        if (it < 3) { if (h.w > 0) { h.d.copy(dw); fist(s, h.d, F1, H1q, bind); } if (h.w < 1) { h.q.copy(qw); palm(s, F1, h.q); if (h.w > 0) h.q.slerp(H1q, h.w); } else h.q.copy(H1q); }
      }
      if (dyn.on) { // where the hand changes from palm to fist its frame can jump: it turns over with the inertia of a hand
        const rel = qh.copy(fa.rq).invert().multiply(h.q), k = 'hi' + c, p = dyn.snap ? null : dyn.prev[k], n = { t: rel.toArray(), r: [0, 0, 0], v: [0, 0, 0] }; if (p) { q1.fromArray(p.t).invert().premultiply(rel); const jump = 2 * Math.acos(Math.min(1, Math.abs(q1.w))); let r = p.r.slice(), v = p.v.slice(); if (jump > .42) { q2.copy(rel).invert(); q1.fromArray(p.t); rvq(r, q3).multiply(q1).multiply(q2); r = qrv(q3); v = [0, 0, 0]; } const m = Math.max(1, Math.ceil(dyn.dt * 240)), hh = dyn.dt / m, W = 13; for (let i = 0; i < 3; i++) for (let j = 0; j < m; j++) { v[i] += (-W * W * r[i] - 2 * W * v[i]) * hh; r[i] += v[i] * hh; } n.r = r; n.v = v; if (Math.hypot(...r) > 1e-4) h.q.copy(fa.rq).multiply(rvq(r, q3)).multiply(rel); if (h.w < 1) palm(s, F1, h.q); } dyn.cur[k] = n; }
      if (hc === c) { const off = W2.clone().sub(wr); h.p.add(off); } // out of reach: the staff stays in the fist
      let tw = pron(s, fa.rq, h.q); { const p = dyn.on && !dyn.snap ? dyn.prev['tw' + c] : null, lim = 12 * dyn.dt; tw = clamp(tw, -28 * RAD, 172 * RAD); if (p) tw = p.e + clamp(tw - p.e, -lim, lim); if (dyn.on) dyn.cur['tw' + c] = { e: tw }; } q2.setFromAxisAngle(t3.set(0, 1, 0), -s * tw * .62); place(fa, t3.copy(fa.rp), q1.copy(fa.rq).multiply(q2)); place(B['hand' + c], W2, h.q);
      if (hc === c) { if (sp0) { if (sp0.hc !== hc) { sf.r = qrv(q3.setFromUnitVectors(h.d, t3.set(...sp0.d))); sf.v = [0, 0, 0]; } h.d.applyQuaternion(rvq(sf.r, q3)); } st.p.copy(h.p).addScaledVector(h.d, -offs(P)); st.q.setFromUnitVectors(t3.set(0, 1, 0), h.d); }
      // fingers
      const cu = spr('fg' + c, P['fingers' + c].map((x, i) => i < 5 ? x + A0['g' + c] * (i ? 1 - .12 * i : .5) : x), DY.fing); for (let i = 0; i < 5; i++) { const k = cu[i], ax = fingerAxis[c + i], sp = i ? (2.5 - i) * .055 * cu[5] * s : 0; for (let j = 0; j < 3; j++) { const b = B[`f${c}${i}${j}`], an = i ? k * [1.42, 1.72, 1.05][j] : k * [.62, .80, .95][j]; b.quaternion.setFromAxisAngle(ax, an); if (!j && sp) b.quaternion.premultiply(q2.setFromAxisAngle(t3.set(0, 0, 1), sp)); b.rq.copy(b.up2.rq).multiply(b.quaternion); b.rp.copy(b.position).applyQuaternion(b.up2.rq).add(b.up2.rp); } }
      // pauldron: half of the arm's swing, no roll
      const pad = B['pad' + c]; q2.copy(B.chest.rq).invert(); pad.position.copy(A).sub(B.chest.rp).applyQuaternion(q2); t2.set(0, -1, 0).applyQuaternion(ua.rq).applyQuaternion(q2); q1.setFromUnitVectors(t3.set(0, -1, 0), t2); pad.quaternion.identity().slerp(q1, .55);
      // tassets ride on the thighs
      q2.copy(B.hips.rq).invert(); t2.set(0, -1, 0).applyQuaternion(th.rq).applyQuaternion(q2); for (const n of ['tas', 'tasB']) { const o = B[n + c], fr = n === 'tas', h = t2.x * Math.sin(o.yaw) + t2.z * Math.cos(o.yaw), pt = Math.atan2(h, fr ? -t2.y : Math.max(-t2.y, .02)), up = fr ? clamp(t2.y / .35, 0, 1) : 0; /* a lifted knee takes the front plate along, else the shin goes through it */ o.quaternion.setFromEuler(e.set(-Math.min(Math.max(pt * .96, 0), 2.45) - .12 - .20 * up, o.yaw, 0, 'YXZ')); }
    }
    if (!hc) { st.p.copy(S.p); st.q.setFromUnitVectors(t3.set(0, 1, 0), sa); } st.k = S.k; st.len = S.len; if (dyn.on) dyn.cur.sf = { ...sf, p: st.p.toArray(), d: axis(st.q).toArray() }; return st;
  }
  function calm(r, v, W) { const m = Math.max(1, Math.ceil(dyn.dt * 240)), hh = dyn.dt / m; for (let i = 0; i < 3; i++) for (let j = 0; j < m; j++) { v[i] += (-W * W * r[i] - 2 * W * v[i]) * hh; r[i] += v[i] * hh; } }
  const H1q = Q(); function rvq(r, q) { const a = Math.hypot(...r); return a < 1e-6 ? q.set(0, 0, 0, 1) : q.setFromAxisAngle(t3.set(r[0] / a, r[1] / a, r[2] / a), a); } function qrv(q) { const s = q.w < 0 ? -1 : 1, l = Math.hypot(q.x, q.y, q.z), a = 2 * Math.atan2(l, s * q.w); return l < 1e-7 ? [0, 0, 0] : [q.x * s * a / l, q.y * s * a / l, q.z * s * a / l]; }
  return { B, bones, skeleton: sk, solve, staff: st, clock, dyn };
}