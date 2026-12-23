// Armour, cloth-covered limbs, hands, boots. Sculpted SDF plates + parametric cloth, authored in bone-local metres.
import * as THREE from 'three';
import { smin, smax, ell, sph, cap, box, curve, sat, mix, sstep, meshSDF, rng, vnoise, sheet, merge, mirrorX } from './sdf.js';
import { wmat, goldMat, clothMat } from './mat.js';
import { makeHair, emptyStrands, scatter } from './hair.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const REST = { hips: [0, .94, 0], spine: [0, 1.04, 0], chest: [0, 1.20, 0], neck: [0, 1.475, -.012], head: [0, 1.535, 0], shoulder: [.192, 1.425, -.012], thigh: [.092, .915, 0] };
export const LEN = { upper: .285, fore: .268, thigh: .420, shin: .415 };

const tor = (u, v, w, cu, cv, cw, R, r) => Math.hypot(Math.hypot(u - cu, v - cv) - R, w - cw) - r;
/** Lion/taotie mask in a flattened frame: u right, v up, w out of the surface, face half-width ≈ 1 */
export function beast(U, v, w) {
  const u = Math.abs(U); let d = cap(u, v, w, .14, .30, .14, .74, .60, .03, .135, .075);
  const eye = sph(u, v, w, .36, .13, .10, .15); d = smin(d, eye, .03); d = Math.min(d, tor(u, v, w, .36, .13, .15, .175, .038));
  d = smin(d, ell(u, v, w, 0, -.08, .14, .23, .27, .27), .10); d = smin(d, sph(u, v, w, .15, -.17, .34, .10), .05);
  d = smin(d, cap(u, v, w, 0, -.33, .18, .62, -.20, .03, .115, .085), .07);
  d = Math.min(d, cap(u, v, w, .33, -.40, .15, .30, -.76, .20, .075, .012)); d = Math.min(d, cap(u, v, w, .12, -.42, .17, .12, -.55, .18, .055, .03));
  for (const [a, b, R, r] of [[.80, .02, .16, .060], [.70, -.40, .125, .050], [.44, .80, .14, .055], [.88, .44, .15, .058]]) { d = Math.min(d, tor(u, v, w, a, b, .04, R, r)); d = Math.min(d, sph(u, v, w, a, b, .03, .062)); }
  d = smin(d, cap(u, v, w, 0, .42, .10, 0, 1.02, .02, .12, .03), .05); d = Math.min(d, cap(u, v, w, .20, .66, .05, .24, 1.05, .0, .075, .02));
  return Math.min(d, cap(u, v, w, .62, .66, .06, 1.02, 1.06, .05, .075, .015));
}
const GOLD = [1.0, .60, .19], GOLD2 = [.78, .42, .13], RED = [.44, .018, .014];
// paint.a: 0 polished · .25 engraved scrolls · .5 mountain mail · 1 crimson enamel / leather
export const armorMat = () => goldMat({
  paint: true, f: 24, params: { color: 0xffffff, roughness: .26, side: THREE.DoubleSide },
  height: `float a=vPaint.a; float h=.62; if(a>.12&&a<.38) h=.30+.55*clouds2(p.xy*30.+p.z*9.); else if(a>=.38&&a<.62) h=shanwen(p.xy*36.+vec2(p.z*22.,0.)); return h;`, bump: .0021,
  color: `float a=vPaint.a; if(a>.87) diffuseColor.rgb=vPaint.rgb*(.85+.3*fbm(vOP*40.,3));`,
  metal: `metalnessFactor=mix(1.,.0,smoothstep(.84,.9,vPaint.a));`, rough: `if(vPaint.a>.87) roughnessFactor=.30;`,
});

