// Small deterministic toolbox for the realm module: RNG, noise, geometry building.
import * as THREE from 'three';

export const rng = (s) => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const lerp = (a, b, k) => a + (b - a) * k;
export const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };

const P = new Uint8Array(512), V = new Float32Array(256); { const r = rng(9241); const p = [...Array(256).keys()]; for (let i = 255; i > 0; i--) { const j = Math.floor(r() * (i + 1));[p[i], p[j]] = [p[j], p[i]]; } for (let i = 0; i < 512; i++) P[i] = p[i & 255]; for (let i = 0; i < 256; i++) V[i] = r(); }
const q5 = (t) => t * t * t * (t * (t * 6 - 15) + 10);
export function n2(x, y) { const X = Math.floor(x), Y = Math.floor(y), u = q5(x - X), v = q5(y - Y), a = X & 255, b = (X + 1) & 255, c = Y & 255, d = (Y + 1) & 255; const A = P[a], B = P[b]; const p0 = V[P[A + c]], p1 = V[P[B + c]], p2 = V[P[A + d]], p3 = V[P[B + d]]; return lerp(lerp(p0, p1, u), lerp(p2, p3, u), v); }
export function n3(x, y, z) { const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z), u = q5(x - X), v = q5(y - Y), w = q5(z - Z), a = P[X & 255], b = P[(X + 1) & 255], c = Y & 255, d = (Y + 1) & 255, e = Z & 255, f = (Z + 1) & 255; const ac = P[a + c], bc = P[b + c], ad = P[a + d], bd = P[b + d];
  return lerp(lerp(lerp(V[P[ac + e]], V[P[bc + e]], u), lerp(V[P[ad + e]], V[P[bd + e]], u), v), lerp(lerp(V[P[ac + f]], V[P[bc + f]], u), lerp(V[P[ad + f]], V[P[bd + f]], u), v), w); }
export const fbm2 = (x, y, o) => { let a = .5, s = 0, n = 0; for (let i = 0; i < o; i++) { s += a * n2(x, y); n += a; const t = 1.6 * x + 1.2 * y + 7.3; y = -1.2 * x + 1.6 * y + 3.1; x = t; a *= .5; } return s / n; };
export const ridge2 = (x, y, o) => { let a = .5, s = 0, n = 0; for (let i = 0; i < o; i++) { const v = 1 - Math.abs(2 * n2(x, y) - 1); s += a * v * v; n += a; const t = 1.6 * x + 1.2 * y + 7.3; y = -1.2 * x + 1.6 * y + 3.1; x = t; a *= .5; } return s / n; };
export const fbm3 = (x, y, z, o) => { let a = .5, s = 0, n = 0; for (let i = 0; i < o; i++) { s += a * n3(x, y, z); n += a; x = x * 2.03 + 17.1; y = y * 2.03 + 3.7; z = z * 2.03 + 9.2; a *= .5; } return s / n; };

/** Merge indexed/non-indexed geometries. Each entry: [geometry, matrix|null, partId]. Produces position, normal, uv, part. */
export function merge(list) {
  let nv = 0, ni = 0; for (const [g] of list) { nv += g.attributes.position.count; ni += g.index ? g.index.count : g.attributes.position.count; }
  const pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), part = new Float32Array(nv), idx = new Uint32Array(ni); let v = 0, k = 0; const p = new THREE.Vector3(), nm = new THREE.Matrix3();
  for (const [g, m, id] of list) {
    const P0 = g.attributes.position, N0 = g.attributes.normal, U0 = g.attributes.uv, S0 = g.attributes.part; if (m) nm.getNormalMatrix(m); const c = P0.count;
    for (let i = 0; i < c; i++) { p.fromBufferAttribute(P0, i); if (m) p.applyMatrix4(m); pos.set([p.x, p.y, p.z], (v + i) * 3); p.fromBufferAttribute(N0, i); if (m) p.applyMatrix3(nm).normalize(); nor.set([p.x, p.y, p.z], (v + i) * 3); if (U0) { uv[(v + i) * 2] = U0.getX(i); uv[(v + i) * 2 + 1] = U0.getY(i); } part[v + i] = id ?? (S0 ? S0.getX(i) : 0); }
    if (g.index) { const a = g.index.array; for (let i = 0; i < a.length; i++) idx[k++] = a[i] + v; } else for (let i = 0; i < c; i++) idx[k++] = i + v; v += c;
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setAttribute('part', new THREE.BufferAttribute(part, 1)); g.setIndex(new THREE.BufferAttribute(idx, 1)); return g;
}
export const T = (x = 0, y = 0, z = 0, ry = 0, sx = 1, sy = sx, sz = sx) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), ry), new THREE.Vector3(sx, sy, sz));

/** Grid surface from f(u,v) → [x,y,z]; computes smooth normals. */
export function surf(nu, nv, f, closeU = false) {
  const pos = [], uv = [], idx = []; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { pos.push(...f(i / nu, j / nv)); uv.push(i / nu, j / nv); }
  const w = nu + 1; for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * w + i, b = a + 1, c = a + w, d = c + 1; idx.push(a, c, b, b, c, d); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
  if (closeU) { const n = g.attributes.normal; for (let j = 0; j <= nv; j++) { const a = j * w, b = a + nu; const x = n.getX(a) + n.getX(b), y = n.getY(a) + n.getY(b), z = n.getZ(a) + n.getZ(b), l = Math.hypot(x, y, z) || 1; n.setXYZ(a, x / l, y / l, z / l); n.setXYZ(b, x / l, y / l, z / l); } }
  return g;
}

/** Chinese hip roof with concave slope and lifted corners. half sizes W,D at eaves, ridge half length R. */
export function hipRoof(W, D, H, R, lift, nu = 8, nv = 5, fascia = .06) {
  const out = []; const side = (ax, az, W1, D1, R1) => surf(nu, nv + 1, (u, v0) => { const v = Math.min(1, v0 * (nv + 1) / nv), drop = v0 > .999 ? fascia * H : 0; const s = u * 2 - 1; const tx = s * R1, bx = s * W1; const x = lerp(tx, bx, v), z = lerp(0, D1, v); const y = H * Math.pow(1 - v, 1.65) + lift * Math.pow(Math.abs(s), 3.5) * v * v * v - drop; return [x * ax + z * az, y, -x * az + z * ax]; });
  out.push([side(1, 0, W, D, R), null, 0], [side(-1, 0, W, D, R), null, 0]);
  const end = (sg) => surf(nu, nv + 1, (u, v0) => { const v = Math.min(1, v0 * (nv + 1) / nv), drop = v0 > .999 ? fascia * H : 0; const s = u * 2 - 1; const z = lerp(0, s * D, v), x = lerp(R, W, v); const y = H * Math.pow(1 - v, 1.65) + lift * Math.pow(Math.abs(s), 3.5) * v * v * v - drop; return [sg * x, y, -sg * z]; });
  out.push([end(1), null, 0], [end(-1), null, 0]); return merge(out);
}
export const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
