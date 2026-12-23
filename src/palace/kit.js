// Geometry kit: a small mesh builder with per-vertex material id + baked occlusion, plus Chinese-architecture parts.
import * as THREE from 'three';

export const rng = (seed) => { let a = (seed * 2654435761) >>> 0 || 1; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
export const lerp = (a, b, k) => a + (b - a) * k, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), sstep = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const fr = (x) => x - Math.floor(x);
const h3 = (x, y, z) => { let a = fr(x * .1031), b = fr(y * .1030), c = fr(z * .0973); const d = a * (b + 33.33) + b * (a + 33.33) + c * (c + 33.33); a += d; b += d; c += d; return fr((a + b) * c); };
export const noise3 = (x, y, z) => { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z); let u = x - i, v = y - j, w = z - k; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w); const L = lerp; return L(L(L(h3(i, j, k), h3(i + 1, j, k), u), L(h3(i, j + 1, k), h3(i + 1, j + 1, k), u), v), L(L(h3(i, j, k + 1), h3(i + 1, j, k + 1), u), L(h3(i, j + 1, k + 1), h3(i + 1, j + 1, k + 1), u), v), w); };
export const fbm3 = (x, y, z, o = 4) => { let s = 0, a = .5, n = 0; for (let i = 0; i < o; i++) { s += a * noise3(x, y, z); n += a; x = x * 2.03 + 17.1; y = y * 2.03 + 3.7; z = z * 2.03 + 9.2; a *= .5; } return s / n; };

// material ids understood by the uber material
export const M = { JADE: 0, RED: 1, GOLD: 2, TILE: 3, PAINT: 4, LATTICE: 5, SOFFIT: 6, WALL: 7, RELIEF: 8, BRONZE: 9, GLOW: 10, EAVE: 11, BRACKET: 12, FLOOR: 13, STAIR: 14, LANTERN: 15, DRAGON: 16, DARK: 17, MASON: 18, SILK: 19, STATUE: 20, LACQ: 21 };

