import * as THREE from 'three';
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const lin = (t, a, b) => clamp((t - a) / (b - a));
export const smooth = (t, a = 0, b = 1) => { const k = lin(t, a, b); return k * k * (3 - 2 * k); };
export const E = {
  lin: k => k, in2: k => k * k, out2: k => 1 - (1 - k) ** 2, io2: k => k < .5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2,
  in3: k => k ** 3, out3: k => 1 - (1 - k) ** 3, io3: k => k < .5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2,
  in5: k => k ** 5, out5: k => 1 - (1 - k) ** 5, io5: k => k < .5 ? 16 * k ** 5 : 1 - (-2 * k + 2) ** 5 / 2,
  outX: k => k >= 1 ? 1 : 1 - 2 ** (-10 * k), inX: k => k <= 0 ? 0 : 2 ** (10 * k - 10),
  back: k => 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2, sm: k => k * k * (3 - 2 * k), hold: k => 0,
};
/** keyframes: [[t, value, ease-into-this-key], …]; value = number | number[] */
export function kf(keys, t) {
  if (t <= keys[0][0]) return keys[0][1]; const n = keys.length; if (t >= keys[n - 1][0]) return keys[n - 1][1];
  let i = 1; while (t > keys[i][0]) i++; const a = keys[i - 1], b = keys[i]; const k = (E[b[2]] || E.sm)((t - a[0]) / (b[0] - a[0]));
  return Array.isArray(a[1]) ? a[1].map((x, j) => x + (b[1][j] - x) * k) : a[1] + (b[1] - a[1]) * k;
}
/** C1 Catmull-Rom through keys [[t,[x,y,z]],…] – for camera paths without stops */
export function spl(keys, t) {
  const n = keys.length; if (t <= keys[0][0]) return keys[0][1].slice(); if (t >= keys[n - 1][0]) return keys[n - 1][1].slice();
  let i = 1; while (t > keys[i][0]) i++; const p1 = keys[i - 1], p2 = keys[i], p0 = keys[i - 2] || p1, p3 = keys[i + 1] || p2; const h = p2[0] - p1[0], k = (t - p1[0]) / h, k2 = k * k, k3 = k2 * k;
  return p1[1].map((_, j) => { const m1 = p0 === p1 ? (p2[1][j] - p1[1][j]) : (p2[1][j] - p0[1][j]) / (p2[0] - p0[0]) * h, m2 = p3 === p2 ? (p2[1][j] - p1[1][j]) : (p3[1][j] - p1[1][j]) / (p3[0] - p1[0]) * h; return (2 * k3 - 3 * k2 + 1) * p1[1][j] + (k3 - 2 * k2 + k) * m1 + (-2 * k3 + 3 * k2) * p2[1][j] + (k3 - k2) * m2; });
}
const h1 = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
/** smooth 1-D noise, −1..1 */
export const n1 = (x, s = 0) => { const i = Math.floor(x), f = x - i, w = f * f * f * (f * (f * 6 - 15) + 10); return lerp(h1(i + s * 57.3), h1(i + 1 + s * 57.3), w) * 2 - 1; };
export const wob = (t, s = 0, f = 1) => n1(t * f, s) * .65 + n1(t * f * 2.3, s + 9) * .35;
/** decaying hit envelope */
export const hit = (t, t0, decay = 6) => t < t0 ? 0 : Math.exp(-(t - t0) * decay);
export const bump = (t, a, b, c, d) => smooth(t, a, b) * (1 - smooth(t, c, d));
export const arr = (v) => [v.x, v.y, v.z];
