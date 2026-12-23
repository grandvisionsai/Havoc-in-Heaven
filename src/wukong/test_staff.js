// Ruyi Jingu Bang at every scale used in the film
import * as THREE from 'three';
import { createStaff } from './staff.js';
import { LOOKS } from '../looks.js';
export async function preview(eng, params) {
  const small = createStaff(eng), big = createStaff(eng); eng.hero.add(small.group); eng.world.add(big.group); eng.seaOn = false; const V = (x, y, z) => new THREE.Vector3(x, y, z), look = () => ({ ...LOOKS[params?.get?.('look') || 'heaven'], rays: 0 });
  const sm = (pos, tgt, fov) => ({ look: look(), cam: { pos: V(...pos), target: V(...tgt), fov }, setup: (e) => { small.group.visible = true; big.group.visible = false; small.set({ length: 2.1, radius: .0185, glow: 1 }); small.group.position.set(0, 261, 0); e.shadow.heroCenter.set(0, 261, 0); e.shadow.heroRadius = 1.4; } });
  const bg = (len, rad, pos, tgt, fov) => ({ look: look(), cam: { pos: V(...pos), target: V(...tgt), fov }, setup: () => { small.group.visible = false; big.group.visible = true; big.set({ length: len, radius: rad, glow: 1.3 }); big.group.position.set(0, 1900 - len / 2, 0); } });
  return { views: { hand: sm([.5, 261.2, 1.1], [0, 261.1, 0], 30), whole: sm([0, 261.1, 4.6], [0, 261, 0], 30), r03: bg(40, .3, [1.6, 1903.2, 3.0], [0, 1896, 0], 50), r115: bg(330, 1.15, [3.5, 1906, 5.5], [0, 1888, 0], 50), r115s: bg(330, 1.15, [4.5, 1884, 6.5], [0, 1880, 0], 50), side20: bg(4900, 20, [120, 1760, 150], [0, 1690, 0], 50), far: bg(4900, 20, [2500, 900, 4300], [0, 200, 0], 45), foot: bg(4900, 20, [90, -1200, 190], [0, -1050, 0], 55) } };
}