const _v = new THREE.Vector3(), _n = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3();
export class GB {
  constructor() { this.p = []; this.n = []; this.uv = []; this.m = []; this.i = []; this.T = new THREE.Matrix4(); this.N = new THREE.Matrix3(); this.st = []; this.id = 0; this.flip = false; }
  push(x = 0, y = 0, z = 0, ry = 0, sx = 1, sy = sx, sz = sx, rx = 0, rz = 0) { this.st.push([this.T.clone(), this.flip]); const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')); this.T.multiply(new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), q, new THREE.Vector3(sx, sy, sz))); this._u(); return this; }
  pop() { [this.T, this.flip] = this.st.pop(); this._u(); return this; }
  _u() { this.N.getNormalMatrix(this.T); this.flip = this.T.determinant() < 0; }
  mat(id) { this.id = id; return this; }
  get count() { return this.p.length / 3; }
  v(x, y, z, nx, ny, nz, u = 0, v = 0, ao = 1) { _v.set(x, y, z).applyMatrix4(this.T); _n.set(nx, ny, nz).applyMatrix3(this.N).normalize(); this.p.push(_v.x, _v.y, _v.z); this.n.push(_n.x, _n.y, _n.z); this.uv.push(u, v); this.m.push(this.id, ao); return this.count - 1; }
  tri(a, b, c) { this.flip ? this.i.push(a, c, b) : this.i.push(a, b, c); }
  quad(a, b, c, d) { this.tri(a, b, c); this.tri(a, c, d); }
  // grid: fn(i,j) -> [x,y,z,u,v,ao]; normals by finite differences. Front face when dU × dV points outward.
  grid(nu, nv, fn, { rev = false, closeU = false, up = [0, 1, 0] } = {}) {
    const P = new Array((nu + 1) * (nv + 1)); for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) P[j * (nu + 1) + i] = fn(i, j);
    const at = (i, j) => P[j * (nu + 1) + i], b0 = this.count, s = rev ? -1 : 1;
    for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) {
      const q = at(i, j); let l = i > 0 ? at(i - 1, j) : (closeU ? at(nu - 1, j) : q), r = i < nu ? at(i + 1, j) : (closeU ? at(1, j) : q), d = j > 0 ? at(i, j - 1) : q, u = j < nv ? at(i, j + 1) : q;
      _a.set(r[0] - l[0], r[1] - l[1], r[2] - l[2]); _b.set(u[0] - d[0], u[1] - d[1], u[2] - d[2]);
      if (_a.lengthSq() < 1e-10) { const jj = Math.min(nv, j + 1) === j ? j - 1 : j + 1; const L = at(Math.max(i - 1, 0), jj), R = at(Math.min(i + 1, nu), jj); _a.set(R[0] - L[0], R[1] - L[1], R[2] - L[2]); }
      if (_b.lengthSq() < 1e-10) { const ii = i > nu / 2 ? i - 1 : i + 1; const D = at(ii, Math.max(j - 1, 0)), U = at(ii, Math.min(j + 1, nv)); _b.set(U[0] - D[0], U[1] - D[1], U[2] - D[2]); }
      _a.cross(_b).multiplyScalar(s); if (_a.lengthSq() < 1e-14) _a.set(...up); else _a.normalize();
      this.v(q[0], q[1], q[2], _a.x, _a.y, _a.z, q[3], q[4], q[5] ?? 1);
    }
    const W = nu + 1; for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = b0 + j * W + i, b = a + 1, c = a + W + 1, d = a + W; rev ? this.quad(a, d, c, b) : this.quad(a, b, c, d); }
    return this;
  }
  box(cx, cy, cz, w, h, d, { ao = 1, aoB = ao, skip = '', uvs = 1 } = {}) {
    const X = w / 2, Y = h / 2, Z = d / 2; const f = (n, o, u, v, U, V) => { const id = []; for (const [s, t] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const x = o[0] + u[0] * s + v[0] * t, y = o[1] + u[1] * s + v[1] * t, z = o[2] + u[2] * s + v[2] * t; id.push(this.v(cx + x, cy + y, cz + z, n[0], n[1], n[2], (s + 1) * U * uvs, (t + 1) * V * uvs, y < 0 ? aoB : ao)); } this.quad(...id); };
    if (!skip.includes('f')) f([0, 0, 1], [0, 0, Z], [X, 0, 0], [0, Y, 0], X, Y); if (!skip.includes('k')) f([0, 0, -1], [0, 0, -Z], [-X, 0, 0], [0, Y, 0], X, Y);
    if (!skip.includes('r')) f([1, 0, 0], [X, 0, 0], [0, 0, -Z], [0, Y, 0], Z, Y); if (!skip.includes('l')) f([-1, 0, 0], [-X, 0, 0], [0, 0, Z], [0, Y, 0], Z, Y);
    if (!skip.includes('t')) f([0, 1, 0], [0, Y, 0], [X, 0, 0], [0, 0, -Z], X, Z); if (!skip.includes('b')) f([0, -1, 0], [0, -Y, 0], [X, 0, 0], [0, 0, Z], X, Z);
    return this;
  }
  // surface of revolution. prof = [[r,y,ao?],...] bottom→top; hard edges where consecutive entries repeat.
  lathe(prof, seg = 16, { x = 0, z = 0, y = 0, a0 = 0, sq = 0, uk = 1 } = {}) {
    let j0 = 0; const runs = []; for (let k = 1; k < prof.length; k++) if (prof[k][0] === prof[k - 1][0] && prof[k][1] === prof[k - 1][1]) { runs.push(prof.slice(j0, k)); j0 = k; } runs.push(prof.slice(j0));
    let L = 0; for (const R of runs) { if (R.length < 2) continue; const len = [L]; for (let k = 1; k < R.length; k++) len.push(len[k - 1] + Math.hypot(R[k][0] - R[k - 1][0], R[k][1] - R[k - 1][1])); L = len[len.length - 1]; const Rm = Math.max(...R.map(q => q[0]));
      this.grid(seg, R.length - 1, (i, k) => { const a = a0 + i / seg * Math.PI * 2, r = R[k][0]; const c = Math.cos(a), s = Math.sin(a); return [x + s * r, y + R[k][1], z + c * r, i / seg * Math.PI * 2 * Rm * uk, len[k], R[k][2] ?? 1]; }, { closeU: true }); }
    return this;
  }
  cyl(x, y, z, r0, r1, h, seg = 12, { cap = true, ao0 = 1, ao1 = 1 } = {}) { this.lathe([[r0, 0, ao0], [r1, h, ao1]], seg, { x, y, z }); if (cap) this.lathe([[r1, h, ao1], [0, h, ao1]], seg, { x, y, z }); return this; }
  // sweep a cross-section [[w,h],...] (closed loop, CCW looking along −T) along points; sc(k) scales section
  sweep(pts, sec, { sc = () => 1, up = [0, 1, 0], cap = true, closed = false, uv0 = 1 } = {}) {
    const n = pts.length, m = sec.length; const U = new THREE.Vector3(...up), P = pts.map(p => p.isVector3 ? p : new THREE.Vector3(...p)); const fr = []; let L = 0;
    for (let k = 0; k < n; k++) { const t = _a.copy(P[closed ? (k + 1) % n : Math.min(k + 1, n - 1)]).sub(P[closed ? (k - 1 + n) % n : Math.max(k - 1, 0)]).normalize().clone(); const s = new THREE.Vector3().crossVectors(t, U).normalize(), u = new THREE.Vector3().crossVectors(s, t).normalize(); if (k) L += P[k].distanceTo(P[k - 1]); fr.push({ t, s, u, L, sc: sc(k / (n - 1)) }); }
    const nk = closed ? n : n - 1; let per = [0]; for (let i = 0; i < m; i++) { const a = sec[i], b = sec[(i + 1) % m]; per.push(per[i] + Math.hypot(a[0] - b[0], a[1] - b[1])); }
    this.grid(m, nk, (i, k) => { const q = sec[i % m], f = fr[k % n], p = P[k % n]; const S = f.sc; return [p.x + f.s.x * q[0] * S + f.u.x * q[1] * S, p.y + f.s.y * q[0] * S + f.u.y * q[1] * S, p.z + f.s.z * q[0] * S + f.u.z * q[1] * S, per[i] * uv0, (k === n ? f.L + L : f.L) * uv0, 1]; }, { closeU: true, rev: true });
    if (cap && !closed) for (const [k, sg] of [[0, -1], [n - 1, 1]]) { const f = fr[k], p = P[k], c = this.v(p.x, p.y, p.z, f.t.x * sg, f.t.y * sg, f.t.z * sg); const id = sec.map(q => this.v(p.x + (f.s.x * q[0] + f.u.x * q[1]) * f.sc, p.y + (f.s.y * q[0] + f.u.y * q[1]) * f.sc, p.z + (f.s.z * q[0] + f.u.z * q[1]) * f.sc, f.t.x * sg, f.t.y * sg, f.t.z * sg)); for (let i = 0; i < m; i++) sg < 0 ? this.tri(c, id[i], id[(i + 1) % m]) : this.tri(c, id[(i + 1) % m], id[i]); }
    return this;
  }
  // extrude a 2-D polygon (triangulated) by depth along local z, centred
  extrude(poly, depth, { bevel = 0 } = {}) {
    const s = new THREE.Shape(poly.map(p => new THREE.Vector2(p[0], p[1]))); const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 1, steps: 1, curveSegments: 1 }); g.translate(0, 0, -depth / 2); return this.add(g);
  }
  add(g, { id = this.id, ao = 1 } = {}) { const o = this.id; this.id = id; const P = g.attributes.position, N = g.attributes.normal, U = g.attributes.uv, A = g.attributes.ao, b = this.count; for (let k = 0; k < P.count; k++) this.v(P.getX(k), P.getY(k), P.getZ(k), N.getX(k), N.getY(k), N.getZ(k), U ? U.getX(k) : 0, U ? U.getY(k) : 0, A ? ao * A.getX(k) : ao); if (g.index) for (let k = 0; k < g.index.count; k += 3) this.tri(b + g.index.getX(k), b + g.index.getX(k + 1), b + g.index.getX(k + 2)); else for (let k = 0; k < P.count; k += 3) this.tri(b + k, b + k + 1, b + k + 2); this.id = o; return this; }
  build() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2)); g.setAttribute('aM', new THREE.Float32BufferAttribute(this.m, 2)); g.setIndex(new THREE.Uint32BufferAttribute(this.i, 1)); g.computeBoundingSphere(); g.computeBoundingBox(); return g; }
}

