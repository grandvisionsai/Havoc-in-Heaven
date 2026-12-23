// Sun Wukong – public API.
export { createWukong, POSES, mixPose } from './wk.js';
export { createStaff } from './staff.js';
export { createClones } from './clones.js';
/** character, poses and clones by default; &set=staff or &set=head for the other view sets */
export async function preview(eng, params) {
  const set = params?.get?.('set') || params?.set, m = await (set === 'staff' ? import('./test_staff.js') : set === 'head' ? import('./test_head.js') : import('./test_body.js'));
  return m.preview(eng, params);
}
