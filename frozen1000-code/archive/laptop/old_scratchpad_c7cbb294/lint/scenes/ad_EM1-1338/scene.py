"""A small dustpan and brush sweeping crumpled tissue on a striped towel.

The scene is the first video frame. No routine or object animation is bound.
Coordinates are metres in a measured tabletop frame; see REPORT.md.
"""
from pathlib import Path
from dataclasses import replace
import json
import numpy as np
from scipy.spatial.transform import Rotation
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish, register_color_finish
from robosimstudio_materials.cloth import TERRY_MEMBRANE
from robosimstudio_materials.paper import PAPER

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets'
def asset(name):
    return str(ASSETS / name)

rss.register_cell(rss.CellSpec(
    name='caryx_table', surface_z=.75, center=(0.,0.,0.),
    half=(.475,.62,.375), provenance='EM1-1338: estimated domestic marble-topped cabinet'))
physics = rss.GENERIC.with_backend('*', rss.backend('vbd', iterations=12, rigid_body_contact_buffer_size=1024, rigid_body_particle_contact_buffer_size=4096, particle_enable_self_contact=True, particle_self_contact_radius=.001, particle_self_contact_margin=.002))
scene = rss.Scene(cell='caryx_table', physics=physics, name='caryx__EM1-1338',
                  render=replace(LAB, scenery='', key_intensity=1.25, ambient=(.85,.85,.85), quality='preview'))
# The YAM is on the operator side, on a distinct pedestal with a clear gap to the cabinet.
scene.add(rss.robot('yam_bimanual', at=(-.57,.03,-.05)))

# Handled things. A free open-shell pan with one compound collider per real wall.
PAN_AT=(-.008,-.285,.005)
PAN_YAW=-.065
pan_colliders=tuple(asset(n) for n in json.load(open(ASSETS/'pan_colliders.json')))
dustpan=scene.add(rss.body(name='dustpan',
    asset=rss.AssetSpec(path=asset('dustpan_detail.obj'),collision_paths=pan_colliders, material_colors=True),
    at=PAN_AT, quat=tuple(Rotation.from_euler('z',PAN_YAW).as_quat()),
    mass=.11, friction=.65, finish=Finish(roughness=.24), ke=1e5,kd=20.))
# Four separately simulated crumpled tissue scraps, with plastic paper hinges.
tissue=replace(PAPER,areal_density=.060,thickness=.00012,particle_radius=.0006,
               edge_ke=2.0,edge_kd=.0001,zero_rest_angle=False,friction=.6,
               yield_angle=.20,tri_ke=10000.,tri_ka=10000.)
PAPER_CENTERS=[(.0148,.0951),(.0159,.0243),(-.0281,-.035),(.0231,-.1493)]
for k,(x,y) in enumerate(PAPER_CENTERS,1):
    scene.add(rss.paper(name=f'paper_{k}',mesh='mesh',asset=rss.AssetSpec(path=asset(f'paper_{k}.obj')),
        at=(x,y,.004), material=tissue, settle_frames=0, color=(.94,.925,.87),
        finish=Finish(roughness=.95)))
# At time zero the brush is outside the upper image edge, in the operator's reach.
BRUSH_AT=(-.035,.505,0.)
scene.add(rss.body(name='brush_handle', asset=rss.AssetSpec(path=asset('brush_handle.obj'),approximate='convex_hull'),
    at=(BRUSH_AT[0],BRUSH_AT[1],BRUSH_AT[2]+.048), mass=.065,
    color=(.90,.91,.88),friction=.8,finish=Finish(roughness=.3)))
scene.add(rss.brush(name='brush', at=BRUSH_AT, handle='brush_handle',rows=4,columns=32,
    sole=(.16,.032,.006),bristle_length=.045,bristle_radius=.00065,bristle_segments=3,
    color=(.30,.32,.32),handle_color=(.88,.90,.88),flare=.10))

# Work surface and cloth; the towel is a physical membrane, including its draped edge.
marble=Finish(roughness=.26, texture=asset('marble_procedural.jpg'),uv_scale=(1.7,1.7))
scene.add(rss.slab(name='tabletop',half=(.46,.62,.018),at=(.25,0,-.018),
    color=(.18,.17,.15),friction=.55,finish=marble))
towel_material=replace(TERRY_MEMBRANE,thickness=.003,particle_radius=.0015,
                       edge_ke=.8,friction=.7,zero_rest_angle=False)
towel=scene.add(rss.sheet(name='striped_towel',mesh='mesh',asset=rss.AssetSpec(path=asset('towel.obj')),
    material=towel_material,at=(0,0,0),settle_frames=0,color=(1.,1.,1.),
    finish=Finish(roughness=.96,texture=asset('towel_weave.png'),uv_scale=(1/.122,1/.17))))

# Furniture visible along the left table edge: honey wood, slatted drawer and brass pull.
wood=Finish(roughness=.48,texture=asset('oak_grain.jpg'),uv_scale=(2.,1.))
scene.add(rss.slab(name='cabinet',half=(.445,.59,.355),at=(.255,0,-.393),color=(.54,.30,.11),finish=wood))
for color in ((.54,.30,.11),(.60,.36,.16)):
    register_color_finish(color,wood)
register_color_finish((.64,.40,.12),Finish(roughness=.25,metallic=.82))
# The closed louvered cabinet door has a passive vertical hinge, -100 to 0 degrees.
scene.add(rss.articulated(name='cabinet_door',asset=asset('cabinet_door.usda'),
    at=(-.204,.56,-.35),fixed_base=True,
    joints=(rss.JointSpec(name='door_hinge',q=0.,damping=1.,friction=.15,target_ke=0.,target_kd=0.),)))
scene.add(rss.slab(name='robot_pedestal',half=(.105,.34,.35),at=(-.57,.03,-.40),
    color=(.22,.23,.24),finish=Finish(roughness=.65)))
# Honey-coloured room flooring, with true plank seams.
for j in range(12):
    scene.add(rss.slab(name=f'floor_plank_{j:02}',half=(.14,1.8,.012),at=(-1.55+.283*j,0,-.762),
        color=(.61,.39,.19),finish=wood))

# Phone intrinsics are carried intact at half resolution. ARKit gravity fixes pitch/roll;
# yaw aligns the towel's long edge with +y. The unknown plane offset assumes camera height .50 m.
cal=json.load(open(ASSETS/'calibration.json'))
R=np.array(cal['R']); E=np.array(cal['eye'])+np.array([0,0,.75])
Q=Rotation.from_matrix(R).as_quat()
phone=rss.CameraSpec(name='phone',width=720,height=960,
    fx=1469.5927734375/2,fy=1469.5927734375/2,cx=698.7503662109375/2,cy=970.1744995117188/2,
    fov_y=66.3085275409,eye=tuple(E),look_at=tuple(E+R[:,2]),up=tuple(-R[:,1]),
    xform=tuple(E)+tuple(Q))
scene.cameras.append(phone)
scene.cameras.append(rss.CameraSpec(name='side',width=960,height=720,fov_y=48,
    eye=(-1.10,-1.15,1.25),look_at=(0.,0.,.75)))
scene.regions.append(rss.RegionSpec(name='dustpan_interior',frame='dustpan',
    xy_ranges=(-.093,-.077,.093,.090),z_range=(.002,.065)))