export function buildBody(B, bones) {
  const R = rng(4242); const out = { meshes: [], hairs: [], skins: [] }; const armor = armorMat(); const AU = { color: [1, .60, .19], rough: .3, metal: 1 };
  const add = (g, bone, mat = armor, bake = AU) => { const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; m.userData.bake = bake; bone.add(m); out.meshes.push(m); return m; };
  const set3 = (o, c, a) => { o[0] = c[0]; o[1] = c[1]; o[2] = c[2]; o[3] = a; };

  // ------------------------------------------------ cuirass
  const ax = curve([[-.17, .114], [-.10, .118], [-.02, .134], [.06, .158], [.13, .172], [.19, .166], [.24, .128], [.285, .085]]), bz = curve([[-.17, .090], [-.10, .092], [-.02, .104], [.06, .118], [.13, .124], [.19, .108], [.24, .088], [.285, .076]]);
  const shell = (x, y, z) => { const a = ax(y), b = bz(y); return (Math.hypot(x / a, z / b) - 1) * Math.min(a, b) * .96; };
  const zf = (x, y) => bz(y) * Math.sqrt(Math.max(1 - (x / ax(y)) ** 2, .02));
  const strapX = (y) => .098 - (y - .19) * .35;
  const cuir = (X, y, z) => {
    const x = Math.abs(X); let d = shell(X, y, z);
    d = smin(d, ell(x, y, z, .070, .135, .050, .074, .060, .062), .035);
    if (z > 0) {
      const w = z - zf(x, y), r = Math.hypot(x - .078, y - .128);
      // beast face over the sternum, heart mirror on the belly, cloud scroll ribs sweeping to the flanks
      const s = .092, bu = X / s, bv = (y - .098) / s, bw = (z - zf(X, y)) / s; if (Math.abs(bu) < 1.5 && bv > -1.4 && bv < 1.5) d = smin(d, beast(bu, bv, bw) * s, .005);
      const rm = Math.hypot(X, y + .050); if (rm < .075) { const wm = z - zf(X, y); d = smin(d, Math.max(rm - .036, wm - .021 + rm * rm * 3.5), .005); d = smin(d, Math.hypot(rm - .040, wm - .011) - .0062, .004); d = Math.min(d, Math.hypot(rm - .023, wm - .020) - .0022); }
      for (const [y0, k, x0] of [[.030, .55, .062], [-.010, .45, .060], [-.050, .35, .058]]) if (x > x0 - .01) d = smin(d, Math.max(Math.hypot(y - y0 - (x - x0) * k - .010 * Math.sin((x - x0) * 60), w - .002) - .0056, x0 - x), .004);
      d = smin(d, Math.max(Math.abs(x - strapX(y)) - .017, Math.abs(w) - .013, .185 - y), .005);
    }
    const ring = (yy, t) => Math.hypot(shell(X, y, z) - .003, y - yy) - t; d = smin(d, ring(-.158, .0095), .004); d = smin(d, ring(-.132, .005), .003); d = smin(d, ring(.268, .011), .005); d = smin(d, ring(.244, .005), .003);
    d = smin(d, Math.hypot(Math.hypot(y - .175, z * .9) - .074, x - .158) - .009, .005);
    d = smax(d, -.165 - y, .004); return smax(d, y - .285, .004);
  };
  add(meshSDF(cuir, [-.21, -.19, -.16], [.21, .31, .21], .0031, { lip: 1.6, paint: (X, y, z, nx, ny, nz, o) => {
    const x = Math.abs(X), sh = shell(X, y, z), r = Math.hypot(x - .078, y - .128); let c = GOLD, a = 0;
    if (sh < .0045 && z > -.02) { c = GOLD2; a = .5; } if (z <= -.02 && sh < .004) { c = GOLD2; a = .25; }
    const rm = Math.hypot(X, y + .050); if (z > 0 && rm < .036 && rm > .025) { c = RED; a = 1; } if (z > 0 && Math.abs(x - strapX(y)) < .0105 && y > .192 && y < .25) { c = RED; a = 1; } if (y > -.151 && y < -.139) { c = RED; a = 1; }
    set3(o, c, a); } }), B.chest);
  // standing gorget collar behind the neck
  add(sheet((u, v) => { const a = mix(-2.5, 2.5, u) + Math.PI, r = .098 + .034 * v, h = .245 + .085 * v * (.35 + .65 * Math.pow(Math.max(-Math.cos(a), 0), .6)); return [Math.sin(a) * r * 1.08, h, Math.cos(a) * r - .014]; }, 60, 10, .005), B.chest, goldMat({ height: `return .35+.6*meander(vec2(uv.x*22.,uv.y*2.));`, bump: .0016, params: { side: THREE.DoubleSide } }));

  // ------------------------------------------------ scarf round the neck
  const scarf = (x, y, z) => { const a = Math.atan2(x, z), r = Math.hypot(x, z * 1.06); let d = 1; for (let i = 0; i < 4; i++) { const yy = .235 + i * .024 + .012 * Math.sin(a * 2 + i * 1.7) + (i === 0 ? -.022 * Math.max(Math.cos(a), 0) : 0), rr = .103 - i * .007 + .006 * Math.sin(a * 3 + i * 2.1) + .010 * Math.max(Math.cos(a), 0); d = smin(d, Math.hypot(r - rr, (y - yy) * .9) - .0185 - .003 * Math.sin(a * 11 + i * 3 + y * 60), .009); } return smin(d, ell(x, y, z, .035, .215, .118, .026, .022, .022), .012); };
  add(meshSDF(scarf, [-.15, .15, -.15], [.15, .36, .17], .0036, { lip: 1.7 }), B.chest, clothMat(.40, .014, .016, { height: `return fbm(p*vec3(60.,160.,60.),3);`, bump: .0025 }), { color: [.42, .02, .02], rough: .8, metal: 0 });

  // ------------------------------------------------ pauldrons (left; mirrored for right)
  const E1 = (x, y, z) => ell(x, y, z, .012, .008, 0, .110, .096, .120), E2 = (x, y, z) => ell(x, y, z, .030, -.034, 0, .104, .092, .114), E3 = (x, y, z) => ell(x, y, z, .040, -.082, 0, .096, .088, .104);
  const paul = (x, y, z) => {
    const lay = (e, cx, cut) => { const wav = cut + .010 * Math.cos(Math.atan2(z, x - cx + .001) * 5) - .02 * sat((x - .05) / .1); let d = smax(e, wav - y, .006); d = Math.max(d, -.070 - x); return smin(d, Math.max(Math.hypot(e - .001, y - wav) - .0062, -.070 - x), .003); };
    const e1 = E1(x, y, z); let d = Math.min(lay(E3(x, y, z), .040, -.150), lay(E2(x, y, z), .030, -.092), lay(e1, .012, -.036));
    const px = (x - .012) * .82 + z * .57, pz = -(x - .012) * .57 + z * .82; if (px > 0) { const k = .064; d = smin(d, beast(pz / k, (y - .026) / k, e1 / k) * k, .004); }
    d = smin(d, cap(x, y, z * 1.25, .070, .070, -.01, .150, .108, -.02, .026, .018), .02); d = smin(d, cap(x, y, z * 1.25, .150, .108, -.02, .205, .165, -.035, .018, .012), .012); d = smin(d, cap(x, y, z, .205, .165, -.028, .222, .222, -.045, .012, .002), .008);
    d = smin(d, cap(x, y, z, .045, .085, .035, .100, .128, .05, .014, .003), .010); return smin(d, cap(x, y, z, .040, .085, -.055, .095, .128, -.085, .014, .003), .010);
  };
  const pg = meshSDF(paul, [-.085, -.175, -.145], [.245, .24, .145], .0031, { lip: 1.6, paint: (x, y, z, nx, ny, nz, o) => { let c = GOLD, a = 0; if (Math.abs(E1(x, y, z)) < .003) { c = GOLD2; a = .25; } else if (Math.abs(E2(x, y, z)) < .0025) { c = RED; a = 1; } else if (Math.abs(E3(x, y, z)) < .0025) { c = GOLD2; a = .5; } set3(o, c, a); } });
  add(pg, B.padL); add(mirrorX(pg), B.padR);

  // ------------------------------------------------ sleeves and trousers (skinned tubes)
  const bi = (b) => bones.indexOf(b);
  const skinMesh = (g, mat, bake, wfn) => { const P = g.attributes.position, n = P.count, si = new Uint16Array(n * 4), sw = new Float32Array(n * 4); for (let i = 0; i < n; i++) { const w = wfn(P.getX(i), P.getY(i), P.getZ(i)); for (let k = 0; k < w.length; k++) { si[i * 4 + k] = bi(w[k][0]); sw[i * 4 + k] = w[k][1]; } } g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4)); const m = new THREE.SkinnedMesh(g, mat); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.userData.bake = bake; out.skins.push(m); out.meshes.push(m); return m; };
  const weld = (g, seg, nv) => { const N = g.attributes.normal, w = seg + 1; for (let j = 0; j <= nv; j++) { const a = j * w, b = a + seg, x = N.getX(a) + N.getX(b), y = N.getY(a) + N.getY(b), z = N.getZ(a) + N.getZ(b), l = Math.hypot(x, y, z) || 1; N.setXYZ(a, x / l, y / l, z / l); N.setXYZ(b, x / l, y / l, z / l); } return g; };
  const cSleeve = clothMat(.34, .012, .014, { height: `return fbm(p*vec3(40.,95.,40.),3);`, bump: .003, color: `float g=clouds2(vUU*vec2(9.,13.)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.75,.36,.08),smoothstep(.55,.8,g)*.55);` });
  const cPants = clothMat(.085, .018, .050, { height: `return fbm(p*vec3(34.,70.,34.),3);`, bump: .0035, color: `float g=clouds2(vUU*vec2(7.,15.)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.55,.27,.07),smoothstep(.6,.85,g)*.5);` });
  const srad = curve([[0, .056], [.2, .060], [.42, .058], [.52, .068], [.62, .066], [.70, .050], [1, .042]]), prad = curve([[0, .098], [.12, .098], [.35, .088], [.47, .084], [.54, .086], [.60, .070], [.8, .058], [1, .045]]);
  for (const s of [1, -1]) {
    const L = s > 0; const fold = (v, a) => 1 + .05 * Math.sin(a * 3 + v * 23) + .035 * Math.sin(a * 5 - v * 41 + s);
    const limb = (org, LA, total, rad, soft, bA, bB, mat, bake) => skinMesh(weld(sheet((u, v) => { const a = u * Math.PI * 2, r = rad(v) * fold(v, a); return [org[0] + Math.sin(a) * r, org[1] - v * total, org[2] + Math.cos(a) * r]; }, 40, 60), 40, 60), mat, bake, (x, y) => { const k = sstep(LA - soft, LA + soft, org[1] - y); return [[bA, 1 - k], [bB, k]]; });
    limb([s * REST.shoulder[0], REST.shoulder[1], REST.shoulder[2]], LEN.upper, LEN.upper + LEN.fore * .6, srad, .055, L ? B.uArmL : B.uArmR, L ? B.fArmL : B.fArmR, cSleeve, { color: [.36, .015, .016], rough: .8, metal: 0 });
    limb([s * REST.thigh[0], REST.thigh[1], REST.thigh[2]], LEN.thigh, LEN.thigh + LEN.shin * .8, prad, .07, L ? B.thighL : B.thighR, L ? B.shinL : B.shinR, cPants, { color: [.10, .022, .055], rough: .8, metal: 0 });
  }
  skinMesh(weld(sheet((u, v) => { const a = u * Math.PI * 2; return [Math.sin(a) * mix(.120, .108, v), mix(.95, 1.10, v), Math.cos(a) * mix(.094, .084, v)]; }, 56, 14), 56, 14), goldMat({ params: { side: THREE.DoubleSide }, height: `return scales(uv*vec2(34.,9.));`, bump: .003 }), { color: [.8, .45, .15], rough: .4, metal: 1 }, (x, y) => { const k = sstep(.97, 1.09, y); return [[B.hips, 1 - k], [B.chest, k]]; });

  // ------------------------------------------------ bracers
  const brad = curve([[-.24, .0405], [-.21, .0385], [-.12, .046], [-.05, .054], [-.01, .056], [.02, .062]]);
  const brac = (x, y, z) => { const a = Math.atan2(x, z), r = Math.hypot(x, z), top = .012 + .030 * Math.max(-Math.cos(a), 0) ** 3 + .006 * Math.cos(a * 6), rr = brad(y); let d = smax((r - rr) * .97, y - top, .004); d = smax(d, -.238 - y, .004); d = Math.min(d, Math.hypot(r - rr - .001, y - top) - .0052, Math.hypot(r - rr - .001, y + .234) - .0058, Math.hypot(r - rr, y + .214) - .0030, Math.hypot(r - rr, y + .030) - .0032);
    const k = .032, u = Math.atan2(Math.sin(a - Math.PI), Math.cos(a - Math.PI)) * rr / k; return Math.abs(u) < 1.5 ? smin(d, beast(u, (y + .085) / k, (r - rr) / k) * k, .003) : d; };
  const bg = meshSDF(brac, [-.08, -.25, -.08], [.08, .06, .08], .0027, { lip: 1.6, paint: (x, y, z, nx, ny, nz, o) => { let c = GOLD, a = 0; if (Math.hypot(x, z) - brad(y) < .0022) { c = GOLD2; a = .25; if (y < -.216) { c = RED; a = 1; } } set3(o, c, a); } });
  add(bg, B.fArmL); add(mirrorX(bg), B.fArmR);

  // ------------------------------------------------ belt, buckle, sash wrap (hips-local, y 0 = .94)
  const wa = (y) => .122 + .05 * Math.max(-y, 0) + .02 * Math.max(y - .05, 0), wb = (y) => .097 + .05 * Math.max(-y, 0), wshell = (x, y, z) => (Math.hypot(x / wa(y), z / wb(y)) - 1) * wb(y);
  const belt = (X, y, z) => { const x = Math.abs(X), sh = wshell(X, y, z); let d = Math.max(Math.abs(sh - .006) - .007, Math.abs(y - .055) - .024); d = smin(d, Math.hypot(sh - .014, Math.abs(y - .055) - .024) - .0058, .003);
    if (z > .02) { const zz = wb(y) * Math.sqrt(Math.max(1 - (X / wa(y)) ** 2, .02)) + .012, k = .058; d = smin(d, Math.max(Math.hypot(X * .95, y - .05) - .062, Math.abs(z - zz) - .012), .006); d = smin(d, beast(X / k, (y - .046) / k, (z - zz - .008) / k) * k, .004); }
    for (const a of [.95, 1.75, 2.5]) { const px = Math.sin(a) * wa(.055), pz = Math.cos(a) * wb(.055); if (Math.hypot(x - px, y - .055, z - pz) < .06) { d = smin(d, sph(x, y, z, px * 1.08, .055, pz * 1.08, .020), .006); const nn = Math.hypot(px, pz), dn = ((x - px) * px + (z - pz) * pz) / nn, tt = Math.sqrt(Math.max((x - px) ** 2 + (z - pz) ** 2 - dn * dn, 0)); d = Math.min(d, Math.hypot(Math.hypot(tt, y - .055) - .027, dn - .016) - .0045); } } return d; };
  add(meshSDF(belt, [-.18, -.03, -.15], [.18, .13, .20], .0030, { lip: 1.6, paint: (X, y, z, nx, ny, nz, o) => { const e = wshell(X, y, z) < .0145 && Math.abs(y - .055) < .0185; set3(o, e ? RED : GOLD, e ? 1 : 0); } }), B.hips);
  const wrap = (x, y, z) => { const a = Math.atan2(x, z), sh = wshell(x, y, z); let d = 1; for (let i = 0; i < 4; i++) d = smin(d, Math.hypot(sh - .004 - .003 * Math.sin(a * 7 + i * 2.6), (y - .088 - i * .017 - .009 * Math.sin(a + i * 2)) * .95) - .0135, .007); return smin(d, ell(x, y, z, .104, .10, .075, .030, .026, .026), .012); };
  add(meshSDF(wrap, [-.17, .05, -.14], [.17, .18, .14], .0038, { lip: 1.7 }), B.hips, clothMat(.46, .016, .012, { height: `return fbm(p*vec3(50.,190.,50.),3);`, bump: .0022 }), { color: [.46, .02, .015], rough: .8, metal: 0 });

  // ------------------------------------------------ hip tassets: lamellar plates (hinge at the top, hang along -Y)
  const tas = (wT, wB, L, bend, rows) => { const parts = []; for (let row = 0; row < rows; row++) parts.push(sheet((u, v) => { const t = (row + v * 1.18) / rows, s = u * 2 - 1, w = mix(wT, wB, Math.min(t, 1)), pt = row === rows - 1 ? .030 * (1 - Math.abs(s) ** 1.6) * v : 0, a = s * w / bend; return [Math.sin(a) * bend, -t * L - pt, (Math.cos(a) - 1) * bend + .020 * v - .010 + .004 * Math.sin(v * Math.PI)]; }, 30, 8, -.0045)); return merge(parts); };
  const tm = goldMat({ params: { side: THREE.DoubleSide }, height: `float rim=smoothstep(.13,.07,min(min(uv.x,1.-uv.x)*2.2,(1.-uv.y)*.75)); float sl=smoothstep(.03,.09,abs(fract(uv.x*7.)-.5)); return .25+.35*sl*(1.-rim)+.6*rim+.25*(1.-rim)*clouds2(vec2(uv.x*7.,uv.y*1.6+2.));`, bump: .0026, color: `float rim=smoothstep(.13,.07,min(min(vUU.x,1.-vUU.x)*2.2,(1.-vUU.y)*.75)); diffuseColor.rgb=mix(diffuseColor.rgb*vec3(.86,.70,.55),diffuseColor.rgb,rim);` }), TB = { color: [.95, .56, .18], rough: .35, metal: 1 };
  const tg = tas(.070, .100, .34, .16, 6), tgb = tas(.055, .075, .24, .14, 4); add(tg, B.tasL, tm, TB); add(tg.clone(), B.tasR, tm, TB); add(tgb, B.tasBL, tm, TB); add(tgb.clone(), B.tasBR, tm, TB);

  // ------------------------------------------------ greaves with beast knee guard
  const grad = curve([[-.36, .046], [-.33, .043], [-.24, .053], [-.14, .064], [-.05, .066], [.03, .070]]), grr = (a, y) => grad(y) + .010 * Math.max(Math.cos(a), 0) ** 8 * sstep(-.34, -.2, y);
  const gre = (x, y, z) => { const a = Math.atan2(x, z), r = Math.hypot(x, z + .004), rr = grr(a, y), top = -.015 + .075 * Math.max(Math.cos(a), 0) ** 2.2; let d = smax((r - rr) * .95, y - top, .004); d = smax(d, -.350 - y, .004); d = Math.min(d, Math.hypot(r - rr - .001, y - top) - .0056, Math.hypot(r - rr - .002, y + .345) - .0068, Math.hypot(r - rr, y + .318) - .0034);
    if (z > 0) { const k = .046; d = smin(d, beast(a * rr / k, (y + .012) / k, (r - rr) / k) * k, .003); } if (y < -.085) d = smin(d, Math.hypot((Math.abs(a) - .42 - .28 * sstep(-.1, -.3, y)) * rr, r - rr) - .0036, .003); return d; };
  const gg = meshSDF(gre, [-.10, -.37, -.10], [.10, .10, .13], .0030, { lip: 1.7, paint: (x, y, z, nx, ny, nz, o) => { const a = Math.atan2(x, z); let c = GOLD, k = 0; if (Math.hypot(x, z + .004) - grr(a, y) < .0026) { if (Math.abs(a) < .40 + .28 * sstep(-.1, -.3, y)) { c = GOLD2; k = .25; } else { c = Math.abs(((y * 14) % 1 + 1) % 1 - .5) < .10 ? RED : [.075, .016, .018]; k = 1; } } set3(o, c, k); } });
  add(gg, B.shinL); add(mirrorX(gg), B.shinR);

  // ------------------------------------------------ cloud-toe boots (ankle-local, sole at y=-.085)
  const boot = (x, y, z) => { let d = cap(x, y, z, 0, .07, -.008, 0, -.02, -.006, .050, .047); d = smin(d, ell(x, y, z, 0, -.045, -.022, .045, .042, .062), .03); d = smin(d, ell(x, y, z, .003, -.045, .070, .047, .036, .098), .035); d = smin(d, cap(x, y, z, 0, -.052, .135, 0, -.030, .190, .031, .019), .03);
    for (let i = 0; i < 9; i++) { const t = i / 8, a = -1.2 + t * 4.6, r = mix(.040, .012, t); d = smin(d, sph(x, y, z, 0, .010 + Math.sin(a) * r, .192 + Math.cos(a) * r, mix(.017, .012, t)), .008); }
    d = smin(d, Math.hypot(Math.hypot(x, z + .008) - .051, y - .062) - .008, .004); d = Math.min(d, box(x, y, z, 0, -.073, .055, .046 - .10 * Math.max(z - .10, 0), .0125, .135, .008)); return Math.max(d, -.0855 - y); };
  const bog = meshSDF(boot, [-.07, -.09, -.10], [.07, .09, .25], .0032, { lip: 1.6, paint: (x, y, z, nx, ny, nz, o) => { let c = [.055, .018, .030], a = 1; if (y < -.0665 && z < .195) c = [.42, .30, .18]; else if (y > .050 || (z > .150 && y > -.05) || (Math.abs(y + .012 + .05 * Math.sin(z * 26 + .6)) < .006 && z > -.03) || Math.abs(z + .045) < .005) { c = GOLD; a = 0; } set3(o, c, a); } });
  add(bog, B.footL); add(mirrorX(bog), B.footR);
  buildHands(B, bones, out, R); return out;
}

