// Parametric ornament for the Celestial Giant: hair & beard locks, flames, plates, halo, halberd, silk, tiny architecture.
import * as THREE from 'three';
import { sin, cos, exp, PI, min, max, hypot, pow, abs, clamp, lerp, sstep, rng, lock, lathe, paint, merge, xf, mirrorX, vnoise } from './sdf.js';
import { HS } from './sculpt.js';

const V3 = THREE.Vector3; const v3 = (x, y, z) => new V3(x, y, z);
const S = (p) => p.map(q => [q[0] * HS, q[1] * HS, q[2] * HS]);
const leaf = (W, tip = 1) => (t) => W * pow(sin(PI * min(1, .10 + t * .90)), .55) * (1 - pow(t, 2.2) * tip) + .004;
const both = (g) => [g, mirrorX(g)];

/** beard, moustache, mane, brows – ivory jade in few, heavy, calligraphic locks. Returned in head space (body units, head origin). Split: jaw-attached / skull-attached */
export function hairLocks() {
  const jaw = [], skull = [], mane = [], brow = [], rings = []; const R = rng(11);
  // continue a path into a carved spiral curl
  const curl = (P, r0, cs, turns = 1.2, zz = .10) => { const e = P[P.length - 1], n = 9; for (let i = 1; i <= n; i++) { const q = i / n, a = q * turns * 2 * PI, r = r0 * (1 - .70 * q); const cx = e[0] + cs * r0, cy = e[1]; P.push([cx - cs * r * cos(a), cy - r * sin(a), e[2] + zz * q]); } return P; };
  const thick = (W, k = .5, t0 = .22) => (t) => W * HS * pow(sin(PI * min(1, t0 + t * (1 - t0))), .55) * (1 - k * t) + .012;
  const one = (P, W, H, n, o = {}) => lock(S(P), thick(W, o.k ?? .55, o.t0), t => H * HS * (1 - .5 * t) + .012, n, { seg: o.seg ?? 72, ring: 16, ridges: o.ridges ?? 3, ridge: .26 });
  const sym = (arr, P, W, H, n, o) => { const g = one(P, W, H, n, o); arr.push(g, mirrorX(g)); };
  // moustache: one heavy S-stroke per side, flicking outward at the tip
  sym(skull, curl([[.03, -.395, 1.30], [.24, -.345, 1.325], [.50, -.40, 1.235], [.73, -.68, 1.125], [.82, -1.10, 1.15], [.90, -1.50, 1.30], [1.10, -1.76, 1.34]], .15, 1, -1.0, .02), .135, .105, v3(.15, .25, 1), { k: .40, seg: 80 });
  // beard: three tiers of broad locks that pour like ink strokes over the gorget; both halves sweep outward together
  const tiers = [{ n: 7, len: 3.10, W: .250, z: .78, sp: .66, y: -.92 }, { n: 5, len: 2.55, W: .235, z: .96, sp: .44, y: -1.00 }, { n: 3, len: 1.66, W: .262, z: 1.19, sp: .19, y: -.935 }];
  tiers.forEach((T, k) => { for (let i = 0; i < T.n; i++) { const u = (i / (T.n - 1)) * 2 - 1, au = abs(u), sg = u === 0 ? (k % 2 ? 1 : -1) : Math.sign(u); const L = T.len * (1 - .30 * au * au) * (.94 + .12 * R()), sw = .17 + .06 * R(), ph = .3 + .5 * R(); const P = []; const n = 12;
      for (let j = 0; j <= n; j++) { const q = j / n; const x = u * T.sp * (1 + .34 * sin(q * PI * .8)) + sg * sw * (sin(q * 4.4 + ph) - sin(ph)) * (.35 + .65 * q); const y = T.y + .26 * au * au - L * q; const z = T.z - .26 * au * au + .30 * sin(min(1, q * 2.2) * PI / 2) + (.44 - .11 * (2 - k)) * sstep(.15, .9, q) + .06 * sin(q * 7 + i * 1.7) * q; const pin = exp(-(((y + 2.50) / .40) ** 2)); P.push([x * (1 - .70 * pin), y, lerp(z, 1.36 + .05 * (k - 1) + (z - 1.36) * .12, pin)]); } // gathered through the clasp, flaring below it
      const cu = (k === 0 && (i === 0 || i === T.n - 1 || i === 2 || i === 4)) || (k === 1 && (i === 0 || i === T.n - 1)); jaw.push(one(cu ? curl(P, .15 + .03 * R(), sg) : P, T.W * (1 - .22 * au), T.W * .62, v3(u * .55, .15, 1).normalize(), { seg: cu ? 88 : 60, k: cu ? .5 : .72 })); } });
  { const g = []; for (const [y, r, w] of [[-2.50, .375, .062], [-2.60, .362, .030], [-2.40, .368, .030]]) { const q = paint(new THREE.TorusGeometry(r * HS, w * HS, 14, 56)); q.scale(1, .66, 1.8); q.rotateX(PI / 2); q.translate(0, y * HS, 1.36 * HS); g.push(q); } rings.push(...g); }
  // mane: four great flames per side, swept back from cheek and temple, tips flicking up – a lion's frame for the mask
  const M = [[.16, 0, .215, 1.0], [-.12, .22, .235, 1.16], [-.42, .46, .230, 1.22], [-.70, .72, .205, 1.05]];
  M.forEach(([y, q, W, l], i) => sym(mane, [[.80 - q * .12, y, .34 + q * .34], [1.00 - q * .10, y - .12 * l, .36 + q * .30], [1.24 - q * .14, y - .42 * l, .28 + q * .32], [1.42 - q * .20, y - .80 * l, .18 + q * .38], [1.60 - q * .30, y - 1.10 * l, .10 + q * .42], [1.92 - q * .42, y - 1.22 * l, .02 + q * .44], [2.16 - q * .52, y - 1.06 * l, -.04 + q * .44]], W, .13, v3(.55, .15, .85).normalize(), { k: .62, t0: .07, seg: 64 }));
  sym(mane, [[.80, .50, .46], [.895, .26, .545], [.925, -.04, .575], [.905, -.36, .590], [.850, -.70, .63], [.86, -1.08, .68], [.98, -1.48, .72]], .135, .10, v3(.72, 0, .7).normalize(), { k: .45, t0: .12, seg: 56 }); // sideburn: a clean border between skin and hair
  for (let i = 0; i < 2; i++) sym(mane, [[.86, .20 - i * .1, .34 - i * .12], [1.06, .22 - i * .12, .24 - i * .14], [1.30, .30 - i * .14, .06 - i * .16], [1.56, .52 - i * .14, -.12 - i * .18]], .13, .08, v3(.6, .1, .8).normalize(), { k: .8, seg: 40 });
  // brows: one bold flame per side with a short under-stroke
  sym(brow, [[.085, .175, 1.245], [.24, .275, 1.285], [.45, .405, 1.225], [.68, .535, 1.045], [.90, .72, .86], [1.09, .99, .74], [1.17, 1.27, .70]], .135, .095, v3(.35, .35, 1), { k: .52, t0: .26, seg: 48, ridges: 2 });
  sym(brow, [[.36, .30, 1.245], [.58, .395, 1.10], [.82, .46, .88], [1.05, .57, .70], [1.24, .78, .60]], .080, .070, v3(.35, .35, 1), { k: .6, seg: 36, ridges: 2 });
  return { jaw: merge(jaw), skull: merge(skull), mane: merge(mane), brow: merge(brow), rings: merge(rings) };
}
/** Helmet crest, phoenix wings, finial. head space, body units. Few, large, clean shapes: the face must win. */
export function crown() {
  const g = [], fl = [], jade = [];
  // phoenix wings: one fan of broad feathers per side
  for (let i = 0; i < 6; i++) { const a = lerp(.02, 1.26, i / 5), len = 1.30 * (1 - .30 * abs(i / 5 - .62)); const ox = 1.06, oy = .50, oz = -.05 - i * .012; const dx = cos(a), dy = sin(a);
    const P = [[ox, oy, oz], [ox + dx * len * .35, oy + dy * len * .32 - .03, oz - .02], [ox + dx * len * .72, oy + dy * len * .74, oz - .12], [ox + dx * len * .92 - .03, oy + dy * len * 1.02 + .06, oz - .24]]; g.push(...both(lock(S(P), t => .135 * HS * pow(sin(PI * min(1, .25 + t * .75)), .5) + .005, t => .034 * HS * (1 - .6 * t) + .004, v3(.18, 0, 1), { seg: 26, ring: 12, ridges: 1, ridge: .45 }))); }
  jade.push(...both(paint(new THREE.SphereGeometry(.17 * HS, 28, 20).scale(1, 1, .7).translate(1.09 * HS, .52 * HS, .10 * HS)))); g.push(...both(paint(new THREE.TorusGeometry(.19 * HS, .035 * HS, 12, 40).translate(1.09 * HS, .52 * HS, .10 * HS))));
  // flame crest over the brow plaque
  const C = [[0, 1.05, 0], [.20, .70, .30]]; C.forEach(([x, h, tw]) => { const P = [[x, 1.16, 1.04 - x * .5], [x * 1.25, 1.16 + h * .35, 1.08 - x * .55], [x * 1.45 + .02, 1.16 + h * .7, .98 - x * .5], [x * 1.30 + tw * .1, 1.16 + h, .95 - x * .5]]; const q = lock(S(P), t => .125 * HS * pow(sin(PI * min(1, .28 + t * .72)), .7) + .004, t => .055 * HS * (1 - t * .7) + .004, v3(.2, 0, 1), { seg: 26, ring: 12, ridges: 1, ridge: .3 }); x ? g.push(...both(q)) : g.push(q); });
  // tiered finial
  const prof = [[.50, 1.44], [.52, 1.50], [.42, 1.56], [.30, 1.60], [.34, 1.66], [.44, 1.70], [.40, 1.78], [.22, 1.84], [.16, 1.95], [.24, 2.02], [.30, 2.06], [.24, 2.14], [.12, 2.20], [.09, 2.32], [.14, 2.38], [.0, 2.40]].map(q => [q[0] * HS, q[1] * HS]); g.push(xf(lathe(prof, 56), [0, 0, -.13 * HS]));
  jade.push(paint(new THREE.SphereGeometry(.15 * HS, 32, 24).translate(0, 2.55 * HS, -.13 * HS)));
  for (let i = 0; i < 9; i++) { const a = (i - 4) / 4; const P = [[a * .13, 2.42, -.13], [a * .30, 2.56, -.13], [a * .34, 2.80, -.13], [a * .16 + .03, 3.08 - abs(a) * .28, -.13]]; fl.push(lock(S(P), t => .075 * HS * pow(sin(PI * min(1, .3 + t * .7)), .8) + .003, t => .035 * HS * (1 - .8 * t) + .003, v3(0, 0, 1), { seg: 22, ring: 8, ridges: 1 })); }
  jade.push(paint(new THREE.SphereGeometry(.185 * HS, 36, 26).scale(1, 1.12, .75).translate(0, 1.0 * HS, 1.10 * HS)));
  // ear-rings: one gold hoop with a jade drop
  for (const sx of [-1, 1]) { g.push(xf(paint(new THREE.TorusGeometry(.17 * HS, .034 * HS, 14, 44)), [sx * .98 * HS, -.92 * HS, -.02 * HS], [0, .5 * sx, 0])); jade.push(paint(new THREE.SphereGeometry(.085 * HS, 20, 16).scale(1, 1.6, 1).translate(sx * 1.0 * HS, -1.22 * HS, -.02 * HS))); }
  return { gold: merge(g), flame: merge(fl), jade: merge(jade) };
}
/** small shield plate, 1×1.25 units, bevelled, hanging from its top edge at origin (−Y down, +Z out) */
export function plateGeo() {
  const s = new THREE.Shape(); s.moveTo(-.44, 0); s.lineTo(.44, 0); s.lineTo(.47, -.85); s.quadraticCurveTo(.44, -1.12, 0, -1.24); s.quadraticCurveTo(-.44, -1.12, -.47, -.85); s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth: .05, bevelEnabled: true, bevelThickness: .05, bevelSize: .045, bevelSegments: 2, curveSegments: 5 }); const p = g.attributes.position, uv = g.attributes.uv; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i); uv.setXY(i, x / 1.04 + .5, (y + 1.29) / 1.34); p.setZ(i, p.getZ(i) + .16 * (1 - x * x * 4) * .5 + .05 * sin(-y * 2.5)); }
  g.computeVertexNormals(); const c = paint(g); if (!c.index) { const n = p.count; c.setIndex([...Array(n).keys()]); } return c;
}

