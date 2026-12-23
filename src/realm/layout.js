// Composition of the Heavenly Realm: where water, mountain masses, gardens and islands lie. −Z = toward the sun.
//
//                       far ranges
//            HF_W   ( HERO MOUNTAIN + palace )   HF_E
//                 \____ mirror lake ____/
//        W2   W1        winding river        E1   E2
//     W3    terraces, orchards  |  orchards, terraces    E3
//                    ( sacred lake + plaza )
//                S_W                       S_E
import { clamp, lerp, sstep, n2, fbm2, ridge2 } from './util.js';

export const WATER = -3000, LAKE_R = 1550, PLAZA_R = 560;
export const HERO = { x: 520, z: -10000, r: 1400, h: 3100, hm: 1700, ry: 0 }; // hm = height of the terraced massif that carries the palace
/** Free corridor for the low flight (≥120 m clear on every side), centre line of a Catmull-Rom spline. */
export const REALM_FLIGHT = [[-430, -1880, -700], [-150, -2420, -1500], [250, -2700, -2150], [700, -2745, -2850], [820, -2690, -3500], [470, -2590, -4120], [40, -2420, -4700], [-130, -2170, -5300]];

// ---- tables for curves given as [[u, v], …] ---------------------------------------------------------------
const table = (pts, step = 20) => { // C1 Hermite through the points, sampled every `step`
  const a = pts[0][0], b = pts[pts.length - 1][0], n = Math.ceil(Math.abs(b - a) / step), out = new Float32Array(n + 1), s = b > a ? 1 : -1;
  for (let i = 0; i <= n; i++) { const u = a + s * i * step; let k = 1; while (k < pts.length - 1 && s * (u - pts[k][0]) > 0) k++; const p1 = pts[k - 1], p2 = pts[k], p0 = pts[k - 2] || p1, p3 = pts[k + 1] || p2, h = p2[0] - p1[0], t = clamp((u - p1[0]) / h), t2 = t * t, t3 = t2 * t; const m1 = p0 === p1 ? p2[1] - p1[1] : (p2[1] - p0[1]) / (p2[0] - p0[0]) * h, m2 = p3 === p2 ? p2[1] - p1[1] : (p3[1] - p1[1]) / (p3[0] - p1[0]) * h; out[i] = (2 * t3 - 3 * t2 + 1) * p1[1] + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * p2[1] + (t3 - t2) * m2; }
  return { a, b, s, n, step, out, at(u) { const q = clamp((u - a) * s / step, 0, n - 1e-3), i = Math.floor(q); return lerp(out[i], out[i + 1], q - i); }, over(u) { return Math.max((a - u) * s, (u - b) * s, 0); }, slope(u) { const q = clamp((u - a) * s / step, 0, n - 1e-3), i = Math.floor(q); return (out[i + 1] - out[i]) / (step * s); } };
};
// rivers: axis 'z' → x = f(z); axis 'x' → z = f(x)
export const RIVERS = [
  { ax: 'z', c: table([[-1100, -20], [-1700, 90], [-2300, 380], [-2950, 760], [-3550, 830], [-4150, 460], [-4750, 20], [-5350, -150], [-5900, -40], [-6500, 120]]), w: table([[-1100, 190], [-2000, 125], [-3300, 150], [-4600, 185], [-5600, 250], [-6500, 420]]) },
  { ax: 'x', c: table([[-1000, -250], [-1800, -640], [-2600, -560], [-3300, -40], [-4000, 260], [-4900, -40], [-5700, -640], [-7200, -900]]), w: table([[-1000, 130], [-2200, 78], [-4000, 105], [-7200, 160]]) },
  { ax: 'x', c: table([[1000, 250], [1800, 560], [2600, 380], [3300, -140], [4100, -60], [4900, 480], [5800, 760], [7200, 500]]), w: table([[1000, 130], [2200, 80], [4200, 105], [7200, 150]]) },
  { ax: 'z', c: table([[1100, 60], [1900, -220], [2700, 40], [3500, 330], [4500, -60], [6500, 200]]), w: table([[1100, 150], [2200, 95], [6500, 170]]) },
];
export const LAKES = [[260, -7320, 1850, 1270], [-3560, -1360, 640, 370], [-2560, 1080, 430, 300], [3250, 1240, 560, 380], [2700, -1500, 330, 210], [3850, -7650, 1000, 480], [-4300, -7700, 1000, 460], [-4700, -2700, 380, 260], [4900, -3000, 420, 260], [560, -3115, 130, 110], [-560, -4590, 150, 120]];

