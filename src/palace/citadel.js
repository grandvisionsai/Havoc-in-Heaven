// The Hall of Miraculous Mist: the hero landmark. A five-tiered golden hall on a red-walled mountain fortress that steps down
// to either side, a lantern-lit grand stair on the axis, a turning sun-halo behind it and the radiance that halo gives off.
import * as THREE from 'three';
import { GB, M, terraceRect, stairs, runner, rng, lerp } from './kit.js';
import { hall, pagoda, clump } from './building.js';
import { cliff, Falls } from './cliffs.js';
import { instance, mtx } from './gate.js';
import { NOISE, SKY, FOG } from '../glsl.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const CITADEL = { K: 1.3, z: -4300, hallTop: 0 };

/** local units (scaled by K about the mountain axis). Returns {falls, puffs} for the city's transparent pass. */
export function buildCitadel(mats, cit, fxCit, banners) {
  const R0 = rng(4177), z = CITADEL.z, falls = new Falls(), puffs = []; const mk = (fn) => { const g = new GB(); fn(g); return g.build(); };
  const ub = (k, o = {}) => mats.uber({ uTileM: { value: k }, uGild: { value: 1 }, uLamp: { value: 1.9 }, uGlowK: { value: 5 }, ...o });
  const T = cliff(21, 980, 1300, { nA: 330, nV: 170, lobes: 7, ledges: 8, foot: 260, flute: .075 }), m = mtx(0, 0, z, .7); instance(T.geo, mats.cliff, [m], cit);
  const wp = (p) => V(p[0], p[1], p[2]).applyMatrix4(m);
  const g = new GB(); g.push(0, 0, z + 60);
  // --- three great terraces
  const TE = [[820, 600, 1050, 1180], [680, 500, 1180, 1290], [545, 420, 1290, 1390]], Y = 1390;
  const windows = (n, w, x0, x1, y, h, zf, skip = 0) => { g.mat(M.LATTICE); for (let q = 0; q < n; q++) { const x = lerp(x0, x1, (q + .5) / n); if (Math.abs(x) < skip) continue; const v = [[-w, 0, 0, .9], [w, 0, 3, .9], [w, h * .78, 3, 4.6], [0, h, 1.5, 5.6], [-w, h * .78, 0, 4.6]].map(p => g.v(x + p[0], y + p[1], zf, 0, 0, 1, p[2], p[3], .95)); g.tri(v[0], v[1], v[2]); g.tri(v[0], v[2], v[3]); g.tri(v[0], v[3], v[4]); } };
  for (const [w, d, a, b] of TE) {
    terraceRect(g, w, d, a, b, { rail: 11, step: 24, lod: 1, gapX: 118 }); const h = b - a, hb = h * .56, yb = a + h * .52; g.mat(M.WALL).box(0, yb, 0, w * 2 + 3, hb, d * 2 + 3, { aoB: .7 }); g.mat(M.GOLD).box(0, yb + hb / 2, 0, w * 2 + 9, 5, d * 2 + 9).box(0, yb - hb / 2, 0, w * 2 + 9, 5, d * 2 + 9);
    windows(Math.round(w / 21), 9, -w + 14, w - 14, yb - hb * .36, hb * .72, d + 2.2, 132); for (const s of [-1, 1]) { g.push(0, 0, 0, s * Math.PI / 2); windows(Math.round(d / 21), 9, -d + 14, d - 14, yb - hb * .36, hb * .72, w + 2.2); g.pop(); }
  }
  g.mat(M.MASON).box(0, 770, 0, 1500, 560, 1080, { uvs: .05, aoB: .5 });
  // --- red bastions stepping down and outward on both flanks (Potala-like), each with its own hall or tower
  const hs = [], pg = []; const bastion = (x, zz, ry, w, d, y1, h) => { g.push(x, y1, zz, ry); const mb = h * .40; g.mat(M.MASON).box(0, -h + mb / 2 - 210, 0, w * 2 + 12, mb + 420, d * 2 + 12, { uvs: .05, aoB: .4 }); g.mat(M.WALL).box(0, -(h - mb) / 2, 0, w * 2, h - mb, d * 2, { uvs: .05, aoB: .7 }); g.mat(M.GOLD).box(0, -2.5, 0, w * 2 + 12, 6, d * 2 + 12).box(0, -h + mb, 0, w * 2 + 15, 6, d * 2 + 15).box(0, -21, 0, w * 2 + 5, 3, d * 2 + 5); g.mat(M.PAINT).box(0, -12, 0, w * 2 + 6, 15, d * 2 + 6, { uvs: .06 });
    const rows = Math.max(1, Math.round((h - mb) / 62)); for (let r = 0; r < rows; r++) { const y = -(h - mb) + 14 + r * ((h - mb) - 34) / rows; windows(Math.round(w / 15), 6.5, -w + 8, w - 8, y, 34, d + 1.2); for (const s of [-1, 1]) { g.push(0, 0, 0, s * Math.PI / 2); windows(Math.round(d / 15), 6.5, -d + 8, d - 8, y, 34, w + 1.2); g.pop(); } } g.pop(); };
  const W = [[262, 700, 96, 90, 1075, 250, 'h', 1.15], [452, 742, 92, 84, 985, 240, 'p', .50], [630, 724, 86, 84, 880, 230, 'h', 1.0], [792, 640, 82, 84, 770, 230, 'p', .40], [932, 500, 78, 80, 655, 220, 'h', .85], [1050, 320, 70, 76, 540, 220, 'p', .30], [300, 905, 74, 60, 850, 230, 'h', .8], [500, 900, 66, 56, 730, 220, 'h', .7]];
  for (const s of [-1, 1]) for (const [x, zz, w, d, y1, h, k, sc] of W) { const ry = s * Math.min(.55, Math.atan2(x, 1500) * .9); bastion(s * x, zz, ry, w, d, y1, h); (k === 'h' ? hs : pg).push(mtx(s * x, y1, z + 60 + zz, ry, sc)); }
  // flanking towers: tall beside the hall, but always a clear step below it
  for (const s of [-1, 1]) pg.push(mtx(s * 690, 1180, z + 60 + 330, s * .2, .84), mtx(s * 760, 1180, z + 60 - 330, s * .1, .98), mtx(s * 470, 1290, z + 60 - 380, s * .3, .92)); for (const s of [-1, 1]) hs.push(mtx(s * 440, 1290, z + 60 + 440, 0, 1.0), mtx(s * 330, 1180, z + 60 + 540, 0, .9));
  // --- the grand stair: one unbroken ribbon from the cloud sea to the hall doors
  const lamp = (x, y, zz, k = 1) => { g.push(x, y, zz, 0, k); g.mat(M.JADE).lathe([[5, 0], [5, 3], [2.6, 5], [2.4, 20], [5, 23]], 8); g.mat(M.GOLD).lathe([[5.5, 23], [7.5, 26]], 10); g.mat(M.GLOW).lathe([[5.5, 25], [7.6, 31], [6.4, 38], [2.2, 45], [0, 49]], 10); g.pop(); };
  const run = [[1500, 150], [1270, 420], [1040, 710], [820, 960], [600, 1180], [500, 1290], [420, 1390]];
  for (let k = 0; k < run.length - 1; k++) { const [za, ya] = run[k], [zb, yb] = run[k + 1], flat = k < 4 ? 46 : 6; stairs(g, 118, za - flat, ya, zb, yb, { n: 70, rail: 12, lod: 1 }); runner(g, 37, za - flat, ya, zb, yb, 2.2); if (k < 5) { g.push(0, 0, za); terraceRect(g, 196, 58, ya - 60, ya, { rail: 10, step: 20, lod: 1, gapX: 118 }); g.mat(M.MASON).box(0, ya - 330, -40, 340, 560, 150, { uvs: .06 }); g.mat(M.WALL).box(0, ya - 34, 60, 392, 44, 3, { aoB: .6 }); g.pop(); runner(g, 37, za + 56, ya, za - flat, ya, 2.2); for (const s of [-1, 1]) { lamp(s * 150, ya, za + 34, 1.35); lamp(s * 180, ya, za - 30, 1.0); } }
    const n = 5; for (let q = 1; q < n; q++) { const u = q / n; for (const s of [-1, 1]) lamp(s * 128, lerp(ya, yb, u), lerp(za - flat, zb, u), .8); } }
  for (const [w, d, , b] of TE) for (let q = 0; q <= 8; q++) for (const s of [-1, 1]) lamp(s * lerp(150, w - 12, q / 8), b, d - 12, .8);
  // --- the hall itself
  g.push(0, Y, -30); hall(g, { w: 400, d: 300, colR: 11, bay: 66, pitch: 8, over: 92, lod: 1, gable: .42, hip: 14, nX: 48, nS: 15, tiers: [{ h: 150, sh: 66, rh: 84 }, { h: 98, sh: 60, rh: 74, ov: .95 }, { h: 84, sh: 54, rh: 66, ov: .90 }, { h: 72, sh: 46, rh: 58, ov: .84 }, { h: 70, rh: 215, ov: .82 }], terr: { n: 1, h: 30, step: 30, rail: 12 } }); g.pop();
  { // crowning finial: a flaming pearl on a golden lotus
    const yT = Y + 30 + (150 + 98 + 84 + 72) + (84 + 74 + 66 + 58) * .96 + 70 + 215; g.push(0, yT - 2, -30, 0, 1.5); g.mat(M.GOLD).lathe([[26, 0], [30, 8], [16, 16], [22, 28], [30, 36], [12, 44], [8, 62]], 20); g.mat(M.GLOW).lathe([[8, 60], [20, 70], [24, 82], [18, 96], [7, 112], [0, 132]], 18); g.pop(); CITADEL.hallTop = (yT + 196) * CITADEL.K; }
  g.pop();
  const me = new THREE.Mesh(g.build(), ub(8)); me.castShadow = me.receiveShadow = true; cit.add(me);
  instance(mk(p => pagoda(p, { R: 66, storeys: 11, h: 58, pitch: 4, taper: .5, over: 46, lift: .7, lod: 1, nX: 12, nS: 5, spire: 1.5 })), ub(4), pg, cit);
  instance(mk(h => hall(h, { w: 70, d: 40, colR: 2.8, bay: 20, pitch: 3, over: 23, lod: 1, gable: .42, nX: 26, nS: 8, tiers: [{ h: 30, sh: 11, rh: 14 }, { h: 15, sh: 9, rh: 12 }, { h: 13, rh: 42 }], terr: { n: 1, h: 10, step: 10, rail: 4 } })), ub(3), hs, cit);
  // groves, falls and mist
  const tr = [[], []]; for (let k = 0; k < 560; k++) { const q = T.sites[Math.floor(R0() * T.sites.length)], p = wp(q); tr[R0() < .55 ? 1 : 0].push(mtx(p.x, p.y - 3, p.z, R0() * 6, 24 + R0() * 30)); } tr.forEach((L, b) => instance(clump(41 + b, !!b, true), mats.leaf, L, cit));
  for (let k = 0; k < 10; k++) { const a = -1.25 + k * .2778 + (R0() - .5) * .08; if (Math.abs(a) < .22) continue; const e = wp(T.at(a - .7, k % 2 ? .97 : .62)), w = 95 + R0() * 90; falls.add(e.x - Math.sin(a) * 8, e.y, e.z - Math.cos(a) * 8, Math.sin(a), Math.cos(a), w, 60, { spread: 2.0 }); for (let q = 0; q < 4; q++) puffs.push([e.x + Math.sin(a) * (90 + q * 60), 130 + R0() * 90, e.z + Math.cos(a) * (90 + q * 60), 250 + R0() * 170, R0(), .7, 0, 0]); }
  // crimson banners down the podium walls
  if (banners) for (const s of [-1, 1]) { for (const x of [210, 330, 470, 610, 740]) banners.push([s * x, 1180 - 40, z + 60 + 605, 0, 34, 150]); }

  // --- sun-halo: twelve-spoked gold wheel with light running in its grooves
  const hg = new GB(), ring = (R, w, t) => { hg.lathe([[R - w, -t], [R + w, -t], [R + w, -t], [R + w, t], [R + w, t], [R - w, t], [R - w, t], [R - w, -t]], 240); };
  hg.mat(M.GOLD); ring(900, 24, 14); ring(812, 9, 10); ring(640, 14, 12); ring(700, 4, 8); hg.mat(M.GLOW); ring(868, 5, 9); ring(660, 3.5, 9);
  for (let k = 0; k < 72; k++) { const a = k / 72 * 6.28318, big = k % 6 === 0; hg.push(0, 0, 0, a); hg.mat(M.GOLD).box(0, 0, 732, big ? 16 : 5, 8, 176); if (big) hg.mat(M.GOLD).lathe([[0, -11], [46, -10], [53, 0], [46, 10], [0, 11]], 28, { z: 856 }).mat(M.GLOW).lathe([[0, -16], [29, -14], [34, 0], [29, 14], [0, 16]], 24, { z: 856 }); else if (k % 3 === 0) hg.mat(M.GLOW).lathe([[0, -12], [15, 0], [0, 12]], 12, { z: 856 });
    hg.mat(M.GOLD); const L = big ? 128 : k % 2 ? 44 : 78, v = [[-(big ? 20 : 9), 0, 922], [(big ? 20 : 9), 0, 922], [0, 0, 922 + L]]; for (const s of [1, -1]) { const q = v.map(p => hg.v(p[0], s * 5, p[2], 0, s, .0)); s > 0 ? hg.tri(q[0], q[2], q[1]) : hg.tri(q[0], q[1], q[2]); } hg.pop(); }
  const halo = new THREE.Mesh(hg.build(), ub(1, { uGlowK: { value: 4.2 } })); halo.position.set(0, 1850, -4900); halo.rotation.x = Math.PI / 2; halo.castShadow = false; cit.add(halo); cit.userData.halo = halo;
  const rad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { ...mats.engU, uPT: mats.uT, uRad: mats.uRad },
    vertexShader: 'varying vec2 vP; varying vec3 vW; void main(){ vP=position.xy*3.0; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }',
    fragmentShader: `precision highp float; varying vec2 vP; varying vec3 vW; uniform float uPT,uRad; uniform vec3 uCamPos; ${NOISE}${SKY}${FOG}
      void main(){ float r=length(vP); vec2 d=vP/max(r,1e-3); float n1=vnoise(vec3(d*7.,uPT*.10)),n2=vnoise(vec3(d*21.,-uPT*.16)),n3=vnoise(vec3(d*52.,uPT*.2)); float ray=smoothstep(.34,.86,n1*.55+n2*.32+n3*.13);
        float disc=smoothstep(1.02,.0,r); float rim=exp(-abs(r-.985)*11.); float out1=smoothstep(.9,1.0,r)*exp(-max(r-1.,0.)*1.9); float fade=smoothstep(3.,1.5,r);
        vec3 c=vec3(1.,.56,.20)*(disc*.34+rim*.42+out1*(.16+.62*ray))*fade; c+=vec3(1.,.80,.46)*disc*disc*.30; vec3 rd=normalize(vW-uCamPos); vec4 aer=aerial(uCamPos,rd,length(vW-uCamPos)); gl_FragColor=vec4(c*aer.a*uRad,0.); }` }));
  rad.scale.setScalar(900 * 3.0); rad.position.set(0, 1850, -4960); rad.frustumCulled = false; rad.renderOrder = 0; fxCit.add(rad);
  return { falls, puffs };
}
