// What his body does in the film, on one page. BODY = the poses in time (rig.js: POSES, seq). BEATS = small acting on top of them. MOOD = how he stands and breathes. (Twin for the face: blender/perf.py.)
// All times are tau, the action clock of the film. Everything here goes in BEFORE the springs of the rig, so every beat arrives with weight, overlap and follow-through.
import { Tof } from '/src/v3/timeline.js';
import { seq, NOW } from './rig.js';

const HIT = { all: 0 }; // everything lands on the same frame: only for the moment of impact
// [tau, pose, ease into it, lags of single parts in film seconds, tau where the move starts if not at the key before]
const ST = { all: 0, hips: -.045, spine: -.04, chest: -.03, legL: -.05, legR: -.05, head: -.02 }, ST1 = { ...ST, head: 0 }; // the blow: hips, spine, ribs, then arms and staff together on the frame
const BODY = [
  // 1A  dip, throw, watch it, take it softly … and once more without looking
  [.30, 'showP'], [.44, 'showP'], [.58, 'dipL', 'io2'], [.72, 'toss', 'in2', { hips: -.07, armL: -.01, head: .06 }], [1.14, 'wait'], [1.70, 'wait'], [1.94, 'toss', 'io2', { head: 0, hips: .02 }], [2.24, 'load', 'io2', { armL: 0, hips: .05, head: -.03 }], [2.37, 'load'], [2.52, 'tossUp', 'in2', { armL: -.01 }], [2.82, 'tease'], [3.26, 'tease2', 'sm'], [3.45, 'tossUp', 'io2', { head: .10 }], [3.72, 'load', 'io2', { armL: 0 }], [4.02, 'surfBack'],
  // 1B  drops off the edge, lets the cloud catch him, swings out of it
  [4.16, 'surfBack'], [4.44, 'leanRp', 'io2'], [4.70, 'leanRp'], [4.95, 'crouchP', 'io2'], [5.24, 'leanLs', 'io2'], [5.48, 'leanLs'], [5.84, 'surfBack', 'io2'], [6.02, 'surfBack'], [6.36, 'leanRp', 'io2'], [6.52, 'leanRp'], [6.92, 'surfBack', 'io2'],
  // 1C  the sky fills with spears. That all?
  [7.56, 'surfBack'], [7.74, 'shrug', 'io2', { armL: .05, armR: .08, head: .04 }], [8.04, 'shrug'], [8.26, 'crouchP', 'io2'], [8.52, 'leanRp', 'io2'], [8.70, 'leanRp'],
  // 1D  dances through them with his eyes shut: left, right, wind up … clang … and the other way … clang
  [9.00, 'leanLp', 'io2'], [9.10, 'leanLp'], [9.38, 'leanRp', 'io2'], [9.48, 'leanRp'], [9.76, 'windR', 'io2'], [9.86, 'windR'], [10.0, 'batR', 'in2', { all: 0, hips: -.05, chest: -.02, armL: .04, fingL: .05 }], [10.10, 'overR', 'out2', { all: .02 }], [10.26, 'overR'], [10.39, 'windL', 'io2'], [10.5, 'batL', 'in2', { all: 0, hips: -.05, chest: -.02, armL: .05, fingL: .06 }], [10.61, 'overL', 'out2', { all: .02 }], [10.70, 'overL'],
  // the Peach goes up, he goes after it
  [10.95, 'gather', 'io2'], [11.01, 'gather'], [11.10, 'fling', 'in2', { hips: -.06, armL: -.03 }], [11.17, 'fling'], [11.37, 'flipBall', 'io2', { legL: -.05, legR: -.05, armR: 0 }], [11.55, 'flipBall'], [11.78, 'catchP', 'io2', { all: .03, armL: -.03, armR: -.05, fingL: .02 }, 11.48], [11.90, 'catchG', 'out2', { all: 0, fingL: 0 }], [12.05, 'surfFwd'],
  // 2A  dives into the palace
  [12.34, 'surfFwd'], [12.60, 'crouch', 'io2'], [12.95, 'dash', 'io2'], [14.52, 'dash'], [14.86, 'brake', 'io2'], [15.20, 'surfFwd', 'io2'],
  // 2B 2C  pillar slalom
  [15.80, 'surfFwd'], [16.24, 'leanR', 'io2'], [16.52, 'leanR'], [16.94, 'surfFwd', 'io2'], [17.16, 'surfFwd'], [17.58, 'leanL', 'io2'], [17.68, 'leanL'], [18.08, 'leanR', 'io2'], [18.17, 'leanR'], [18.59, 'leanL', 'io2'], [18.67, 'leanL'], [19.10, 'leanR', 'io2'], [19.20, 'leanR'], [19.62, 'leanL', 'io2'], [19.72, 'leanL'], [20.12, 'surfFwd', 'io2'],
  // 2D  the rings
  [20.22, 'surfFwd'], [20.44, 'crouch', 'io2'], [20.74, 'dash', 'io2'], [21.58, 'dash'], [21.98, 'surfFwd', 'io2'],
  // 2E  the kick: sinks, springs off the cloud, knee to the chest, heel into the rim; his weight runs into it, he pushes off, sails away and lands with a hand in the gold
  [22.20, 'surfFwd'], [22.50, 'passR', 'io2', { armL: .04 }], [22.62, 'passL', 'lin', { all: 0 }], [22.96, 'crouchL', 'io2'], [23.24, 'kickCoil', 'io2', { armL: .03, armR: .03, staff: .02 }], [23.36, 'kickCoil'], [23.50, 'kickHit', 'in2', { all: 0, hips: -.07, spine: -.03 }], [23.62, 'kickPress', 'out2', { all: 0, spine: .01, chest: .02, head: .04, armR: .03, armL: .04 }], [23.86, 'kickOpen', 'io2', { all: 0, spine: .01, chest: .02, head: .03, armR: .05, armL: .06, legL: .03 }], [24.17, 'kickBack', 'io2', { all: 0, hips: -.04, chest: .03, head: .05, armR: .06, armL: .08, legL: .05 }], [24.36, 'kickFold', 'io2', { all: 0, hips: -.03, chest: .03, head: .04, armR: .05, armL: .08 }, 24.10], [24.51, 'kickLand', 'sm', { all: 0, armR: .04, armL: .06 }, 24.24], [24.59, 'kickLow', 'out2', { all: 0, hips: -.13, legL: .07, legR: .07, chest: .02, head: .04, armR: .05, armL: .06 }], [24.80, 'landL', 'sm', { all: 0 }], [24.90, 'landL'], [25.30, 'surfFwd', 'io2'],
  // 2F  the hurricane of embers
  [25.36, 'surfFwd'], [25.68, 'leanL', 'io2'], [25.80, 'leanL'], [26.18, 'leanR', 'io2'], [26.36, 'leanR'], [26.80, 'surfFwd', 'io2'], [26.92, 'surfFwd'], [27.16, 'crouch', 'io2'], [27.46, 'dash', 'io2'],
  // 3A  slams on the brakes
  [28.46, 'dash'], [28.76, 'brake', 'io2', { hips: -.08, legL: -.08, legR: -.04 }], [28.98, 'brake'], [29.24, 'leanR', 'io2'], [29.52, 'surfFwd', 'io2'],
  // 3B  how big is this guy?
  [29.74, 'surfFwd'], [30.14, 'brake', 'io2'], [30.32, 'brake'], [30.90, 'cocky', 'io2', { armR: .14, fingL: .2, armL: .10 }], [31.36, 'cocky'], [31.62, 'shadeUp', 'in2', { armL: 0, fingL: .02, hips: -.04 }], [31.92, 'shade', 'out2', { armL: 0, fingL: .04, hips: -.04 }], [32.50, 'shade'], [32.76, 'shadeUp', 'in2', { armL: 0 }], [33.12, 'leanOn', 'out2', { armL: 0, legL: .05 }],
  // 3C  not impressed: the staff goes over into the other hand
  [33.98, 'leanOn'], [34.32, 'cocky2', 'io2'], [34.86, 'watch', 'sm'],
  // 3D  turns his back on it, the grin, the hair, the breath
  [35.78, 'watch'], [36.08, 'grin', 'io3', { head: -.06, chest: .05, hips: .02 }], [36.22, 'grin'], [36.49, 'pluck', 'io2', { armR: 0, fingR: .05 }], [36.58, 'pluck'], [36.80, 'show', 'out3', { armR: 0, fingR: 0 }], [37.21, 'show'], [37.36, 'arc', 'in2', { armR: 0, fingR: .03 }], [37.49, 'blow', 'out2', { armR: 0 }, 37.25], [38.62, 'blow'],
  // 3E  a thousand monkeys. Get him, boys
  [39.02, 'blow'], [39.10, 'tadaUp', 'io2'], [39.28, 'tada', 'out3', { hips: -.03, armR: 0, fingR: .04, head: .03 }], [39.88, 'tada2', 'sm'], [40.14, 'sendUp', 'io2', { hips: -.02, armL: .02, staff: .02 }], [40.40, 'send', 'io3', { hips: -.05, spine: -.03, head: -.05, armL: .02, staff: .03, armR: .03 }], [40.80, 'send'], [41.06, 'proud', 'io2'], [41.4, 'surfFwd'],
  // 4A  up the throat of the storm (hard cut at 43)
  [42.0, 'surfFwd'], [42.4, 'rocket'], [43.50, 'rocket'], [43.80, 'salute', 'io2', { armL: .03 }], [44.02, 'salute'], [44.14, 'flick', 'io2', { armL: 0, fingL: .03, head: .05 }], [44.34, 'flick'], [44.68, 'coil', 'io2', { armR: -.07 }], [44.80, 'coil'], [44.95, 'burstMid', 'in2', { all: 0, hips: -.04 }], [45.08, 'burstLow', 'out2', { all: .01, head: .04, armL: .05, fingL: .08 }], [45.26, 'burstLow2', 'io2', { hips: -.04, armR: .03, armL: .10, staff: .03, head: .05 }], [45.32, 'burstLow2'],
  // 4B  somersaults, hangs in the sky, slams down
  [45.56, 'crouchUp', 'io2', { armL: -.05, armR: .05, fingL: -.03 }], [45.86, 'flipOff', 'io2', { armL: .03, legL: .06 }], [46.22, 'flipOver', 'sm'], [46.34, 'flipOver'], [46.54, 'flipCatch', 'in2', { armR: -.02, armL: -.07, staff: -.02 }], [46.74, 'leapUp', 'out2', { armL: .01, head: .03 }], [46.96, 'leapHang', 'sm'], [47.19, 'leapWind', 'io2', { hips: -.04, chest: 0, armL: .02, armR: .02, staff: .02 }], [47.262, 'leapWind'], [47.328, 'blow1', 'in2', ST1], [47.359, 'blow2', 'lin', ST], [47.389, 'blow3', 'lin', ST], [47.420, 'blow4', 'lin', ST], [47.451, 'blow5', 'lin', ST], [47.482, 'blow6', 'lin', ST],
  // hands and feet stay on the metal while it grows: thrown up, down with his whole weight, hangs on
  [47.505, 'blow6'], [47.63, 'topPush', 'out2', { all: 0, legL: .02, legR: 0, head: .07 }], [47.68, 'topPush'], [47.90, 'topPress', 'io2', { all: 0, head: .05 }], [48.18, 'topRide', 'sm', { all: 0 }], [48.90, 'topRide'], [49.30, 'perch'],
  // 4D 4E  the joyride: rides backwards and waves, drops in, arms up, right, left, looks back laughing
  [50.0, 'perch'], [50.6, 'rideW'], [51.24, 'rideW'], [51.44, 'waveB', 'io2'], [51.50, 'waveB'], [51.64, 'waveA', 'sm', { chest: .06 }], [51.78, 'waveB'], [51.92, 'waveA'], [52.06, 'waveB'], [52.34, 'rideW', 'io2'], [52.42, 'rideW'], [52.62, 'whoop', 'io2'], [52.78, 'whoop'], [53.00, 'rideR', 'io2'], [53.56, 'rideR'], [53.86, 'rideL', 'io2'], [54.24, 'rideL'], [54.44, 'rideR', 'io2'], [54.60, 'lookBack', 'io2'], [54.76, 'lookBack'], [54.92, 'rideF', 'io2'],
  // 5  one last somersault, lands on the tip of the staff like a cat
  [55.05, 'rideF'], [55.20, 'tuckBall', 'io2', { all: 0 }], [55.275, 'tuckBall'], [55.36, 'tipReach', 'io2', { all: 0, armL: 0, armR: .01, tail: .03 }], [55.43, 'tipReach'], [55.53, 'perchLow', 'out2', { all: 0, chest: .01, head: .03, armL: .04, armR: .01 }], [55.58, 'perchLow'], [55.88, 'perchUp', 'io2', { all: 0, chest: .02, head: .04, armL: .05, armR: .07 }], [56.22, 'perchHand', 'io2'], [57.02, 'perchHand'], [57.30, 'perchRise', 'io2'], [57.96, 'perchGlance', 'io2', { head: -.14, chest: .02, spine: .08, hips: .14, armL: .16 }],
];
let lastT = -1, last = null;
/** his pose at action time t */
export const body = (t) => { if (t !== lastT) { lastT = t; let i = 0; while (i < BODY.length - 1 && BODY[i + 1][0] < t - 1.2) i++; last = seq(BODY.slice(i), t); } return last; };