/** instance matrices for lames wrapped on an elliptical cone */
export function lamesOnCone({ y0, y1, r0, r1, rows, w, h, gaps = [], aMin = -PI, aMax = PI, curve = 0, tilt = 0 }) {
  const out = []; const m = new THREE.Matrix4(), X = v3(), Y = v3(), Z = v3();
  for (let k = 0; k < rows; k++) { const t = k / rows, y = lerp(y0, y1, t); const f = t + curve * t * t; const rx = lerp(r0[0], r1[0], f / (1 + curve)), rz = lerp(r0[1], r1[1], f / (1 + curve)); const slopeX = (r1[0] - r0[0]) / (y0 - y1);
    const per = PI * (rx + rz) * (aMax - aMin) / (2 * PI); const n = Math.max(3, Math.round(per / w)); for (let i = 0; i < n; i++) { const a = aMin + (i + .5 + (k % 2) * .5) / n * (aMax - aMin); let skip = false; for (const [g0, gw] of gaps) { let d = abs(a - g0); d = min(d, 2 * PI - d); if (d < gw) skip = true; } if (skip) continue;
      const sa = sin(a), ca = cos(a); const N = v3(sa / rx, 0, ca / rz).normalize(); Z.copy(N).addScaledVector(v3(0, 1, 0), slopeX * .9 + tilt).normalize(); X.crossVectors(v3(0, 1, 0), Z).normalize(); Y.crossVectors(Z, X); const sc = per / n / w; m.makeBasis(X.clone().multiplyScalar(w * sc * 1.0), Y.clone().multiplyScalar(h), Z.clone().multiplyScalar(w)); m.setPosition(sa * rx + N.x * .04, y, ca * rz + N.z * .04); out.push(m.clone()); } }
  return out;
}