/** signed distance to water (positive on land) */
export function shore(x, z) {
  const r = Math.hypot(x, z); let d = r - LAKE_R - 120 * (n2(x / 900 + 31, z / 900) - .5) * 2;
  for (let i = 0; i < 4; i++) { const R = RIVERS[i], u = R.ax === 'z' ? z : x, v = R.ax === 'z' ? x : z; const o = R.c.over(u); if (o > 1600) continue; const dv = Math.abs(v - R.c.at(u)); if (dv > 3000) continue; const sl = R.c.slope(u), q = Math.hypot(dv / Math.sqrt(1 + sl * sl), o) - R.w.at(u); if (q < d) d = q; else if (q < d + 90) { const h = 1 - (q - d) / 90; d -= h * h * 22; } }
  for (const L of LAKES) { const ex = (x - L[0]) / L[2], ez = (z - L[1]) / L[3], k = Math.hypot(ex, ez); if (k > 5) continue; const q = (k - 1) * Math.min(L[2], L[3]) * lerp(1, k > .001 ? Math.hypot(ex * L[2], ez * L[3]) / (k * Math.min(L[2], L[3])) : 1, .7); if (q < d) d = q; }
  return d + 44 * (n2(x / 330 + 7, z / 330 + 9) - .5) + 16 * (n2(x / 95, z / 95 + 4) - .5);
}

// ---- mountain masses: curved spines [x, z, height] with a forested skirt --------------------------------------
export const SPINES = [
  { id: 'E1', near: 1, w: 780, p: [[1900, -2250, 560], [2120, -2800, 1020], [2260, -3420, 1500], [2080, -4120, 1260], [1900, -4760, 780]] },
  { id: 'W1', near: 1, w: 820, p: [[-1300, -3300, 620], [-1480, -3900, 1080], [-1420, -4600, 1560], [-1720, -5300, 1240], [-2150, -5900, 760]] },
  { id: 'E2', w: 1150, p: [[3500, -3900, 900], [3980, -4700, 1500], [3900, -5600, 1680], [3350, -6400, 1080]] },
  { id: 'W2', w: 1200, p: [[-3300, -3800, 860], [-3900, -4500, 1480], [-4100, -5400, 1720], [-3700, -6400, 1120]] },
  { id: 'HW', w: 1000, p: [[-1950, -9300, 1000], [-2700, -9700, 1550], [-3700, -9900, 1300], [-4700, -9700, 900]] },
  { id: 'HE', w: 1000, p: [[2700, -9250, 1050], [3400, -9650, 1480], [4300, -9850, 1250], [5200, -9600, 900]] },
  { id: 'E3', w: 1500, p: [[6100, -1500, 900], [6700, -2700, 1500], [7100, -4200, 1800], [6700, -5900, 1500], [6100, -7300, 1000]] },
  { id: 'W3', w: 1500, p: [[-6300, -1900, 950], [-7000, -3100, 1650], [-7300, -4600, 1800], [-6900, -6200, 1400], [-6200, -7600, 950]] },
  { id: 'SW', w: 1000, p: [[-2500, 2500, 640], [-3300, 3100, 1040], [-4300, 3500, 860]] },
  { id: 'SE', w: 1000, p: [[2400, 2600, 700], [3300, 3000, 1120], [4500, 3100, 900]] },
  { id: 'W4', w: 1200, p: [[-6100, 700, 760], [-6700, 1700, 1200], [-6500, 3000, 900]] },
  { id: 'E4', w: 1200, p: [[6500, 1300, 800], [7000, 2400, 1150], [6500, 3700, 850]] },
];
for (const s of SPINES) { s.x0 = Math.min(...s.p.map(q => q[0])) - s.w * 1.7; s.x1 = Math.max(...s.p.map(q => q[0])) + s.w * 1.7; s.z0 = Math.min(...s.p.map(q => q[1])) - s.w * 1.7; s.z1 = Math.max(...s.p.map(q => q[1])) + s.w * 1.7; }
const pseg = { d: 0, h: 0 };
function spineAt(s, x, z) { let bd = 1e9, bh = 0; const P = s.p; for (let i = 1; i < P.length; i++) { const a = P[i - 1], b = P[i], ax = b[0] - a[0], az = b[1] - a[1], t = clamp(((x - a[0]) * ax + (z - a[1]) * az) / (ax * ax + az * az)); const dx = x - a[0] - ax * t, dz = z - a[1] - az * t, d = dx * dx + dz * dz; if (d < bd) { bd = d; bh = a[2] + (b[2] - a[2]) * t; } } pseg.d = Math.sqrt(bd); pseg.h = bh; return pseg; }

