"""The evening sky of each cloud world without sun disc and clouds, as light for tools/plates.py: blender -P skylight.py   -> out/bl/pl_sky_<name>.exr (1024 x 512, lon -180..180 around +y, lat -90..90)"""
import sys, math, bpy; sys.path.insert(0, 'blender'); bpy.ops.wm.read_factory_settings(use_empty=True)
from fx import *; from shotlock import lock, unlock
W = dict(d0=(.34, .93, .14), d1=(.34, .93, .14), d2=(.78, .61, .14), d3=(.24, .96, .14), dusk=(.0, .9925, .122))
s = render_setup(1024, 16, look='AgX - Punchy'); s.render.resolution_y = 512; motion(s, False); cd = bpy.data.cameras.new('c'); cam = link(bpy.data.objects.new('c', cd)); s.camera = cam; cd.type = 'PANO'; q = cd if hasattr(cd, 'panorama_type') else cd.cycles; q.panorama_type = 'EQUIRECTANGULAR'; q.latitude_min, q.latitude_max, q.longitude_min, q.longitude_max = -math.pi / 2, math.pi / 2, -math.pi, math.pi; cam.rotation_euler = (math.pi / 2, 0, 0)
s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_mode = 'RGB'; s.render.image_settings.color_depth = '32'; s.render.use_compositing = False
for nm, S in W.items():
    S = unit(S); k = dusk(S, strength=.15, dust=3.6, el=math.radians(4.5), sun_int=0., cirrus=1.1, warm=(12., 4.6, 1.5), cool=(3.0, 1.9, 2.6)) if nm == 'dusk' else dusk(S, strength=.13, dust=3.0, el=math.radians(7.), sun_int=0., cirrus=1., warm=(10.5, 5., 2.), cool=(2.6, 2.3, 2.9)); k.sun_disc = False
    for tag, w, n in (('', 1024, 16), ('h', 8192, 8)):
        if tag == 'h' and nm == 'd1': continue          # same sun as d0
        s.render.resolution_x, s.render.resolution_y, s.cycles.samples = w, w // 2, n; s.cycles.use_denoising = False; s.render.filepath = f'{ROOT}/out/bl/pl_sky{tag}_{nm}.exr'; L = lock('gpu', 1); bpy.ops.render.render(write_still=True); unlock(L)
