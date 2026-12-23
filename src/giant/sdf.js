// Signed-distance sculpting → smooth indexed meshes (sparse surface nets, Newton-projected, baked AO + cavity).
import * as THREE from 'three';

export const { abs, min, max, sqrt, hypot, sin, cos, exp, PI, floor, pow, atan2, sign } = Math;
export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const lerp = (a, b, k) => a + (b - a) * k;
export const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const smin = (a, b, k) => { const h = max(k - abs(a - b), 0) / k; return min(a, b) - h * h * k * .25; };
export const smax = (a, b, k) => -smin(-a, -b, k);
export const sph = (x, y, z, r) => sqrt(x * x + y * y + z * z) - r;
export const ell = (x, y, z, a, b, c) => { const X = x / a, Y = y / b, Z = z / c; const k0 = sqrt(X * X + Y * Y + Z * Z); const k1 = sqrt(X * X / (a * a) + Y * Y / (b * b) + Z * Z / (c * c)); return k1 < 1e-9 ? -min(a, b, c) : k0 * (k0 - 1) / k1; };
export const cap = (x, y, z, ax, ay, az, bx, by, bz, ra, rb = ra) => { const px = x - ax, py = y - ay, pz = z - az, dx = bx - ax, dy = by - ay, dz = bz - az; const h = clamp((px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz)); const qx = px - dx * h, qy = py - dy * h, qz = pz - dz * h; return sqrt(qx * qx + qy * qy + qz * qz) - (ra + (rb - ra) * h); };
export const box = (x, y, z, bx, by, bz, r = 0) => { const X = abs(x) - bx + r, Y = abs(y) - by + r, Z = abs(z) - bz + r; const ox = max(X, 0), oy = max(Y, 0), oz = max(Z, 0); return sqrt(ox * ox + oy * oy + oz * oz) + min(max(X, Y, Z), 0) - r; };
export const cylY = (x, y, z, r, h, rr = 0) => { const d = sqrt(x * x + z * z) - r + rr, e = abs(y) - h + rr; return min(max(d, e), 0) + hypot(max(d, 0), max(e, 0)) - rr; };
export const cylZ = (x, y, z, r, h, rr = 0) => cylY(x, z, y, r, h, rr);
export const torY = (x, y, z, R, r) => hypot(hypot(x, z) - R, y) - r;
export const torZ = (x, y, z, R, r) => hypot(hypot(x, y) - R, z) - r;
/** poly-capsule through points [[x,y,z,r],...] */
export const chain = (x, y, z, P, k = .02) => { let d = 1e9; for (let i = 0; i < P.length - 1; i++) { const a = P[i], b = P[i + 1]; const e = cap(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], a[3], b[3]); d = i ? smin(d, e, k) : e; } return d; };
export const rot2 = (a) => { const c = cos(a), s = sin(a); return (x, y) => [c * x - s * y, s * x + c * y]; };

export function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const h3 = (x, y, z) => { let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(z, 1274126177); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
export function vnoise(x, y, z) { const i = floor(x), j = floor(y), k = floor(z); let f = x - i, g = y - j, h = z - k; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); h = h * h * (3 - 2 * h);
  return lerp(lerp(lerp(h3(i, j, k), h3(i + 1, j, k), f), lerp(h3(i, j + 1, k), h3(i + 1, j + 1, k), f), g), lerp(lerp(h3(i, j, k + 1), h3(i + 1, j, k + 1), f), lerp(h3(i, j + 1, k + 1), h3(i + 1, j + 1, k + 1), f), g), h); }

/**
 * mesh(f, lo, hi, h, {ao, lip}) → BufferGeometry with position, normal, uv(0), color(ao,cavity,0)
 * f(x,y,z) signed distance; sparse: only blocks near the surface are evaluated.
 */