// ---- gardens: [x, z, rx, rz] ellipses; terraces also carry the height of their hill ------------------------------
export const TERR = [[-2500, -1950, 780, 620, 250], [-4500, -900, 760, 560, 270], [-3750, 900, 700, 480, 230], [2650, -650, 720, 440, 240], [4100, -1450, 780, 620, 290], [4350, 1500, 760, 560, 240], [-2700, -7250, 700, 480, 230], [2550, -7650, 620, 420, 220], [-1450, 2500, 620, 460, 190], [1500, 2350, 560, 420, 190]];
export const ORCH = [[-1150, -1500, 760, 420], [900, -1650, 640, 420], [-350, -2650, 560, 560], [1350, -2450, 330, 420], [150, -3500, 380, 560], [1260, -3900, 380, 460], [-700, -4300, 420, 420], [620, -5000, 480, 460], [-950, -5700, 520, 420], [900, -5900, 560, 360], [-1950, 300, 460, 760], [2050, 0, 420, 620], [-3200, 380, 620, 330], [-3000, -1950, 420, 420], [3400, 700, 720, 300], [3500, -900, 480, 420], [-1300, 1900, 620, 360], [1400, 1750, 640, 360], [-4300, -1900, 560, 460], [-1750, -7300, 520, 460], [1950, -7300, 560, 420], [-5300, 300, 520, 420], [5300, -300, 560, 420], [4300, -2300, 420, 420]];
const ell = (L, x, z) => { let m = -9; for (const e of L) { const a = (x - e[0]) / e[2], b = (z - e[1]) / e[3], q = a * a + b * b; if (q < 4) { const k = 1 - Math.sqrt(q); if (k > m) m = k; } } return m; };
export const orchardAt = (x, z) => { const m = ell(ORCH, x, z); return m < -1 ? 0 : sstep(.02, .16, m * .9 + (n2(x / 260 + 77, z / 260 + 77) - .5) * .9 + (n2(x / 88 + 5, z / 88) - .5) * .35 + .06); };

/** height of the land; out = { d: distance to water, ter: terrace 0…1, orch: orchard 0…1, mass: 0…1 inside a mountain mass } */
export function ground(x, z, out) {
  const d = shore(x, z); let h, ter = 0, orch = 0, mass = 0;
  if (d < 0) h = WATER - Math.min(46, -d * .30);
  else {
    const far = sstep(9500, 24000, Math.hypot(x, z + 2500)), m = sstep(30, 700, d); const f3 = fbm2(x / 1100 + 4, z / 1100 - 8, 5);
    h = Math.min(d * .30, 5) + Math.min(d * .075, 26) + m * (190 * f3 * f3 * 1.5 + 44 * (fbm2(x / 330, z / 330, 3) - .4));
    let sk = 0; for (const s of SPINES) { if (x < s.x0 || x > s.x1 || z < s.z0 || z > s.z1) continue; const q = spineAt(s, x, z), w = s.w * (1.02 + .75 * (n2(x / 700 + 3, z / 700 + 8) - .5)); if (q.d > w) continue; const k = 1 - q.d / w; const e = k * k * (3 - 2 * k); sk = Math.max(sk, e * (.30 * q.h) * (.62 + .76 * ridge2(x / 620 + 5, z / 620, 4))); if (e > mass) mass = e; }
    { const q = Math.hypot(x - HERO.x, (z - HERO.z) * .92) / (HERO.r * 1.75); if (q < 1) { const e = sstep(0, 1, 1 - q); sk = Math.max(sk, e * 560 * (.7 + .6 * ridge2(x / 700 + 5, z / 700, 4))); mass = Math.max(mass, e); } }
    h += sk * sstep(10, 330, d) + far * 900 * ridge2(x / 3100 + 11, z / 3100 + 5, 5) * m;
    // terraced hills
    const tk = ell(TERR, x, z); if (tk > 0) { let hh = 0; for (const e of TERR) { const a = (x - e[0]) / e[2], b = (z - e[1]) / e[3], q = 1 - Math.sqrt(a * a + b * b); if (q > 0) hh = Math.max(hh, e[4] * Math.pow(q, 1.15) * (.72 + .56 * n2(x / 420 + 50, z / 420 + 9))); } h += hh * sstep(10, 200, d); ter = sstep(.02, .10, tk) * sstep(40, 90, d) * (1 - sstep(.30, .55, mass)); if (ter > 0) { const s = 17, q = h / s, f = q - Math.floor(q); h = lerp(h, (Math.floor(q) + sstep(.80, 1, f)) * s, ter); } }
    orch = orchardAt(x, z) * sstep(14, 44, d) * (1 - sstep(.24, .5, mass)) * (1 - ter);
    h = Math.max(h, Math.min(d * .30, 2)) + WATER;
  }
  if (out) { out.d = d; out.ter = ter; out.orch = orch; out.mass = mass; } return h;
}

// ---- small helpers for the flight -----------------------------------------------------------------------------------
export function flightAt(u, P = REALM_FLIGHT) { const n = P.length - 1, q = clamp(u) * n, i = Math.min(Math.floor(q), n - 1), t = q - i, a = P[Math.max(i - 1, 0)], b = P[i], c = P[i + 1], d = P[Math.min(i + 2, n)]; return b.map((_, k) => .5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - 3 * c[k] + d[k] - a[k]) * t * t * t)); }
export const FLIGHT_PTS = Array.from({ length: 97 }, (_, i) => flightAt(i / 96));
export const flightDistXZ = (x, z) => { let m = 1e18; for (const p of FLIGHT_PTS) { const a = p[0] - x, b = p[2] - z, q = a * a + b * b; if (q < m) m = q; } return Math.sqrt(m); };
