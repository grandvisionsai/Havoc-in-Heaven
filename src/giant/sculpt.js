// SDF sculpts of the Celestial Giant. Body units: 1 = 100 m. Head sculpts use head units (scaled by HS).
import { abs, min, max, sqrt, hypot, sin, cos, exp, PI, floor, pow, atan2, clamp, lerp, sstep, smin, smax, sph, ell, cap, box, cylY, cylZ, torY, torZ, chain, rot2, vnoise, mesh } from './sdf.js';

export const HS = 2.40;                    // head unit → body units
export const EYE = [.375, .075, .735, .235]; // eyeball centre + radius (head units)

// ---- FACE ------------------------------------------------------------------------------------------------
const FOLD = [[.30, -.13, 1.05, .060], [.47, -.36, .98, .105], [.57, -.64, .80, .090], [.54, -.90, .60, .05]];
const GROOVE = [[.27, -.30, 1.14, .030], [.385, -.48, 1.07, .048], [.455, -.74, .90, .036]];
const LIPU = [[0, -.455, 1.180, .050], [.09, -.425, 1.180, .058], [.22, -.418, 1.130, .060], [.36, -.452, 1.02, .056], [.48, -.560, .87, .046], [.505, -.655, .80, .034]];
const LIPD = [[0, -.815, 1.115, .066], [.16, -.808, 1.090, .066], [.32, -.790, .99, .058], [.45, -.740, .86, .046], [.505, -.660, .80, .034]];
export function skin(X, y, z) {
  const x = abs(X);
  let d = ell(x, y - .42, z + .12, .93, .98, 1.02);
  d = smin(d, ell(x, y + .16, z - .24, .77, .94, .72), .32);
  d = smin(d, sph(x - .48, y + .62, z - .06, .32), .32); d = smax(d, -ell(x - .93, y + .30, z - .62, .20, .34, .26), .16);
  d = smin(d, ell(x, y + .80, z - .42, .50, .40, .48), .28);
  d = smin(d, ell(x, y + 1.10, z - .84, .25, .19, .20), .18);
  d = smax(d, -cap(x, y, z, 0, -.93, 1.14, .18, -.92, 1.10, .040), .09);
  d = smin(d, ell(x - .52, y + .10, z - .76, .22, .13, .20), .14);          // cheekbone
  // brow: angry, knotted, overhanging
  d = smin(d, cap(x, y, z, .11, .175, 1.10, .36, .315, 1.06, .125, .165), .09);
  d = smin(d, cap(x, y, z, .36, .315, 1.06, .68, .375, .72, .165, .085), .10);
  d = smin(d, ell(x - .065, y - .33, z - 1.02, .070, .17, .085), .07);
  d = smax(d, -cap(x, y, z, 0, .20, 1.17, 0, .47, 1.10, .020), .05);
  for (let i = 0; i < 3; i++) { const Y = .52 + i * .085; d = smax(d, -cap(x, y, z, .10, Y - .01, 1.02 - i * .03, .50, Y + .07, .80 - i * .03, .010, .004), .035); }
  d = smax(d, -ell(x - EYE[0], y - EYE[1], z - 1.06, .25, .165, .26), .07);   // socket
  // eyelids: shell around the ball with an almond, up-slanted opening
  const ex = x - EYE[0], ey = y - EYE[1], ez = z - EYE[2]; const r = sqrt(ex * ex + ey * ey + ez * ez);
  if (r < .5) { const yU = .036 + .34 * ex - 1.9 * ex * ex, yL = -.066 + .10 * ex + .95 * ex * ex; const lipd = min(abs(ey - yU), abs(ey - yL)); const open = min(yU - ey, ey - yL);
    const sh = r - (EYE[3] + .028 + .022 * exp(-lipd * lipd * 1400)); d = smin(d, smax(sh, open, .012), .045);
    d = smax(d, -cap(x, y, z, .20, .235, 1.02, .52, .305, .90, .012, .010), .03); }
  d = smin(d, chain(x, y, z, [[.19, -.075, .99, .030], [.36, -.13, .965, .045], [.54, -.05, .84, .028]], .03), .06); // eye bag
  // nose
  d = smin(d, cap(x, y, z, 0, .17, 1.05, 0, -.17, 1.27, .085, .115), .11);
  d = smin(d, ell(x, y + .250, z - 1.275, .150, .118, .140), .09);
  d = smin(d, ell(x - .205, y + .285, z - 1.12, .135, .098, .160), .07);
  d = smax(d, -ell(x - .125, y + .355, z - 1.20, .078, .050, .095), .02);
  d = smin(d, chain(x, y, z, FOLD, .05), .09); d = smax(d, -chain(x, y, z, GROOVE, .03), .05);
  // muzzle + snarling mouth
  d = smin(d, ell(x, y + .57, z - .78, .50, .27, .33), .12);
  { const yu = -.455 - 1.6 * pow(x, 4) - .10 * x, yl = -.765 + .9 * pow(x, 4); const m = max(x - .490, y - yu, yl - y, .40 - z); d = smax(d, -m, .02); }
  d = smin(d, chain(x, y, z, LIPU, .03), .035); d = smin(d, chain(x, y, z, LIPD, .03), .035);
  // ears with long lobes
  { let e = ell(x - .95, y - .02, z + .12, .070, .31, .20); e = smax(e, -ell(x - 1.02, y - .05, z + .07, .055, .20, .11), .04); e = smin(e, cap(x, y, z, .94, -.18, -.04, .97, -.66, -.02, .075, .10), .07); d = smin(d, e, .06); }
  // neck, cords
  d = smin(d, cap(x, y, z, 0, -.55, -.20, 0, -2.2, -.40, .72, 1.02), .16);
  d = smin(d, cap(x, y, z, .62, -.55, -.12, .16, -1.75, .56, .13, .13), .12);
  if (y < -1.12) { const f = abs(((y + 1.12) / .26) % 1); d += .014 * exp(-pow((f - .5) * 9, 2)); }
  return d;
}
// mouth plane splits the skull from the hinged jaw
const jawPlane = (x, y, z) => { const pl = -.575 + (z - 1.0) * -.24 - .06 * abs(x); return y - pl; };
const jawRegion = (x, y, z) => smax(jawPlane(x, y, z), smax(-.08 - z, smax(-(y + 1.27), abs(x) - .95, .10), .10), .05);
const sut = (x, y, z) => sstep(-1.32, -1.40, y) * sstep(-2.05, -1.95, y);
export const buildHead = () => mesh((x, y, z) => smax(skin(x, y, z), -jawRegion(x, y, z), .035), [-1.15, -2.3, -1.35], [1.15, 1.5, 1.6], .0155, { ao: 1.2, attr: sut });
export const buildJaw = () => mesh((x, y, z) => smax(skin(x, y, z), jawRegion(x, y, z) + .006, .05), [-.98, -1.4, -.2], [.98, -.38, 1.4], .0145, { ao: 1.0 });
// ---- HELMET ----------------------------------------------------------------------------------------------
const rimY = (z) => z > 0 ? lerp(.34, .70, sstep(0, .95, z)) : lerp(.34, -.42, sstep(0, -.9, z));
export function helmet(X, y, z) {
  const x = abs(X); const o = ell(x, y - .47, z + .13, 1.06, 1.09, 1.19); const ry = rimY(z);
  let d = smax(o, ry - y, .03);
  d = smin(d, smax(smax(o - .065, abs(y - ry - .095) - .10, .03), -9, .01), .02);
  d = smax(d, -smax(abs(o - .065) - .016, abs(y - ry - .095) - .012, .01), .012);
  d = smin(d, smax(smax(o - .075, x - .075, .03), ry - y, .03), .025);           // sagittal ridge
  { const a = atan2(x, z + .13); const g = abs(((a / .5236) % 1) - .5) * .5236; d = smin(d, smax(smax(o - .036, g - .022, .02), ry + .22 - y, .02), .02); } // ribs
  // pointed peak over the brow
  d = smin(d, smax(ell(x, y - .70, z - 1.00, .30, .17 + .10 * (1 - min(x / .3, 1)), .13), -9, .01), .06);
  // central plaque: ruyi cloud holding a pearl
  { const zz = z - 1.08; let r = torZ(x, y - 1.0, zz, .235, .050); r = smin(r, ell(x - .34, y - .93, zz + .08, .17, .075, .05), .06); d = smin(d, r, .04); }
  // ear guards
  d = smin(d, smax(ell(x - 1.05, y - .10, z + .12, .11, .42, .36), -ell(x - 1.10, y + .02, z + .06, .2, .27, .20), .04), .05);
  return d;
}
export const buildHelmet = () => mesh(helmet, [-1.3, -.62, -1.5], [1.3, 1.75, 1.35], .0175, { ao: .8 });

