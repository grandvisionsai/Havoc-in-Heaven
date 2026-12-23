// Breathing players: bamboo flute, erhu, and sections of strings / horns / singers. Every player has an own pitch drift,
// vibrato, entry time and seat on the stage, so a section never moves like one oscillator bank.
//   notes: [{t, d, m, v, from, slide, grace:[semis], vib, dim, cres, att, rel, detach}] – seconds relative to the phrase start
import { SR, TAU, F, rng, mtof, clamp, lerp, smooth, biquad, fadeEnds, normR, SIN, sweepLP, pink } from './dsp.js';

const CR = 32;                                                         // control block (1.5 kHz)
const cache = new Map();
const memo = (key, fn) => { let v = cache.get(key); if (!v) cache.set(key, v = fn()); return v; };

/** pitch (midi), level, note age and vibrato depth of a legato line at control rate */
function track(notes, end, o) {
  const nc = Math.ceil(end * SR / CR) + 3, P = new Float32Array(nc), A = new Float32Array(nc), U = new Float32Array(nc), V = new Float32Array(nc), C = new Float32Array(nc), ns = notes.slice().sort((a, b) => a.t - b.t);
  let k = 0, lv = 0; const sm = 1 - Math.exp(-CR / (SR * .005));
  for (let c = 0; c < nc; c++) {
    const t = c * CR / SR; while (k + 1 < ns.length && ns[k + 1].t <= t) k++; const N = ns[k], Q = ns[k - 1], X = ns[k + 1], u = t - N.t;
    if (u < 0) { P[c] = N.from ?? N.m; continue; }
    const leg = Q && Q.t + Q.d > N.t - .015 && !N.detach, nleg = X && N.t + N.d > X.t - .015 && !X.detach; let m = N.m;
    if (N.from !== undefined) m = lerp(N.from, N.m, smooth(0, N.slide ?? .12, u)); else if (leg) m = lerp(Q.m, N.m, smooth(0, N.slide ?? o.slide, u)); else m -= o.scoop * Math.exp(-u / .028);
    if (N.grace) { const i = Math.floor(u / .055); if (i < N.grace.length) m = N.m + N.grace[i]; }
    const rel = N.rel ?? o.rel; let e = leg ? 1 - o.dip * Math.exp(-u / .035) : smooth(0, N.att ?? o.att, u); e *= 1 - o.swell + o.swell * smooth(0, .4, u);
    if (N.dim !== undefined) e *= lerp(1, N.dim, clamp(u / N.d, 0, 1)); if (N.cres !== undefined) e *= lerp(N.cres, 1, clamp(u / N.d, 0, 1)); if (!nleg) e *= 1 - smooth(N.d - rel * .35, N.d + rel * .65, u);
    let v = N.v ?? .85; if (leg) v = lerp(Q.v ?? .85, v, smooth(0, .05, u)); lv += (e * v - lv) * sm;
    P[c] = m; A[c] = lv; U[c] = u; V[c] = (N.vib ?? o.vd) * smooth(o.vdel, o.vdel + .35, u); C[c] = leg ? .3 * Math.exp(-u / .018) : Math.exp(-u / .024);
  }
  return { P, A, U, V, C };
}
const endOf = (ns, rel) => Math.max(...ns.map(n => n.t + n.d)) + rel + .06;

