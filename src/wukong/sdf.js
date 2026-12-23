// Tiny SDF sculpting kit: primitives, smooth ops and a block-culled surface-nets mesher.
import * as THREE from 'three';

export const clamp = (x, a, b) => x < a ? a : x > b ? b : x;
export const sat = (x) => x < 0 ? 0 : x > 1 ? 1 : x;
export const mix = (a, b, k) => a + (b - a) * k;
export const sstep = (a, b, x) => { const t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const smin = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * .25; };
export const smax = (a, b, k) => -smin(-a, -b, k);
export const sph = (x, y, z, cx, cy, cz, r) => Math.hypot(x - cx, y - cy, z - cz) - r;
export const ell = (x, y, z, cx, cy, cz, rx, ry, rz) => {
  x -= cx; y -= cy; z -= cz; const a = x / rx, b = y / ry, c = z / rz, k0 = Math.sqrt(a * a + b * b + c * c);
  const d = x / (rx * rx), e = y / (ry * ry), f = z / (rz * rz), k1 = Math.sqrt(d * d + e * e + f * f);
  return k1 < 1e-9 ? -Math.min(rx, ry, rz) : k0 * (k0 - 1) / k1;
};
export const cap = (x, y, z, ax, ay, az, bx, by, bz, ra, rb = ra) => {
  const dx = bx - ax, dy = by - ay, dz = bz - az, px = x - ax, py = y - ay, pz = z - az;
  const t = sat((px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz));
  return Math.hypot(px - dx * t, py - dy * t, pz - dz * t) - (ra + (rb - ra) * t);
};
export const box = (x, y, z, cx, cy, cz, hx, hy, hz, r = 0) => {
  const a = Math.abs(x - cx) - hx + r, b = Math.abs(y - cy) - hy + r, c = Math.abs(z - cz) - hz + r;
  return Math.hypot(Math.max(a, 0), Math.max(b, 0), Math.max(c, 0)) + Math.min(Math.max(a, b, c), 0) - r;
};
/** piecewise smooth lookup: pts=[[x,v],...] ascending */
export const curve = (pts) => (x) => {
  if (x <= pts[0][0]) return pts[0][1]; const n = pts.length; if (x >= pts[n - 1][0]) return pts[n - 1][1];
  let i = 0; while (x > pts[i + 1][0]) i++;
  const p0 = pts[Math.max(i - 1, 0)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(i + 2, n - 1)], h = p2[0] - p1[0], t = (x - p1[0]) / h;
  const m1 = (p2[1] - p0[1]) / Math.max(p2[0] - p0[0], 1e-6) * h, m2 = (p3[1] - p1[1]) / Math.max(p3[0] - p1[0], 1e-6) * h, t2 = t * t, t3 = t2 * t;
  return (2 * t3 - 3 * t2 + 1) * p1[1] + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * p2[1] + (t3 - t2) * m2;
};
export const rng = (s) => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const h3 = (x, y, z) => { let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(z, 2147483647 - 1234567) | 0; n = Math.imul(n ^ n >>> 13, 1274126177); return ((n ^ n >>> 16) >>> 0) / 4294967296; };
export const vnoise = (x, y, z) => {
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z); let u = x - i, v = y - j, w = z - k; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w);
  const l = (a, b, t) => a + (b - a) * t;
  return l(l(l(h3(i, j, k), h3(i + 1, j, k), u), l(h3(i, j + 1, k), h3(i + 1, j + 1, k), u), v), l(l(h3(i, j, k + 1), h3(i + 1, j, k + 1), u), l(h3(i, j + 1, k + 1), h3(i + 1, j + 1, k + 1), u), v), w);
};

/**
 * Surface nets over f(x,y,z) in box lo..hi with voxel h. Coarse blocks far from the surface are skipped.
 * paint(x,y,z,nx,ny,nz,out) may fill out[0..2] colour, out[3] extra.
 */