// ---- naive surface nets for sculpted ornaments ------------------------------------------------------------
export function sdfMesh(f, lo, hi, res) {
  const s = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / res, nx = Math.ceil((hi[0] - lo[0]) / s) + 1, ny = Math.ceil((hi[1] - lo[1]) / s) + 1, nz = Math.ceil((hi[2] - lo[2]) / s) + 1;
  const F = new Float32Array(nx * ny * nz), I = (i, j, k) => i + nx * (j + ny * k); for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) F[I(i, j, k)] = f(lo[0] + i * s, lo[1] + j * s, lo[2] + k * s);
  const map = new Int32Array(nx * ny * nz).fill(-1), P = [], X = [];
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) { let c = 0, x = 0, y = 0, z = 0; const g = []; for (let q = 0; q < 8; q++) g.push(F[I(i + (q & 1), j + (q >> 1 & 1), k + (q >> 2))]); for (const [a, b] of EDG) { const A = g[a], B = g[b]; if ((A < 0) === (B < 0)) continue; const t = A / (A - B); x += lerp(a & 1, b & 1, t); y += lerp(a >> 1 & 1, b >> 1 & 1, t); z += lerp(a >> 2, b >> 2, t); c++; } if (c) { map[I(i, j, k)] = P.length / 3; P.push(lo[0] + (i + x / c) * s, lo[1] + (j + y / c) * s, lo[2] + (k + z / c) * s); } }
  const q = (a, b, c, d, r) => r ? X.push(a, c, b, a, d, c) : X.push(a, b, c, a, c, d);
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) { const a = F[I(i, j, k)] < 0; if (a !== (F[I(i + 1, j, k)] < 0)) q(map[I(i, j - 1, k - 1)], map[I(i, j, k - 1)], map[I(i, j, k)], map[I(i, j - 1, k)], !a); if (a !== (F[I(i, j + 1, k)] < 0)) q(map[I(i - 1, j, k - 1)], map[I(i - 1, j, k)], map[I(i, j, k)], map[I(i, j, k - 1)], !a); if (a !== (F[I(i, j, k + 1)] < 0)) q(map[I(i - 1, j - 1, k)], map[I(i, j - 1, k)], map[I(i, j, k)], map[I(i - 1, j, k)], !a); }
  const N = [], e = s * .5; for (let k = 0; k < P.length; k += 3) { const x = P[k], y = P[k + 1], z = P[k + 2]; let a = f(x + e, y, z) - f(x - e, y, z), b = f(x, y + e, z) - f(x, y - e, z), c = f(x, y, z + e) - f(x, y, z - e); const l = Math.hypot(a, b, c) || 1; N.push(a / l, b / l, c / l); }
  const O = [], hh = [.018, .045, .10].map(q => q * res * s); for (let k = 0; k < P.length; k += 3) { let o = 0; hh.forEach((h, i) => { o += Math.max(0, h - f(P[k] + N[k] * h, P[k + 1] + N[k + 1] * h, P[k + 2] + N[k + 2] * h)) / h * [.40, .55, .60][i]; }); O.push(clamp(1.06 - o, .10, 1)); } // cavity occlusion straight from the field
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('ao', new THREE.Float32BufferAttribute(O, 1)); g.setIndex(X); return g;
}
const EDG = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
export const S = { // sdf primitives
  sph: (x, y, z, a, b, c, r) => Math.hypot(x - a, y - b, z - c) - r,
  ell: (x, y, z, a, b, c, p, q, r) => { const X = (x - a) / p, Y = (y - b) / q, Z = (z - c) / r; const k = Math.hypot(X, Y, Z), k1 = Math.hypot(X / p, Y / q, Z / r); return k < 1e-6 ? -Math.min(p, q, r) : k * (k - 1) / k1; },
  cap: (x, y, z, A, B, ra, rb = ra) => { const px = x - A[0], py = y - A[1], pz = z - A[2], bx = B[0] - A[0], by = B[1] - A[1], bz = B[2] - A[2]; const h = clamp((px * bx + py * by + pz * bz) / (bx * bx + by * by + bz * bz)); return Math.hypot(px - bx * h, py - by * h, pz - bz * h) - lerp(ra, rb, h); },
  box: (x, y, z, a, b, c, p, q, r, e = 0) => { const X = Math.abs(x - a) - p + e, Y = Math.abs(y - b) - q + e, Z = Math.abs(z - c) - r + e; return Math.hypot(Math.max(X, 0), Math.max(Y, 0), Math.max(Z, 0)) + Math.min(Math.max(X, Y, Z), 0) - e; },
  smin: (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * .25; },
};

