"""second uv set for every mesh of an export, computed on the rest shape; one process per share: unwrap.py -- <name> <k> <n>"""
import sys, time, bpy; sys.path.insert(0, 'blender'); T = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
from wkload import *
F = Film(sys.argv[-3]); k, n = int(sys.argv[-2]), int(sys.argv[-1]); os.makedirs(ROOT + '/out/bl/tex', exist_ok=True)
ids = sorted([i for i, m in enumerate(F.d['meshes']) if m['kind'] == 'mesh'], key=lambda i: -F.d['meshes'][i]['nv'])[k::n]
for i in ids:
    m = F.d['meshes'][i]; f = F.arr(m['idx'], np.uint32).reshape(-1, 3); uv = F.arr(m['uv']).reshape(-1, 2) if 'uv' in m else np.zeros((m['nv'], 2)); R = np.ptp(uv, axis=0); full = np.zeros((len(f), 3, 2), np.float32)
    grid = m['nv'] < 15000 and 'paint' not in m and R[0] > .5 and R[1] > .5 and uv.max() < 1.01 and (uv.min() > -1.01)   # sheets with a clean 0..1 layout keep it
    if grid: u = uv.copy(); u[:, 0] = (u[:, 0] - uv[:, 0].min()) / R[0]; u[:, 1] = (u[:, 1] - uv[:, 1].min()) / R[1]; full[:] = (u * .996 + .002)[f]; a = full; chk = np.abs(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])).sum() * .5; grid = .6 < chk < 1.05
    if not grid:
        o = F.mesh(i, rest=True); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); l = o.data.uv_layers.new(name='uv2'); o.data.uv_layers.active = l
        bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.0015, area_weight=.2, correct_aspect=False, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT'); q = np.zeros(len(o.data.loops) * 2, np.float32); o.data.uv_layers['uv2'].data.foreach_get('uv', q); full[:] = 0; full[F.keep] = np.nan_to_num(q).reshape(-1, 3, 2); bpy.data.objects.remove(o)
    full.tofile(f'{ROOT}/out/bl/tex/{F.asset}_{i}.uv2'); print('uv', i, 'grid' if grid else 'smart', round(time.time() - T, 1))