/** halo wheel, centred at origin in XY plane. returns {ringGold, ringGold2, flames, gems, glowLines} */
export function halo() {
  const a = [], b = [], f = [], gem = [], ln = []; const tor = (R, r, z = 0, s = 200) => paint(new THREE.TorusGeometry(R, r, 18, s).translate(0, 0, z));
  a.push(tor(7.3, .26), tor(6.72, .10, .1), tor(7.86, .10, .05)); ln.push(tor(7.02, .035, .22, 160)); ln.push(tor(7.60, .035, .16, 160));
  { const p = [[6.78, -.10], [7.8, -.10], [7.8, .08], [6.78, .08], [6.78, -.10]]; const g = lathe(p, 200); g.rotateX(PI / 2); a.push(g); }
  for (let i = 0; i < 24; i++) { const q = i / 24 * 2 * PI; a.push(xf(paint(new THREE.SphereGeometry(.24, 18, 12).scale(1, 1, .7)), [cos(q) * 7.3, sin(q) * 7.3, .16])); if (i % 3 === 0) gem.push(xf(paint(new THREE.SphereGeometry(.36, 24, 16).scale(1, 1, .7)), [cos(q) * 7.3, sin(q) * 7.3, .28])); }
  b.push(tor(4.9, .17), tor(4.45, .07, .05), tor(5.35, .07, .05)); ln.push(tor(5.12, .03, .10, 140));
  for (let i = 0; i < 12; i++) { const q = i / 12 * 2 * PI; const w = (t) => .085 + .20 * exp(-pow((t - .5) / .13, 2)) + .10 * exp(-pow((t - .12) / .06, 2)) + .10 * exp(-pow((t - .88) / .06, 2)); b.push(xf(lock([[0, 5.3, .02], [0, 5.75, .06], [0, 6.2, .06], [0, 6.65, .02]], w, t => w(t) * .55, v3(0, 0, 1), { seg: 40, ring: 12, ridge: .1, ridges: 1 }), [0, 0, 0], [0, 0, q])); const c = q + PI / 12; b.push(xf(paint(new THREE.TorusGeometry(.40, .06, 10, 36)), [cos(c) * 5.98, sin(c) * 5.98, .04])); gem.push(xf(paint(new THREE.SphereGeometry(.15, 14, 10)), [cos(c) * 5.98, sin(c) * 5.98, .06])); }
  const R = rng(5); for (let i = 0; i < 40; i++) { const q = i / 40 * 2 * PI, L = (i % 2 ? 1.9 : 3.3) * (.80 + .4 * R()), s = .55; const P = [[0, 7.75, 0], [.18, 8.0 + L * .2, .05], [s * .55, 7.9 + L * .55, .02], [s * .35 + .1, 7.9 + L * .8, 0], [s * 1.05, 7.9 + L, -.05]]; f.push(xf(lock(P, t => (i % 2 ? .28 : .40) * pow(sin(PI * min(1, .22 + t * .78)), .8) + .004, t => .13 * (1 - .8 * t) + .004, v3(0, 0, 1), { seg: 22, ring: 8, ridges: 1, ridge: .3 }), [0, 0, 0], [0, 0, q])); }
  return { outer: merge(a), inner: merge(b), flames: merge(f), gems: merge(gem), lines: merge(ln) };
}