// ---- roofs --------------------------------------------------------------------------------------------------
const curve = (s) => .70 * Math.pow(1 - s, 2.0) + .30 * (1 - s);
/** One roof panel. Local: X along the eave, Z outward, y=0 at eave line, height h at the inner edge.
 *  ai/a half-width inner/outer, bi/b outward distance inner/outer, sg = gable cut (0..1), pitch = tile-row spacing (m), seg = mesh points per row (0 → bump only) */
export function panel(g, o) {
  const { ai, a, bi, b, h, L = 0, ext = 0, sg = 0, sgFull = false, pitch = 1, seg = 0, nS = 10, th = .8, soff = .5, hip = 0, uvk = 1, ew = 4.2, beasts = 0, nX = 30, ao = 1 } = o;
  const hw = (s) => ai + (a - ai) * s, eps = 1e-5;
  const P = (x, s) => { const w = Math.max(sgFull && s < sg ? hw(sg) : hw(s), eps), u = clamp(Math.abs(x) / w), k = Math.pow(u, ew) * Math.pow(s, 2.0); const e = 1 + ext * k; return [x * e, h * curve(s) + L * k, (bi + (b - bi) * s) * (1 + ext * k * .9)]; };
  const cols = []; if (seg) { const n = Math.round(a / pitch); for (let r = -n; r < n; r++) for (let q = 0; q < seg; q++) cols.push([(r + q / seg) * a / n, q / seg]); cols.push([a, 0]); } else for (let i = 0; i <= nX; i++) { const q = i / nX * 2 - 1; cols.push([a * Math.sign(q) * (1 - Math.pow(1 - Math.abs(q), 1.35)), 0]); }
  const wg = hw(sg);
  const s0 = (x) => { const X = Math.abs(x); if (sgFull) return X <= wg ? 0 : (X - ai) / (a - ai); return Math.max(sg, X <= ai ? 0 : (X - ai) / Math.max(a - ai, eps)); };
  g.mat(M.TILE); const slope = Math.hypot(b - bi, h);
  g.grid(cols.length - 1, nS, (i, j) => { const [x, f] = cols[i]; const a0 = s0(x), s = lerp(a0, 1, j / nS); const p = P(x, s); let up = 0; if (seg) { const t = f * 2 - .5; up = f < .5 ? Math.sqrt(Math.max(0, 1 - Math.pow(f * 4 - 1, 2))) * pitch * .24 : 0; } return [p[0], p[1] + up, p[2], x / pitch * uvk, s * slope / pitch, (.55 + .45 * sstep(0, .25, s)) * ao]; }, { rev: true });
  // eave face with tile ends + soffit
  const E = cols.length - 1; g.mat(M.EAVE); g.grid(E, 1, (i, j) => { const x = cols[i][0]; const p = P(x, 1); return [p[0], p[1] - (1 - j) * th * .0 - j * th, p[2] - j * th * .15, x / pitch * uvk, j, 1]; }, { rev: true });
  g.mat(M.SOFFIT); const nX2 = Math.min(nX, 24), cs = []; for (let i = 0; i <= nX2; i++) { const q = i / nX2 * 2 - 1; cs.push(a * Math.sign(q) * (1 - Math.pow(1 - Math.abs(q), 1.35))); }
  g.grid(nX2, 4, (i, j) => { const x = cs[i], a0 = Math.max(s0(x), soff), s = lerp(a0, 1, j / 4), p = P(x, s); return [p[0], p[1] - th, p[2] - th * .15 * (j / 4), x / pitch * uvk, s * slope / pitch, lerp(.18, .62, j / 4)]; }, { rev: false, up: [0, -1, 0] });
  if (hip > 0) { // hip ridge at +X end, sweeping up past the corner
    const pts = [], sA = sgFull || sg > 0 ? sg : 0, n = 14; for (let k = 0; k <= n; k++) { const s = lerp(sA, 1, k / n), p = P(hw(s), s); pts.push([p[0], p[1] + hip * .25, p[2]]); } const e = pts[n], d = pts[n - 1]; const dx = e[0] - d[0], dz = e[2] - d[2], l = Math.hypot(dx, dz) || 1; pts.push([e[0] + dx / l * hip * 1.6, e[1] + hip * 1.0, e[2] + dz / l * hip * 1.6], [e[0] + dx / l * hip * 2.5, e[1] + hip * 2.6, e[2] + dz / l * hip * 2.5]);
    g.mat(M.GOLD).sweep(pts, ridgeSec(hip), { sc: (k) => k > .93 ? lerp(1, .25, (k - .93) / .07) : 1 });
    for (let q = 0; q < beasts; q++) { const s = .97 - q * .055 * Math.min(1, 6 / beasts + .3), p = P(hw(s), s), r = hip * .42; g.push(p[0], p[1] + hip * .8, p[2], Math.atan2(dx, dz)); g.lathe([[r * .9, 0], [r * .6, r * 1.1], [r * .85, r * 1.7], [r * .55, r * 2.3], [0, r * 2.6]], 6); g.push(0, r * 2.3, r * .5, 0, 1); g.lathe([[r * .45, -r * .4], [r * .5, 0], [0, r * .6]], 5); g.pop(); g.pop(); }
  }
  return P;
}
export const ridgeSec = (w) => [[-w * .5, -w * .5], [w * .5, -w * .5], [w * .42, w * .15], [w * .55, w * .3], [w * .3, w * .62], [-w * .3, w * .62], [-w * .55, w * .3], [-w * .42, w * .15]];