// ---- BEAST MASK (belly guard, pauldrons, buckle) ----------------------------------------------------------
export function beast(X, y, z) {
  const x = abs(X);
  let d = ell(x, y, z + .05, .92, .84, .52);
  // mane of curls
  for (let i = 0; i < 7; i++) { const a = -.95 + i * .42; const cx = sin(PI / 2 - a) * 1.02, cy = sin(a) * .98 + .06; const q = ell(x - abs(cx), y - cy, z + .08, .23, .23, .22); if (q < .3) { const px = x - abs(cx), py = y - cy; const rr = hypot(px, py), th = atan2(py, px); d = smin(d, q - .022 * cos(th + rr * 26), .06); } else d = min(d, q); }
  d = smin(d, chain(x, y, z, [[.10, .20, .56, .13], [.36, .40, .52, .15], [.66, .42, .36, .12], [.80, .62, .26, .09], [.66, .74, .28, .06]], .05), .07);
  d = smax(d, -cap(x, y, z, 0, .22, .74, 0, .62, .55, .03), .05);
  d = smax(d, -sph(x - .36, y - .13, z - .60, .19), .05); d = min(d, sph(x - .36, y - .12, z - .46, .165)); d = smin(d, torZ(x - .36, y - .12, z - .55, .175, .03), .02);
  d = smin(d, ell(x, y + .10, z - .62, .30, .24, .34), .10); d = smin(d, ell(x - .17, y + .04, z - .88, .13, .10, .11), .05); d = smin(d, ell(x, y - .0, z - .88, .12, .10, .12), .05); d = smax(d, -sph(x - .15, y + .08, z - .98, .045), .02);
  for (let i = 0; i < 3; i++) d = smax(d, -cap(x, y, z, .10, -.0 + i * .06, .80 - i * .05, .24, .05 + i * .07, .70 - i * .05, .010), .02);
  d = smin(d, chain(x, y, z, [[0, -.26, .92, .09], [.22, -.30, .84, .10], [.48, -.30, .60, .10], [.70, -.12, .40, .09], [.80, .06, .28, .06]], .04), .05);
  d = smax(d, -ell(x, y + .55, z - .66, .47, .19, .42), .05);
  d = smin(d, chain(x, y, z, [[0, -.80, .66, .10], [.30, -.78, .58, .10], [.55, -.58, .44, .08], [.66, -.36, .40, .06]], .04), .05);
  d = min(d, cap(x, y, z, .30, -.36, .80, .31, -.70, .76, .075, .012)); d = min(d, cap(x, y, z, .40, -.74, .62, .40, -.48, .66, .055, .012)); d = min(d, cap(x, y, z, .10, -.38, .82, .10, -.50, .80, .055, .03));
  d = smin(d, chain(x, y, z, [[.42, .70, .20, .11], [.62, .98, .10, .09], [.60, 1.28, .10, .055], [.44, 1.46, .16, .018]], .04), .06);
  return d;
}
export const buildBeast = (h = .026) => mesh(beast, [-1.4, -1.25, -.75], [1.4, 1.62, 1.2], h, { ao: .7 });

