// Life in the wide shots: silk banners and streamers, drifting sky-lanterns. All motion lives in the vertex shaders.
import * as THREE from 'three';
import { GB, M, rng } from './kit.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z), Yax = V(0, 1, 0);
const tag = (g, id) => { const n = g.attributes.position.count, a = new Float32Array(n * 2); for (let i = 0; i < n; i++) { a[i * 2] = id; a[i * 2 + 1] = 1; } g.setAttribute('aM', new THREE.BufferAttribute(a, 2)); return g; };
const inst = (g, m, L, grp, cast = true) => { const im = new THREE.InstancedMesh(g, m, L.length); L.forEach((q, i) => im.setMatrixAt(i, q)); im.castShadow = cast; im.receiveShadow = true; im.computeBoundingSphere(); im.boundingSphere.radius += 60; grp.add(im); return im; };
const TRS = (x, y, z, ry, sx, sy, sz) => new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromAxisAngle(Yax, ry), V(sx, sy, sz));

/** hanging silk: list of [x, yTop, z, ry, width, length] (metres). Slow, heavy waves travel down the cloth; the hem swings free. */
export function buildBanners(mats, list, grp) {
  const g = tag(new THREE.PlaneGeometry(1, 1, 6, 44).translate(0, -.5, 0), M.SILK);
  const mat = mats.cloth(1);
  inst(g, mat, list.map(b => TRS(b[0], b[1], b[2], b[3], b[4], b[5], 1)), grp);
  const r = new GB(); r.push(0, .02, 0, 0, 1, 1, 1, 0, Math.PI / 2); r.mat(M.GOLD).lathe([[0, -.66], [.05, -.63], [.02, -.58], [.024, -.55], [.024, .55], [.02, .58], [.05, .63], [0, .66]], 8); r.pop();
  inst(r.build(), mats.uber({}), list.map(b => TRS(b[0], b[1], b[2], b[3], b[4], b[4], b[4])), grp);
}
/** wind-borne streamers: list of [x, y, z, ry, length, width]; the cloth flies along local +X */
export function buildStreamers(mats, list, grp) {
  const g = tag(new THREE.PlaneGeometry(1, 1, 64, 2).translate(.5, 0, 0), M.SILK); { const u = g.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getY(i), u.getX(i)); } // pattern runs along the cloth
  const mat = mats.cloth(2);
  inst(g, mat, list.map(b => TRS(b[0], b[1], b[2], b[3], b[4], b[5], 1)), grp, false);
}
/** paper sky-lanterns drifting between the cliffs: list of [x, y, z, size] */
export function buildSkyLanterns(mats, list, grp) {
  const g = new GB(); g.mat(M.LANTERN).lathe([[.30, -.62], [.46, -.30], [.56, .12], [.50, .46], [.28, .66], [0, .70]], 9); g.mat(M.GOLD).lathe([[.32, -.70], [.34, -.62], [.30, -.58]], 9); g.mat(M.GLOW).lathe([[0, -.60], [.16, -.52], [0, -.22]], 6);
  const mat = mats.paper;
  const r = rng(515); inst(g.build(), mat, list.map(b => TRS(b[0], b[1], b[2], r() * 6.28, b[3], b[3] * 1.15, b[3])), grp, false);
}
