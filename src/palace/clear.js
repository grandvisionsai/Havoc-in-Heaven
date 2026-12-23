// Check only: exact point-to-triangle clearance of the film's flight and camera
// paths, and of straight probe lines, against every palace mesh. Paths are copies of act2.js / act3.js as of the last check.
import * as THREE from 'three';
import { spl, lerp, smooth, clamp, kf, E, lin } from '../util.js';
const V = (x, y, z) => new THREE.Vector3(x, y, z), V3 = (a) => V(a[0], a[1], a[2]);

/** min distance from each point to the triangles of the given objects, capped at `cap`; returns [{d, hit}] */
function nearest(objs, pts, cap) {
  const best = pts.map(() => ({ d: cap, hit: '-' })), tri = new THREE.Triangle(), q = V(), M = new THREE.Matrix4(), S = new THREE.Sphere(), im = new THREE.Matrix4();
  for (const root of objs) { root.updateWorldMatrix(true, true); root.traverse(o => { if (!o.isMesh || o.userData.lod === 1) return; const g = o.geometry; if (!g.index || !g.attributes.position || g.attributes.aW) return; const nm = (g.index.count / 3 | 0) + 't x' + (o.count || 1); g.boundingSphere || g.computeBoundingSphere(); const P = g.attributes.position.array, I = g.index.array, n = o.isInstancedMesh ? o.count : 1, W = new Float32Array(P.length);
    for (let k = 0; k < n; k++) { M.copy(o.matrixWorld); if (o.isInstancedMesh) { o.getMatrixAt(k, im); M.multiply(im); } S.copy(g.boundingSphere).applyMatrix4(M); const C = []; for (let i = 0; i < pts.length; i++) if (pts[i].distanceTo(S.center) < S.radius + best[i].d) C.push(i); if (!C.length) continue;
      const e = M.elements; for (let i = 0; i < P.length; i += 3) { const x = P[i], y = P[i + 1], z = P[i + 2]; W[i] = e[0] * x + e[4] * y + e[8] * z + e[12]; W[i + 1] = e[1] * x + e[5] * y + e[9] * z + e[13]; W[i + 2] = e[2] * x + e[6] * y + e[10] * z + e[14]; }
      for (let t = 0; t < I.length; t += 3) { const a = I[t] * 3, b = I[t + 1] * 3, c = I[t + 2] * 3; const x0 = Math.min(W[a], W[b], W[c]), x1 = Math.max(W[a], W[b], W[c]), y0 = Math.min(W[a + 1], W[b + 1], W[c + 1]), y1 = Math.max(W[a + 1], W[b + 1], W[c + 1]), z0 = Math.min(W[a + 2], W[b + 2], W[c + 2]), z1 = Math.max(W[a + 2], W[b + 2], W[c + 2]);
        for (const i of C) { const p = pts[i], D = best[i].d; const dx = Math.max(x0 - p.x, p.x - x1, 0); if (dx > D) continue; const dy = Math.max(y0 - p.y, p.y - y1, 0); if (dy > D) continue; const dz = Math.max(z0 - p.z, p.z - z1, 0); if (dx * dx + dy * dy + dz * dz > D * D) continue; tri.a.set(W[a], W[a + 1], W[a + 2]); tri.b.set(W[b], W[b + 1], W[b + 2]); tri.c.set(W[c], W[c + 1], W[c + 2]); tri.closestPointToPoint(p, q); const d = q.distanceTo(p); if (d < D) { best[i].d = d; best[i].hit = [q.x, q.y, q.z].map(v => v.toFixed(1)).join(',') + ' (' + nm + ')'; } } } } }); }
  return best;
}

