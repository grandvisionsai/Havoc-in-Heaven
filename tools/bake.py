"""Everything that has to exist before the first frame can be rendered, in the right order. Finished steps are skipped, so it can be stopped and started again.
  python tools/bake.py list            what is done and what is missing
  python tools/bake.py run [from] [to] the missing steps (or only those between two numbers)"""
import glob, os, subprocess, sys, time
from paths import BLENDER
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(R); B = 'out/bl/'
PY = (sorted(glob.glob(os.path.dirname(BLENDER) + '/*/python/bin/python' + ('.exe' if os.name == 'nt' else '3.*'))) or [sys.executable])[-1]      # Blender's own Python has numpy, OpenImageIO and openvdb
web = lambda url, out='out/bl': [sys.executable, 'tools/run.py', url, '--out', out, '--timeout', '7200']
num = lambda *a: [PY, '-B', *a]
bl = lambda s, *a: [BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python', s, '--', *a]
LAYERS = 'pano=6 ppd=40 sea=0 comp=0 head=0 bird=0 petals=0 embers=0 dust=0 puff=0 spp=72 at=.015 layer=2 out=rea_pn'.split()
LONG = {'FILM': 'film14_melt'}
STEPS = [      # name, files in out/ that prove it is done (None: only the mark of this script), command, [extra environment]
    # motion: the first cut places the world, the long takes are the film
    ('motion of the first cut, act 2', ['bl/film/a2_s5.json'], web('pages/motion_first_cut.html?acts=2&name=a2&end=27.5')),
    ('motion of the first cut, act 3', ['bl/film/a3_s4.json'], web('pages/motion_first_cut.html?acts=3&name=a3&end=43')),
    ('motion of the first cut, act 4', ['bl/film/a4_s5.json'], web('pages/motion_first_cut.html?acts=4&name=a4')),
    ('motion of the film, act 1', ['bl/film14/a1_s3.json'], web('pages/motion.html?acts=1&name=a1&dir=film14&tend=12&step=1')),
    ('motion of the film, acts 2 and 3', ['bl/film14/a2_s10.json'], web('pages/motion.html?acts=2,3&name=a2&dir=film14&tend=43&step=1')),
    ('motion of the film, acts 4 and 5', ['bl/film14/a4_s5.json'], web('pages/motion.html?acts=4,5&name=a4&dir=film14&tend=99&step=1&lead=4:12,5:12')),
    ('soft transitions of the golden cloud', ['bl/film14_melt/a4_s5.json'], num('tools/melt.py', 'write')),
    ('score', ['audio/score.wav'], web('audio.html', 'out/audio')),
    # Sun Wukong
    ('his meshes', ['bl/hs.json', 'bl/hs.bin'], web('pages/still.html?t=58.9&acts=4,5&what=wk&name=hs')),
    ('ornaments', ['bl/orn_dragon.npy', 'bl/orn_rope.npy', 'bl/orn_shan.npy'], num('blender/ornament.py')),
    ('armour', ['bl/arm_16.npz', 'bl/arm_7.npz'], num('blender/armor.py')),
    ('scarf, a cloth simulation', None, bl('blender/scarf.py')),
    ('texture coordinates', ['bl/tex/wk_16.uv2'], bl('blender/unwrap.py', 'hs', '0', '1')),
    ('texture bakes', None, web('pages/still.html?t=58.9&acts=4,5&what=wk&name=hs&bake=all&res=4096')),
    ('texture files', ['bl/tex/wk_16_c.png'], bl('blender/packtex.py', '0', '1')),
    # palaces
    ('billow noise', ['bl/billow.npy'], num('blender/tiles.py')),
    ('sea of clouds', ['bl/sea3.vdb'], num('blender/clouds.py', 'sea3')),
    ('painted beams and tiles', ['bl/pal_tex_scale.png', 'bl/pal_tex_silk.png'], num('blender/palace_tex.py')),
    ('pines and plum trees', ['bl/pal_tree_plumn.npz', 'bl/pal_tree_pinef.npz'], num('blender/palace_trees.py')),
    ('karst towers', ['bl/pal2_rock_cit.npz', 'bl/pal2_rock_altar.npz'], num('blender/palace_rock.py')),
    ('plank roads', ['bl/pal2_road.npz'], num('blender/palace_road.py')),
    # the Celestial Giant
    ('the Giant: head', ['bl/gia_head.npz'], num('blender/giant_head.py')),
    ('the Giant: armour', ['bl/gia_temples.npz', 'bl/gia_cloak.npz', 'bl/gia_torso.npz'], num('blender/giant_gen.py', *'torso belt skirt pauldron upperarm forearm hand helm halo halberd cloak temples'.split())),
    ('the Giant: neck and collar', None, num('blender/giant_fit.py')),
    ('storm wall', ['bl/gia_wall.vdb'], num('blender/giant_sky.py', 'wall')),
    ('storm sky', ['bl/gia_storm.exr', 'bl/gia_flash.exr'], bl('blender/giant_sky.py', 'bake')),
    ('storm ceiling', ['bl/gia_storm_raw.exr'], num('blender/giant_sky.py', 'ceiling')),
    ('cloud bank', ['bl/gia_bank.vdb'], num('blender/giant_sky.py', 'bank')),
    ('cloud bank, light', ['bl/gia_bank2.vdb'], num('blender/giant_light.py')),
    # the Heavenly Realm
    ('the realm: ground plan', ['bl/rea_base.npz'], num('blender/realm_gen.py', 'base')),
    ('the realm: land', ['bl/rea_land.npz'], num('blender/realm_gen.py', 'land')),
    ('the realm: rocks', ['bl/rea_rock_hero.npz'], num('blender/realm_gen.py', 'rocks')),
    ('the realm: rocks, clean-up', None, num('blender/realm_gen.py', 'mend')),
    ('the realm: orchards and gardens', ['bl/rea_place.npz'], num('blender/realm_gen.py', 'place')),
    ('the realm: houses', None, num('blender/realm_gen.py', 'houses')),
    ('the realm: floating islands', ['bl/rea_isles.npz'], num('blender/realm_gen.py', 'isles')),
    ('the realm: islands of the last shot', ['bl/rea_isles5.npz'], num('blender/realm_gen.py', 'isles5')),
    ('the realm: waterfalls', ['bl/rea_falls.npz'], num('blender/realm_gen.py', 'falls')),
    ('the realm: mist', ['bl/rea_fog2.vdb'], num('blender/realm_gen.py', 'fog2')),
    ('the realm: palaces', ['bl/rea_palace.npz'], num('blender/realm_gen.py', 'palaces')),
    ('the opening in the clouds', ['bl/rea_wave_000.vdb', 'bl/rea_wave_071.vdb'], num('blender/realm_gen.py', 'waves', '0-71')),
    ('cloud ring', ['bl/rea_wave_ring.vdb'], num('blender/realm_gen.py', 'ring')),
    ('cloud ring, billows', ['bl/rea_wave_ring2.vdb'], num('blender/realm_ring.py')),
    # cloud worlds of the sky shots
    ('evening skies', ['bl/pl_sky_dusk.exr', 'bl/pl_skyh_dusk.exr'], bl('blender/skylight.py')),
    ('cumulus ring', ['bl/cu_ring.vdb'], num('blender/cumulus_gen.py', 'ring')),
    ('cumulus sea', ['bl/cu_sea.vdb'], num('blender/cumulus_gen.py', 'sea')),
    ('data for the cloud path tracer', ['bl/pl_ring.bin', 'bl/pl_sea.bin', 'bl/pl_skyh_dusk.bin'], num('tools/plates_data.py', 'ring', 'sea', 'sky')),
    # the distant realm of the last shot as one wide picture
    ('panorama, land', [f'bl/rea_pn_45_{n:04d}.exr' for n in range(70, 76)], bl('blender/shot.py', '4', '5', '70-75', *LAYERS), LONG),
    ('panorama, clouds', ['bl/pp/pp_45_0070.exr'], num('tools/plates.py', '4', '5', '70', 'w=8640', 'h=640', 'pano=-182,34,2,-14', 'spp=160', 'out=pp', 'ev=0'), LONG),
    ('panorama', ['bl/rea_pano.exr'], bl('blender/realm_pano.py', '6', '0.01', '8640', 'out/bl/pp/pp_45_0070.exr'), LONG),
    ('mist joins', ['bl/veil_film14'], num('tools/mist.py'))]


def mark(i): return f'{B}done/{i:02d}'


def done(i):
    f = STEPS[i - 1][1]
    if os.path.exists(mark(i) + '_running'): return False      # stopped or failed half way
    return all(os.path.exists('out/' + x) for x in f) if f else os.path.exists(mark(i))


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ('list', 'run'): sys.exit(__doc__)
    lo, hi = int(a[1]) if len(a) > 1 else 1, int(a[2]) if len(a) > 2 else len(STEPS)
    if a[0] == 'run': [os.makedirs(B + q, exist_ok=True) for q in ('done', 'tex')]
    for i, (name, _, cmd, *env) in enumerate(STEPS, 1):
        if not lo <= i <= hi: continue
        if a[0] == 'list' or done(i): print(f'{i:2d}', 'done   ' if done(i) else 'missing', name, flush=True); continue
        print(f'{i:2d} running', name, flush=True); t = time.time(); open(mark(i) + '_running', 'w').close(); r = subprocess.run(cmd, env={**os.environ, **(env[0] if env else {})}).returncode
        if not r: open(mark(i), 'w').close(); os.remove(mark(i) + '_running')
        if r or not done(i): sys.exit(f'{i:2d} FAILED  {name} (exit code {r}): ' + ' '.join(cmd))
        print(f'{i:2d} done    {name}, {time.time() - t:.0f} s', flush=True)


if __name__ == '__main__': main()