// ---- TORSO -------------------------------------------------------------------------------------------------
const rA = rot2(-.30);
export function cuirass(X, y, z) {
  const x = abs(X);
  let d = ell(x, y - 15.7, z - .10, 5.7, 3.3, 3.05);
  d = smin(d, ell(x, y - 13.0, z - .10, 5.25, 2.7, 2.95), 1.6); d = smin(d, ell(x, y - 10.8, z - .05, 4.75, 3.6, 2.95), 1.6);
  d = smin(d, cap(x, y, z, 0, 18.5, -.70, 5.5, 18.0, -.40, 1.40, 1.65), .9);
  d = smin(d, ell(x, y - 17.4, z + 1.7, 4.4, 2.4, 1.7), .8);
  // heart mirror: one great disc on the breastbone, held by crossing straps
  { const py = y - 14.75, pz = z - 2.86 - .02 * py, rr = hypot(x, py); d = smin(d, smax(rr - 1.95, abs(pz - .10) - .42, .12), .12); d = smin(d, hypot(rr - 1.86, pz - .52) - .175, .05); d = smin(d, ell(x, py, pz - .36, 1.50, 1.50, .46), .06); d = smin(d, hypot(rr - 1.22, pz - .70) - .055, .03); d = smin(d, hypot(rr - .62, pz - .79) - .045, .03);
    const n = 28, a = atan2(py, x); const k = (((a / (2 * PI) * n) % 1) + 1) % 1 - .5; d = smin(d, hypot(k / n * 2 * PI * 1.55, rr - 1.55, pz - .56) - .095, .03);
    // eight ruyi petals round the rim
    const k8 = (((a / (2 * PI) * 8) % 1) + 1) % 1 - .5; d = smin(d, ell(k8 / 8 * 2 * PI * 2.18, rr - 2.12, pz - .30, .42, .30, .24), .10); }
  // layered shoulder arcs sweeping down over the breastplate
  if (z > 0) { const zz = 3.05 * sqrt(max(1 - (x * x) / 34 - (y - 15.7) * (y - 15.7) / 12.5, 0)), s = z - zz - .12, rr = hypot(x - 6.3, (y - 18.9) * 1.05); for (let i = 0; i < 3; i++) d = smin(d, max(abs(rr - 2.7 - i * .62), abs(s)) - (i === 2 ? .14 : .085), .09); }
  d = smin(d, smax(box(x, y - 12.2, z - 3.0, .36, .95, .34, .08), -9, .01), .08);  d = smin(d, smax(ell(x, y - 12.7, z - .08, 5.50, 2.4, 3.24), abs(y - 12.75) - .22, .08), .08);
  // carved trim lines on flanks
  { const w = 11.6 + 1.3 * sin(x * .8); const q = abs(((y - w) / .62) % 1 - .5); if (y < 12.8 && y > 9 && x > 1.7) d += .05 * exp(-q * q * 90) * sstep(1.7, 2.1, x); }
  // gorget rings
  for (let i = 0; i < 4; i++) { const R = 2.15 + i * .42, Y = 19.45 - i * .42 - .13 * (z > 0 ? z : z * -.25); d = smin(d, max(abs(hypot(x, (z + .20 - i * .06) * 1.02) - R - (Y - y) * .45) - .10, abs(y - Y) - .32) - .045, .05); }
  // belt
  { const q = (hypot(x / 4.45, z / 2.95) - 1) * 3.5; const b = max(abs(q) - .30, abs(y - 8.75) - .72); d = smin(d, b - .06, .10); d = smin(d, hypot(q - .30, y - 9.42) - .13, .05); d = smin(d, hypot(q - .30, y - 8.08) - .13, .05); }
  return d;
}
export const buildCuirass = () => mesh(cuirass, [-7.4, 7.6, -3.9], [7.4, 20.6, 4.4], .070, { ao: 3 });

