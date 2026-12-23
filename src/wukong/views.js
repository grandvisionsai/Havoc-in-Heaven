// Preview views for the whole character (used by index.js and test_body.js)
import * as THREE from 'three';
import { LOOKS } from '../looks.js';
import { POSES } from './rig.js';
export function makeViews(eng, wk, { lookName = 'heaven' } = {}) {
  const Y = 260, V = (x, y, z) => new THREE.Vector3(x, y, z), FACE0 = { grin: .35, smirk: .4, jaw: 0, blow: 0, lidL: 0, lidR: 0, squint: .2, browUpL: .2, browUpR: 0, browAngry: .3, gaze: [0, 0], eyeGlow: 1, cheek: 0 };
  eng.hero.add(wk.root); eng.seaOn = false; wk.root.position.set(0, Y, 0);
  const lk = () => ({ ...(LOOKS[lookName] || LOOKS.heaven), rays: 0 });
  const v = (pose, pos, tgt, fov, o = {}) => ({ look: lk(), t: 2, shutter: o.shutter ?? 0, cam: { pos: V(pos[0], pos[1] + Y, pos[2]), target: V(tgt[0], tgt[1] + Y, tgt[2]), fov }, setup: (e) => { wk.root.visible = true; wk.root.quaternion.setFromEuler(new THREE.Euler(...(o.rot || [0, 0, 0]))); e.shadow.heroCenter.set(0, Y + .95, 0); e.shadow.heroRadius = o.rad ?? 1.9; wk.wind = o.wind ? { dir: V(...o.wind.d).normalize(), speed: o.wind.s, turb: o.wind.t ?? 1 } : { dir: V(-.25, .10, -1).normalize(), speed: 9, turb: 1 }; wk.setPose(typeof pose === 'string' ? POSES[pose] : pose); wk.face({ ...FACE0, ...(o.face || {}) }); wk.root.updateMatrixWorld(true); wk.reset(o.t ?? 2); }, update: (ts) => wk.update((o.t ?? 2) + (ts - 2)) });
  const full = [0, 1.0, 0]; const views = { front: v('stand', [0, 1.15, 5.2], full, 27), back: v('stand', [-1.2, 1.3, -5.0], full, 27), side: v('stand', [5.2, 1.15, .3], full, 27), q: v('stand', [2.6, 1.25, 4.4], full, 27), torso: v('stand', [.5, 1.38, 1.75], [0, 1.28, 0], 32), legs: v('stand', [.7, .7, 2.1], [0, .50, 0], 32), handR: v('stand', [-.75, 1.15, .75], [-.40, 1.08, .20], 26), feathers: v('stand', [4.5, 2.2, 6], [0, 1.6, -1.2], 34) };
  for (const n in POSES) if (n !== 'stand') { views[n] = v(n, [2.3, 1.35, 4.3], [0, 1.0, 0], 30, { face: n === 'blow' ? { blow: 1, grin: 0, smirk: 0 } : n === 'leap' || n === 'slam' ? { grin: 1, jaw: .35, browAngry: .6 } : {} }); views[n + '_f'] = v(n, [0, 1.25, 4.6], [0, 1.0, 0], 30); }
  return { views, v };
}
