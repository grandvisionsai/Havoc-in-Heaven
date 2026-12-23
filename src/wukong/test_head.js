import * as THREE from 'three';
import { buildHead } from './head.js';
import { LOOKS } from '../looks.js';
import { buildCrown } from './crown.js';
export async function preview(eng) {
  const t0 = performance.now(); const h = buildHead(eng); console.log('head build', (performance.now() - t0).toFixed(0), 'ms verts', h.geom.attributes.position.count);
  const Y = 260; h.group.position.set(0, Y, 0); eng.hero.add(h.group); eng.seaOn = false; const cr = buildCrown(h.sdf, .1); h.group.add(cr.group); h.group.position.y = Y;
  const V = (x, y, z) => new THREE.Vector3(x, y, z);
  const v = (pos, face = {}, t = [0, 0, .02], fov = 26) => ({ look: { ...LOOKS.heaven, rays: 0 }, cam: { pos: V(pos[0], pos[1] + Y, pos[2]), target: V(t[0], t[1] + Y, t[2]), fov }, setup: (e) => { e.shadow.heroCenter.set(0, Y, 0); e.shadow.heroRadius = .35; h.setFace({ grin: 0, smirk: 0, jaw: 0, blow: 0, lidL: 0, lidR: 0, squint: 0, browUpL: 0, browUpR: 0, browAngry: .25, gaze: [0, 0], ...face }); } });
  return { views: {
    front: v([0, 0, .95]), grin: v([0, 0, .95], { grin: 1, browAngry: .5, squint: .2 }), q: v([.62, .04, .74]), smirk: v([-.45, .02, .84], { smirk: 1, browUpL: .8, browAngry: .3, gaze: [-.35, 0] }), side: v([.98, 0, .1]), blow: v([.5, 0, .8], { blow: 1, squint: .3 }),
    jaw: v([.3, 0, .9], { jaw: 1, grin: .8, browUpL: .6, browUpR: .6 }), wink: v([0, 0, .95], { grin: .8, lidR: 1, browUpL: .9 }), eyes: v([.05, .02, .42], { grin: .6, browAngry: .6 }, [0, .015, .05], 26), back: v([-.6, .3, -.8]),
  } };
}
