// Low-level synthesis kernels. Everything is computed from maths into Float32Arrays – no recordings.
export const SR = 48000;
export const TAU = Math.PI * 2;
export const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);
export const clamp = (x, a, b) => x < a ? a : x > b ? b : x;
export const lerp = (a, b, k) => a + (b - a) * k;
export const smooth = (a, b, x) => { const k = clamp((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k); };
export const db = (x) => Math.pow(10, x / 20);

export function rng(seed) { let s = (seed * 2654435761) >>> 0 || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

/** piecewise curve through [[t,v],...]; mode 'lin' | 'exp' | 'smooth' */
export function curve(pts, mode = 'lin') {
  return (t) => {
    if (t <= pts[0][0]) return pts[0][1];
    for (let i = 1; i < pts.length; i++) if (t < pts[i][0]) {
      const [a, va] = pts[i - 1], [b, vb] = pts[i]; let k = (t - a) / (b - a);
      if (mode === 'smooth') k = k * k * (3 - 2 * k);
      return mode === 'exp' ? va * Math.pow(vb / va, k) : va + (vb - va) * k;
    }
    return pts[pts.length - 1][1];
  };
}

// ---------------- filters (in place) --------------------------------------------------------------------
export function biquad(x, type, f, q = .707, gdb = 0) {
  const w = TAU * f / SR, c = Math.cos(w), s = Math.sin(w), al = s / (2 * q), A = Math.pow(10, gdb / 40); let b0, b1, b2, a0, a1, a2;
  if (type === 'lp') { b0 = (1 - c) / 2; b1 = 1 - c; b2 = b0; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; }
  else if (type === 'hp') { b0 = (1 + c) / 2; b1 = -(1 + c); b2 = b0; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; }
  else if (type === 'bp') { b0 = al; b1 = 0; b2 = -al; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; }
  else if (type === 'pk') { b0 = 1 + al * A; b1 = -2 * c; b2 = 1 - al * A; a0 = 1 + al / A; a1 = -2 * c; a2 = 1 - al / A; }
  else if (type === 'hs') { const r = 2 * Math.sqrt(A) * al; b0 = A * ((A + 1) + (A - 1) * c + r); b1 = -2 * A * ((A - 1) + (A + 1) * c); b2 = A * ((A + 1) + (A - 1) * c - r); a0 = (A + 1) - (A - 1) * c + r; a1 = 2 * ((A - 1) - (A + 1) * c); a2 = (A + 1) - (A - 1) * c - r; }
  else if (type === 'ls') { const r = 2 * Math.sqrt(A) * al; b0 = A * ((A + 1) - (A - 1) * c + r); b1 = 2 * A * ((A - 1) - (A + 1) * c); b2 = A * ((A + 1) - (A - 1) * c - r); a0 = (A + 1) + (A - 1) * c + r; a1 = -2 * ((A - 1) + (A + 1) * c); a2 = (A + 1) + (A - 1) * c - r; }
  b0 /= a0; b1 /= a0; b2 /= a0; a1 /= a0; a2 /= a0; let z1 = 0, z2 = 0;
  for (let i = 0; i < x.length; i++) { const v = x[i], y = b0 * v + z1; z1 = b1 * v - a1 * y + z2; z2 = b2 * v - a2 * y; x[i] = y; }
  return x;
}
export function peakOf(...ch) { let p = 0; for (const x of ch) for (let i = 0; i < x.length; i++) { const a = Math.abs(x[i]); if (a > p) p = a; } return p; }
export function norm(ch, to = 1) { const p = peakOf(...ch) || 1; for (const x of ch) for (let i = 0; i < x.length; i++) x[i] *= to / p; return ch; }
export function fadeEnds(ch, a = .0005, b = .02) { const na = Math.floor(a * SR), nb = Math.floor(b * SR); for (const x of ch) { for (let i = 0; i < na; i++) x[i] *= i / na; const L = x.length; for (let i = 0; i < nb; i++) x[L - 1 - i] *= i / nb; } return ch; }
export const F = (sec) => new Float32Array(Math.max(8, Math.ceil(sec * SR)));

// ---------------- extended Karplus-Strong string ----------------------------------------------------------
/** f Hz, dur s, hits [{t,v}], pitch(t)→semitones, t60 s, a loop brightness .6-.99, pick position, exc brightness Hz */
export function ksString({ f, dur, hits = [{ t: 0, v: 1 }], pitch = null, t60 = 2, a = .92, pick = .13, excLP = 5000, noise = .5, seed = 1, damp = null }) {
  const out = F(dur), n = out.length, R = rng(seed);
  const size = 1 << Math.ceil(Math.log2(SR / (f * .55) + 16)), mask = size - 1, line = new Float32Array(size);
  const P0 = SR / f, exc = new Float32Array(n);
  // excitation: velocity-dependent smooth pulse + noise, comb-filtered by the pluck position
  for (const h of hits) {
    const st = Math.floor(h.t * SR), L = Math.floor(P0), e = new Float32Array(L + 8); let z = 0, z2 = 0; const lp = 1 - Math.exp(-TAU * Math.min(excLP * (.35 + .75 * h.v), 16000) / SR);
    for (let i = 0; i < L; i++) { const ph = i / L; const tri = ph < pick ? ph / pick : 1 - (ph - pick) / (1 - pick); const saw = (tri - .5) * 1.6; const nz = (R() * 2 - 1); const x = lerp(saw, nz, noise); z += (x - z) * lp; z2 += (z - z2) * lp; e[i] = z2; }
    const mean = e.reduce((s, x) => s + x, 0) / L, c = Math.max(1, Math.floor(P0 * pick));
    for (let i = 0; i < L; i++) { if (st + i < n) exc[st + i] += (e[i] - mean) * h.v; if (st + i + c < n) exc[st + i + c] -= (e[i] - mean) * h.v * .72; }
  }
  let w = 0, x1 = 0, dcx = 0, dcy = 0; let D = P0, g = 1, dm = 1;
  for (let i = 0; i < n; i++) {
    if ((i & 15) === 0) { const t = i / SR; const fr = pitch ? f * Math.pow(2, pitch(t) / 12) : f; D = SR / fr - (1 - a); dm = damp ? damp(t) : 1; g = Math.pow(10, -3 / (fr * t60 * dm)); }
    const rp = w - D, ip = Math.floor(rp), fr = rp - ip; // 3rd-order Lagrange read
    const ym = line[(ip - 1) & mask], y0 = line[ip & mask], y1 = line[(ip + 1) & mask], y2 = line[(ip + 2) & mask];
    const c0 = -fr * (fr - 1) * (fr - 2) / 6, c1 = (fr + 1) * (fr - 1) * (fr - 2) / 2, c2 = -(fr + 1) * fr * (fr - 2) / 2, c3 = (fr + 1) * fr * (fr - 1) / 6;
    const x = ym * c0 + y0 * c1 + y1 * c2 + y2 * c3; const y = (a * x + (1 - a) * x1) * g; x1 = x;
    const v = y + exc[i]; line[w & mask] = v; w++;
    const o = v - dcx + .995 * dcy; dcx = v; dcy = o; out[i] = o;
  }
  return out;
}

// ---------------- modal bank ----------------------------------------------------------------------------------
/** parts: [{f,a,t60,att,pan}] ; pitch(t) → ratio (shared) ; returns [L,R] */
export function modal({ dur, parts, pitch = null, seed = 3, pdepth = null }) {
  const L = F(dur), Rr = F(dur), n = L.length, R = rng(seed);
  let inc = null; if (pitch) { inc = new Float32Array(n); let v = 1, nv = pitch(0); for (let i = 0; i < n; i += 32) { v = nv; nv = pitch((i + 32) / SR); for (let k = 0; k < 32 && i + k < n; k++) inc[i + k] = v + (nv - v) * k / 32; } }
  for (const p of parts) {
    if (p.f > 20000) continue; const w = TAU * p.f / SR, r = Math.pow(10, -3 / (p.t60 * SR)); const att = Math.max(1, (p.att || .0004) * SR); const pan = (p.pan ?? (R() * 1.6 - .8)); const gl = Math.cos((pan + 1) * Math.PI / 4) * p.a, gr = Math.sin((pan + 1) * Math.PI / 4) * p.a; const ph0 = p.ph ?? R() * TAU;
    const len = Math.min(n, Math.ceil((p.t60 * 1.25 + (p.att || 0) * 4) * SR));
    if (!inc) { // rotating phasor
      const cr = Math.cos(w), ci = Math.sin(w); let x = Math.cos(ph0), y = Math.sin(ph0), e = 1, at = 0; const ak = 1 / att;
      for (let i = 0; i < len; i++) { const nx = x * cr - y * ci; y = x * ci + y * cr; x = nx; e *= r; if (at < 1) at = Math.min(1, at + ak); const s = y * e * at * (at < 1 ? at : 1); L[i] += s * gl; Rr[i] += s * gr; if ((i & 4095) === 0) { const m = 1 / Math.hypot(x, y); x *= m; y *= m; } }
    } else { let ph = ph0, e = 1, at = 0; const ak = 1 / att; for (let i = 0; i < len; i++) { ph += w * inc[i]; e *= r; if (at < 1) at = Math.min(1, at + ak); const s = Math.sin(ph) * e * at * at; L[i] += s * gl; Rr[i] += s * gr; } }
  }
  return [L, Rr];
}

// ---------------- swept noise (state-variable band-pass) --------------------------------------------------------
/** f(t) Hz, q(t) or number, amp(t), pan(t) -1..1, corr 0..1 stereo correlation, tilt: extra low-pass mix */
export function sweptNoise({ dur, f, q = 1.2, amp, pan = null, corr = .5, seed = 5, low = 0, hp = 0 }) {
  const L = F(dur), Rr = F(dur), n = L.length, R = rng(seed); let l1 = 0, b1 = 0, l2 = 0, b2 = 0, g = 0, k = 1, A = 0, pl = .7, pr = .7, A0 = amp(0), ph1 = 0, ph2 = 0;
  for (let i = 0; i < n; i++) {
    if ((i & 31) === 0) { const t = i / SR; g = Math.tan(Math.PI * clamp(f(t), 20, 18000) / SR); k = 1 / (typeof q === 'function' ? q(t) : q); A = A0; A0 = amp(t + 32 / SR); const p = pan ? clamp(pan(t), -1, 1) : 0; pl = Math.cos((p + 1) * Math.PI / 4); pr = Math.sin((p + 1) * Math.PI / 4); }
    const am = A + (A0 - A) * (i & 31) / 32; const c = R() * 2 - 1, a = lerp(R() * 2 - 1, c, corr), b = lerp(R() * 2 - 1, c, corr); const d = 1 / (1 + g * (g + k));
    let hpv = (a - (g + k) * b1 - l1) * d, bp = g * hpv + b1, lp = g * bp + l1; b1 = g * hpv + bp; l1 = g * bp + lp; const o1 = bp * k + low * lp;
    hpv = (b - (g + k) * b2 - l2) * d; bp = g * hpv + b2; lp = g * bp + l2; b2 = g * hpv + bp; l2 = g * bp + lp; const o2 = bp * k + low * lp;
    L[i] = o1 * am * pl; Rr[i] = o2 * am * pr;
  }
  if (hp) { biquad(L, 'hp', hp); biquad(Rr, 'hp', hp); }
  return [L, Rr];
}

/** pink-ish noise */
export function pink(n, seed) { const R = rng(seed), x = new Float32Array(n); let b0 = 0, b1 = 0, b2 = 0; for (let i = 0; i < n; i++) { const w = R() * 2 - 1; b0 = .99765 * b0 + w * .0990460; b1 = .96300 * b1 + w * .2965164; b2 = .57000 * b2 + w * 1.0526913; x[i] = (b0 + b1 + b2 + w * .1848) * .22; } return x; }

export function add(dst, src, at = 0, g = 1) { const o = Math.floor(at * SR); const n = Math.min(src.length, dst.length - o); for (let i = Math.max(0, -o); i < n; i++) dst[o + i] += src[i] * g; return dst; }
export function drive(x, k) { const m = 1 / Math.tanh(k); for (let i = 0; i < x.length; i++) x[i] = Math.tanh(x[i] * k) * m; return x; }

// ---------------- impulse responses -------------------------------------------------------------------------------
/** Synthetic room: exponential multi-band diffuse tail with density build-up + discrete early reflections. */
export function impulse({ t60, dur, pre = .012, bright = 6000, lowMul = 1.25, early = 10, earlySpan = .07, seed = 9, diffuse = .03, tail = 1 }) {
  const out = []; const n = Math.ceil(dur * SR);
  for (let c = 0; c < 2; c++) {
    const R = rng(seed + c * 77); const y = new Float32Array(n); const bands = [[0, 250, t60 * lowMul, 1.1], [250, 1000, t60, 1], [1000, 3500, t60 * .78, .85], [3500, bright, t60 * .48, .62]];
    for (const [lo, hi, rt, g] of bands) { const x = new Float32Array(n); for (let i = 0; i < n; i++) x[i] = R() * 2 - 1; if (lo) biquad(x, 'hp', lo, .6); biquad(x, 'lp', hi, .6); const k = Math.pow(10, -3 / (rt * SR)); let e = 1; const p0 = Math.floor(pre * SR), dn = diffuse * SR; for (let i = 0; i < n; i++) { if (i < p0) { x[i] = 0; continue; } const u = (i - p0) / dn; e *= k; x[i] *= e * (u < 1 ? u * u * (3 - 2 * u) : 1); } for (let i = 0; i < n; i++) y[i] += x[i] * g * tail; }
    for (let k = 0; k < early; k++) { const t = pre * .5 + earlySpan * Math.pow((k + R()) / early, 1.3); const i = Math.floor(t * SR); const a = (R() < .5 ? -1 : 1) * (3.2 / (1 + k * .55)); if (i + 3 < n) { y[i] += a * .5; y[i + 1] += a * .35; y[i + 2] += a * .15; } }
    fadeEnds([y], 0, .1); out.push(y);
  }
  let e = 0; for (const y of out) for (const v of y) e += v * v; const k = Math.sqrt(2 / e); for (const y of out) for (let i = 0; i < n; i++) y[i] *= k; // unit energy
  return out;
}

// ---------------- v2 additions ---------------------------------------------------------------------------------------
/** big sine table for integer-phase additive voices (index = uint32 phase >>> 18) */
export const SIN = new Float32Array(16384); for (let i = 0; i < 16384; i++) SIN[i] = Math.sin(TAU * i / 16384);
/** scale so the loudest 60 ms window has RMS = to (both channels averaged) – makes sustained parts comparable by ear, not by peak */
export function normR(ch, to = .25) { const W = Math.round(.06 * SR), n = ch[0].length; let best = 0, acc = 0; for (let i = 0; i < n; i++) { for (const x of ch) { acc += x[i] * x[i]; if (i >= W) acc -= x[i - W] * x[i - W]; } if (acc > best) best = acc; } const k = to / Math.sqrt(best / (Math.min(W, n) * ch.length) + 1e-20); for (const x of ch) for (let i = 0; i < n; i++) x[i] *= k; return ch; }
/** instrument body: parallel resonances [Hz, Q, gain] excited by the string, added to the dry signal */
export function body(x, modes, dry = 1) { const n = x.length, y = new Float32Array(n); for (const [f, q, g] of modes) { const w = TAU * f / SR, al = Math.sin(w) / (2 * q), a0 = 1 + al, b = al / a0, a1 = -2 * Math.cos(w) / a0, a2 = (1 - al) / a0; let z1 = 0, z2 = 0; for (let i = 0; i < n; i++) { const v = x[i], o = b * v + z1; z1 = -a1 * o + z2; z2 = -b * v - a2 * o; y[i] += o * g; } } for (let i = 0; i < n; i++) x[i] = x[i] * dry + y[i]; return x; }
/** time-varying 2-pole low-pass; fc(t) in Hz read every 32 samples */
export function sweepLP(x, fc, q = .75) { let l = 0, b = 0, g = 0; const k = 1 / q; for (let i = 0; i < x.length; i++) { if ((i & 31) === 0) g = Math.tan(Math.PI * clamp(fc(i / SR), 30, 18000) / SR); const h = (x[i] - (g + k) * b - l) / (1 + g * (g + k)), bp = g * h + b, lp = g * bp + l; b = g * h + bp; l = g * bp + lp; x[i] = lp; } return x; }
/** sympathetic strings: an impulse response made of the open strings of a guzheng ringing in the room */
export function stringHalo(midis, { dur = 2.6, t60 = 2.2, seed = 3 } = {}) { const out = []; for (let c = 0; c < 2; c++) { const R = rng(seed + c * 31), y = F(dur); for (const m of midis) for (const [h, a] of [[1, 1], [2, .45], [3, .22]]) { const f = mtof(m) * h * (1 + (R() - .5) * .0016), w = TAU * f / SR, r = Math.pow(10, -3 / (t60 * (1 - (m - 50) * .009) / Math.sqrt(h) * SR)), ph = R() * TAU, g = a * (.6 + .8 * R()) / Math.sqrt(f / 200); let e = 1; for (let i = 0; i < y.length; i++) { y[i] += Math.sin(ph + w * i) * e * g * Math.min(1, i / 480); e *= r; } } out.push(fadeEnds([y], .001, .2)[0]); } let e = 0; for (const y of out) for (const v of y) e += v * v; const k = Math.sqrt(2 / e); for (const y of out) for (let i = 0; i < y.length; i++) y[i] *= k; return out; }