export function meshSDF(f, lo, hi, h, { paint, scale = 1, lip = 1.25, project = 2, offset = [0, 0, 0] } = {}) {
  const B = 4, nx = Math.ceil((hi[0] - lo[0]) / h / B) * B + 1, ny = Math.ceil((hi[1] - lo[1]) / h / B) * B + 1, nz = Math.ceil((hi[2] - lo[2]) / h / B) * B + 1;
  const V = new Float32Array(nx * ny * nz).fill(1e9), sx = 1, sy = nx, sz = nx * ny;
  const bx = (nx - 1) / B, by = (ny - 1) / B, bz = (nz - 1) / B, act = [];
  const m = h * B * .5 * 1.7321 * lip + h;
  for (let k = 0; k < bz; k++) for (let j = 0; j < by; j++) for (let i = 0; i < bx; i++) {
    const d = f(lo[0] + (i + .5) * B * h, lo[1] + (j + .5) * B * h, lo[2] + (k + .5) * B * h);
    if (Math.abs(d) > m) { continue; }
    act.push(i, j, k);
    for (let c = 0; c <= B; c++) for (let b = 0; b <= B; b++) for (let a = 0; a <= B; a++) { const x = i * B + a, y = j * B + b, z = k * B + c, q = x + y * sy + z * sz; if (V[q] === 1e9) V[q] = f(lo[0] + x * h, lo[1] + y * h, lo[2] + z * h); }
  }
  const pos = [], id = new Map();
  const cx = [0, 1, 0, 1, 0, 1, 0, 1], cy = [0, 0, 1, 1, 0, 0, 1, 1], cz = [0, 0, 0, 0, 1, 1, 1, 1];
  const E = [0, 1, 2, 3, 4, 5, 6, 7, 0, 2, 1, 3, 4, 6, 5, 7, 0, 4, 1, 5, 2, 6, 3, 7];
  for (let q = 0; q < act.length; q += 3) for (let c = 0; c < B; c++) for (let b = 0; b < B; b++) for (let a = 0; a < B; a++) {
    const x = act[q] * B + a, y = act[q + 1] * B + b, z = act[q + 2] * B + c, o = x + y * sy + z * sz; let mask = 0;
    for (let i = 0; i < 8; i++) if (V[o + cx[i] + cy[i] * sy + cz[i] * sz] < 0) mask |= 1 << i;
    if (mask === 0 || mask === 255) continue; let X = 0, Y = 0, Z = 0, n = 0;
    for (let e = 0; e < 24; e += 2) { const p = E[e], r = E[e + 1]; if ((mask >> p & 1) === (mask >> r & 1)) continue; const va = V[o + cx[p] + cy[p] * sy + cz[p] * sz], vb = V[o + cx[r] + cy[r] * sy + cz[r] * sz], t = va / (va - vb); X += cx[p] + (cx[r] - cx[p]) * t; Y += cy[p] + (cy[r] - cy[p]) * t; Z += cz[p] + (cz[r] - cz[p]) * t; n++; }
    id.set(o, pos.length / 3); pos.push(lo[0] + (x + X / n) * h, lo[1] + (y + Y / n) * h, lo[2] + (z + Z / n) * h);
  }
  const idx = []; const quad = (a, b, c, d, fl) => { if (a === undefined || b === undefined || c === undefined || d === undefined) return; if (fl) idx.push(a, b, c, a, c, d); else idx.push(a, c, b, a, d, c); };
  for (const [o, v] of id) {
    const x = o % nx, y = Math.floor(o / nx) % ny, z = Math.floor(o / sz); const s0 = V[o] < 0;
    if (x < nx - 1 && y > 0 && z > 0 && s0 !== (V[o + sx] < 0)) quad(v, id.get(o - sy), id.get(o - sy - sz), id.get(o - sz), s0);
    if (y < ny - 1 && x > 0 && z > 0 && s0 !== (V[o + sy] < 0)) quad(v, id.get(o - sz), id.get(o - sz - sx), id.get(o - sx), s0);
    if (z < nz - 1 && x > 0 && y > 0 && s0 !== (V[o + sz] < 0)) quad(v, id.get(o - sx), id.get(o - sx - sy), id.get(o - sy), s0);
  }
  const N = pos.length / 3, P = new Float32Array(pos), Nr = new Float32Array(N * 3), C = paint ? new Float32Array(N * 4) : null, e = h * .45, out = [1, 1, 1, 0];
  for (let i = 0; i < N; i++) {
    let x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], a, b, c;
    for (let it = 0; it <= project; it++) {
      const k1 = f(x + e, y - e, z - e), k2 = f(x - e, y - e, z + e), k3 = f(x - e, y + e, z - e), k4 = f(x + e, y + e, z + e);
      a = k1 - k2 - k3 + k4; b = -k1 - k2 + k3 + k4; c = -k1 + k2 - k3 + k4; const l = Math.hypot(a, b, c) || 1; a /= l; b /= l; c /= l;
      if (it < project) { const d = clamp((k1 + k2 + k3 + k4) * .25, -h * .4, h * .4); x -= a * d; y -= b * d; z -= c * d; }
    }
    if (paint) { out[3] = 0; paint(x, y, z, a, b, c, out); C[i * 4] = out[0]; C[i * 4 + 1] = out[1]; C[i * 4 + 2] = out[2]; C[i * 4 + 3] = out[3]; }
    P[i * 3] = (x + offset[0]) * scale; P[i * 3 + 1] = (y + offset[1]) * scale; P[i * 3 + 2] = (z + offset[2]) * scale; Nr[i * 3] = a; Nr[i * 3 + 1] = b; Nr[i * 3 + 2] = c;
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(Nr, 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(N * 2), 2));
  if (C) g.setAttribute('paint', new THREE.BufferAttribute(C, 4)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(idx), 1));
  return g;
}

