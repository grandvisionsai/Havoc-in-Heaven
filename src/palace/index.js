// The Heavenly Palace – public API.
import * as THREE from 'three';
import { makeMats, makeFallMat, makePuffMat } from './mats.js';
import { buildColonnade, buildRings } from './landmarks.js';
import { buildCauldron } from './cauldron.js';
import { buildGate, buildAvenue } from './gate.js';
import { buildCity } from './city.js';
import { look, dir as DIR } from '../looks.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
export async function createPalace(engine) {
  const mats = makeMats(engine), fall = makeFallMat(engine, mats.uT), puff = makePuffMat(engine, mats.uT);
  const group = new THREE.Group(), fxGroup = new THREE.Group(); group.visible = fxGroup.visible = false; engine.world.add(group); engine.fx.add(fxGroup);
  const col = buildColonnade(mats), rings = buildRings(mats), cau = buildCauldron(mats), gate = buildGate(mats, fall), ave = buildAvenue(mats), city = buildCity(mats, fall, puff);
  const cauG = new THREE.Group(); cauG.add(cau.root, cau.altar);
  group.add(col.grp, rings.grp, cauG, gate.group, ave.grp, city.near, city.cit); fxGroup.add(city.fxCity, city.fxCit, gate.fx); [city.near, city.cit].forEach(g => g.traverse(o => { o.userData.cs = o.castShadow; }));
  const D = { city: [city.near, city.fxCity], citadel: [city.cit, city.fxCit], colonnade: [col.grp], rings: [rings.grp], cauldron: [cauG], avenue: [ave.grp], gate: [gate.group, gate.fx] };
  group.traverse(o => { if (o.isMesh) { o.matrixAutoUpdate = false; o.updateMatrix(); } }); rings.rings.forEach(m => { m.matrixAutoUpdate = true; }); cau.root.traverse(o => { o.matrixAutoUpdate = true; });
  if (city.cit.userData.halo) city.cit.userData.halo.matrixAutoUpdate = true;
  const api = { _cit: true, _manual: false,
    group, fxGroup, mats, _D: D,
    show(b) { group.visible = fxGroup.visible = !!b; },
    /** any subset of {city,citadel,colonnade,rings,cauldron,avenue,gate}; unspecified keys become `rest` (default true) */
    setDistricts(o = {}, rest = true) { api._citForced = o.citadel === true; for (const k in D) { const v = o[k] ?? (k === 'citadel' && o.city === false ? false : rest); D[k].forEach(g => { g.visible = v; }); if (k === 'citadel') api._cit = v; } },
    update(t) { api._manual = true; api._tick(t); },
    _tick(t) { mats.uT.value = t; if (api._cit && !api._citForced) city.cit.visible = city.fxCit.visible = engine.U.uCamPos.value.z > -1650; const wide = engine.shadow.radius > 900; if (!api._lod) { api._lod = []; group.traverse(o => { if (o.userData.lod != null) api._lod.push(o); }); } if (wide !== api._wide) { api._wide = wide; [city.near, city.cit].forEach(g => g.traverse(o => { o.castShadow = wide && o.userData.cs; })); } { const cz = engine.U.uCamPos.value.z; for (const o of api._lod) { const z = o.userData.z, far = wide || (z ? cz > z[1] + 230 || cz < z[0] - 230 : false); o.visible = (o.userData.lod === 1) === far; } } // the city only casts into wide shadow boxes
      if (rings.grp.visible) rings.update(t); const h = city.cit.userData.halo; if (h && city.cit.visible) h.rotation.y = t * .02; },
    cauldron: { group: cau.root, altar: cau.altar, body: cau.body, lid: cau.lid, coals: cau.coals, setTip: cau.setTip, fall: cau.fall, HIT: cau.HIT, mouth: cau.mouth, kick: cau.kick, pos: cau.pos, radius: 18 },
    gate: { group: gate.group, opening: gate.opening },
    colonnade: { pillars: col.pillars, floorY: col.floorY, z0: col.z0, z1: col.z1 },
    ringInfo: rings.info,
    shadowHints: { act2wide: { center: V(0, 500, 1300), radius: 2700 }, colonnade: { center: V(0, 335, 1450), radius: 190 }, rings: { center: V(0, 430, 500), radius: 420 }, cauldron: { center: V(0, 330, 0), radius: 80 }, avenue: { center: V(0, 300, -620), radius: 420 }, gate: { center: V(0, 400, -1600), radius: 560 } },
  };
  // self-driving: if nobody calls update(t), every render ticks the palace from engine.U.uTime (rings, falls, banners, LOD and
  // shadow toggles; the citadel mountain is hidden once the camera is beyond the Southern Gate, where the Giant stands)
  const umw = group.updateMatrixWorld; group.updateMatrixWorld = function (f) { if (group.visible && !api._manual) api._tick(engine.U.uTime.value); umw.call(this, f); };
  return api;
}