/** bamboo flute. kind 'dizi' = bright transverse flute, 'xiao' = dark, breathy end-blown flute */
export function flute(notes, { kind = 'dizi', seed = 1, breath = 1, vib } = {}) {
  return memo(`fl${kind}${seed}${breath}${vib}${JSON.stringify(notes)}`, () => {
    const x = kind === 'xiao', o = { slide: x ? .040 : .024, scoop: x ? .55 : .32, att: x ? .085 : .032, rel: x ? .22 : .09, dip: .20, swell: x ? .22 : .14, vd: vib ?? (x ? .16 : .20), vdel: x ? .28 : .16 };
    const end = endOf(notes, o.rel), T = track(notes, end, o), L = F(end), n = L.length, R = rng(seed * 7 + 3), H = x ? [1, .17, .12, .040, .020, .008] : [1, .42, .30, .13, .085, .05, .028, .014], nh = H.length, am = new Float32Array(nh);
    let ph = 0, vp = 0, jp = 0, ja = 0, inc = 0, a0 = 0, a1 = 0, no = 0, na = 0, g1 = 0, g2 = 0, l1 = 0, b1 = 0, l2 = 0, b2 = 0, hz = 0, ha = 0; const q1 = 1 / 11, q2 = 1 / 9;
    for (let i = 0; i < n; i++) {
      const c = i >> 5, r = i & 31;
      if (r === 0) {
        vp += TAU * (x ? 4.7 : 5.4) * (1 + .06 * Math.sin(c * .0021)) * CR / SR; jp = jp * .985 + (R() - .5) * .010; ja = ja * .98 + (R() - .5) * .024;
        const f = mtof(T.P[c] + T.V[c] * Math.sin(vp) + jp); inc = Math.round(f / SR * 4294967296); a0 = a1; a1 = Math.max(0, T.A[c] * (1 + T.V[c] * .62 * Math.sin(vp + .6) + ja)); const hi = clamp((T.P[c] - 74) / 24, 0, 1);
        for (let h = 0; h < nh; h++) am[h] = f * (h + 1) > 13000 ? 0 : H[h] * Math.pow(a1 + 1e-4, h * (x ? .42 : .24)) * (h ? 1 - .45 * hi : 1);
        no = T.C[c]; na = (x ? 2.7 : 1.35) * breath * (1 + 3.4 * no); ha = (x ? .030 : .017) * breath * (1 + 5 * no); g1 = Math.tan(Math.PI * Math.min(f, 8000) / SR); g2 = Math.tan(Math.PI * Math.min(2 * f, 12000) / SR);
      }
      ph = (ph + inc) >>> 0; let s = 0; for (let h = 0; h < nh; h++) s += am[h] * SIN[Math.imul(ph, h + 1) >>> 18]; s += no * .30 * SIN[Math.imul(ph, 2) >>> 18];        // the tone speaks through its octave first
      const w = R() * 2 - 1; let hp = (w - (g1 + q1) * b1 - l1) / (1 + g1 * (g1 + q1)), bp = g1 * hp + b1, lp = g1 * bp + l1; b1 = g1 * hp + bp; l1 = g1 * bp + lp; const n1 = bp * q1; hp = (w - (g2 + q2) * b2 - l2) / (1 + g2 * (g2 + q2)); bp = g2 * hp + b2; lp = g2 * bp + l2; b2 = g2 * hp + bp; l2 = g2 * bp + lp; hz += (w - hz) * .32;
      L[i] = (s + na * (n1 + .5 * bp * q2) + ha * (w - hz)) * (a0 + (a1 - a0) * r / 32);
    }
    biquad(L, 'hp', 170, .7); biquad(L, 'pk', 900, .8, 1.5); biquad(L, 'hs', 7000, .7, x ? -6 : -3); return normR(fadeEnds([L], .001, .03));
  });
}