/** Tube along points with varying radius (r: number|fn(t)), optional flattening & closed ends. */
export function tube(pts, r, seg = 12, { flat = 1, caps = true, up = [0, 1, 0] } = {}) {
  const n = pts.length, P = [], N = [], U = [], I = [], T = new THREE.Vector3(), X = new THREE.Vector3(...up), Y = new THREE.Vector3(), a = new THREE.Vector3(), c = new THREE.Vector3();
  const v = pts.map(p => p.isVector3 ? p : new THREE.Vector3(...p));
  for (let i = 0; i < n; i++) {
    T.copy(v[Math.min(i + 1, n - 1)]).sub(v[Math.max(i - 1, 0)]).normalize(); X.addScaledVector(T, -X.dot(T)); if (X.lengthSq() < 1e-8) X.set(T.y, T.z, T.x).addScaledVector(T, -(T.y * T.x + T.z * T.y + T.x * T.z)); X.normalize(); Y.crossVectors(T, X);
    const t = i / (n - 1), rr = typeof r === 'function' ? r(t) : r;
    for (let j = 0; j <= seg; j++) { const q = j / seg * Math.PI * 2, cs = Math.cos(q), sn = Math.sin(q); a.copy(X).multiplyScalar(cs * rr).addScaledVector(Y, sn * rr * flat); c.copy(X).multiplyScalar(cs * flat).addScaledVector(Y, sn).normalize(); P.push(v[i].x + a.x, v[i].y + a.y, v[i].z + a.z); N.push(c.x, c.y, c.z); U.push(j / seg, t); }
  }
  for (let i = 0; i < n - 1; i++) for (let j = 0; j < seg; j++) { const q = i * (seg + 1) + j, w = q + seg + 1; I.push(q, q + 1, w, q + 1, w + 1, w); }
  if (caps) for (const e of [0, n - 1]) { const b = P.length / 3; T.copy(v[e === 0 ? 0 : n - 1]).sub(v[e === 0 ? 1 : n - 2]).normalize(); P.push(v[e].x, v[e].y, v[e].z); N.push(T.x, T.y, T.z); U.push(.5, e ? 1 : 0); for (let j = 0; j <= seg; j++) { const q = (e * (seg + 1) + j) * 3; P.push(P[q], P[q + 1], P[q + 2]); N.push(T.x, T.y, T.z); U.push(j / seg, e ? 1 : 0); } for (let j = 0; j < seg; j++) e ? I.push(b, b + 1 + j, b + 2 + j) : I.push(b, b + 2 + j, b + 1 + j); }
  return geo(P, N, U, I);
}
export function geo(P, N, U, I) {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); if (N) g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U || new Float32Array(P.length / 3 * 2), 2)); g.setIndex(I); if (!N) g.computeVertexNormals(); return g;
}
/** Solid from a (u,v) grid function giving [x,y,z]; thickness extrudes along the normal and closes the rim. */
export function sheet(fn, nu, nv, thick = 0) {
  const P = [], U = [], I = []; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const p = fn(i / nu, j / nv); P.push(p[0], p[1], p[2]); U.push(i / nu, j / nv); }
  const w = nu + 1; for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * w + i; I.push(a, a + 1, a + w, a + 1, a + w + 1, a + w); }
  const g = geo(P, null, U, I); if (!thick) return g;
  const n = g.attributes.normal.array, m = P.length / 3, P2 = P.slice(), U2 = U.concat(U), I2 = I.slice(), N2 = Array.from(n);
  for (let i = 0; i < m; i++) { P2.push(P[i * 3] - n[i * 3] * thick, P[i * 3 + 1] - n[i * 3 + 1] * thick, P[i * 3 + 2] - n[i * 3 + 2] * thick); N2.push(-n[i * 3], -n[i * 3 + 1], -n[i * 3 + 2]); }
  for (let i = 0; i < I.length; i += 3) I2.push(I[i] + m, I[i + 2] + m, I[i + 1] + m);
  const rim = []; for (let i = 0; i < nu; i++) rim.push([i + 1, i]); for (let j = 0; j < nv; j++) rim.push([(j + 1) * w + nu, j * w + nu]); for (let i = nu; i > 0; i--) rim.push([nv * w + i - 1, nv * w + i]); for (let j = nv; j > 0; j--) rim.push([(j - 1) * w, j * w]);
  const A = new THREE.Vector3(), Bv = new THREE.Vector3(), Cn = new THREE.Vector3();
  for (const [a, b] of rim) { const s = P2.length / 3; for (const q of [a, b, a + m, b + m]) { P2.push(P2[q * 3], P2[q * 3 + 1], P2[q * 3 + 2]); U2.push(U2[q * 2], U2[q * 2 + 1]); } A.set(P2[b * 3] - P2[a * 3], P2[b * 3 + 1] - P2[a * 3 + 1], P2[b * 3 + 2] - P2[a * 3 + 2]); Bv.set(-n[a * 3], -n[a * 3 + 1], -n[a * 3 + 2]); Cn.crossVectors(A, Bv).normalize(); for (let q = 0; q < 4; q++) N2.push(Cn.x, Cn.y, Cn.z); I2.push(s, s + 1, s + 2, s + 1, s + 3, s + 2); }
  return geo(P2, N2, U2, I2);
}
export function merge(list) {
  const names = ['position', 'normal', 'uv']; const has = list.some(g => g.attributes.paint); if (has) names.push('paint'); let n = 0, m = 0; for (const g of list) { n += g.attributes.position.count; m += g.index.count; }
  const o = new THREE.BufferGeometry(), ix = new Uint32Array(m); const size = { position: 3, normal: 3, uv: 2, paint: 4 };
  for (const k of names) { const a = new Float32Array(n * size[k]); let q = 0; for (const g of list) { const s = g.attributes[k]; if (s) a.set(s.array, q); else a.fill(1, q, q + g.attributes.position.count * size[k]); q += g.attributes.position.count * size[k]; } o.setAttribute(k, new THREE.BufferAttribute(a, size[k])); }
  let b = 0, q = 0; for (const g of list) { const s = g.index.array; for (let i = 0; i < s.length; i++) ix[q++] = s[i] + b; b += g.attributes.position.count; } o.setIndex(new THREE.BufferAttribute(ix, 1)); return o;
}
export const xf = (g, { p = [0, 0, 0], r = [0, 0, 0], s = 1, order = 'XYZ' } = {}) => { const m = new THREE.Matrix4().compose(new THREE.Vector3(...p), new THREE.Quaternion().setFromEuler(new THREE.Euler(...r, order)), Array.isArray(s) ? new THREE.Vector3(...s) : new THREE.Vector3(s, s, s)); g.applyMatrix4(m); if (m.determinant() < 0) { const i = g.index.array; for (let k = 0; k < i.length; k += 3) { const t = i[k]; i[k] = i[k + 1]; i[k + 1] = t; } } return g; };
export const paintAll = (g, r, gg, b, a = 0) => { const n = g.attributes.position.count, c = new Float32Array(n * 4); for (let i = 0; i < n; i++) { c[i * 4] = r; c[i * 4 + 1] = gg; c[i * 4 + 2] = b; c[i * 4 + 3] = a; } g.setAttribute('paint', new THREE.BufferAttribute(c, 4)); return g; };
export const mirrorX = (g) => xf(g.clone(), { s: [-1, 1, 1] });