// ---- PAULDRON (local: shoulder joint at origin, +X outwards) ------------------------------------------------
export function pauldron(x, y, z) {
  let d = 1e9; // three overlapping domes stepping down the arm
  for (let i = 0; i < 4; i++) { const Y = .55 - i * .92, R = 2.0 + i * .13; let s = ell(x - .25 - i * .16, y - Y, z, R, 1.62, R * .98); s = smax(s, -ell(x - .25 - i * .16, y - Y + .22, z, R - .16, 1.62, R * .98 - .16), .05); s = smax(s, Y - .30 - y, .05); s = smax(s, -x - 1.0 - y * .15, .08); const rr = hypot((x - .25 - i * .16) / (R * .985), z / (R * .965)); const rim = hypot((rr - 1) * R, y - (Y - .30)) - .115; d = min(d, smin(s, smax(rim, -x - 1.0, .05), .05)); }
  return d;
}
export const buildPauldron = () => mesh(pauldron, [-1.5, -3.3, -2.8], [3.4, 2.5, 2.8], .05, { ao: 1.2 });

// ---- ARMS (jade) ------------------------------------------------------------------------------------------
export const UA = 4.7, FA = 4.35;
export function upperArm(x, y, z) {
  let d = cap(x, y, z, 0, 0, 0, 0, -UA, 0, 1.02, .80); d = smin(d, ell(x - .10, y + .7, z, 1.45, 1.6, 1.35), .5);
  d = smin(d, ell(x + .05, y + 2.35, z - .42, .88, 1.45, .82), .35); d = smin(d, ell(x + .1, y + 2.3, z + .45, .92, 1.6, .78), .35); d = smax(d, -cap(x, y, z, .92, -1.7, .12, .95, -3.6, .05, .06), .25);
  d = smin(d, chain(x, y, z, [[.35, -1.2, 1.12, .035], [.05, -2.0, 1.30, .045], [.30, -2.9, 1.18, .04], [.05, -3.9, .86, .03]], .05), .06); return d;
}
export function foreArm(x, y, z) {
  let d = cap(x, y, z, 0, 0, 0, 0, -FA, 0, .84, .56); d = smin(d, ell(x - .15, y + 1.15, z - .1, .98, 1.5, .92), .4); d = smin(d, sph(x, y - .05, z + .2, .82), .3); return d;
}
export const buildUpperArm = () => mesh(upperArm, [-1.8, -5.9, -1.8], [1.8, 1.8, 1.8], .052, { ao: 1.6, attr: (x, y) => 0 });
export const buildForeArm = () => mesh(foreArm, [-1.4, -5.2, -1.4], [1.4, 1.2, 1.4], .05, { ao: 1.6 });