const FORM = { ah: [[760, 170, 1], [1180, 200, .62], [2700, 330, .16], [3400, 400, .07]], oh: [[470, 130, 1], [820, 170, .55], [2600, 320, .07], [3300, 380, .03]], oo: [[340, 110, 1], [700, 150, .22], [2450, 300, .022], [3200, 380, .01]], mm: [[260, 110, 1], [900, 200, .06], [2200, 300, .008], [3200, 380, .003]] };
const KIND = {
  str: { n: 6, vr: 5.8, vd: .13, vdel: .14, scatter: .022, slide: .045, scoop: .10, att: .08, rel: .24, dip: .10, swell: .12, cents: 7 },
  horn: { n: 4, vr: 4.9, vd: .035, vdel: .35, scatter: .012, slide: .026, scoop: .42, att: .040, rel: .15, dip: .24, swell: .05, cents: 5 },
  choir: { n: 3, vr: 5.2, vd: .20, vdel: .28, scatter: .055, slide: .075, scoop: .35, att: .28, rel: .55, dip: .08, swell: .12, cents: 9 },
};
/** a section playing one line together → [L, R].  kind 'str' | 'horn' | 'choir' */
export function section(kind, notes, opt = {}) {
  return memo(`se${kind}${JSON.stringify(opt)}${JSON.stringify(notes)}`, () => {
    const o = { ...KIND[kind], spread: .8, pan: 0, bright: 1, seed: 1, trem: 0, vowel: 'ah', cut: 3200, ...Object.fromEntries(Object.entries(opt).filter(([, v]) => v !== undefined)) }, end = endOf(notes, o.rel + o.scatter), L = F(end), Rr = F(end), n = L.length, T = track(notes, end, o), nc = T.P.length, top = Math.max(...T.A) || 1;
    const V0 = FORM[Array.isArray(o.vowel) ? o.vowel[0] : o.vowel], V1 = FORM[Array.isArray(o.vowel) ? o.vowel[1] : o.vowel], male = notes[0].m < 57 ? .88 : 1;
    for (let j = 0; j < o.n; j++) {
      const R = rng(o.seed * 101 + j * 17 + notes[0].m), off = Math.round(R() * o.scatter * SR / CR), det = (o.n > 1 ? ((j + .5) / o.n * 2 - 1) : 0) * o.cents / 100 + (R() - .5) * .02, vr = o.vr * (.90 + .20 * R()), vd = .65 + .7 * R(), lev = .82 + .36 * R(), form = 1 + (R() - .5) * .07;
      const seat = clamp(o.pan + o.spread * (o.n > 1 ? ((j * 5 + 2) % o.n + .5) / o.n * 2 - 1 : 0), -1, 1), gl = Math.cos((seat + 1) * Math.PI / 4) * lev, gr = Math.sin((seat + 1) * Math.PI / 4) * lev; let vp = R() * TAU, dr = 0, ph = (R() * 4294967296) >>> 0, inc = 0, a0 = 0, a1 = 0, sp = R(), dt = 0, tp = R(), tr = 1;
      const f0 = mtof(Math.min(...notes.map(q => q.m))), nh = kind === 'str' ? 0 : Math.min(kind === 'horn' ? 34 : 26, Math.floor((kind === 'horn' ? 7500 : 4600) / f0)), am = new Float32Array(nh);
      for (let i = 0; i < n; i++) {
        const r = i & 31;
        if (r === 0) {
          const c = Math.max(0, (i >> 5) - off); vp += TAU * vr * CR / SR; dr = dr * .996 + (R() - .5) * .006; const m = T.P[Math.min(c, nc - 1)] + det + dr + T.V[c] * vd * Math.sin(vp), f = mtof(m); a0 = a1; let a = T.A[c];
          if (o.trem) { tp += o.trem * (.9 + .2 * R()) * CR / SR; tr = .42 + .58 * Math.pow(Math.abs(Math.sin(Math.PI * tp)), .8); a *= tr; }
          a1 = a; dt = f / SR; inc = Math.round(dt * 4294967296);
          if (kind === 'horn') { const u = a / top, blat = 1 + .55 * T.C[c], fc = (330 + 2300 * o.bright * Math.pow(u, 1.6)) * blat + .7 * f; for (let h = 0; h < nh; h++) { const fh = f * (h + 1), z = fh / fc, g = (fh - 520) / 300; am[h] = (1 + .7 * Math.exp(-g * g)) / (1 + z * z * Math.sqrt(z)) / Math.pow(h + 1, .30); } }
          else if (kind === 'choir') { const k = i / n; for (let h = 0; h < nh; h++) { const fh = f * (h + 1); let s = .018; for (let q = 0; q < 4; q++) { const F1 = lerp(V0[q][0], V1[q][0], k) * form * male, B = lerp(V0[q][1], V1[q][1], k) * 1.25, G = lerp(V0[q][2], V1[q][2], k), z = (fh - F1) / B; if (z < 3 && z > -3) s += G * Math.exp(-z * z); } am[h] = s / Math.pow(h + 1, .55); } if (nh) am[0] += .22; }
        }
        let s = 0; if (nh) { ph = (ph + inc) >>> 0; for (let h = 0; h < nh; h++) s += am[h] * SIN[Math.imul(ph, h + 1) >>> 18]; }
        else { sp += dt; if (sp >= 1) sp -= 1; s = 2 * sp - 1; if (sp < dt) { const q = sp / dt; s -= q + q - q * q - 1; } else if (sp > 1 - dt) { const q = (sp - 1) / dt; s -= q * q + q + q + 1; } }
        s *= a0 + (a1 - a0) * r / 32; L[i] += s * gl; Rr[i] += s * gr;
      }
    }
    const f1 = mtof(notes[0].m), lvl = (t) => T.A[Math.min(nc - 1, Math.floor(t * SR / CR))] / top;
    [L, Rr].forEach((x, s) => {
      if (kind === 'str') { const w = pink(n, 77 + s + o.seed); for (let i = 0; i < n; i++) x[i] += w[i] * .10 * T.A[i >> 5] * o.n * .3; sweepLP(x, (t) => o.cut * (.42 + .58 * lvl(t)), .7); biquad(x, 'pk', 290, 1.4, 2.5); biquad(x, 'pk', 520, 1.6, 1.8); biquad(x, 'pk', 1150, 1.2, 1.5); biquad(x, 'pk', 3000, 1, -2); biquad(x, 'hp', Math.max(32, f1 * .6), .7); }
      else if (kind === 'choir') { const w = pink(n, 91 + s + o.seed); biquad(w, 'bp', V0[1][0], .7); for (let i = 0; i < n; i++) x[i] += w[i] * T.A[i >> 5] * .34; biquad(x, 'hp', Math.max(60, f1 * .6), .7); }
      else { biquad(x, 'hp', Math.max(30, f1 * .55), .7); biquad(x, 'pk', 2600, .8, -1.5); }
    });
    return normR(fadeEnds([L, Rr], .001, .04));
  });
}