export async function clearance(pal) {
  const D = pal._D, all = Object.values(D).flat().filter(g => pal.group.children.includes(g)); const say = (nm, pts, ts, r) => { let m = 0; r.forEach((b, i) => { if (b.d < r[m].d) m = i; }); const p = pts[m]; console.log('CLEAR', nm.padEnd(26), 'min', r[m].d.toFixed(1), 'm', ts ? 't=' + ts[m].toFixed(2) : '', 'at', [p.x, p.y, p.z].map(v => v.toFixed(0)).join(','), 'nearest', r[m].hit); };
  const K = pal.cauldron.kick, col = pal.colonnade; let z0 = 1964; const pz = col.pillars.filter(p => Math.abs(p.x - 15) < 1.5).map(p => p.z); z0 = pz.reduce((a, b) => Math.abs(b - z0) < Math.abs(a - z0) ? b : a) + 12; const TAU = Math.PI * 2;
  const colP = (t) => { const u = t - 15.5, w = smooth(t, 17.4, 18), x1 = 9.4 + 1.5 * Math.sin(u * 2.4), x2 = 15 + 7.4 * Math.sin(TAU * (t - 18)); return V(lerp(x1, x2, w), 309.2 + 1.3 * Math.sin(u * 3.1) + .5 * Math.sin(u * 7), z0 - 96 * u); };
  const camA = (t) => V3(spl([[11.6, [-226, 680, 5200]], [12, [-215, 660, 5110]], [12.6, [-196, 628, 4960]], [13.2, [-140, 545, 4560]], [13.8, [-56, 452, 3980]], [14.5, [-9, 376, 3290]], [15.1, [3, 345, 2740]], [15.6, [4, 331, 2330]]], t));
  const S = {
    '2A camera': [12, 15.5, .02, (t) => camA(t)],
    '2A hero': [12.2, 15.5, .02, (t) => camA(t).add(V3(spl([[12.2, [-34, 7, 60]], [12.36, [-15, 2.6, 12]], [12.45, [-6.2, -.2, -4.6]], [12.54, [1.6, -1.6, -11]], [12.68, [9.5, -5.5, -38]], [12.95, [15, -13, -82]], [13.5, [2, -17, -98]], [14.1, [-13, -9.5, -58]], [14.7, [5.5, -5.0, -25]], [15.2, [1.2, -3.6, -15]], [15.6, [-1.8, -3.0, -12]]], t)))],
    '2B/2C hero': [15.5, 20, .02, colP],
    '2B camera': [15.5, 18, .02, (t) => V(kf([[15.5, 1.5], [17, -1.2], [18, .4]], t), kf([[15.5, 307.6], [18, 310.4]], t), colP(t).z + kf([[15.5, 5.5], [18, -7.5]], t))],
    '2C camera': [18, 20, .01, (t) => colP(t + kf([[18, .050], [19.0, .026, 'io2'], [20, .036]], t)).add(V(kf([[18, -1.3], [19, .55], [20, 1.2]], t), kf([[18, .7], [19, 1.42], [20, .8]], t), 0))],
    '2F hero': [24.8, 28, .015, (t) => V3(spl([[24.8, [-6, 352, -60]], [25.3, [-9, 338, -190]], [26.0, [12, 331, -390]], [26.6, [-3, 327, -560]], [27.0, [3.4, 325.2, -690]], [27.5, [0, 330, -900]], [28, [0, 335, -1250]]], t))],
    '2F camera': [25, 27.5, .02, (t) => V3(spl([[25, [-40, 384, -345]], [25.75, [-16, 364, -500]], [26.4, [-4, 331, -648]], [27, [.2, 323.6, -704]], [27.5, [-1, 325.5, -722]]], t))],
    '3A hero': [27.4, 29.9, .02, (t) => V3(spl([[27.4, [0, 330, -1290]], [28.0, [0, 331, -1520]], [28.45, [4, 332, -1720]], [28.75, [-12, 324, -1880]], [29.0, [-26, 316, -2010]], [29.45, [-10, 360, -2330]], [29.9, [0, 415, -2640]]], t))],
    '3A camera': [27.5, 29.7, .02, (t) => V3(spl([[27.5, [-118, 258, -2190]], [28.1, [-84, 280, -2120]], [28.6, [-40, 306, -2062]], [29.0, [-29.6, 314.6, -2016]], [29.7, [-25, 322, -2070]]], t))],
  };
  const stat = all.filter(g => !D.rings.includes(g));
  for (const [nm, [a, b, st, f]] of Object.entries(S)) { const ts = []; for (let t = a; t <= b; t += st) ts.push(t); const pts = ts.map(f); say(nm, pts, ts, nearest(stat, pts, 60)); }
  const ringP = (t) => V3(spl([[19.6, [6, 330, 1010]], [20, [0, 352, 880]], [20.8, [-18, 418, 660]], [21.4, [6, 436, 480]], [22, [10, 424, 300]], [22.6, [0, 380, 130]], [23, [0, 360, 30]]], t));
  { const ts = [], pts = [], r = []; for (let t = 20; t <= 22.6; t += .05) { D.rings[0].visible = true; pal.update(t); const p = ringP(t); ts.push(t); pts.push(p); r.push(nearest(D.rings, [p], 200)[0]); } say('2D hero vs moving rings', pts, ts, r); }
  { const ts = [], pts = [], r = [], cp = [], rc = []; const hero = (s) => V3(spl([[-1.0, [K.x + 26, K.y - 24, K.z + 150]], [-.45, [K.x + 7, K.y - 7, K.z + 62]], [0, [K.x + .4, K.y - .75, K.z + 1.05]], [.10, [K.x - .2, K.y + .4, K.z + 1.3]], [.5, [K.x - 6, K.y + 16, K.z - 22]], [1.2, [K.x - 6, K.y + 14, K.z - 130]]], s));
    for (let s = -.6; s <= 1.2; s += .03) { pal.cauldron.setTip(s < 0 ? 0 : .06 * E.out3(clamp(s / .06)) + .94 * E.in2(clamp((s - .02) / 1.25)), Math.max(0, s) * 1.2); const p = hero(s); ts.push(s); pts.push(p); r.push(nearest(D.cauldron, [p], 60)[0]); } say('2E hero vs cauldron (s)', pts, ts, r); console.log('CLEAR 2E by s', r.map((b, i) => ts[i].toFixed(2) + ':' + b.d.toFixed(1)).join(' ')); pal.cauldron.setTip(0, 0); }
  // straight probe lines down each district
  const line = (nm, x, y, a, b, st = 2) => { const pts = []; for (let z = a; z >= b; z -= st) pts.push(V(x, typeof y === 'function' ? y(z) : y, z)); say(`${nm} x${x}`, pts, null, nearest(stat, pts, 90)); };
  for (const y of [306, 316, 330, 345, 352]) line('colonnade y' + y, 0, y, 1990, 930);
  const deck = (z) => z > -450 ? 300 : z > -820 ? 280 : z > -1190 ? 260 : 240; for (const h of [20, 40, 65, 90]) for (const x of [0, 10]) line('avenue deck+' + h, x, (z) => deck(z) + h, -100, -1500);
  for (const y of [255, 330, 410]) for (const x of [0, 45]) line('south gate y' + y, x, y, -1530, -1700); for (const y of [275, 310, 350]) for (const x of [0, 25]) line('vermilion y' + y, x, y, 2420, 2260);
}
