// Golden circlet (jin gu) with ruyi curls + phoenix-wing crown. Head space, units of 10 cm like the head sculpt.
import * as THREE from 'three';
import { mix, sstep, tube, sheet, merge, xf, clamp, paintAll, mirrorX } from './sdf.js';
import { goldMat, wmat, col } from './mat.js';

/** leaf/feather plate: grows along +Y from the origin, faces +Z */
export function blade({ len = 1, w = .2, bend = .2, ridge = .04, curl = 0, thick = .02, pow = .8, side = 0, nu = 10, nv = 22, notch = 0 }) {
  return sheet((u, v) => {
    const s = u * 2 - 1, ww = w * Math.pow(Math.sin(Math.PI * Math.min(.06 + v * .94, 1) ** pow), .75) * (1 - .15 * v) * (1 - notch * .5 * (.5 + .5 * Math.cos(v * 40)) * Math.abs(s)) + .004;
    const a = curl * v * v; const y = len * v * Math.cos(a * .5), z = -bend * v * v * len - ridge * Math.abs(s) * (1 - v * .6); return [s * ww + side * v * v * len, y, z + Math.sin(a) * .1 * len];
  }, nu, nv, thick);
}
export function buildCrown(sdf, S) {
  const parts = [], glowP = [], gems = [], sock = [];
  const surf = (a, y, off) => { // radius at which the skull field equals off, along azimuth a (0 = front)
    let r = 2.0; const sx = Math.sin(a), cz = Math.cos(a); for (let i = 0; i < 40; i++) { const d = sdf(sx * r, y, cz * r - .1) - off; if (d < .0015) break; r -= d * .8; } return [sx * r, y, cz * r - .1];
  };
  const yb = (a) => .72 - .02 * Math.cos(a) + .13 * sstep(.55, 0, Math.abs(Math.atan2(Math.sin(a), Math.cos(a))));
  // --- circlet band: rounded profile with two raised beads
  const N = 160, M = 20, path = []; for (let i = 0; i <= N; i++) { const a = i / N * Math.PI * 2; path.push(new THREE.Vector3(...surf(a, yb(a), mix(.030, .095, sstep(1.45, .7, Math.abs(Math.atan2(Math.sin(a), Math.cos(a)))))))); }
  for (let k = 0; k < 3; k++) { const q = path.map((p, i) => { const a = path[(i + N - 1) % N], b = path[(i + 1) % N]; return new THREE.Vector3().addVectors(a, b).multiplyScalar(.25).addScaledVector(p, .5); }); q[N].copy(q[0]); path.splice(0, path.length, ...q); }
  glowP.push(sheet((u, v) => { const i = Math.min(Math.floor(u * N), N - 1), f = u * N - i; const p = path[i].clone().lerp(path[i + 1], f); const out = new THREE.Vector3(p.x, 0, p.z + .1).normalize(); const q = v * Math.PI * 2, c = Math.cos(q), s = Math.sin(q); const bead = .012 * Math.pow(Math.abs(s), 6) + .010 * Math.max(0, Math.cos(q * 1)) ** 4; const rx = .034 + bead, ry = .078; return [p.x - out.x * c * rx * -1, p.y + s * ry, p.z + out.z * c * rx]; }, N, M));
  // --- opposing ruyi spirals above the brow
  for (const s of [1, -1]) {
    const pts = []; for (let i = 0; i <= 60; i++) { const t = i / 60, a = -1.9 + t * 7.6, r = mix(.175, .035, Math.pow(t, .8)); const x = s * (.185 + Math.cos(a) * r), y = 1.0 + Math.sin(a) * r * 1.05; const q = surf(Math.atan2(x, 1.1), clamp(y, .5, 1.12), .15); pts.push([x, y, q[2] + .03 + t * .035]); }
    glowP.push(tube(pts, t => mix(.046, .026, t), 12));
    const link = []; for (let i = 0; i <= 14; i++) { const t = i / 14, x = s * mix(.42, .125, t); const q = surf(Math.atan2(x, 1.1), mix(.80, .835, t), .15); link.push([x, mix(.80, .835, t), q[2] + .02]); } glowP.push(tube(link, t => mix(.035, .046, t), 10));
  }
  const gx = new THREE.SphereGeometry(1, 28, 20); gx.scale(.062, .085, .05); gx.translate(0, .87, surf(0, .85, .16)[2] + .035); gems.push(gx);
  parts.push(tube(Array.from({ length: 25 }, (_, i) => { const a = i / 24 * Math.PI * 2; return [Math.cos(a) * .075, .87 + Math.sin(a) * .098, surf(0, .85, .16)[2] + .02]; }), .018, 8, { caps: false }));
  // --- crown base: flaring collar behind the circlet
  const ybase = (a) => .98 + .10 * Math.cos(a) * 0;
  parts.push(sheet((u, v) => { const a = mix(-2.35, 2.35, u); const b = surf(a, .93 + .02 * v, .10); const f = v; const h = .30 + .10 * Math.cos(a * 3) + .22 * Math.exp(-a * a * 5); const o = .02 + .11 * f * f; return [b[0] * (1 - .16 * f) + Math.sin(a) * o, .92 + f * h, (b[2] + .1) * (1 - .16 * f) - .1 + Math.cos(a) * o - .05 * f]; }, 90, 12, .025));
  parts.push(tube(Array.from({ length: 91 }, (_, i) => { const a = mix(-2.35, 2.35, i / 90), b = surf(a, .95, .10), h = .30 + .10 * Math.cos(a * 3) + .22 * Math.exp(-a * a * 5); return [b[0] * .84 + Math.sin(a) * .13, .92 + h, (b[2] + .1) * .84 - .1 + Math.cos(a) * .13 - .05]; }), .022, 8));
  for (let i = 0; i < 27; i++) { const a = mix(-2.2, 2.2, i / 26), b = surf(a, .95, .10); const g = new THREE.SphereGeometry(.026, 10, 8); g.translate(b[0] + Math.sin(a) * .045, .945, b[2] + Math.cos(a) * .045); parts.push(g); }
  // --- central flame plaque with pearl
  const f0 = surf(0, 1.02, .10)[2];
  for (const [l, w, x, r, z] of [[.92, .17, 0, 0, .0], [.62, .11, .15, -.30, -.03], [.62, .11, -.15, .30, -.03], [.42, .085, .27, -.55, -.07], [.42, .085, -.27, .55, -.07]]) parts.push(xf(blade({ len: l, w, bend: .22, ridge: .035, thick: .025, notch: .12 }), { p: [x, 1.05, f0 - .06 + z], r: [-.10, 0, r] }));
  const pearl = new THREE.SphereGeometry(.088, 28, 20); pearl.translate(0, 1.38, f0 + .03); gems.push(pearl);
  parts.push(tube(Array.from({ length: 25 }, (_, i) => { const a = i / 24 * Math.PI * 2; return [Math.cos(a) * .098, 1.38 + Math.sin(a) * .098, f0 + .0]; }), .020, 8, { caps: false }));
  // --- phoenix wings: layered feather blades sweeping up & back from the temples
  const wing = []; const nB = 7;
  for (let i = 0; i < nB; i++) { const t = i / (nB - 1); const l = mix(.62, 1.62, Math.pow(1 - Math.abs(t - .62) / .62, .8)) * mix(.8, 1, t); const b = blade({ len: l, w: mix(.095, .135, t), bend: -.10, ridge: .035, thick: .022, side: -.10, notch: .18 });
    // fan in the plane of the temple: from forward-low to back-high
    xf(b, { r: [0, 0, 0] }); xf(b, { r: [0, Math.PI / 2, 0] }); xf(b, { r: [mix(.55, -1.05, t), 0, 0] }); xf(b, { r: [0, 0, mix(-.62, -.34, t)] }); xf(b, { r: [0, mix(.18, -.28, t), 0], p: [1.05 + .03 * i, .86 + .02 * i, .28 - .055 * i] }); wing.push(b); }
  for (let i = 0; i < 4; i++) { const t = i / 3; const b = blade({ len: mix(.42, .72, t), w: .085, bend: -.12, ridge: .03, thick: .02, notch: .18 }); xf(b, { r: [0, Math.PI / 2, 0] }); xf(b, { r: [mix(.35, -.65, t), 0, 0] }); xf(b, { r: [0, 0, mix(-.78, -.5, t)] }); xf(b, { p: [1.13, .84, .24 - .06 * i] }); wing.push(b); }
  const sp = []; for (let i = 0; i <= 40; i++) { const t = i / 40, a = -1 + t * 7.2, r = mix(.16, .03, t); sp.push([1.15 + .03 * t, .84 + Math.sin(a) * r, .18 + Math.cos(a) * r]); } wing.push(tube(sp, t => mix(.040, .024, t), 10));
  const W = merge(wing); parts.push(W, mirrorX(W));
  // --- feather sockets
  for (const s of [1, -1]) { const L = new THREE.LatheGeometry([[0, 0], [.075, 0], [.085, .05], [.055, .09], [.06, .16], [.085, .22], [.075, .30], [.05, .33], [.045, .36], [0, .36]].map(p => new THREE.Vector2(...p)), 20); L.rotateX(-.42); L.rotateZ(-s * .34); L.translate(s * .42, 1.30, .05); parts.push(L); sock.push(new THREE.Vector3(s * .42, 1.30, .05).add(new THREE.Vector3(0, .34, 0).applyEuler(new THREE.Euler(-.42, 0, 0)).applyAxisAngle(new THREE.Vector3(0, 0, 1), -s * .34)).multiplyScalar(S)); }
  const g = new THREE.Group();
  const gm = goldMat({ f: 30, params: { side: THREE.DoubleSide }, height: `float ch=abs(fract(uv.y*16.+abs(uv.x-.5)*7.)-.5)*2.; float mid=smoothstep(.10,.04,abs(uv.x-.5)); float edge=smoothstep(.10,.03,min(uv.x,1.-uv.x)); return .35+.40*smoothstep(.15,.5,ch)*(1.-mid)*(1.-edge)+.6*max(mid,edge);`, bump: .0011 });
  const mesh = new THREE.Mesh(merge(parts), gm); mesh.castShadow = mesh.receiveShadow = true; mesh.scale.setScalar(S); mesh.userData.bake = { color: [1, .62, .20], rough: .3, metal: 1 }; g.add(mesh);
  const uGlow = { value: 1 };
  const gl = goldMat({ f: 20, params: { roughness: .2 }, uniforms: { uCG: uGlow }, pars: 'uniform float uCG;', emissive: `float fr=pow(1.-saturate(dot(normalize(vViewPosition),normal)),1.6); vec2 q=vec2(vUU.x*64.,vUU.y*5.); float key=smoothstep(.10,.03,abs(abs(fract(q.x)-.5)-.22-.14*step(.5,fract(q.x*.5))))*step(abs(vUU.y-.03),.075)+smoothstep(.012,.004,abs(abs(vUU.y-.03)-.095)); totalEmissiveRadiance+=vec3(1.,.50,.10)*uCG*(.24+.60*fr)+vec3(1.,.52,.10)*uCG*2.6*key;` });
  const circ = new THREE.Mesh(merge(glowP), gl); circ.castShadow = circ.receiveShadow = true; circ.scale.setScalar(S); circ.userData.bake = { color: [1, .68, .22], rough: .3, metal: 1, glow: .7 }; g.add(circ);
  const gemM = wmat({ color: col(.62, .012, .02), roughness: .06, metalness: 0, clearcoat: 1, clearcoatRoughness: .02 }, { emissive: `float f=pow(saturate(dot(normalize(vViewPosition),normal)),2.); totalEmissiveRadiance+=vec3(1.,.06,.03)*(.12+.55*f*f);` });
  const gem = new THREE.Mesh(merge(gems), gemM); gem.scale.setScalar(S); gem.userData.bake = { color: [.8, .03, .03], rough: .1, metal: 0, glow: .3 }; g.add(gem);
  return { group: g, sockets: sock, uGlow };
}