export function mesh(f, lo, hi, h, { ao = 1, lip = 1.35, proj = 2, attr = null } = {}) {
  const nx = Math.ceil((hi[0] - lo[0]) / h) + 1, ny = Math.ceil((hi[1] - lo[1]) / h) + 1, nz = Math.ceil((hi[2] - lo[2]) / h) + 1;
  const F = new Float32Array(nx * ny * nz).fill(NaN); const B = 6; const sx = 1, sy = nx, sz = nx * ny;
  const bx = Math.ceil((nx - 1) / B), by = Math.ceil((ny - 1) / B), bz = Math.ceil((nz - 1) / B); const rad = B * h * .5 * 1.7321 * lip + h; const act = [];
  for (let k = 0; k < bz; k++) for (let j = 0; j < by; j++) for (let i = 0; i < bx; i++) {
    const d = f(lo[0] + (i + .5) * B * h, lo[1] + (j + .5) * B * h, lo[2] + (k + .5) * B * h);
    if (abs(d) < rad) { act.push(i, j, k); const x1 = min(i * B + B, nx - 1), y1 = min(j * B + B, ny - 1), z1 = min(k * B + B, nz - 1);
      for (let c = k * B; c <= z1; c++) for (let b = j * B; b <= y1; b++) for (let a = i * B; a <= x1; a++) { const q = a + b * sy + c * sz; if (F[q] !== F[q]) F[q] = f(lo[0] + a * h, lo[1] + b * h, lo[2] + c * h); } }
  }
  const P = [], vi = new Int32Array(nx * ny * nz).fill(-1), cells = [];
  const ed = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]], off = [0, sx, sy, sx + sy, sz, sx + sz, sy + sz, sx + sy + sz]; const v = new Float64Array(8);
  for (let n = 0; n < act.length; n += 3) { const i0 = act[n] * B, j0 = act[n + 1] * B, k0 = act[n + 2] * B, i1 = min(i0 + B, nx - 1), j1 = min(j0 + B, ny - 1), k1 = min(k0 + B, nz - 1);
    for (let k = k0; k < k1; k++) for (let j = j0; j < j1; j++) for (let i = i0; i < i1; i++) {
      const q = i + j * sy + k * sz; let m = 0; for (let c = 0; c < 8; c++) { v[c] = F[q + off[c]]; if (v[c] < 0) m |= 1 << c; } if (m === 0 || m === 255) continue;
      let X = 0, Y = 0, Z = 0, w = 0; for (const [a, b] of ed) { if ((v[a] < 0) === (v[b] < 0)) continue; const t = v[a] / (v[a] - v[b]); X += (a & 1) + ((b & 1) - (a & 1)) * t; Y += (a >> 1 & 1) + ((b >> 1 & 1) - (a >> 1 & 1)) * t; Z += (a >> 2) + ((b >> 2) - (a >> 2)) * t; w++; }
      vi[q] = P.length / 3; P.push(lo[0] + (i + X / w) * h, lo[1] + (j + Y / w) * h, lo[2] + (k + Z / w) * h); cells.push(i, j, k);
    } }
  const I = []; const quad = (a, b, c, d, flip) => { if (a < 0 || b < 0 || c < 0 || d < 0) return; flip ? I.push(a, c, b, b, c, d) : I.push(a, b, c, b, d, c); };
  for (let n = 0; n < cells.length; n += 3) { const i = cells[n], j = cells[n + 1], k = cells[n + 2], q = i + j * sy + k * sz, s = F[q] < 0;
    if (j > 0 && k > 0 && s !== (F[q + sx] < 0)) quad(vi[q - sy - sz], vi[q - sz], vi[q - sy], vi[q], !s);
    if (i > 0 && k > 0 && s !== (F[q + sy] < 0)) quad(vi[q - sx - sz], vi[q - sz], vi[q - sx], vi[q], s);
    if (i > 0 && j > 0 && s !== (F[q + sz] < 0)) quad(vi[q - sx - sy], vi[q - sy], vi[q - sx], vi[q], !s); }
  const N = P.length / 3, pos = new Float32Array(P), nor = new Float32Array(P.length), col = new Float32Array(P.length), e = h * .55; const at = attr ? new Float32Array(N) : null;
  for (let n = 0; n < N; n++) { let x = pos[n * 3], y = pos[n * 3 + 1], z = pos[n * 3 + 2], gx, gy, gz;
    for (let it = 0; it <= proj; it++) { gx = f(x + e, y, z) - f(x - e, y, z); gy = f(x, y + e, z) - f(x, y - e, z); gz = f(x, y, z + e) - f(x, y, z - e); const gl = hypot(gx, gy, gz) || 1; const G = max(gl / (2 * e), .3); gx /= gl; gy /= gl; gz /= gl; if (it < proj) { const d = clamp(f(x, y, z) / G, -h * .5, h * .5); x -= gx * d; y -= gy * d; z -= gz * d; } }
    pos[n * 3] = x; pos[n * 3 + 1] = y; pos[n * 3 + 2] = z; nor[n * 3] = gx; nor[n * 3 + 1] = gy; nor[n * 3 + 2] = gz;
    let o = 0, w = 1; for (let k = 1; k <= 5; k++) { const r = ao * .10 * k * k * .5; o += w * max(0, r - f(x + gx * r, y + gy * r, z + gz * r)) / r; w *= .72; } col[n * 3] = clamp(1 - o * .42, .06, 1);
    const c = h * 2.5; col[n * 3 + 1] = clamp(.5 + (c - f(x + gx * c, y + gy * c, z + gz * c)) / c * -.9 - (-c - f(x - gx * c, y - gy * c, z - gz * c)) / c * .9, 0, 1); col[n * 3 + 2] = at ? attr(x, y, z) : 0; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(N * 2), 2)); g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(I), 1)); return g;
}

// ---- parametric sculpt helpers ---------------------------------------------------------------------------
const V = (a) => new THREE.Vector3(a[0], a[1], a[2]);
/**
 * lock(): carved tapered lock / flame tongue. pts = [[x,y,z],...] control points, w(t) half width, th(t) half thickness,
 * nrm = reference normal of the flat side (Vector3 or fn(t,p)). uv = (across -1..1 → 0..1, along). color.r = AO, color.b = along.
 */