const sm = (x) => { x = Math.min(Math.max(x, 0), 1); return x * x * (3 - 2 * x); };
const h1 = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
const n1 = (x, s) => { const i = Math.floor(x), f = x - i, w = f * f * f * (f * (f * 6 - 15) + 10); return (h1(i + s * 57.3) * (1 - w) + h1(i + 1 + s * 57.3) * w) * 2 - 1; };
const wob = (t, s, f) => n1(t * f, s) * .68 + n1(t * f * 2.17, s + 9) * .32;

// small acting on top. parts: hp hips position · hr hips · sp spine · ch chest · hd head (pitch + = down, yaw + = his left, roll + = tilts to his right) · sL sR shoulder lift (m) · aL aR hand offset (m, root axes) · rL rR hand turn · tl tail side · tc tail curl
// [from, to, { part: value }, attack, release]
const BEATS = [
  // 1A
  [1.42, 1.74, { hd: [.05, -.10, .20], ch: [.03, -.05, .03] }, .14, .14], [2.00, 2.14, { ch: [.04, 0, -.02], sL: -.01 }, .05, .22],
  [2.40, 3.22, { ch: [.05, .05, -.05], hd: [.02, -.06, -.20], hp: [.01, 0, .02] }, .22, .18], [2.84, 3.06, { sL: .03, hd: [.05, 0, -.06] }, .10, .14], [3.24, 4.05, { hd: [-.13, .05, .08], ch: [-.07, 0, .03], shake: 1 }, .16, .14],
  // 1B
  [5.20, 5.60, { ch: [-.08, .04, 0], hd: [-.10, 0, .05] }, .18, .25], [6.04, 6.72, { aL: [0, 0, .20] }, .14, .12],
  // 1C  the volley breaks out behind him: glance, shrug, one more glance
  [7.22, 7.56, { hd: [.02, .66, -.06], ch: [0, .22, 0], sp: [0, .10, 0], hr: [0, .05, .02], sL: -.01 }, .12, .13], [7.70, 8.02, { sL: .062, sR: .056 }, .12, .16], [8.44, 8.70, { hd: [-.10, .38, 0], ch: [0, .08, 0] }, .10, .12], [8.30, 8.60, { aL: [0, 0, .24] }, .12, .12],
  [8.89, 8.93, { aR: [.03, -.08, -.05], ch: [.04, .04, 0], hd: [.05, .04, .04], sR: .025 }, .015, .12], // the staff catches the first spear: hand and shoulder give
  // 1D
  [9.08, 9.48, { aL: [-.04, 0, .18] }, .13, .16], [9.40, 9.90, { hd: [-.15, .06, .13], ch: [-.05, 0, .02] }, .18, .08], [10.01, 10.12, { hp: [.02, -.02, -.03], hd: [.08, .05, -.10], sR: .03, ch: [.03, .06, 0] }, .02, .14], [10.14, 10.36, { hd: [-.06, -.05, .16] }, .12, .10], [10.51, 10.60, { ch: [.06, .06, 0], hd: [.10, .06, .06] }, .02, .12], [10.66, 11.00, { hd: [-.15, -.03, .10], ch: [-.06, 0, 0], shake: .9 }, .12, .10],
  // 2   the palace run
  [13.35, 14.3, { ch: [-.05, 0, 0], hd: [-.08, .10, .05] }, .2, .3], [16.72, 17.35, { hd: [-.05, .30, .08], ch: [0, .08, 0] }, .16, .18], [18.45, 18.95, { hd: [-.04, -.24, -.08] }, .14, .16], [20.8, 21.7, { ch: [-.06, 0, 0], hd: [-.06, .08, 0] }, .2, .2],
  [23.80, 24.5, { hd: [-.05, -.06, .10], ch: [-.05, 0, .04] }, .3, .2], [25.80, 26.7, { hd: [-.08, .18, .08], shake: .5 }, .2, .2],
  // 3B  how big is this guy?
  [30.9, 31.75, { hd: [-.22, .04, 0], ch: [-.06, 0, 0] }, .35, .25], [31.95, 32.45, { hd: [-.05, -.10, .12], ch: [-.04, 0, 0], hp: [0, .01, .02] }, .16, .20], [33.24, 33.44, { sL: .035, sR: .02, hd: [.05, .05, .06] }, .10, .16], [33.58, 33.88, { hd: [-.04, -.14, .05] }, .12, .16],
  // 3C
  [33.85, 34.45, { hd: [-.08, .06, .15], ch: [-.04, 0, .02] }, .14, .16], [34.70, 35.2, { hd: [-.04, -.12, -.12], hp: [-.02, -.01, 0] }, .18, .2], [34.86, 35.12, { sL: .04, sR: .03 }, .12, .16],
  // 3D  plucks a hair, sells the trick, blows
  [36.02, 36.30, { ch: [.06, 0, -.03], hd: [.05, 0, -.08] }, .12, .12], [36.38, 36.48, { hd: [.02, -.03, .07], sR: .02 }, .06, .02], [36.49, 36.64, { hd: [.11, .10, -.17], sL: .045, sR: .035, ch: [.06, .04, -.03], hp: [0, -.02, 0] }, .035, .16], [36.98, 37.14, { hd: [-.05, 0, .06] }, .06, .06], [37.12, 37.40, { ch: [-.15, 0, 0], sp: [-.05, 0, 0], hd: [-.10, 0, .02], sL: .04, sR: .04, hp: [0, .02, -.02] }, .20, .07], [37.43, 38.5, { ch: [.10, 0, 0], sp: [.04, 0, 0], hd: [.05, .03, -.03], sL: -.015, sR: -.015, hp: [0, -.02, .02] }, .16, .25], [38.56, 39.02, { ch: [-.07, 0, .02], hd: [-.08, -.04, .10] }, .16, .1],
  // 3E
  [39.25, 39.95, { hd: [-.07, .02, .03], ch: [-.03, 0, 0], shake: 1 }, .14, .2], [39.50, 39.66, { hp: [.045, -.012, 0], hr: [0, 0, .07], ch: [0, 0, -.06], hd: [0, 0, .06] }, .10, .14], [40.44, 40.56, { aL: [.02, .03, -.03], ch: [-.03, .03, 0] }, .05, .12],
  // 4   storm climb, leap, slam
  [43.76, 44.00, { hd: [-.04, -.26, .10], ch: [-.03, .02, .03], sL: .03 }, .14, .10], [44.02, 44.30, { hd: [-.12, -.30, -.10], ch: [-.07, .03, 0], sL: -.01 }, .08, .16], [45.02, 45.28, { ch: [-.05, 0, 0], hd: [-.08, 0, .04], sL: .03, sR: .03, shake: .5 }, .06, .16], [46.70, 47.24, { sL: .05, sR: .05 }, .22, .12], [47.51, 47.53, { hp: [0, -.03, 0], ch: [.05, 0, 0] }, .02, .06], [47.92, 48.02, { trem: 1 }, .10, .55], [48.02, 48.12, { trem: .8 }, .03, .30], [48.4, 49.2, { hd: [-.16, .12, 0], ch: [-.08, 0, 0] }, .3, .3],
  // 4F  the last look
  [55.9, 56.6, { ch: [-.07, 0, 0], sL: .018, sR: .018, hd: [-.05, .05, .03] }, .5, .6], [56.3, 57.1, { hd: [-.02, .16, .08] }, .35, .3], [57.06, 57.30, { hd: [.05, -.10, -.03], ch: [.02, -.03, 0] }, .14, .14], [58.24, 58.52, { hd: [-.05, -.03, .10] }, .12, .14], [58.56, 60.2, { hd: [.09, .02, -.09], ch: [.03, .03, -.02], sL: -.02 }, .30, .2], [59.22, 59.75, { shake: .45 }, .12, .2], [58.90, 59.18, { hd: [.03, 0, -.05] }, .10, .14],
];
// how he stands: [until, balance on the moving cloud, monkey-like head snaps, breath]
const MOOD = [[4, .75, .8, .7], [7, 1.3, .6, 1], [9, .9, .9, .7], [12, 1.1, .5, 1], [27.5, 1.1, .8, 1], [29.5, 1.1, .6, 1.2], [33.5, .55, .5, .9], [35.5, .5, .8, .7], [39, .28, .35, .6], [43, .9, .7, 1.2], [45.5, .6, .4, 1.2], [47.5, .15, 0, .5], [49.5, .3, .3, 1.8], [55, .3, .4, 1], [61, .22, .35, .9]];
const KEYS = ['hp', 'hr', 'sp', 'ch', 'hd', 'aL', 'aR', 'rL', 'rR'];
/** t film seconds, st story seconds (slow-motion clock) → offsets */
export function acting(t, st) {
  NOW.st = st;
  const o = { hp: [0, 0, 0], hr: [0, 0, 0], sp: [0, 0, 0], ch: [0, 0, 0], hd: [0, 0, 0], aL: [0, 0, 0], aR: [0, 0, 0], rL: [0, 0, 0], rR: [0, 0, 0], sL: 0, sR: 0, tl: 0, tc: 0 }; let shake = 0, trem = 0;
  for (const [a, b, P, at = .12, re = .2] of BEATS) { if (t < a || t > b + re) continue; const k = sm((t - a) / at) * (1 - sm((t - b) / re)); if (k <= 0) continue; for (const p of KEYS) if (P[p]) for (let i = 0; i < 3; i++) o[p][i] += P[p][i] * k; o.sL += (P.sL || 0) * k; o.sR += (P.sR || 0) * k; shake += (P.shake || 0) * k; trem += (P.trem || 0) * k; }
  if (shake) { const q = Math.sin(t * Math.PI * 2 * 4.6), w = Math.abs(q); o.ch[0] += (.028 * q - .01) * shake; o.sL += .020 * w * shake; o.sR += .018 * w * shake; o.hd[0] -= .035 * q * shake; o.hp[1] += .008 * q * shake; }
  if (trem) { const T = Tof(t) * Math.PI * 2, a = Math.sin(T * 7.3), b = Math.sin(T * 8.9 + 1); o.hp[1] += .034 * a * trem; o.ch[0] += .050 * b * trem; o.ch[2] += .035 * a * trem; o.sL += .022 * b * trem; o.sR -= .022 * b * trem; o.hd[0] += .03 * a * trem; } // the staff shudders under him
  const T = Tof(t), i0 = MOOD.findIndex(m => t < m[0]), m0 = MOOD[i0 < 0 ? MOOD.length - 1 : i0], m1 = MOOD[Math.min((i0 < 0 ? MOOD.length : i0) + 1, MOOD.length - 1)], mk = i0 < 0 ? 0 : sm((t - m0[0] + .4) / .4), [bal, snap, br] = [1, 2, 3].map(i => m0[i] + (m1[i] - m0[i]) * mk);
  // balance: hips ride the cloud, ribs and head counter it, the free arm feels for level
  const x = wob(st, 1, .95) * bal, y = wob(st, 2, 1.5) * bal, z = wob(st, 3, .8) * bal, r = wob(st, 4, 1.1) * bal;
  o.hp[0] += x * .030; o.hp[1] += y * .024 - .008 * bal; o.hp[2] += z * .022; o.hr[2] += -x * .055 + r * .02; o.hr[0] += z * .045; o.hr[1] += r * .05; o.sp[2] += x * .022; o.ch[2] += x * .038 - r * .012; o.ch[0] += -z * .030; o.ch[1] += -r * .04; o.hd[2] += x * .020; o.hd[0] += y * .016;
  o.aL[1] += (wob(st, 5, 1.2) * .030 - x * .02) * bal; o.aL[0] += wob(st, 6, .9) * .022 * bal; o.aR[1] += wob(st, 7, 1.1) * .010 * bal;
  // breath
  const b = Math.sin(T * 2.3 + .4 * Math.sin(T * .7)) * br; o.ch[0] -= .014 * b; o.sL += .0045 * b; o.sR += .0045 * b; o.hd[0] += .008 * b;
  // quick head re-aims, held still in between – a monkey looks in jumps
  { const u = T / .85, i = Math.floor(u + .35 * h1(Math.floor(u) + 5)); o.hd[1] += (h1(i + 11) - .5) * .13 * snap; o.hd[2] += (h1(i + 23) - .5) * .11 * snap; o.hd[0] += (h1(i + 37) - .5) * .07 * snap; }
  // the tail has its own mind
  o.tl = .55 * wob(st, 8, .7) + .35 * Math.sin(st * 3.1); o.tc = .45 * wob(st, 9, .6); return o;
}
