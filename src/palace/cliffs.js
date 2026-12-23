// Jade cliffs: bundles of split jade columns (flat faces, sharp clefts, broken joints) with ledges and mossy crowns. Plus floating islands and cloud-falls.
import * as THREE from 'three';
import { rng, lerp, clamp, sstep, noise3, fbm3 } from './kit.js';

/** Cliff: radius R (m), height H (m) above y=0, foot reaching to −foot. */
export function cliff(seed, R, H, { nA = 260, nV = 150, foot = 1000, lobes = 5, ledges = 5, flute = .085, over = 0, lean = 0, slim = 0, dMax = .12 } = {}) {
  const r = rng(seed * 7 + 3); const L = Array.from({ length: lobes }, (_, k) => ({ a: (k + r() * .7) / lobes * 6.283, w: .5 + r() * .5, k: .10 + r() * .24, h: 1 - r() * .42 }));
  const T = Array.from({ length: ledges }, (_, k) => ({ v: .14 + Math.pow((k + r()) / ledges, 1.25) * .78, d: .02 + Math.pow(r(), 2) * dMax })); const nc1 = 17 + Math.floor(r() * 7), nc2 = 53 + Math.floor(r() * 20);
  const c1 = Array.from({ length: nc1 }, () => r()), c2 = Array.from({ length: nc2 }, () => r()); const so = r() * 100;
  const dA = (a, b) => { let d = Math.abs(a - b) % 6.2832; return d > Math.PI ? 6.2832 - d : d; };
  // crown height as a function of angle: lobes end at different heights → clustered towers
  const crown = (a) => { let h = .62; for (const q of L) h = Math.max(h, q.h * (1 - .35 * sstep(q.w * .5, q.w * 1.25, dA(a, q.a)))); return h; };
  // one column: flat split face, tilted its own way, falling into a sharp cleft on either side
  const wn = (a, y, k) => noise3(Math.sin(a) * 1.9 + so, y, Math.cos(a) * 1.9 + k);
  const flu = (a, y, c, n, amp, wob, pw = 5) => { const t = ((a / 6.28318 * n + (wn(a, y * wob, 3.3) - .5) * 2.6 + (wn(a * 1, y * .4, 9.1) - .5) * 2.2) % n + n) % n, i = Math.floor(t), f = t - i - .5; const bulge = Math.pow(Math.max(0, 1 - Math.pow(Math.abs(f) * 2, pw)), .62); return [amp * (bulge - .72) + amp * (c[i] - .5) * .9 + amp * (c[(i * 5 + 2) % n] - .5) * f * 2.2, bulge, i]; };
  const J = Array.from({ length: nc1 }, () => Array.from({ length: 5 }, (_, k) => [.02 + (k + r()) * .19, .010 + r() * r() * .070])); // broken joints: every column steps back at its own heights
  const nB = 12, yB = -120, yRow = (j, top) => j < nB ? lerp(-foot, yB, j / nB) : lerp(yB, top, (j - nB) / (nV - nB)), rowOf = (y, top) => y < yB ? (y + foot) / (yB + foot) * nB : nB + clamp((y - yB) / (top - yB)) * (nV - nB);
  const geo = new THREE.BufferGeometry(), P = [], A = [], X = []; const caps = 26, nT = nV + caps, W = nA + 1; const rad = new Float32Array(W), hh = new Float32Array(W), out = [];
  for (let j = 0; j <= nT; j++) for (let i = 0; i <= nA; i++) {
    const a = (i % nA) / nA * 6.28318, sa = Math.sin(a), ca = Math.cos(a); const ch = crown(a) * (1 + (c1[Math.floor(((a / 6.28318 * nc1) % nc1 + nc1) % nc1)] - .5) * .10);
    if (j <= nV) {
      const y = yRow(j, H * ch), v = clamp((y + 260) / (H * ch + 260)), vh = clamp(y / H); let rr = lerp(1.32, .80, Math.pow(clamp(vh + 260 / H * v * .3), .75)) + .34 * sstep(60, -foot, y);
      rr *= 1 - slim * sstep(0, .5, vh); rr += over * (sstep(.55, .92, vh + .12 * Math.sin(a * 2 + so)) - .35 * Math.sin(clamp(vh / .7) * Math.PI)); for (const q of L) rr += q.k * sstep(q.w, 0, dA(a, q.a)) * lerp(1.1, .8, vh);
      let ao = 1; for (const t of T) { const vv = t.v + (noise3(sa * 1.7 + so, ca * 1.7, t.v * 9) - .5) * .09, s = sstep(vv + .006, vv - .006, vh); rr += t.d * s - t.d * .5; if (vh >= vv) ao *= lerp(.55, 1, clamp((vh - vv) / .035)); }
      const [f1, b1, i1] = flu(a, vh * 3, c1, nc1, flute * 1.7, .8), [f2, b2] = flu(a, vh * 5, c2, nc2, flute * .50, 1.6, 3); rr += f1 + f2; ao *= lerp(.26, 1, sstep(.30, .95, b1)) * lerp(.62, 1, sstep(.25, .9, b2)); for (const [jv, jd] of J[i1]) { rr += jd * (sstep(jv + .005, jv - .005, vh) - .5); if (vh >= jv) ao *= lerp(.62, 1, clamp((vh - jv) / .022)); else ao = Math.min(1, ao * lerp(1.16, 1, clamp((jv - vh) / .03))); }
      rr += (fbm3(sa * 3 + so, y / H * 4, ca * 3, 3) - .5) * .30; const rnd = sstep(.965, 1, v); rr *= 1 - .05 * rnd * rnd; ao *= lerp(.45, 1, sstep(-40, 200, y) * .6 + .4);
      const q = rr * R; const lx = lean * R * vh * vh; if (j === nV) { rad[i] = q; hh[i] = y; } P.push(sa * q + lx, y, ca * q); A.push(.2 + .8 * sstep(.2, .3, vh), ao);
    } else { const k = (j - nV) / caps, q = rad[i] * (1 - k), hc = H * .86; const e = sstep(0, .55, k); const y = lerp(hh[i], hc, e) + (fbm3(sa * q / R * 3 + so, 1, ca * q / R * 3, 4) - .5) * H * .05 * sstep(0, .2, k); P.push(sa * q + lean * R * (hh[i] / H) ** 2 * (1 - k) + lean * R * .75 * k, y, ca * q); A.push(1, lerp(.95, 1, k)); }
  }
  for (let j = 0; j < nT; j++) for (let i = 0; i < nA; i++) { const a = j * W + i, b = a + 1, c = a + W + 1, d = a + W; X.push(a, b, c, a, c, d); }
  geo.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute('aM', new THREE.Float32BufferAttribute(A, 2)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3 * 2), 2)); geo.setIndex(X); geo.computeVertexNormals();
  // weld seam normals
  const N = geo.attributes.normal; for (let j = 0; j <= nT; j++) { const a = j * W, b = a + nA; const x = N.getX(a) + N.getX(b), y = N.getY(a) + N.getY(b), z = N.getZ(a) + N.getZ(b), l = Math.hypot(x, y, z) || 1; N.setXYZ(a, x / l, y / l, z / l); N.setXYZ(b, x / l, y / l, z / l); }
  geo.computeBoundingSphere();
  // ledge sites: vertices whose normal points up, on the wall part (local coords)
  for (let j = Math.floor(nV * .25); j < nT - 4; j++) for (let i = 0; i < nA; i += 1) { const k = j * W + i; if (N.getY(k) > .62) out.push([P[k * 3], P[k * 3 + 1], P[k * 3 + 2], j > nV ? 1 : 0]); }
  const col = (a) => Math.round(((a / 6.28318) % 1 + 1) % 1 * nA) % nA;
  const rAt = (a, y) => { const i = col(a), k = Math.min(nV, Math.max(0, Math.round(rowOf(y, hh[i])))) * W + i; return Math.hypot(P[k * 3], P[k * 3 + 2]); };
  const rMax = (a, y, w = 3) => { let m = 0; for (let q = -w; q <= w; q++) m = Math.max(m, rAt(a + q * 6.28318 / nA, y)); return m; };
  const at = (a, f) => { const i = col(a), j = Math.min(nV, Math.round(rowOf(f * hh[i], hh[i]))), k = (j * W + i) * 3; return [P[k], P[k + 1], P[k + 2]]; }; // wall point at angle a, fraction f of the lip height
  return { geo, sites: out, at, rAt, rMax, lean, R, H, plateau: H * .86 };
}