export function lock(pts, w, th, nrm, { seg = 40, ring = 14, ridge = .16, ridges = 3, closed = false } = {}) {
  const cv = new THREE.CatmullRomCurve3(pts.map(V), closed, 'centripetal'); const pos = [], uv = [], col = [], idx = [], T = new THREE.Vector3(), N = new THREE.Vector3(), B = new THREE.Vector3(), p = new THREE.Vector3();
  for (let i = 0; i <= seg; i++) { const t = i / seg; cv.getPointAt(t, p); cv.getTangentAt(t, T); N.copy(typeof nrm === 'function' ? nrm(t, p) : nrm); B.crossVectors(T, N).normalize(); N.crossVectors(B, T).normalize(); const W = w(t), H = th(t);
    for (let j = 0; j <= ring; j++) { const a = j / ring * 2 * PI, c = cos(a), s = sin(a); const rr = 1 - ridge * (.5 + .5 * cos(c * PI * ridges)) * abs(s); const X = c * W, Y = sign(s) * pow(abs(s), .8) * H * rr; pos.push(p.x + B.x * X + N.x * Y, p.y + B.y * X + N.y * Y, p.z + B.z * X + N.z * Y); uv.push(j / ring, t); col.push(.55 + .45 * abs(s) * rr, .5, t); } }
  for (let i = 0; i < seg; i++) for (let j = 0; j < ring; j++) { const a = i * (ring + 1) + j, b = a + ring + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals(); weldRing(g, seg, ring); return g;
}
function weldRing(g, seg, ring) { const n = g.attributes.normal; for (let i = 0; i <= seg; i++) { const a = i * (ring + 1), b = a + ring; const x = n.getX(a) + n.getX(b), y = n.getY(a) + n.getY(b), z = n.getZ(a) + n.getZ(b), l = hypot(x, y, z) || 1; n.setXYZ(a, x / l, y / l, z / l); n.setXYZ(b, x / l, y / l, z / l); } }

/** lathe(profile [[r,y],...]) around Y with smooth/sharp handled by duplicates; elliptical via sx,sz */
export function lathe(prof, seg = 96, { sx = 1, sz = 1, a0 = 0, a1 = 2 * PI } = {}) {
  const P = prof.map(q => new THREE.Vector2(q[0], q[1])); const g = new THREE.LatheGeometry(P, seg, a0, a1 - a0); g.scale(sx, 1, sz); g.computeVertexNormals(); return paint(g);
}
export function paint(g, ao = 1, b = 0) { const n = g.attributes.position.count, c = new Float32Array(n * 3); for (let i = 0; i < n; i++) { c[i * 3] = ao; c[i * 3 + 1] = .5; c[i * 3 + 2] = b; } g.setAttribute('color', new THREE.BufferAttribute(c, 3)); if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2)); return g; }

/** merge geometries (position, normal, uv, color) */
export function merge(list) {
  let nv = 0, ni = 0; for (const g of list) { nv += g.attributes.position.count; ni += g.index ? g.index.count : g.attributes.position.count; }
  const P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), U = new Float32Array(nv * 2), C = new Float32Array(nv * 3).fill(1), I = new Uint32Array(ni); let a = 0, b = 0;
  for (const g of list) { const n = g.attributes.position.count; P.set(g.attributes.position.array, a * 3); N.set(g.attributes.normal.array, a * 3); if (g.attributes.uv) U.set(g.attributes.uv.array, a * 2); if (g.attributes.color) C.set(g.attributes.color.array, a * 3);
    if (g.index) { const s = g.index.array; for (let i = 0; i < s.length; i++) I[b + i] = s[i] + a; b += s.length; } else { for (let i = 0; i < n; i++) I[b + i] = a + i; b += n; } a += n; }
  const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.BufferAttribute(P, 3)); o.setAttribute('normal', new THREE.BufferAttribute(N, 3)); o.setAttribute('uv', new THREE.BufferAttribute(U, 2)); o.setAttribute('color', new THREE.BufferAttribute(C, 3)); o.setIndex(new THREE.BufferAttribute(I, 1)); return o;
}
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler();
export const xf = (g, p = [0, 0, 0], r = [0, 0, 0], s = 1) => { const S = Array.isArray(s) ? s : [s, s, s]; _m.compose(V(p), _q.setFromEuler(_e.set(r[0], r[1], r[2])), V(S)); const o = g.clone(); o.applyMatrix4(_m); if (_m.determinant() < 0) { const I = o.index.array; for (let i = 0; i < I.length; i += 3) { const t = I[i]; I[i] = I[i + 1]; I[i + 1] = t; } } return o; };
export const mirrorX = (g) => xf(g, [0, 0, 0], [0, 0, 0], [-1, 1, 1]);