const CHIWEN = [[-.9, 0], [.75, 0], [.8, .55], [1.15, .62], [1.2, .95], [.8, 1.0], [.95, 1.45], [.7, 2.0], [.2, 2.45], [-.35, 2.75], [-1.0, 2.7], [-1.35, 2.35], [-1.3, 1.95], [-.95, 1.85], [-.75, 2.1], [-.45, 2.05], [-.35, 1.7], [-.65, 1.25], [-1.0, .8]];
export function chiwen(g, x, y, z, s, dir) { g.mat(M.GOLD).push(x, y, z, 0, s * dir, s, s); g.extrude(CHIWEN, .55, { bevel: .08 }); g.push(.55, 1.35, 0); for (const k of [-1, 1]) g.lathe([[.22, -.2], [.26, 0], [0, .24]], 6, { z: k * .3 }); g.pop(); g.pop(); }

/** Full roof for a rectangle: inner (ai,bi) → outer (a,b). If bi==0 it is the main roof with ridge; gable>0 → hip-and-gable. */
export function rectRoof(g, o) {
  const { a, b, ai, bi, h, y, gable = 0, hip = 1.4, ridge = hip * 1.5, chi = ridge * 2.0 } = o;
  g.push(0, y, 0); const wg = ai + (a - ai) * gable;
  for (let k = 0; k < 2; k++) { g.push(0, 0, 0, k * Math.PI); panel(g, { ...o, sg: gable, sgFull: true, beasts: o.beasts || 0 }); g.pop(); }
  for (let k = 0; k < 2; k++) { g.push(0, 0, 0, Math.PI / 2 + k * Math.PI); panel(g, { ...o, ai: bi, a: b, bi: ai, b: a, sg: gable, nX: Math.max(10, Math.round((o.nX || 30) * .6)) }); g.pop(); }
  if (bi === 0) {
    const R = gable > 0 ? wg : ai; const n = 12, pts = []; for (let k = 0; k <= n; k++) { const q = k / n * 2 - 1; pts.push([q * R, h + ridge * .35 + Math.pow(Math.abs(q), 3) * ridge * .5, 0]); }
    g.mat(M.GOLD).sweep(pts, ridgeSec(ridge)); chiwen(g, -R, h + ridge * .5, 0, chi * .5, -1); chiwen(g, R, h + ridge * .5, 0, chi * .5, 1);
    g.mat(M.GLOW).lathe([[ridge * .2, 0], [ridge * .7, ridge * .5], [ridge * .3, ridge * .95], [ridge * .5, ridge * 1.3], [0, ridge * 2.3]], 8, { y: h + ridge * .9 });
    if (gable > 0) for (const sx of [-1, 1]) { // gable triangles + descending ridges
      g.push(0, 0, 0, sx > 0 ? Math.PI / 2 : -Math.PI / 2); const zs = 10; g.mat(M.PAINT); const yB = h * curve(gable), dB = b * gable;
      g.grid(zs, 4, (i, j) => { const q = (i / zs * 2 - 1), z = q * dB; const s = Math.abs(z) / b, yT = h * curve(s) - .1 * hip; return [z, lerp(yB, Math.max(yT, yB), j / 4), R - hip * .55, z / o.pitch * .5, j, .75]; });
      for (const kk of [-1, 1]) { const p2 = []; for (let k = 0; k <= 8; k++) { const s = gable * k / 8; p2.push([kk * b * s, h * curve(s) + hip * .3, R]); } if (kk < 0) p2.reverse(); g.mat(M.GOLD).sweep(p2, ridgeSec(hip)); }
      g.pop();
    }
  } else { const t = hip * .8; g.mat(M.GOLD); for (const [w, d, x, z] of [[ai * 2 + t * 2, t, 0, bi + t * .3], [ai * 2 + t * 2, t, 0, -bi - t * .3], [t, bi * 2, ai + t * .3, 0], [t, bi * 2, -ai - t * .3, 0]]) g.box(x, h + t * .4, z, w, t * 1.4, d); }
  g.pop();
}
/** Roof ring on an n-gon (pagodas). */
export function polyRoof(g, o) { const { n = 8, ri, ro, h, y } = o, T = Math.tan(Math.PI / n); g.push(0, y, 0); for (let k = 0; k < n; k++) { g.push(0, 0, 0, k * 2 * Math.PI / n); panel(g, { ...o, ai: ri * T, a: ro * T, bi: ri, b: ro }); g.pop(); } g.pop(); }

