"""eval_2__0ebed0ea016d4819a9b14222c9d2e3db (recovered package, rebuilt as a RoboSimStudio twin 2026-11-13).

The source clip is untraceable: every pose and mesh comes from the recovered Isaac package (assets/*.obj, exported
from its scene.usda; assets/recovered_layout.json). Ring packing: seven clear zip-lock bags stacked in the small white
container, seven rings on the grey ring tray, a large white output bin on the left.
The bags are real film bags (rss.bag) with a modelled zip seal each (rss.seal, built OPEN): a hand opens a bag by its
lips, puts a ring inside, and presses the lips shut to close the seal. Recovered statics that floated 45 mm above the
desk mesh (tray, bins, binders, cartons) stand on one worktop at z = 0.75; the timer is lifted onto it too.
"""
import math
from pathlib import Path
from dataclasses import replace
import robosimstudio as rss
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.cloth import ClothMaterialSpec

AS = Path(__file__).resolve().parent / "assets"
Z = 0.75
PHYS = rss.SEAL_500HZ.with_backend('*', rss.backend('mujoco', use_mujoco_cpu=True, use_mujoco_contacts=True, enable_multiccd=True, nconmax=4096, njmax=4096)) \
    .with_backend('bag', rss.backend('superdex', substeps=2, feedback_dv_max=.2)) \
    .with_backend('cloth', rss.backend('superdex', substeps=2, feedback_dv_max=.2))
scene = rss.Scene(cell='void', name='eval_2__0ebed0ea016d4819a9b14222c9d2e3db', physics=PHYS,
                  render=replace(LAB, scenery='', key_intensity=1.4, ambient=(1.1, 1.1, 1.1)))
scene.add(rss.CameraSpec(name='ego', width=1280, height=720, fov_y=62, eye=(0.0, -0.62, 1.30), look_at=(0.0, -0.02, 0.76)))
scene.add(rss.robot('yam_bimanual', at=(0, -0.62, Z + .022, 0, 0, .70710678, .70710678)))
for side, px in [('left', -.31), ('right', .31)]:
    scene.add(rss.slab(name=f'robot_mount_{side}', half=(.075, .075, (Z + .022) / 2), at=(px, -.62, (Z + .022) / 2), color=(.20, .21, .22)))

# ------------------------------------------------------------------ room, desk and worktop
scene.add(rss.slab(name='floor', half=(1.5, 1.5, .02), at=(0, -.3, -.02), color=(.45, .44, .42)))
scene.add(rss.slab(name='desk', half=(.675, .38, .0225), at=(0, .02, Z - .0225), color=(.56, .57, .58), friction=.6))
for i, x in enumerate((-.64, .64)):
    for j, y in enumerate((-.32, .36)):
        scene.add(rss.slab(name=f'desk_leg_{i}{j}', half=(.02, .02, (Z - .045) / 2), at=(x, y, (Z - .045) / 2), color=(.4, .4, .42)))

GREY = (.45, .46, .48); WHITE = (.93, .93, .91)
def static(name, color, collider=None, dz=0.0, **kw):
    import json
    L = json.loads((AS / 'recovered_layout.json').read_text())[name]
    o = L['origin']
    extra = {'collider': collider} if collider else {}
    scene.add(rss.body(name=name, asset=str(AS / L['obj']), at=(o[0], o[1], o[2] + dz), static=True, color=color, friction=.55, **extra, **kw))

static('ring_tray', GREY, collider='components')          # slotted velvet tray: rings sit in its slots
static('tray_context_rings', (.72, .70, .62), collider='components')
static('bag_bin', WHITE, collider='components')           # open container holding the bag stack
static('output_bin', WHITE, collider='components')        # open bin the sealed bags go into
static('output_bin_contents', (.90, .92, .93), collider='components')
static('blue_binders', (.10, .22, .55))
static('side_cartons', (.55, .38, .20))
static('digital_timer', (.92, .45, .60), dz=Z - .70603)    # lifted from the desk mesh (0.706) onto the worktop

# ------------------------------------------------------------------ the seven rings (free rigid)
import json as _json
_L = _json.loads((AS / 'recovered_layout.json').read_text())
METAL = Finish(roughness=.22, metallic=.85)
for k in range(1, 8):
    o = _L[f'ring_{k}']['origin']
    scene.add(rss.body(name=f'ring_{k}', asset=str(AS / f'ring_{k}.obj'), at=(o[0], o[1], o[2] + .0004), mass=.00505,
                       friction=.5, contact_gap=.0002, color=(.72, .70, .62), finish=METAL))

# ------------------------------------------------------------------ seven zip-lock bags, each with a zip seal
# Clear polyethylene film, 50 um (as the other film-bag twins).
FILM = ClothMaterialSpec(shell='membrane', thickness=.00005, areal_density=.046, shell_young=2e8, shell_poisson=.4,
                         particle_radius=.0012, friction=.32)
CLEAR = Finish(roughness=.2, opacity=.18, ior=1.49)
for k in range(1, 8):
    L = _L[f'bag_{k}']
    cx, cy = (L['lo'][0] + L['hi'][0]) / 2, (L['lo'][1] + L['hi'][1]) / 2
    # tri4 2026-11-15: cells (10, 12) -> (20, 25) [4 mm cells: (16,20) still let 1-5 film vertices >1 mm into a ring hull in Isaac, pkf_0ebed]; was: 8.3 mm cells with particle_radius 1.2 mm (R/cell 0.14) let the 5 mm ring pass through the film
    # in Isaac (pack: both layers on one side of every ring); 5 mm cells -> R/cell 0.24 (kit README rule 1: R >= ~0.2 x cell edge)
    scene.add(rss.bag(name=f'bag_{k}', size=(.08, .10), cells=(20, 25), at=(cx, cy, L['lo'][2] + .0012),
                      material=FILM, lip=.015, lip_angle=.25, mass_damping=5, settle_frames=45,
                      color=(.94, .96, .97), finish=CLEAR, opacity=.18))
    # zip seal built OPEN; the lips swing a few mm while the empty film settles, so it re-arms only past 20 mm
    scene.add(rss.seal(f'bag_seal_{k}', f'bag_{k}', state='open', points=3, break_force=2.0, pos_tol=.003,
                       hold=350, release_pos_tol=.02))
BUILD = {'use_cuda_graph': False}