/** natural rock arch between two points (world metres), radius r */
export function rockArch(A, B, rise, r, seed = 1) {
  const P = [], K = [], X = [], n = 90, m = 40, so = seed * 9.1; const pt = (u) => new THREE.Vector3(lerp(A[0], B[0], u), lerp(A[1], B[1], u) + rise * Math.pow(Math.sin(u * Math.PI), .6), lerp(A[2], B[2], u));
  for (let j = 0; j <= n; j++) { const u = j / n, c = pt(u), t = pt(Math.min(1, u + .01)).sub(pt(Math.max(0, u - .01))).normalize(), s = new THREE.Vector3().crossVectors(t, new THREE.Vector3(0, 1, 0)).normalize(), w = new THREE.Vector3().crossVectors(s, t); const base = r * (1.55 - .75 * Math.sin(u * Math.PI));
    for (let i = 0; i <= m; i++) { const a = (i % m) / m * 6.28318, ca = Math.cos(a), sa = Math.sin(a); const f = noise3(c.x * .02 + ca * 2 + so, c.y * .02 + sa * 2, c.z * .02), f2 = fbm3(c.x * .05 + ca * 3, c.y * .05 + sa * 3 + so, c.z * .05, 3); const q = base * (.62 + .55 * f + .5 * f2) * (sa > 0 ? 1 - .25 * sa : 1 + .2 * -sa * f2); P.push(c.x + s.x * ca * q + w.x * sa * q, c.y + s.y * ca * q + w.y * sa * q, c.z + s.z * ca * q + w.z * sa * q); K.push(1, lerp(.45, 1, sstep(.3, .65, f2)) * (sa < 0 ? .75 : 1)); } }
  for (let j = 0; j < n; j++) for (let i = 0; i < m; i++) { const a = j * (m + 1) + i; X.push(a, a + 1, a + m + 2, a, a + m + 2, a + m + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aM', new THREE.Float32BufferAttribute(K, 2)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3 * 2), 2)); g.setIndex(X); g.computeVertexNormals();
  { const N = g.attributes.normal; let s = 0; for (let k = 0; k < N.count; k += 7) { const c = pt(Math.floor(k / (m + 1)) / n); s += N.getX(k) * (P[k * 3] - c.x) + N.getY(k) * (P[k * 3 + 1] - c.y) + N.getZ(k) * (P[k * 3 + 2] - c.z); } if (s < 0) { for (let k = 0; k < X.length; k += 3) { const q = X[k + 1]; X[k + 1] = X[k + 2]; X[k + 2] = q; } g.setIndex(X); g.computeVertexNormals(); } } // face outward
  return g;
}

/** floating island: plateau with irregular hanging-rock underside and roots. radius ~1, returned in unit scale */
export function island(seed, { nA = 120, nV = 60 } = {}) {
  const P = [], A = [], X = [], W = nA + 1, so = seed * 13.7; const nT = nV + 14; const rad = [];
  for (let j = 0; j <= nT; j++) for (let i = 0; i <= nA; i++) { const a = (i % nA) / nA * 6.28318, sa = Math.sin(a), ca = Math.cos(a);
    if (j <= nV) { const v = j / nV; const big = 1 + .55 * (noise3(sa * 1.1 + so, 2, ca * 1.1) - .5) * 2; const f = noise3(sa * 7 + so, v * 2.2, ca * 7), f2 = noise3(sa * 3.1 + so, 5, ca * 3.1); let r = (.10 + .90 * Math.pow(v, .42)) * big; r *= .84 + .30 * f; const dep = .30 + .80 * Math.pow(f2, 1.6); const y = -dep * Math.pow(1 - v, 1.25) * (1 + .9 * Math.max(0, noise3(sa * 11 + so, 9, ca * 11) - .45) * 2 * (1 - v)); r += .07 * sstep(.80, .95, v); P.push(sa * r, y, ca * r); A.push(1, lerp(.35, 1, sstep(.2, .7, f)) * lerp(.55, 1, v)); if (j === nV) rad[i] = r; }
    else { const k = (j - nV) / 14, r = rad[i] * (1 - k); P.push(sa * r, .10 * sstep(0, .6, k) + (noise3(sa * r * 4 + so, 1, ca * r * 4) - .5) * .06, ca * r); A.push(1, 1); } }
  for (let j = 0; j < nT; j++) for (let i = 0; i < nA; i++) { const a = j * W + i; X.push(a, a + 1, a + W + 1, a, a + W + 1, a + W); }
  // hanging roots
  const rr = rng(seed + 90); for (let k = 0; k < 44; k++) { const i = Math.floor(rr() * nA), j = Math.floor(nV * (.25 + rr() * .7)), s = j * W + i; const x = P[s * 3] * .97, y = P[s * 3 + 1], z = P[s * 3 + 2] * .97; const len = .25 + rr() * .75, w0 = .010 + rr() * .012, b0 = P.length / 3;
    for (let q = 0; q <= 7; q++) { const u = q / 7, w = w0 * (1 - u * .85); const px = x + Math.sin(u * 4 + k) * .035 * u, pz = z + Math.cos(u * 3.3 + k * 2) * .035 * u, py = y + .03 - u * len; for (let e = 0; e < 4; e++) { const a = e * 1.5708; P.push(px + Math.sin(a) * w, py, pz + Math.cos(a) * w); A.push(2, .8); } }
    for (let q = 0; q < 7; q++) for (let e = 0; e < 4; e++) { const a = b0 + q * 4 + e, b = b0 + q * 4 + (e + 1) % 4; X.push(a, b + 4, b, a, a + 4, b + 4); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aM', new THREE.Float32BufferAttribute(A, 2)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3 * 2), 2)); g.setIndex(X); g.computeVertexNormals(); return g;
}

/** Accumulates cloud-fall ribbons into one geometry (attribute aF = seed,width,length,opacity). */
export class Falls {
  constructor() { this.p = []; this.n = []; this.uv = []; this.f = []; this.i = []; this.s = 1; }
  /** from lip point (x,y,z) flowing along (dx,dz) then falling to yEnd; spread = width factor at the bottom */
  add(x, y, z, dx, dz, w, yEnd, { spread = 1.7, throwD = w * .55, op = .95, layers = 3 } = {}) {
    const l = Math.hypot(dx, dz); dx /= l; dz /= l; const tx = dz, tz = -dx, L = y - yEnd;
    for (let q = 0; q < layers; q++) { const b = this.p.length / 3, nx = 10, ny = 30, seed = (this.s = (this.s * 16807) % 2147483647) / 2147483647, W = w * (1 + q * .28), th = throwD * (1 + q * .55), ww = 9 * (1 + q);
      for (let j = 0; j <= ny; j++) { const v = j / ny, fall = v < .06 ? 0 : (v - .06) / .94; const out = v < .06 ? lerp(-w * .35, 0, v / .06) : th * Math.pow(fall, .5); const Y = y + ww * .2 - (v < .06 ? 0 : L * Math.pow(fall, 1.25)); const hw = W * .5 * lerp(1, spread, Math.pow(v, .8));
        for (let i = 0; i <= nx; i++) { const u = i / nx * 2 - 1, bow = (1 - u * u) * W * .16; this.p.push(x + tx * u * hw + dx * (out + bow), Y - Math.abs(u) * W * .03, z + tz * u * hw + dz * (out + bow)); this.n.push(dx, 0, dz); this.uv.push((u + 1) / 2, v); this.f.push(seed, hw * 2, L, op * (q ? .62 : 1)); } }
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = b + j * (nx + 1) + i; this.i.push(a, a + 1, a + nx + 2, a, a + nx + 2, a + nx + 1); } }
  }
  build(mat) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2)); g.setAttribute('aF', new THREE.Float32BufferAttribute(this.f, 4)); g.setIndex(this.i); const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.renderOrder = 1; return m; }
}
