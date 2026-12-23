export { createRealm } from './realm.js';
export { createPeach } from './peach.js';
export { createSpears } from './spears.js';
export { REALM_FLIGHT, HERO as REALM_HERO } from './layout.js';
import * as THREE from 'three';
import { createRealm } from './realm.js';
import { REALM_FLIGHT, HERO, flightAt } from './layout.js';
import { look } from '../looks.js';

// Look of the realm: white-gold key, thin blue-green haze that turns gold toward the sun, warm undersides on the parted clouds.
const C = (r, g, b) => new THREE.Vector3(r, g, b);
export const REALM_LOOK = look('realm', { fogDen: .000062, fogH: 1150, fogBase: -2850, fogCol: C(.080, .235, .300), fogSun: C(1.0, .70, .40), key: C(10.2, 7.6, 4.6), mid: C(.050, .165, .270), cAmbB: C(.74, .50, .43), cAmbT: C(.46, .44, .62), sat: 1.18 });
/** Point on the flight for u = 0…1 (Catmull-Rom through REALM_FLIGHT). */
export const realmFlight = (u) => new THREE.Vector3(...flightAt(u));

const V = (x, y, z) => new THREE.Vector3(x, y, z), L3 = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k);
export async function preview(eng, q) {
  createRealm.verbose = !!q.verbose; const t0 = performance.now(); const realm = createRealm(eng); console.log('realm built', (performance.now() - t0).toFixed(0), 'ms');
  const lk = q.plain ? look('realm') : REALM_LOOK;
  const setup = (R = 11000, W = 900, sh = realm.shadow) => (e) => { realm.show(true); realm.update(0); realm.setImpact(-1); e.shadow.center.copy(sh.center); e.shadow.radius = sh.radius; e.mSea.uniforms.uHole.value.set(0, 0, R, W); };
  const cam = (p, t, fov = 50, roll = 0) => ({ pos: V(...p), target: V(...t), fov, roll });
  const fl = (u, ahead = .13, fov = 58) => { const p = realmFlight(u), a = u + ahead <= 1 ? realmFlight(u + ahead) : V(HERO.x, -2150, HERO.z).lerp(realmFlight(1), Math.max(0, 1 - (u + ahead - 1) * 6)); return { pos: p, target: a, fov, roll: 0 }; };
  const FS = realm.flightShadow; const views = {
    down: { look: lk, setup: setup(), cam: cam([0, 2600, 3200], [0, -2600, -1500]) },
    over: { look: lk, setup: setup(), cam: cam([-1800, 1500, 3000], [400, -1800, -9000]) },
    glide: { look: lk, setup: setup(17000), cam: cam([0, -900, 2500], [0, -1700, -8000]) },
    plaza: { look: lk, setup: setup(), cam: cam([900, -2050, 1900], [-60, -2950, -300], 45) },
    impact: { look: lk, setup: (e) => { setup(7000)(e); realm.setImpact(.8); }, cam: cam([0, 2600, 3200], [0, -2600, -1500]) },
    low: { look: lk, setup: setup(17000), cam: cam([-900, -2500, -1300], [500, -2350, -6000], 45) },
    wide12: { look: lk, setup: setup(12000, 1200), cam: cam([0, 1900, 1500], [0, -2200, -9000], 45) },
    // real camera positions of act 4 / 5
    d1: { look: lk, setup: setup(6500, 420), cam: cam([1500, 2850, 5000], [0, 100, -300], 56) }, d2: { look: lk, setup: setup(9300, 800), cam: cam([500, 3500, 5600], [0, -700, -1300], 50) },
    e1: { look: lk, setup: setup(9700, 900), cam: cam([-1500, 900, 1900], [250, -2300, -2600], 60, .14) }, e2: { look: lk, setup: setup(10500, 900), cam: cam([-900, 60, 500], [500, -1700, -5600], 56) }, e3: { look: lk, setup: setup(11000, 900), cam: cam([-380, -300, -1100], [500, -1150, -9000], 52) },
    p1: { look: lk, setup: setup(11450, 900), cam: cam([10.8, 1913.5, -2], [0, 1898.8, 0], 50, -.06) }, p2: { look: lk, setup: setup(11450, 900), cam: cam([7, 1908, 3.5], [0, 1899.5, 0], 45) }, p3: { look: lk, setup: setup(11450, 900), cam: cam([1.2, 1901.3, 2.0], [0, 1901.3, 0], 37) },
    hero: { look: lk, setup: setup(17000, 900, FS), cam: cam([-130, -2170, -5300], [HERO.x - 60, -2180, HERO.z], 58) }, heroClose: { look: lk, setup: setup(17000), cam: cam([-700, -1500, -7300], [HERO.x, -1650, HERO.z], 50) },
  };
  for (let i = 0; i <= 20; i++) views['f' + i] = { look: lk, setup: setup(17000, 900, FS), cam: fl(i / 20) };
  if (q.check) checkFlight(realm);
  if (q.time) for (const n of q.time === '1' ? ['down', 'e2'] : q.time.split(',')) { const v = views[n]; eng.setLook(lk); v.setup(eng); const go = (n) => { const a = performance.now(); eng.render(0, { samples: n, update: () => eng.setCam({ roll: 0, aperture: 0, ...v.cam }) }); eng.readPixels(); return performance.now() - a; }; go(2); eng.renderer.info.reset(); const ms = go(16) / 16; console.log('time', n, 'ms per sub-frame', ms.toFixed(1), 'Mtris', (eng.renderer.info.render.triangles / 16e6).toFixed(1), 'calls', eng.renderer.info.render.calls / 16); }
  return { views };
}