let _p;
export async function preview(eng, q) {
  const t0 = performance.now(); const pal = _p || (_p = await createPalace(eng)); if (q.stat) { for (const [k, gs] of Object.entries({ city: pal._D.city, citadel: pal._D.citadel, col: pal._D.colonnade, rings: pal._D.rings, cau: pal._D.cauldron, ave: pal._D.avenue, gate: pal._D.gate })) { const L = []; gs.forEach(g => g.traverse(o => { if (o.isMesh) { const n = (o.geometry.index ? o.geometry.index.count : 0) / 3, c = o.isInstancedMesh ? o.count : (o.geometry.instanceCount || 1); L.push([Math.round(n / 1000), c === Infinity ? 1 : c]); } })); console.log(k, 'Mtris', (L.reduce((a, b) => a + b[0] * b[1], 0) / 1000).toFixed(2), L.filter(a => a[0] * a[1] > 60).map(a => a.join('kx')).join(' ')); } }
  console.log('palace built in', (performance.now() - t0).toFixed(0), 'ms'); const T = +(q.t || 13);
  const mk = (lk, hint, d, cam, extra = {}) => ({ look: lk, t: T, setup(e) { e.setPuffs([]); pal.show(true); pal.setDistricts(d); pal.cauldron.setTip(0, 0); const h = typeof hint === 'string' ? pal.shadowHints[hint] : hint; e.shadow.center.copy(h.center); e.shadow.radius = h.radius; extra.setup && extra.setup(e); }, update() { }, cam: { pos: V(...cam[0]), target: V(...cam[1]), fov: cam[2], ...(cam[3] || {}) } });
  if (q.bench) { const R = {}; setTimeout(() => 0); pal._bench = async (views) => { for (const nm of q.bench.split(',')) { const v = views[nm], gl = eng.gl, px = new Uint8Array(4); eng.setLook(typeof v.look === 'string' ? look(v.look) : v.look); v.setup(eng); const go = (n) => { const t0 = performance.now(); eng.render(v.t, { samples: n, seaSteps: 60, update: (ts) => { eng.setCam({ roll: 0, aperture: 0, focus: 10, fov: 40, ...v.cam }); v.update(ts, eng); } }); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); return performance.now() - t0; }; go(2); go(2); eng.renderer.info.reset(); const a = go(4), b = go(20); console.log('BENCH', nm, ((b - a) / 16).toFixed(1), 'ms per sub-frame,', (eng.renderer.info.render.triangles / 24e6).toFixed(1), 'Mtris incl. shadow'); } }; }
  const all = {}, noCit = { citadel: false };
  const views = {
    reveal: mk('heaven', 'act2wide', all, [[-300, 520, 4600], [60, 520, 0], 42]),
    ...(() => { const L = look('heaven', { rays: .34, sunDir: DIR(102, 27), key: V(9.4, 6.4, 3.4), env: .95, fogDen: .000052, fogCol: V(.22, .36, .60), contrast: 1.22 }), q = (p, t, f, r = 0) => mk(L, 'act2wide', all, [p, t, f, { roll: r }]); return { c125: q([-200, 634, 4990], [20, 540, 1430], 48), c132: q([-140, 545, 4560], [10, 470, 1500], 62), c138: q([-56, 452, 3980], [6, 440, 1450], 60), c145: q([-9, 376, 3290], [4, 425, 1400], 58), c149: q([1, 356, 2930], [3, 385, 1900], 54), c153: q([4, 340, 2580], [2, 350, 1700], 52), cliffL: q([-420, 560, 4300], [-900, 480, 3420], 44), cliffR: q([200, 420, 3900], [900, 380, 2800], 40), hallz: q([-20, 420, 3600], [0, 1900, -4300], 18) }; })(),
    reveal2: mk('heaven', 'act2wide', all, [[-120, 470, 3500], [60, 560, 0], 48]),
    colside: mk('heaven', 'colonnade', { avenue: false, gate: false }, [[44, 317, 1480], [0, 316, 1462], 46], { }),
    colfront: mk('heaven', { center: V(0, 335, 1560), radius: 190 }, { avenue: false, gate: false }, [[3, 312, 1430], [0, 316, 1560], 50]),
    ...(() => { const H = { roll: 0 }; const o = { avenue: false, gate: false }; return { b160: mk('heaven', { center: V(9, 330, 1914), radius: 90 }, o, [[1.2, 308, 1921], [10, 311.4, 1914], 36, H]), b175: mk('heaven', { center: V(9, 330, 1772), radius: 90 }, o, [[-.4, 309.6, 1768], [11.4, 311, 1772.6], 30, H]), c190: mk('heaven', { center: V(15, 330, 1618), radius: 80 }, o, [[14, 311, 1625.5], [17, 310.6, 1629], 36, H]), nave: mk('heaven', { center: V(0, 330, 1640), radius: 190 }, o, [[-4, 306.5, 1560], [3, 309, 1640], 52, H]) }; })(),
    colback: mk('heaven', 'colonnade', all, [[6, 312, 1700], [0, 322, 1400], 60]),
    rings: mk('heaven', 'rings', all, [[20, 350, 830], [0, 450, 300], 58]),
    rings2: mk('heaven', 'rings', all, [[0, 420, 610], [10, 430, 200], 65]),
    cauldron: mk('heaven', 'cauldron', all, [[34, 312, 62], [0, 334, 0], 48]),
    cauldron34: mk('heaven', 'cauldron', all, [[-46, 356, 40], [0, 332, 0], 44]),
    cautip: mk('heaven', 'cauldron', all, [[60, 330, 60], [0, 336, -14], 50], { setup() { pal.cauldron.setTip(.55, .5); } }),
    kick: mk('heaven', 'cauldron', all, [[4.5, 347.6, 22], [-3, 347.4, 14], 50]),
    kick2: mk('heaven', 'cauldron', all, [[-5, 350.5, 21], [2, 347.8, 14], 46], { setup() { pal.cauldron.setTip(.06, .1); } }),
    cautip1: mk('heaven', 'cauldron', all, [[-22, 362, 34], [0, 350, -8], 50], { setup() { pal.cauldron.setTip(.25, .3); } }),
    coals: mk('heaven', 'cauldron', all, [[-9, 362, 6], [0, 342, -11], 44], { setup() { pal.cauldron.setTip(.42, .5); } }),
    coalmac: mk('heaven', 'cauldron', all, [[3, 351, 9], [0, 344.5, 0], 40], { setup() { pal.cauldron.setTip(.3, .5); pal.cauldron.setTip(.3, .5); pal.cauldron.group.children[0].rotation.set(0, 0, 0); pal.cauldron.group.children[0].position.set(0, 0, 0); } }),
    avenue3: mk('heaven', 'avenue', all, [[3, 327.5, -560], [0, 326, -700], 60]),
    tip10: mk('heaven', 'cauldron', all, [[24, 356, 46], [2, 345, -10], 52], { setup() { pal.cauldron.setTip(0.1, 0.12); } }),
    tip35: mk('heaven', 'cauldron', all, [[24, 356, 46], [2, 345, -10], 52], { setup() { pal.cauldron.setTip(0.35, 0.42); } }),
    tip70: mk('heaven', 'cauldron', all, [[24, 356, 46], [2, 345, -10], 52], { setup() { pal.cauldron.setTip(0.7, 0.84); } }),
    tip100: mk('heaven', 'cauldron', all, [[24, 356, 46], [2, 345, -10], 52], { setup() { pal.cauldron.setTip(1, 1.2); } }),
    rings9: { ...mk('heaven', 'rings', all, [[20, 350, 830], [0, 450, 300], 58]), t: 21.4 },
    ...(() => { const L = look('heaven', { rays: .34 }), q = (p, t, f, r) => mk(L, { center: V(0, 330, -1700), radius: 420 }, { rings: false, cauldron: false, colonnade: false, citadel: false }, [p, t, f, { roll: r }]); return { g276: q([-118, 258, -2190], [0, 450, -1690], 52, -.14), g282: q([-80, 284, -2110], [0, 366, -1690], 50, 0), liong: q([-60, 262, -1990], [-100, 285, -1730], 26, 0), archg: q([-20, 300, -1900], [0, 345, -1600], 40, 0) }; })(),
    gateback: mk('heaven', { center: V(0, 330, -1700), radius: 420 }, { rings: false, cauldron: false, colonnade: false }, [[-30, 319, -2050], [-10, 368, -2400], 44]),
    vgate: mk('heaven', { center: V(0, 330, 2400), radius: 400 }, all, [[-90, 330, 2900], [0, 350, 2330], 50]),
    gatelow: mk('storm', { center: V(0, 330, -1700), radius: 420 }, noCit, [[-150, 262, -2240], [0, 330, -1600], 58]),
    avenue: mk('heaven', 'avenue', all, [[-10, 322, -130], [0, 330, -900], 56]),
    avenue2: mk('heaven', 'avenue', all, [[30, 312, -470], [-60, 318, -640], 50]),
    gatein: mk('heaven', 'gate', all, [[-60, 300, -1130], [0, 400, -1600], 58]),
    gateout: mk('heaven', 'gate', noCit, [[-350, 260, -2500], [0, 400, -1600], 48]),
    gatestorm: mk('storm', 'gate', noCit, [[-350, 260, -2500], [0, 400, -1600], 48]),
    cliffnear: mk('heaven', { center: V(-930, 700, 3420), radius: 600 }, all, [[-300, 700, 4100], [-930, 640, 3420], 46]),
    citadel: mk('heaven', { center: V(0, 1300, -4300), radius: 1400 }, { citadel: true }, [[-500, 900, -1900], [0, 1500, -4300], 48]),
  }; if (q.bench) await pal._bench(views); if (q.clear) await (await import('./clear.js')).clearance(pal); return { views };
}
