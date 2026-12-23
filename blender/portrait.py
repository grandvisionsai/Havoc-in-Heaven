"""portrait studio for the new head alone"""
import sys, time, bpy; sys.path.insert(0, 'blender'); T = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
from wkhead import *
A = sys.argv[sys.argv.index('--') + 1:]; opt = dict(x.split('=') for x in A[1:]); W = int(opt.get('w', 1280)); s = render_setup(W, int(opt.get('spp', 128))); s.render.resolution_y = int(W * float(opt.get('asp', .62)))
H = Head(); print('data', round(time.time() - T, 1)); FA = dict(neutral={}, smirk=dict(grin=.10, smirk=.85, squint=.45, angry=.45, browUpL=.55, browUpR=-.1, cheek=.3, gazeX=-.05), grin=dict(grin=.75, smirk=.45, squint=.5, angry=.5, browUpL=.3, cheek=.5, jaw=.05), roar=dict(grin=.5, jaw=.9, angry=1., squint=.4, cheek=.4))
f = dict(FA[opt.get('face', 'neutral')]); yaw = math.radians(float(opt.get('yaw', 25))); M = np.eye(4); M[:3, :3] = [[math.cos(yaw), 0, math.sin(yaw)], [0, 1, 0], [-math.sin(yaw), 0, math.cos(yaw)]]; H.place(M, f, kids=int(opt.get('kids', 2)))
[bpy.data.objects.remove(o) for o in list(bpy.data.objects) if any(o.name.startswith(k) for k in opt.get('hide', '-').split('+'))]
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.10, .13, .19, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .35
cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); bpy.context.collection.objects.link(co); s.camera = co; cd.lens = float(opt.get('lens', 100)); tx, tz = map(float, opt.get('at', '0,-.01').split(',')); co.location = (tx, -1.35, tz + .02); co.rotation_euler = (math.radians(89.2), 0, 0); cd.dof.use_dof = True; cd.dof.focus_distance = 1.25; cd.dof.aperture_fstop = 5.6
kp = float(opt.get('key', 9)); area(None, (-.95, -1.1, .85), (0, -.05, 0), .45, kp, (1, .87, .70)); area(None, (1.4, -.7, .1), (0, 0, 0), .7, kp * .16, (.55, .72, 1)); area(None, (.75, 1.0, .75), (0, 0, .02), .35, kp * 1.5, (1, .78, .50)); area(None, (-.9, 1.1, .4), (0, 0, 0), .35, kp * .8, (.62, .78, 1))
print('build', round(time.time() - T, 1)); s.render.filepath = f'{ROOT}/out/bl/{A[0]}.png'; T = time.time(); bpy.ops.render.render(write_still=True); print('render', round(time.time() - T, 1))