/** Dougong bracket set facing +Z, about 1 unit deep */
export function dougong(g, x, y, z, ry, s) { g.push(x, y, z, ry, s); g.mat(M.PAINT); const B = (cx, cy, cz, w, h, d) => g.box(cx, cy, cz, w, h, d, { ao: .8, aoB: .45, uvs: 1.6 }); B(0, .12, 0, .42, .24, .42); for (let t = 0; t < 3; t++) { const Y = .32 + t * .3, Z = t * .33; B(0, Y, Z * .5 + .1, .16, .17, Z + .75); B(0, Y + .02, Z, .85 + t * .16, .15, .15); g.mat(M.GOLD); for (const q of [-1, 0, 1]) B(q * (.36 + t * .08), Y + .15, Z, .2, .11, .2); g.mat(M.PAINT); } g.pop(); }

/** Balustrade along a polyline (local XZ) at height y. */
export function balustrade(g, pts, { h = 1.3, step = 2.2, closed = false, post = .28, lod = 0 } = {}) {
  const n = pts.length; for (let k = 0; k < (closed ? n : n - 1); k++) { const A = pts[k], B = pts[(k + 1) % n], dx = B[0] - A[0], dz = B[2] - A[2], dy = B[1] - A[1], l = Math.hypot(dx, dz); if (l < .01) continue; const m = Math.max(1, Math.round(l / step)); const ang = Math.atan2(-dz, dx);
    g.push(A[0], A[1], A[2], ang); const sl = dy / l;
    for (let q = 0; q <= m; q++) { if (q === m && (closed || k < n - 2)) continue; const x = q * l / m, y = x * sl; g.mat(M.JADE); g.box(x, y + h * .6, 0, post, h * 1.2, post, { skip: 'b' }); if (lod < 2) g.lathe([[post * .35, 0], [post * .62, post * .7], [post * .5, post * 1.3], [0, post * 1.9]], lod ? 4 : 6, { x, y: y + h * 1.2, z: 0 }); }
    g.mat(M.RELIEF); const t = post * .38; const q4 = (y0, y1, id, tt) => { g.mat(id); for (const s of [1, -1]) { const v = [[0, y0], [l, y0 + dy], [l, y1 + dy], [0, y1]].map(([x, y]) => g.v(x, y, s * tt, 0, 0, s, x, y, 1)); s > 0 ? g.quad(...v) : g.quad(v[3], v[2], v[1], v[0]); } const T = [[0, y1, tt], [l, y1 + dy, tt], [l, y1 + dy, -tt], [0, y1, -tt]].map(p => g.v(p[0], p[1], p[2], 0, 1, 0, p[0], p[2], 1)); g.quad(...T); };
    q4(h * .05, h * .68, M.RELIEF, t); q4(h * .82, h * 1.0, M.JADE, t * 1.4); g.pop(); }
}
/** Sumeru-style terrace slab with mouldings (rectangle). top at y */
export function terraceRect(g, w, d, y0, y1, { rail = 1.3, step = 2.4, lod = 1, gapX = 0, floor = true, inset = 0 } = {}) {
  const h = y1 - y0, m = Math.min(h * .16, 1.2); const P = [[0, y0], [0, y0 + m], [-m, y0 + m * 1.6], [-m * 1.2, y0 + h * .5], [-m, y1 - m * 1.9], [m * .35, y1 - m], [m * .35, y1]];
  const rect = (off) => [[-w - off, d + off], [w + off, d + off], [w + off, -d - off], [-w - off, -d - off]];
  for (let k = 0; k < P.length - 1; k++) { const A = rect(P[k][0]), B = rect(P[k + 1][0]); g.mat(k === 2 || k === 3 ? (h > 24 ? M.MASON : M.RELIEF) : M.JADE); for (let e = 0; e < 4; e++) { const f = (e + 1) % 4, n = [[0, 1], [1, 0], [0, -1], [-1, 0]][e]; const l = Math.hypot(A[e][0] - A[f][0], A[e][1] - A[f][1]); const dy = P[k + 1][1] - P[k][1], dr = P[k + 1][0] - P[k][0], ln = Math.hypot(dy, dr) || 1; const N = [n[0] * dy / ln, -dr / ln, n[1] * dy / ln]; const a0 = k < 1 ? .6 : k < 4 ? .72 : 1; const v = [[A[e], P[k][1], 0], [A[f], P[k][1], l], [B[f], P[k + 1][1], l], [B[e], P[k + 1][1], 0]].map(q => g.v(q[0][0], q[1], q[0][1], N[0], N[1], N[2], q[2], q[1], a0)); g.quad(...v); } }
  if (floor) { g.mat(M.FLOOR); const o = P[6][0]; const v = [[-w - o, d + o], [w + o, d + o], [w + o, -d - o], [-w - o, -d - o]].map(q => g.v(q[0], y1, q[1], 0, 1, 0, q[0], q[1], 1)); g.quad(...v); }
  if (rail) { const W = w - .3, D = d - .3; const seg = (a, b) => balustrade(g, [a, b], { h: rail, step, post: rail * .22, lod }); if (gapX > 0) { seg([-W, y1, D], [-gapX, y1, D]); seg([gapX, y1, D], [W, y1, D]); seg([W, y1, -D], [gapX, y1, -D]); seg([-gapX, y1, -D], [-W, y1, -D]); } else { seg([-W, y1, D], [W, y1, D]); seg([W, y1, -D], [-W, y1, -D]); } seg([W, y1, D], [W, y1, -D]); seg([-W, y1, -D], [-W, y1, D]); }
}
/** silk runner laid over floors and stairs */
export function runner(g, w, z0, y0, z1, y1, lift = .4) { g.mat(M.SILK); const l = Math.hypot(z1 - z0, y1 - y0), ny = Math.abs(z1 - z0) / l, nz = (y1 - y0) / l * (z1 < z0 ? 1 : -1), k = l / (w * 6.8); const v = [[-w, y0, z0, 0, 0], [w, y0, z0, 1, 0], [w, y1, z1, 1, k], [-w, y1, z1, 0, k]].map(p => g.v(p[0], p[1] + lift, p[2], 0, ny, nz, p[3], p[4], 1)); z1 < z0 ? g.quad(...v) : g.quad(v[3], v[2], v[1], v[0]); }
/** straight stair rising toward −Z: from (z0,y0) up to (z1,y1), half width w; central carved ramp */
export function stairs(g, w, z0, y0, z1, y1, { n = 24, ramp = .3, rail = 1.3, lod = 1, real = false } = {}) {
  const cw = w * ramp; g.mat(M.STAIR); const sgn = z1 < z0 ? 1 : -1;
  const strip = (xa, xb) => { if (real) { g.mat(M.JADE); const nz = (z1 - z0) / n, ny = (y1 - y0) / n; for (let k = 0; k < n; k++) { const Z = z0 + nz * k, Y = y0 + ny * k; g.box((xa + xb) / 2, Y + ny / 2 - ny, Z + nz / 2, xb - xa, ny * 3, Math.abs(nz) * 1.06, { skip: 'bkrl', aoB: .25 }); } g.mat(M.STAIR); } else { const l = Math.hypot(z1 - z0, y1 - y0), ny = Math.abs(z1 - z0) / l, nz = (y1 - y0) / l * sgn; const v = [[xa, y0, z0], [xb, y0, z0], [xb, y1, z1], [xa, y1, z1]].map((p, i) => g.v(p[0], p[1], p[2], 0, ny, nz, p[0], i > 1 ? n : 0, 1)); sgn > 0 ? g.quad(...v) : g.quad(v[3], v[2], v[1], v[0]); } };
  strip(-w, -cw); strip(cw, w);
  g.mat(M.RELIEF); { const l = Math.hypot(z1 - z0, y1 - y0), ny = Math.abs(z1 - z0) / l, nz = (y1 - y0) / l * sgn; const v = [[-cw, y0 + .3, z0], [cw, y0 + .3, z0], [cw, y1 + .3, z1], [-cw, y1 + .3, z1]].map((p, i) => g.v(p[0], p[1], p[2], 0, ny, nz, p[0], i > 1 ? l : 0, 1)); sgn > 0 ? g.quad(...v) : g.quad(v[3], v[2], v[1], v[0]); }
  g.mat(M.JADE); for (const x of [-w, w]) { const v = []; for (const s of [-1, 1]) for (const [y, z] of [[y0 - 1, z0], [y0 + .4, z0], [y1 + .4, z1], [y0 - 1, z1]]) v.push(g.v(x + s * .5, y, z, s, 0, 0, z, y, .85)); g.quad(v[0], v[1], v[2], v[3]); g.quad(v[7], v[6], v[5], v[4]); if (rail) balustrade(g, [[x, y0 + .3, z0], [x, y1 + .3, z1]], { h: rail, step: rail * 1.8, post: rail * .22, lod }); }
}