// ---- HANDS (articulated jade): wrist at origin, fingers along -Y, palm faces +Z ------------------------------
export function palm(x, y, z) { // x>0 thumb side
  let d = box(x + .02, y + .92, z + .02, .74, .74, .27, .24); d = smin(d, cap(x, y, z, 0, .15, 0, 0, -.5, 0, .50, .46), .25);
  d = smin(d, ell(x - .46, y + .66, z - .20, .36, .52, .28), .16); d = smin(d, ell(x + .42, y + .78, z - .16, .30, .58, .22), .16);
  for (let i = 0; i < 4; i++) { const X = .57 - i * .375; d = smin(d, sph(x - X, y + 1.60 - (i === 3 ? .12 : i === 0 ? .04 : 0), z + .04, .225), .10); d = smin(d, cap(x, y, z, X * .55, -.35, -.26, X, -1.5, -.26, .045, .06), .10); }
  d = smax(d, -cap(x, y, z, -.5, -1.12, .34, .35, -1.28, .34, .03), .06); d = smax(d, -cap(x, y, z, .10, -.3, .33, .30, -1.1, .34, .03), .06); return d;
}
export const buildPalm = () => mesh(palm, [-1.05, -2.05, -.75], [1.15, .75, .8], .028, { ao: .6 });
export const seg = (L, r0, r1, nail) => (x, y, z) => { let d = cap(x, y, z, 0, 0, 0, 0, -L, 0, r0, r1); d = smin(d, ell(x, y + L * .55, z - .05, r0 * .92, L * .42, r0 * .95), .08); d = smin(d, sph(x, y, z + .02, r0 * 1.07), .05); d = smax(d, -cap(x, y, z, -r0, -.02, r0 * 1.0, r0, -.02, r0 * 1.0, .018), .04);
  if (nail) { d = smax(d, -box(x, y + L + r1 * .15, z + r1 * 1.02, r1 * .72, r1 * 1.15, .03, .02), .02); d = smin(d, box(x, y + L + r1 * .45, z + r1 * .90, r1 * .62, r1 * 1.25, .05, .04), .01); } return d; };