// left hand at rest: fingers along -Y, palm +Z, thumb +X. Joint origins relative to the wrist.
export const FING = [
  { b: [.030, -.030, .008], d: [.70, -.66, .27], l: [.040, .034, .028], r: [.0138, .0098] },
  { b: [.0300, -.094, .001], d: [.085, -1, .0], l: [.041, .028, .023], r: [.0112, .0082] },
  { b: [.0098, -.100, .001], d: [.02, -1, .0], l: [.046, .031, .024], r: [.0115, .0083] },
  { b: [-.0112, -.096, .001], d: [-.045, -1, .0], l: [.042, .029, .023], r: [.0110, .0080] },
  { b: [-.0300, -.086, .001], d: [-.12, -1, .0], l: [.033, .023, .020], r: [.0098, .0072] },
];
export const fingerJoints = () => FING.map(f => { const d = new THREE.Vector3(...f.d).normalize(), p = [new THREE.Vector3(...f.b)]; for (const l of f.l) p.push(p[p.length - 1].clone().addScaledVector(d, l)); return p; });
function buildHands(B, bones, out, R) {
  const J = fingerJoints();
  const sdf = (x, y, z) => { let d = box(x, y, z, 0, -.055, -.001, .037, .046, .0145, .013); d = smin(d, cap(x, y, z, 0, .03, 0, 0, -.02, 0, .0275, .029), .025); d = smin(d, ell(x, y, z, .024, -.040, .012, .017, .028, .014), .012); d = smin(d, ell(x, y, z, -.024, -.050, .010, .013, .032, .012), .012); d = smax(d, -ell(x, y, z, .001, -.062, .030, .015, .024, .015), .012);
    let fs = 1; J.forEach((p, i) => { const f = FING[i]; let q = 1; for (let k = 0; k < 3; k++) { const r0 = mix(f.r[0], f.r[1], k / 3), r1 = mix(f.r[0], f.r[1], (k + 1) / 3); q = smin(q, cap(x, y, z, p[k].x, p[k].y, p[k].z, p[k + 1].x, p[k + 1].y, p[k + 1].z, r0, r1), .004); q = smin(q, sph(x, y, z, p[k].x, p[k].y, p[k].z - .0015, r0 * 1.10), .004); } fs = i ? smin(fs, q, .002) : q; });
    return smin(d, fs, .010); };
  const nail = (x, y, z) => { let m = 1; for (const p of J) { const t = p[3], q = p[2], ax = t.x - q.x, ay = t.y - q.y, l = Math.hypot(ax, ay); m = Math.min(m, Math.hypot(x - t.x - ax / l * .002, (y - t.y - ay / l * .002) * .8, z - t.z + .006) - .0062); } return m; };
  const g = meshSDF(sdf, [-.075, -.225, -.04], [.105, .045, .045], .0021, { lip: 1.6, paint: (x, y, z, nx, ny, nz, o) => { const n = .88 + .24 * vnoise(x * 160, y * 160, z * 160); let r = .60, gg = .255, b = .145; const m = (A, C, D, k) => { k = sat(k); r = mix(r, A, k); gg = mix(gg, C, k); b = mix(b, D, k); }; m(.74, .36, .22, sstep(-.1, .6, nz) * .8); for (const p of J) for (let k = 1; k < 3; k++) m(.52, .16, .09, sstep(.013, .006, Math.hypot(x - p[k].x, y - p[k].y, z - p[k].z)) * .35 * sstep(.2, -.5, nz)); const back = sstep(.1, -.35, nz) * sstep(-.098, -.082, y); m(.24, .08, .022, back); if (nail(x, y, z) < 0 && nz < .25) m(.06, .025, .018, 1); o[0] = r * n; o[1] = gg * n; o[2] = b * n; o[3] = back; } });
  const P = g.attributes.position.array, n = P.length / 3;
  const weights = (names) => { const si = new Uint16Array(n * 4), sw = new Float32Array(n * 4);
    for (let i = 0; i < n; i++) { const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; let bf = 0, bd = 9; J.forEach((p, f) => { for (let k = 0; k < 3; k++) { const d = cap(x, y, z, p[k].x, p[k].y, p[k].z, p[k + 1].x, p[k + 1].y, p[k + 1].z, .008); if (d < bd) { bd = d; bf = f; } } });
      const pd = box(x, y, z, 0, -.045, 0, .036, .048, .014, .01), p = J[bf], dir = p[1].clone().sub(p[0]).normalize(), s = (x - p[0].x) * dir.x + (y - p[0].y) * dir.y + (z - p[0].z) * dir.z, l = FING[bf].l, sf = .006;
      const k0 = sstep(-sf * (bf ? 1.2 : 2.2), sf, s) * (bd < pd + .004 || s > .002 ? 1 : 0), k1 = sstep(l[0] - sf, l[0] + sf, s), k2 = sstep(l[0] + l[1] - sf, l[0] + l[1] + sf, s);
      [[0, 1 - k0], [1 + bf * 3, k0 * (1 - k1)], [2 + bf * 3, k0 * k1 * (1 - k2)], [3 + bf * 3, k0 * k1 * k2]].forEach(([b, w], q) => { si[i * 4 + q] = bones.indexOf(names[b]); sw[i * 4 + q] = w; }); } return [si, sw]; };
  const mat = wmat({ color: 0xffffff, roughness: .55 }, { paint: true, height: `float a=vnoise(p*1400.)*.4+vnoise(p*600.)*.6; float cr=smoothstep(.35,.5,ridged2(p.xy*vec2(190.,90.),3)); return a+cr*1.3;`, bump: .00018, emissive: `totalEmissiveRadiance+=diffuseColor.rgb*wrapSSS(normal,vec3(.95,.30,.16),.5)*.20*(1.-vPaint.a);` });
  for (const s of [1, -1]) { const names = s > 0 ? B.handBonesL : B.handBonesR, hg = s > 0 ? g.clone() : mirrorX(g), [si, sw] = weights(names); hg.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); hg.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4));
    const w = names[0].userData.rest; hg.translate(w.x, w.y, w.z); const m = new THREE.SkinnedMesh(hg, mat); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.userData.bake = { rough: .6, metal: 0 }; out.skins.push(m); out.meshes.push(m);
    // fur on the back of hand and wrist (rigid with the palm)
    const H = emptyStrands(), d = V(0, 0, 0); scatter(g, 4200, R, (p, q, a) => (p.y > -.098 && p.y < .02 ? a * a : 0), (p, q) => { d.set((R() - .5) * .5, -1, -.15); d.addScaledVector(q, -d.dot(q) * .7).normalize(); const v = R(), l = .5 + .6 * v; H.root.push(s * p.x, p.y, p.z); H.nrm.push(s * q.x, q.y, q.z); H.dir.push(s * d.x, d.y, d.z); H.prm.push((.010 + .012 * R()) * sstep(-.104, -.07, p.y) + .003, .00075, .12, R()); H.colr.push(mix(.27, .66, v) * l, mix(.062, .26, v) * l, mix(.009, .045, v) * l, 0); H.clump.push(0, 0, 0); });
    const hm = makeHair(H); names[0].add(hm); out.hairs.push(hm); }
}
