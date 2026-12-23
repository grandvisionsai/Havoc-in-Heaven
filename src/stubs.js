// Simple stand-ins used while blocking cameras before the real assets exist.
import * as THREE from 'three';
export function stubs(eng) {
  const std = (r, g, b, o = {}) => new THREE.MeshStandardMaterial({ color: new THREE.Color().setRGB(r, g, b), roughness: .5, ...o });
  const names = ['surfBack', 'toss', 'surfFwd', 'leanL', 'leanR', 'flipTuck', 'kick', 'rocket', 'cocky', 'pluck', 'blow', 'leap', 'slam', 'perch', 'perchGlance'];
  const POSES = Object.fromEntries(names.map(n => [n, { name: n }]));
  const grp = () => { const g = new THREE.Group(); return g; };
  return {
    POSES, mixPose: (a, b, k) => k < .5 ? a : b,
    wukong() {
      const root = grp(), red = std(.6, .05, .03), au = std(1, .7, .25, { metalness: 1, roughness: .3 }); const add = (g, m, x, y, z) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; root.add(o); return o; };
      add(new THREE.SphereGeometry(.17, 32, 24), std(.9, .5, .3), 0, 1.6, .02); add(new THREE.CapsuleGeometry(.2, .4, 8, 24), au, 0, 1.15, 0); add(new THREE.CapsuleGeometry(.08, .6, 8, 16), red, .14, .45, 0); add(new THREE.CapsuleGeometry(.08, .6, 8, 16), red, -.14, .45, 0);
      add(new THREE.SphereGeometry(.03), std(1, .8, .1, { emissive: 0xffaa22, emissiveIntensity: 6 }), .06, 1.63, .17); add(new THREE.SphereGeometry(.03), std(1, .8, .1, { emissive: 0xffaa22, emissiveIntensity: 6 }), -.06, 1.63, .17);
      const soc = {}; for (const [n, p] of Object.entries({ handL: [.45, 1.35, .3], handR: [-.45, 1.1, .3], staffTip: [-.45, 2, .3], head: [0, 1.6, 0], eyes: [0, 1.63, .17], mouth: [0, 1.52, .18], templeR: [-.17, 1.66, .02] })) { soc[n] = new THREE.Object3D(); soc[n].position.set(...p); root.add(soc[n]); }
      return { root, face() {}, setPose() {}, update() {}, reset() {}, wind: { dir: new THREE.Vector3(0, 0, 1), speed: 10, turb: 1 }, socket: n => soc[n] };
    },
    palace() { const group = grp(); group.visible = false; eng.world.add(group); return { group, show(v) { group.visible = v; }, setDistricts() {}, update() {}, cauldron: { group: grp(), setTip() {}, pos: new THREE.Vector3(0, 335, 0) }, shadowHints: {} }; },
    giant() { const group = grp(); group.visible = false; const m = new THREE.Mesh(new THREE.CapsuleGeometry(500, 1800, 8, 32), std(.2, .5, .4)); m.position.set(0, 900, -5600); group.add(m); eng.world.add(group); return { group, show(v) { group.visible = v; }, pose() {}, update() {}, socket: () => m }; },
    realm() { const group = grp(); group.visible = false; eng.world.add(group); return { group, show(v) { group.visible = v; }, update() {} }; },
    peach() { const group = grp(); group.add(new THREE.Mesh(new THREE.SphereGeometry(.065, 32, 24), std(1, .45, .35, { emissive: 0xff8855, emissiveIntensity: .8 }))); return { group, set() {} }; },
    spears() { const g = new THREE.CylinderGeometry(.04, .04, 5); g.rotateX(Math.PI / 2); const m = new THREE.InstancedMesh(g, std(1, .8, .3, { emissive: 0xffcc66, emissiveIntensity: 4 }), 90); m.frustumCulled = false; eng.world.add(m); const M = new THREE.Matrix4(), q = new THREE.Quaternion(), z = new THREE.Vector3(0, 0, 1), one = new THREE.Vector3(1, 1, 1), z0 = new THREE.Matrix4().makeScale(0, 0, 0); return { set(i, p, d) { m.setMatrixAt(i, M.compose(p, q.setFromUnitVectors(z, d), one)); }, hide(i) { m.setMatrixAt(i, z0); }, flush() { m.instanceMatrix.needsUpdate = true; }, eruption() {} }; },
    staff() { const group = grp(); const m = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 32), std(1, .7, .25, { metalness: 1, emissive: 0xffaa33, emissiveIntensity: .5 })); group.add(m); return { group, set({ length, radius }) { m.scale.set(radius, length, radius); } }; },
    clones(n) { const m = new THREE.InstancedMesh(new THREE.CapsuleGeometry(.3, 1.2), std(1, .7, .2, { emissive: 0xffaa33, emissiveIntensity: 1 }), n); m.frustumCulled = false; m.visible = false; return { mesh: m, setCount(k) { m.count = k; m.visible = k > 0; }, setClone(i, M) { m.setMatrixAt(i, M); m.instanceMatrix.needsUpdate = true; } }; },
  };
}
