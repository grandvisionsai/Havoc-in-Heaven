// Film time T <-> action time tau of the long-take film. One smooth curve: RATE = how fast the action plays at each moment of the story (tau).
export const TA = .42, TB = 60;
export const RATE = [
  // take 1: the thief
  [.42, 1], [2.9, 1], [3.6, .78], [4.6, .66], [5.4, .62], [6.6, .72], [7.6, .78], [9.6, .78], [10.0, .44], [10.46, .44], [10.75, .78], [12, .90],
  // take 2: the palace
  [12.4, .90], [12.9, .72], [14.4, .92], [15.6, .74], [16.6, .70], [18.6, .78], [19.3, .66], [19.9, .46], [20.7, .58], [22.2, .78], [23.3, .82], [23.7, .70], [24.3, .60], [24.7, .30], [25.2, .32], [25.7, .60], [26.8, .74], [27.5, .66], [27.9, .80], [28.4, .84], [28.75, .54], [29.0, .40], [29.3, .38], [29.5, .44],
  // take 3: the giant
  [29.8, .56], [30.4, .82], [33.2, .84], [34.6, .78], [35.5, .82], [36.1, .92], [38.5, .92], [39.2, .82], [40.1, .66], [40.7, .38], [41.8, .38], [42.7, .52], [43, .60],
  // take 4: up and down
  [43.5, .72], [44.3, .64], [45.1, .54], [45.8, .64], [46.6, .80], [47.4, .74], [48.4, .66], [49.5, .80],
  // take 5: the realm and he
  [50.1, .62], [51.3, .56], [52.0, .46], [53.2, .40], [53.9, .36], [54.5, .34], [55.1, .38], [55.6, .54], [56.3, .74], [57.2, .84], [58.2, .95], [59.3, .95], [60, .85],
];const N = 24000, H = (TB - TA) / N, TT = new Float64Array(N + 1);
export const rateAt = (x) => { const K = RATE, n = K.length; if (x <= K[0][0]) return K[0][1]; if (x >= K[n - 1][0]) return K[n - 1][1]; let i = 1; while (x > K[i][0]) i++; const a = K[i - 1], b = K[i], k = (x - a[0]) / (b[0] - a[0]), s = k * k * (3 - 2 * k); return Math.exp(Math.log(a[1]) + (Math.log(b[1]) - Math.log(a[1])) * s); };
for (let i = 0; i < N; i++) TT[i + 1] = TT[i] + H / rateAt(TA + (i + .5) * H);
export const DUR = TT[N];
export const Tof = (tau) => { const x = Math.min(N, Math.max(0, (tau - TA) / H)), i = Math.min(N - 1, Math.floor(x)); return TT[i] + (TT[i + 1] - TT[i]) * (x - i); };
export const tauOf = (T) => { if (T <= 0) return TA; if (T >= DUR) return TB; let a = 0, b = N; while (b - a > 1) { const m = (a + b) >> 1; if (TT[m] <= T) a = m; else b = m; } return TA + H * (a + (T - TT[a]) / (TT[b] - TT[a])); };
export const JOINS = [12, 29.5, 43, 49.5, 52.5]; // the world is swapped and the camera may jump, hidden in cloud, flash or mist
export const actsOf = (ts) => { const lo = tauOf(Math.min(...ts) - .3), hi = tauOf(Math.max(...ts) + .3), A = new Set(); for (const [n, a, b] of [[1, 0, 12], [2, 12, 27.5], [3, 27.5, 43], [4, 43, 55], [5, 55, 61]]) if (lo < b + .5 && hi > a - .5) A.add(n); if (A.has(2)) A.add(3); if (A.has(3)) A.add(2); if (A.has(4) || A.has(5)) { A.add(4); A.add(5); } return [...A]; };