/** Smallest distance between the flight line and any vertex of the realm. */
export function checkFlight(realm) {
  const pts = Array.from({ length: 241 }, (_, i) => flightAt(i / 240)); const best = []; const v = new THREE.Vector3(), M = new THREE.Matrix4(), I = new THREE.Matrix4(); realm.group.updateMatrixWorld(true);
  const test = (g, m, name) => { g.boundingSphere || g.computeBoundingSphere(); const c = g.boundingSphere.center.clone().applyMatrix4(m), s = g.boundingSphere.radius * m.getMaxScaleOnAxis(); const P = pts.filter(p => Math.hypot(p[0] - c.x, p[1] - c.y, p[2] - c.z) < s + 400); if (!P.length) return; const a = g.attributes.position, seen = g.index && g.index.count < a.count ? new Set(g.index.array) : null; let m2 = 1e18, at = null; const each = (i) => { v.fromBufferAttribute(a, i).applyMatrix4(m); for (const p of P) { const x = p[0] - v.x, y = p[1] - v.y, z = p[2] - v.z, d = x * x + y * y + z * z; if (d < m2) { m2 = d; at = [v.x, v.y, v.z, p[0], p[1], p[2]].map(Math.round); } } }; if (seen) for (const i of seen) each(i); else for (let i = 0; i < a.count; i++) each(i); best.push([Math.sqrt(m2), name, at]); };
  realm.group.traverse(o => { if (!o.isMesh || o.geometry.attributes.iC) return; const n = `${o.geometry.attributes.position.count}v`; if (o.isInstancedMesh) for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, I); M.multiplyMatrices(o.matrixWorld, I); test(o.geometry, M, 'inst ' + n); } else test(o.geometry, o.matrixWorld, 'mesh ' + n); }); realm.fxGroup.traverse(o => { if (o.isMesh && o.geometry.attributes.fa) test(Object.assign(o.geometry, { boundingSphere: new THREE.Sphere(new THREE.Vector3(0, -2000, -3000), 2e4) }), o.matrixWorld, 'waterfalls'); });
  best.sort((a, b) => a[0] - b[0]); console.log('clearance, nearest objects:\n' + best.slice(0, 8).map(b => b[0].toFixed(0) + ' m  ' + b[1] + '  object/path ' + b[2]).join('\n'));
}