/** Halberd: shaft on +Y. grip at y=0, blade edge toward +X. */
export const HB = { y0: 15.6, tip: 28.4, socket: 13.2, butt: -13.5 };
export function halberdGeo() {
  const g = [], gem = [];
  const prof = []; const Y0 = HB.butt, Y1 = HB.socket - 1.3; const n = 90; for (let i = 0; i <= n; i++) { const y = lerp(Y0, Y1, i / n); prof.push([.34, y]); } const shaft = lathe(prof, 40); // relief: coiling dragon ridge
  { const p = shaft.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), a = Math.atan2(x, z); let k = ((a / (2 * PI) + y * .16) % 1 + 1) % 1 - .5; const r = 1 + .16 * Math.exp(-k * k * 60) * (abs(y) > 1.6 || y > 0 ? 1 : 0); p.setXYZ(i, x * r, y, z * r); } shaft.computeVertexNormals(); }
  for (const y of [-13, -10.5, -7.6, -2.4, 2.4, 5.4, 8.4, 10.6]) g.push(xf(lathe([[.34, -.42], [.50, -.40], [.56, -.28], [.46, -.18], [.46, .18], [.56, .28], [.50, .40], [.34, .42]], 40), [0, y, 0]));
  g.push(lathe([[.0, -16.0], [.10, -15.4], [.42, -14.6], [.60, -14.1], [.42, -13.7], [.38, -13.4]], 40)); g.push(xf(lathe([[.1, -.3], [.75, -.12], [.80, 0], [.75, .12], [.1, .3]], 40), [0, -13.9, 0]));
  // blade cross-section, spine → edge: gold spine bar | hollow-ground jade body | raised gold bead | broad gold bevel with a second facet at the cutting edge.
  // Every zone owns its vertices, so the creases stay razor sharp at any distance. attributes: see BLADE in mats.js
  const curve = (P) => new THREE.CatmullRomCurve3(P.map(q => v3(q[0], q[1], 0)), false, 'centripetal');
  const bar = (q) => Math.sqrt(max(1 - (2 * q - 1) ** 2, 0));
  const ZONE = (v0, v1, v2) => [[0, v0, .33, 8, q => .55 + .50 * bar(q)], [v0, v1, 0, 26, q => .84 - .20 * sin(q * PI)], [v1, v2, .66, 8, q => .80 + .34 * bar(q)], [v2, 1, 1, 14, q => q < .72 ? .86 - .62 * (q / .72) : .24 * (1 - (q - .72) / .28)]];
  const sheet = (back, edge, T, nu, [v0, v1, v2] = [.085, .64, .70]) => { const A = curve(back), B = curve(edge); const mid = []; let s0 = 0; const pos = [], uv = [], col = [], idx = [];
    for (let i = 0; i <= nu; i++) { const a = A.getPoint(i / nu), b = B.getPoint(i / nu); const m = [lerp(a.x, b.x, .38), lerp(a.y, b.y, .38)]; if (i) s0 += hypot(m[0] - mid[i - 1][0], m[1] - mid[i - 1][1]); mid.push([m[0], m[1], s0, a, b, hypot(b.x - a.x, b.y - a.y)]); }
    for (const [q0, q1, id, nv, prof] of ZONE(v0, v1, v2)) for (let sd = 0; sd < 2; sd++) { const o = pos.length / 3; for (let i = 0; i <= nu; i++) { const [, , s, a, b, wd] = mid[i]; for (let j = 0; j <= nv; j++) { const q = j / nv, v = lerp(q0, q1, q); const th = T * min(1, wd / 1.3) * prof(q); pos.push(lerp(a.x, b.x, v), lerp(a.y, b.y, v), (sd ? -1 : 1) * max(th, .003)); uv.push(s, (v - .38) * wd); col.push(wd >= 2 ? .6 : .4, id, id === 1 ? q * min(1, .3 + wd * .7) : v); } }
      for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const a = o + i * (nv + 1) + j, b = a + nv + 1; sd ? idx.push(a, b, a + 1, b, b + 1, a + 1) : idx.push(a, a + 1, b, b, a + 1, b + 1); } }
    const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); q.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); q.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); q.setIndex(idx); q.computeVertexNormals(); return q; };
  const main = sheet([[-.35, 15.2], [-.50, 17], [-.30, 19.2], [-.55, 21.4], [.05, 24.0], [-.10, 26.4], [-1.50, 28.4]], [[1.1, 14.9], [2.5, 16.0], [3.65, 18.4], [4.1, 21.2], [3.55, 24.2], [1.8, 26.9], [-1.52, 28.45]], .40, 220); { const c = main.attributes.color; for (let i = 0; i < c.count; i++) c.setX(i, .6); }
  const small = [sheet([[-.30, 16.6], [-.95, 17.6], [-1.25, 18.8], [-1.0, 20.2], [-.32, 21.3]], [[-.9, 15.6], [-2.45, 16.7], [-3.0, 18.8], [-2.5, 20.9], [-1.1, 22.3]], .26, 90, [.10, .56, .64]), sheet([[-.4, 21.9], [-1.0, 22.8], [-1.7, 23.3], [-2.5, 23.4]], [[-.5, 24.6], [-1.0, 24.4], [-1.9, 24.0], [-2.55, 23.42]], .18, 40, [.10, .54, .64])]; for (const q of small) { const c = q.attributes.color; for (let i = 0; i < c.count; i++) c.setX(i, .4); }
  // the dragon's horns, whiskers and mane (around local y = HB.socket)
  const wild = []; { const Y = HB.socket, q = (P, W, o = {}) => { for (const s of [-1, 1]) wild.push(lock(P.map(([x, y, z]) => [x, y + Y, z * s]), t => W * pow(sin(PI * min(1, .30 + t * .70)), .75) + .008, t => W * (o.f ?? .7) * (1 - .75 * t) + .008, v3(.12, 0, s), { seg: o.seg ?? 40, ring: 12, ridges: o.ridges ?? 2, ridge: .28 })); };
    q([[.72, .42, .62], [1.24, -.10, .86], [1.42, -.86, 1.02], [1.62, -1.60, 1.08], [2.16, -2.20, 1.02], [2.70, -2.26, .92]], .25, { f: .95, seg: 50 }); q([[1.40, -.66, 1.00], [1.86, -.86, 1.04], [2.28, -.66, 1.04]], .15, { f: .95, seg: 24 });
    q([[1.78, 2.00, .42], [2.30, 1.78, .66], [2.42, 1.20, .82], [2.12, .66, .92], [2.42, .10, .98], [3.00, .02, .92], [3.24, .36, .86]], .10, { f: .9, seg: 60, ridges: 0 });
    q([[-1.16, 2.12, .10], [-1.62, 1.92, .16], [-1.78, 1.42, .20], [-2.16, 1.06, .20]], .16, { seg: 30 });
    for (let i = 0; i < 7; i++) { const a = .75 + i * .40, ca = cos(a), sa = sin(a), L = 1.55 + .55 * ((i * 5) % 3) / 2, r = .62; q([[ca * r, .55, sa * r * .9], [ca * 1.15, .10, sa * 1.0], [ca * 1.38 - .06, -.55, sa * 1.12], [ca * 1.22 - .10, -.55 - L * .55, sa * 1.05], [ca * 1.62 - .16, -.55 - L, sa * 1.16]], .27, { f: .55 }); } }
  gem.push(paint(new THREE.SphereGeometry(.46, 28, 20).scale(1, 1, 1.35).translate(.35, 15.6, 0))); g.push(paint(new THREE.TorusGeometry(.52, .09, 12, 40).translate(.35, 15.6, .36)), paint(new THREE.TorusGeometry(.52, .09, 12, 40).translate(.35, 15.6, -.36)));
  // tassel: a gold cap and long heavy horse-hair locks; color.b = along → bent by gravity and drag in the vertex shader
  g.push(xf(lathe([[.36, .42], [.62, .36], [.86, .10], [.98, -.22], [.90, -.34], [.36, -.30]], 40), [0, 11.75, 0]));
  const tas = []; const R = rng(3); for (let i = 0; i < 34; i++) { const a = i / 34 * 2 * PI + .2 * R(), L = 4.2 + R() * 1.5, r = .55 + .40 * R(); const P = [[cos(a) * .55, 11.7, sin(a) * .55], [cos(a) * (r + .45), 11.1, sin(a) * (r + .45)], [cos(a) * (r + .55), 10.0, sin(a) * (r + .55)], [cos(a) * (r + .32), 11.4 - L * .7, sin(a) * (r + .32)], [cos(a) * r * .7, 11.4 - L, sin(a) * r * .7]]; tas.push(lock(P, t => .20 * (1 - .75 * t) + .012, t => .13 * (1 - .7 * t) + .01, v3(cos(a), .2, sin(a)), { seg: 26, ring: 8, ridges: 2, ridge: .3 })); }
  return { gold: merge(g), shaft, blade: merge([main, ...small]), gem: merge(gem), tassel: merge(tas), wild: merge(wild) };
}
/** celestial scarf: broad silk with gathered pleats that run along its length. attributes: color(ao, fold, v), aT(tangent, length) */
export function ribbon(P, width, { seg = 520, nv = 44, twist = 0, fold = .8, seed = 1, taper = [.5, .5], nrm = null, gather = .45, cup = .22 } = {}) {
  const cv = new THREE.CatmullRomCurve3(P.map(q => v3(...q)), false, 'centripetal'); const pos = [], uv = [], col = [], tan = [], frn = [], idx = []; const T = v3(), N = v3(), B = v3(), p = v3(), L = cv.getLength();
  for (let i = 0; i <= seg; i++) { const t = i / seg; cv.getPointAt(t, p); cv.getTangentAt(t, T); N.copy(nrm ? nrm(t, p) : v3(0, 0, 1)); B.crossVectors(T, N).normalize(); N.crossVectors(B, T).normalize(); const tw = twist * (.7 * sin(t * 5.1 + seed) + .3 * sin(t * 9.7 + seed * 2.1)); const c = cos(tw), s = sin(tw); const b = B.clone().multiplyScalar(c).addScaledVector(N, s), n = N.clone().multiplyScalar(c).addScaledVector(B, -s);
    const ga = .5 + .5 * sin(t * 8.3 + seed * 1.7); const w = width * lerp(taper[0], 1, sstep(0, .16, t)) * lerp(taper[1], 1, sstep(1, .62, t)) * (1 - gather * ga * ga); const am = fold * (.45 + .75 * ga) * min(1, w / width * 1.4);
    for (let j = 0; j <= nv; j++) { const v = j / nv, u = v * 2 - 1; const d1 = 1.1 * sin(t * 3.7 + seed), d2 = 1.4 * sin(t * 5.9 + seed * 3); const f0 = sin(u * 5.0 + d1) * .60 + sin(u * 10.5 + d2 + t * 6) * .30 + sin(u * 19 + d1 * 2 - t * 9) * .11; const f = am * f0 * min(1, w / 3.2) + cup * w * u * u * (sin(t * 4.4 + seed) + .35); const uu = u + .05 * sin(u * 10 + d2); pos.push(p.x + b.x * uu * w * .5 + n.x * f, p.y + b.y * uu * w * .5 + n.y * f, p.z + b.z * uu * w * .5 + n.z * f); uv.push(v, t); col.push(clamp(.70 + .42 * f0, .25, 1), clamp(.5 + .5 * f0, 0, 1), v); tan.push(T.x, T.y, T.z, L); frn.push(n.x, n.y, n.z); } }
  for (let i = 0; i < seg; i++) for (let j = 0; j < nv; j++) { const a = i * (nv + 1) + j, b = a + nv + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setAttribute('aT', new THREE.Float32BufferAttribute(tan, 4)); g.setAttribute('aF', new THREE.Float32BufferAttribute(frn, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
/** war cloak: hangs from the shoulders behind the back, flares into the clouds. t runs down, a wraps from flank to flank behind */
export function cloak({ seg = 300, ny = 64 } = {}) {
  const pos = [], uv = [], col = [], idx = [];
  for (let k = 0; k <= ny; k++) { const t = k / ny, y = 18.9 - 22.5 * t; for (let i = 0; i <= seg; i++) { const q = i / seg * 2 - 1, a = PI + q * lerp(1.45, 1.72, t); const pl = pow(.5 + .5 * cos(q * 46 + 2.2 * sin(q * 6 + t * 1.6) + 1.2 * sin(q * 15 + 2) + t * .8), .8), big = sin(q * 9 + 1.3 + t * 1.4); const f = (.12 + 1.35 * pow(t, .8)) * pl + .7 * t * big; const rx = lerp(6.0, 14.5, pow(t, .72)) + f, rz = lerp(2.2, 9.5, pow(t, .85)) + f; const sag = .5 * (1 - t) * (1 - abs(q)); pos.push(sin(a) * rx, y - sag, cos(a) * rz - .55); uv.push(i / seg, t); col.push(.22 + .78 * pl, 0, 0); } }
  for (let k = 0; k < ny; k++) for (let i = 0; i < seg; i++) { const a = k * (seg + 1) + i, b = a + seg + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
/** pleated cloth skirt */
export function skirt({ y0, y1, r0, r1, pleats = 34, amp = .28, seg = 420, ny = 60, open = 0 }) {
  const pos = [], uv = [], col = [], idx = []; for (let k = 0; k <= ny; k++) { const t = k / ny, y = lerp(y0, y1, t); for (let i = 0; i <= seg; i++) { const a = i / seg * 2 * PI; const am = amp * t * (1 + .5 * sin(a * 5 + 1)); const pl = pow(.5 + .5 * cos(a * pleats + 1.2 * sin(a * 7 + t * 2)), .7); const f = am * pl; const rx = lerp(r0[0], r1[0], pow(t, .8)) + f + .3 * t * sin(a * 3 + t * 3), rz = lerp(r0[1], r1[1], pow(t, .8)) + f; pos.push(sin(a) * rx, y, cos(a) * rz); uv.push(i / seg, t); col.push(.25 + .75 * pl, 0, 0); } }
  for (let k = 0; k < ny; k++) for (let i = 0; i < seg; i++) { const a = k * (seg + 1) + i, b = a + seg + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}

/** miniature two/three-tier pavilion ~1 unit tall (scaled to 25–45 m), plus its lamp boxes */
export function pavilion() {
  const w = [], r = [], l = []; const roof = (s, y, h) => { const pos = [], idx = [], n = 8, col = [], uv = []; for (let k = 0; k <= n; k++) { const t = k / n; for (let i = 0; i < 16; i++) { const a = i / 16 * 2 * PI + PI / 4; const sq = 1 / max(abs(cos(a - PI / 4 + PI / 4)), abs(sin(a - PI / 4 + PI / 4))); const R = s * lerp(1, .12, t) * min(sq, 1.38); const lift = pow((sq - 1) / .414, 2) * .10 * s * pow(1 - t, 3); pos.push(cos(a) * R, y + h * pow(t, 1.5) + lift, sin(a) * R); col.push(1, .5, 0); uv.push(i / 16, t); } } for (let k = 0; k < n; k++) for (let i = 0; i < 16; i++) { const a = k * 16 + i, b = k * 16 + (i + 1) % 16; idx.push(a, a + 16, b, b, a + 16, b + 16); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals(); return g; };
  const bx = (x, y, z, sx, sy, sz) => paint(new THREE.BoxGeometry(sx, sy, sz).translate(x, y, z));
  w.push(bx(0, .05, 0, .82, .10, .82), bx(0, .24, 0, .40, .30, .40), bx(0, .56, 0, .30, .20, .30)); for (const x of [-1, 1]) for (const z of [-1, 1]) w.push(bx(x * .29, .24, z * .29, .05, .30, .05)); r.push(roof(.52, .38, .16), roof(.40, .66, .30)); r.push(paint(new THREE.ConeGeometry(.03, .16, 8).translate(0, 1.0, 0)));
  for (const s of [-1, 1]) { l.push(bx(0, .22, s * .21, .22, .18, .02), bx(s * .21, .22, 0, .02, .18, .22), bx(0, .56, s * .16, .14, .10, .02), bx(s * .16, .56, 0, .02, .10, .14)); } return { wall: merge(w), roof: merge(r), lamp: merge(l) };
}