export const buildSeg = (L, r0, r1, nail) => mesh(seg(L, r0, r1, nail), [-.36, -L - .55, -.36], [.36, .36, .36], .022, { ao: .3 });

// ---- HALBERD HEAD: a dragon whose jaws gape around the root of the blade (local: shaft axis +Y = out of the mouth, +X = brow side = cutting edge).
// Only the skull is sculpted here; horns, whiskers and mane are smooth locks, see halberdGeo()
export function dragonSocket(x, y, z0) {
  const z = abs(z0);
  let d = cap(x, y, z, 0, -1.9, 0, 0, .1, 0, .50, .66); // neck, scaled
  if (y < .3) { const a = atan2(z, x), r = floor(y / .22), f = ((a * 2.55 + (r % 2 ? .5 : 0)) % 1 + 1) % 1 - .5, g = y / .22 - r; d -= .045 * max(0, 1 - hypot(f * 1.9, g - .15) * .95) * sstep(.3, .0, y); }
  d = smin(d, ell(x - .20, y - .45, z, .98, .95, .76), .24);
  d = smin(d, ell(x + .02, y - .80, z - .44, .46, .46, .30), .12);                                                                   // jaw muscle
  d = smin(d, cap(x, y, z, .50, .80, .16, 1.52, 1.84, .14, .52, .37), .20); d = smin(d, ell(x - 1.80, y - 2.08, z - .17, .33, .30, .27), .14);     // upper jaw along the edge, bulbous nose
  d = smax(d, -ell(x - 2.02, y - 2.26, z - .26, .11, .10, .13), .05); d = smin(d, torZ(x - 2.0, y - 2.2, z - .30, .15, .05), .05);
  d = smin(d, cap(x, y, z, -.28, .72, .14, -1.02, 1.90, .10, .44, .27), .18); d = smin(d, ell(x + 1.18, y - 2.12, z - .06, .22, .24, .22), .10);  // lower jaw along the spine
  for (let i = 0; i < 4; i++) { const t = i / 3; d = smax(d, -cap(x, y, z, .98 + t * .74, 1.00 + t * .66, 0, .86 + t * .74, 1.10 + t * .68, .56, .030), .05); } // wrinkles over the snout
  d = smin(d, cap(x, y, z, .18, 1.02, .60, .98, 1.86, .52, .085, .095), .05); d = smin(d, cap(x, y, z, .98, 1.86, .52, 1.62, 2.34, .38, .095, .08), .05); // rolled lips
  d = smin(d, cap(x, y, z, .10, 1.00, .60, -.42, 1.52, .52, .085, .085), .05); d = smin(d, cap(x, y, z, -.42, 1.52, .52, -.98, 2.26, .34, .085, .07), .05);
  for (let i = 0; i < 5; i++) { const t = i / 4, X = .46 + t * .92, Y = 1.32 + t * .82, L = i === 4 ? .72 : i === 3 ? .34 : .24; d = min(d, cap(x, y, z, X, Y, .54 - t * .10, X - L * .72, Y + L * .74, .50, .105, .012)); }
  for (let i = 0; i < 4; i++) { const t = i / 3, X = -.22 - t * .52, Y = 1.36 + t * .72, L = i === 3 ? .58 : .22; d = min(d, cap(x, y, z, X, Y, .52 - t * .10, X + L * .80, Y + L * .62, .50, .090, .012)); }
  d = smax(d, -ell(x - .66, y - .88, z - .80, .27, .22, .20), .06); d = min(d, sph(x - .66, y - .88, z - .56, .215));                 // eye
  d = smin(d, cap(x, y, z, 1.24, 1.22, .46, .92, .70, .70, .12, .17), .14); d = smin(d, cap(x, y, z, .92, .70, .70, .58, .36, .78, .17, .09), .14); // brow
  d = smin(d, cap(x, y, z, .74, 1.20, .66, .38, .86, .78, .060, .05), .09);                                                           // lower lid
  return d;
}
export const buildDragon = () => mesh(dragonSocket, [-1.6, -2.5, -1.15], [2.5, 3.1, 1.15], .031, { ao: .7 });
