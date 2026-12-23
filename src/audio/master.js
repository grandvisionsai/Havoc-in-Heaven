// Mastering chain computed in place: tone → glue compression → loudness to target → look-ahead true-peak limiter.
import { SR, biquad, clamp } from './dsp.js';

function kWeight(x) { // ITU-R BS.1770 K-weighting at 48 kHz
  const y = x.slice(); let a1 = -1.69065929318241, a2 = .73248077421585, b0 = 1.53512485958697, b1 = -2.69169618940638, b2 = 1.19839281085285, z1 = 0, z2 = 0;
  for (let i = 0; i < y.length; i++) { const v = y[i], o = b0 * v + z1; z1 = b1 * v - a1 * o + z2; z2 = b2 * v - a2 * o; y[i] = o; }
  a1 = -1.99004745483398; a2 = .99007225036621; b0 = 1; b1 = -2; b2 = 1; z1 = z2 = 0;
  for (let i = 0; i < y.length; i++) { const v = y[i], o = b0 * v + z1; z1 = b1 * v - a1 * o + z2; z2 = b2 * v - a2 * o; y[i] = o; } return y;
}
export function lufs(L, R) {
  const a = kWeight(L), b = kWeight(R), blk = .4 * SR, hop = .1 * SR, ms = []; for (let s = 0; s + blk <= a.length; s += hop) { let e = 0; for (let i = s; i < s + blk; i++) e += a[i] * a[i] + b[i] * b[i]; ms.push(e / blk); }
  const l = (m) => -.691 + 10 * Math.log10(m + 1e-12), mean = (v) => v.reduce((s, x) => s + x, 0) / (v.length || 1); const g1 = ms.filter(m => l(m) > -70), th = l(mean(g1)) - 10; return l(mean(g1.filter(m => l(m) > th)));
}
// 4× oversampled peak with a short windowed-sinc
const OS = (() => { const t = []; for (let p = 0; p < 4; p++) { const h = []; for (let k = -7; k <= 8; k++) { const x = k - p / 4; const s = Math.abs(x) < 1e-9 ? 1 : Math.sin(Math.PI * x) / (Math.PI * x); h.push(s * (.5 + .5 * Math.cos(Math.PI * clamp(x / 8.5, -1, 1)))); } t.push(h); } return t; })();
export function peakTrack(L, R) { const n = L.length, P = new Float32Array(n); for (let i = 0; i < n; i++) { let m = Math.max(Math.abs(L[i]), Math.abs(R[i])); if (m > .35 && i > 8 && i < n - 9) for (let p = 1; p < 4; p++) { let a = 0, b = 0; const h = OS[p]; for (let k = 0; k < 16; k++) { a += L[i + k - 7] * h[k]; b += R[i + k - 7] * h[k]; } m = Math.max(m, Math.abs(a), Math.abs(b)); } P[i] = m; } return P; }

export function master(buf, { target = -14, ceiling = -1.2 } = {}) {
  const L = buf.getChannelData(0), R = buf.getChannelData(1), n = L.length;
  for (const x of [L, R]) { biquad(x, 'hp', 24, .707); biquad(x, 'ls', 55, .7, -1.5); biquad(x, 'pk', 300, .7, -1.5); biquad(x, 'pk', 2400, .6, 1.2); biquad(x, 'hs', 7500, .7, 4.5); }
  { let lo = 0, sl = 0; const k = 1 - Math.exp(-2 * Math.PI * 110 / SR); for (let i = 0; i < n; i++) { const s = (L[i] - R[i]) * .5, m = (L[i] + R[i]) * .5; sl += (s - sl) * k; L[i] = m + (s - sl); R[i] = m - (s - sl); } } // mono below ~110 Hz
  // glue compressor: 1.35:1 soft knee, 25 ms / 220 ms, RMS detector with a high-passed side-chain
  { const pre = 10 ** ((-17 - lufs(L, R)) / 20); for (let i = 0; i < n; i++) { L[i] *= pre; R[i] *= pre; } let e = 0, g = 0, lp = 0; const at = 1 - Math.exp(-1 / (.025 * SR)), re = 1 - Math.exp(-1 / (.22 * SR)), rm = 1 - Math.exp(-1 / (.012 * SR)); for (let i = 0; i < n; i++) { const m = (L[i] + R[i]) * .5; lp += (m - lp) * .012; const s = m - lp; e += (s * s - e) * rm; const d = 10 * Math.log10(e + 1e-9) + 16; const over = d > 4 ? d : d > -4 ? (d + 4) * (d + 4) / 16 : 0; const want = -over * (1 - 1 / 1.35); g += (want - g) * (want < g ? at : re); const k = 10 ** (g / 20); L[i] *= k; R[i] *= k; } }
  const dry = [L.slice(), R.slice()]; let gain = 10 ** ((target - lufs(L, R)) / 20), out, red = 0; const c = 10 ** (ceiling / 20);
  for (let pass = 0; pass < 4; pass++) {
    for (let i = 0; i < n; i++) { for (const [x, d] of [[L, dry[0]], [R, dry[1]]]) { const v = d[i] * gain, a = Math.abs(v); x[i] = a > .7 ? Math.sign(v) * (.7 + .75 * Math.tanh((a - .7) / .75)) : v; } } // gentle saturation of the very top
    // look-ahead limiter: 2.5 ms window minimum, smoothed, 90 ms release
    const P = peakTrack(L, R), W = Math.round(.0025 * SR), need = new Float32Array(n).fill(1); for (let i = 0; i < n; i++) if (P[i] > c) need[i] = c / P[i];
    const mn = new Float32Array(n), dq = new Int32Array(n); let h = 0, t = 0; for (let i = 0; i < n + W; i++) { if (i < n) { while (t > h && need[dq[t - 1]] >= need[i]) t--; dq[t++] = i; } const o = i - W; if (o >= 0) { while (dq[h] < o - W) h++; mn[o] = need[dq[h]]; } }
    const rel = 1 - Math.exp(-1 / (.09 * SR)); let r = 1; for (let i = 0; i < n; i++) { r = mn[i] < r ? mn[i] : r + (mn[i] - r) * rel; mn[i] = Math.min(r, mn[i]); } // instant attack inside the look-ahead window …
    const sm = new Float32Array(n); let acc = 0; for (let i = 0; i < n + W; i++) { acc += i < n ? mn[i] : 1; if (i > 2 * W) acc -= mn[i - 2 * W - 1]; else if (i <= 2 * W) { } const o = i - W; if (o >= 0) sm[o] = acc / Math.min(i + 1, 2 * W + 1); } // … then box-smoothed so gain never steps
    red = 0; for (let i = 0; i < n; i++) { const g = Math.min(sm[i], 1); L[i] *= g; R[i] *= g; red = Math.min(red, 20 * Math.log10(g)); }
    out = lufs(L, R); if (Math.abs(out - target) < .1) break; gain *= 10 ** ((target - out) / 20);
  }
  const P = peakTrack(L, R); let tp = 0; for (const v of P) if (v > tp) tp = v; if (tp > c) { const k = c / tp; for (let i = 0; i < n; i++) { L[i] *= k; R[i] *= k; } tp = c; }
  return { lufs: +out.toFixed(2), truePeakDb: +(20 * Math.log10(tp)).toFixed(2), maxLimiterDb: +red.toFixed(1), gainDb: +(20 * Math.log10(gain)).toFixed(1) };
}
