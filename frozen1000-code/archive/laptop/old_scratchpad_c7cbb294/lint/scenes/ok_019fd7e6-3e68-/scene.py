# SPDX-License-Identifier: Apache-2.0
"""Phone disassembly bench, reconstructed from the first frame of ref/clip.mp4.

No routine or scripted object motion. Dimensions and camera fit: assets/calibration.json.
The free screws are removable rigid parts; the model does not simulate screw threads.
"""
from pathlib import Path
from dataclasses import replace
import json
import math
import numpy as np
from scipy.spatial.transform import Rotation
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish

HERE = Path(__file__).resolve().parent
A = HERE / 'assets'
cal = json.loads((A / 'calibration.json').read_text())
K = np.array(cal['K'])
B = np.array(cal['basis'])
ORIGIN = np.array(cal['origin'])
HEIGHT = 0.740
R_CAM = Rotation.from_quat(cal['quat']).as_matrix()
EYE = np.array(cal['eye'])

def on_plane(u, v, z=0.0):
    """Backproject a first-frame pixel onto a horizontal plane, table z=0."""
    ray = R_CAM @ np.linalg.inv(K) @ np.array([u, v, 1.0])
    return EYE + ray * ((z-EYE[2]) / ray[2])

def point(u,v,z=0):
    p=on_plane(u,v,z); p[2]+=HEIGHT; return tuple(p)

def yaw_from_pixels(bottom, top):
    d=on_plane(*top)-on_plane(*bottom)
    return math.atan2(-d[0], d[1])

def quat_yaw(yaw):
    return (0.,0.,math.sin(yaw/2),math.cos(yaw/2))

def prop(name, asset, uv, *, z, yaw=0, mass=.05, static=False, collider='aabb', friction=.65):
    return scene.add(rss.body(name=name,
        asset=rss.AssetSpec(path=str(A/(asset+'.obj')), material_colors=True),
        at=point(*uv,z), quat=quat_yaw(yaw), mass=mass, static=static,
        collider=collider, friction=friction, contact_gap=.0002,
        finish=Finish(roughness=.75) if asset in {'phone','display','back_cover','bit_case'} else Finish(roughness=.36,metallic=.65), ke=5.e4, kd=100.))

# Rigid objects and fingers share MuJoCo. The unhandled background tissue uses VBD.
physics = rss.MUJOCO_500HZ.with_backend('*',rss.backend('mujoco',nconmax=2048,njmax=8192,enable_multiccd=True))
physics = physics.with_backend('paper',rss.backend('vbd',iterations=10))
physics = replace(physics,coupling=rss.coupler('one_way'),
    collision=rss.CollisionSpec(rigid_gap=.0001,contact_ke=6e4,contact_kd=500.))
scene = rss.Scene(cell='void', physics=physics, name='phone_disassembly',
    render=replace(LAB, scenery='', key_intensity=1.6, ambient=(.25,.25,.25), quality='final'))
# Camera fitting uses a tabletop-centred frame; constructors add its 740 mm floor height.
# A void cell avoids the starter's differently sized bench beneath the measured tabletop.
phone_yaw=yaw_from_pixels((887,759),(860,578))
cover_yaw=yaw_from_pixels((832,532),(797,377))
display_yaw=yaw_from_pixels((517,499),(527,326))
kit_yaw=yaw_from_pixels((998,637),(1030,389))
phone=prop('phone','phone',(875,670),z=.0035,yaw=phone_yaw,mass=.095)
display=prop('display','display',(522,412),z=.004,yaw=display_yaw,mass=.065)
back_cover=prop('back_cover','back_cover',(813,456),z=.002,yaw=cover_yaw,mass=.014)
bit_case=prop('bit_case','bit_case',(1010,513),z=.003,yaw=kit_yaw,mass=.14)
# The clip begins with these held by fingers. Without a person they rest beside the kit.
screwdriver=prop('screwdriver','screwdriver',(1110,655),z=.0055,yaw=kit_yaw-.18,mass=.025)
selected_bit=prop('selected_bit','selected_bit',(1114,557),z=.0018,yaw=kit_yaw-.18,mass=.001)
scene.add(rss.snap('bit_snap', 'screwdriver', 'selected_bit', break_force=5.0,
    state='separate', mated=(0., -.051, 0., 0., 0., 0., 1.)))
# Four candidate screw sites inferred behind the hands; each screw is a free rigid body.
phone_xy=np.array(point(875,670,0))
rot=Rotation.from_quat(quat_yaw(phone_yaw)).as_matrix()
for i,(x,y) in enumerate([(-.024,-.050),(.024,-.050),(-.024,.048),(.024,.048)],1):
    p=phone_xy+rot@np.array([x,y,.0140])
    scene.add(rss.body(name=f'screw_{i}',asset=rss.AssetSpec(path=str(A/'screw.obj'),material_colors=True),
        at=tuple(p),mass=.00006,collider='aabb',friction=.6,contact_gap=.0001,ke=2e4,kd=50))
scene.add(rss.screw('screw_1_thread', 'screw_1', 'phone',
    pitch=.0005, thread_len=.002, crack_torque=.2))
loose_component=prop('loose_component','loose_component',(706,187),z=.002,yaw=.3,mass=.003)
# Surrounding support surfaces.
wood=Finish(roughness=.64,texture=str(A/'oak.png'),uv_scale=(1.7,1.7))
scene.add(rss.slab(name='worktable',half=(.244,.38,.013),at=(0,0,HEIGHT-.013),
                   color=(.73,.52,.31),finish=wood,friction=.6))
for x in [-.20,.20]:
    for y in [-.33,.33]:
        scene.add(rss.slab(name=f'table_leg_{x}_{y}',half=(.023,.023,(HEIGHT-.036)/2),
            at=(x,y,(HEIGHT-.026+.01)/2),color=(.15,.12,.08),finish=Finish(roughness=.75)))
# The robot approaches from the seated operator's side; bases have their own rear mounting beam.
scene.add(rss.robot('yam_bimanual',at=(-.49,-.18,HEIGHT+.022)))
scene.add(rss.slab(name='robot_mount',half=(.075,.40,.025),at=(-.49,-.18,HEIGHT-.003),
    color=(.15,.17,.18),finish=Finish(roughness=.45,metallic=.7)))
for y in [-.48,.12]:
    scene.add(rss.slab(name=f'robot_mount_leg_{y}',half=(.035,.035,.351),at=(-.49,y,.361),color=(.14,.16,.17)))
# Other items on the tabletop.
prop('red_camera','red_camera',(310,110),z=.009,yaw=-.8,mass=.10)
scene.add(rss.cylinder(name='spare_metal_rod',radius=.0012,half_height=.052,
    at=point(108,36,.0013),quat=tuple(Rotation.from_euler('xy',[math.pi/2,.1]).as_quat()),
    mass=.003,color=(.52,.54,.52),friction=.55,finish=Finish(roughness=.3,metallic=.85)))
# The tissue is a creasing shell, with authored corrugations as its stress-free geometry.
tissue_mat=replace(rss.papers.PAPER, zero_rest_angle=False, areal_density=.028,
                   edge_ke=.4, yield_angle=.30, particle_radius=.0004)
scene.add(rss.paper(name='tissue',mesh='mesh',asset=rss.AssetSpec(path=str(A/'tissue.obj')),
    at=point(650,70,.001),material=tissue_mat,color=(.92,.92,.88),settle_frames=75,settle_substeps=12))
# Blue steel shelving to the right of the bench. Real boxes, shelves and posts in 3D.
blue=(.015,.35,.75)
steel=Finish(roughness=.39,metallic=.05)
# Decks end before the perforated posts, with 1.5 mm assembly clearances.
for x in [.02,1.03]:
    for y in [-1.108,-.532]:
        scene.add(rss.StaticSpec(name=f'shelf_post_{x}_{y}',asset=rss.AssetSpec(path=str(A/'perforated_post.obj')),xform=(x,y,.85,0,0,0,1),color=blue,finish=steel))
for j,z in enumerate([.12,.46,.93,1.55]):
    scene.add(rss.slab(name=f'blue_shelf_{j}',half=(.49,.273,.009),at=(.525,-.82,z),color=blue,finish=steel))
    for y in [-1.092,-.548]:
        scene.add(rss.slab(name=f'shelf_rail_{j}_{y}',half=(.49,.008,.026),at=(.525,y,z+.027),color=blue,finish=steel))
# Contents visible through the open steel framework.
for i,(x,y,z,sx,sy,sz,col) in enumerate([
    (.72,-.88,.24,.20,.18,.11,(.42,.46,.45)),
    (.22,-.88,.24,.14,.18,.11,(.26,.30,.31)),
    (.74,-.88,.62,.18,.18,.15,(.44,.48,.47)),
    (.25,-.88,.60,.12,.18,.13,(.12,.15,.17)),
    (.76,-.88,1.06,.18,.18,.12,(.27,.29,.29)),
]):
    scene.add(rss.slab(name=f'storage_box_{i}',half=(sx,sy,sz),at=(x,y,z),color=col,finish=Finish(roughness=.8)))
# Turquoise low stool beyond the table's far right corner.
stool_xy=on_plane(1313,246,-.10)
scene.add(rss.StaticSpec(name='turquoise_stool',asset=rss.AssetSpec(path=str(A/'stool_seat.obj')),
    xform=(float(stool_xy[0]),float(stool_xy[1]),HEIGHT-.10,0,0,0,1),
    color=(.02,.52,.63),finish=Finish(roughness=.33)))
for dx in [-.078,.078]:
    for dy in [-.070,.070]:
        scene.add(rss.slab(name=f'stool_leg_{dx}_{dy}',half=(.018,.018,.305),
            at=(float(stool_xy[0]+dx),float(stool_xy[1]+dy),.315),color=(.02,.45,.57)))
scene.add(rss.slab(name='stool_label',half=(.093,.079,.0003),
    at=(float(stool_xy[0]),float(stool_xy[1]),HEIGHT-.0795),
    color=(.78,.79,.73),finish=Finish(roughness=.8,texture=str(A/'stool_label.png'),uv_scale=(5.38,6.33))))
# Dark tiled shop floor and doorway trim at the left side, all separate from task objects.
floor=Finish(roughness=.88,texture=str(A/'stone.png'),uv_scale=(3,3))
scene.add(rss.slab(name='shop_floor',half=(2,2,.005),at=(0,0,.005),color=(.29,.30,.28),finish=floor))
for i in range(-5,6):
    scene.add(rss.slab(name=f'floor_joint_x_{i}',half=(.0006,1.9,.00015),at=(i*.30,0,.0102),color=(.15,.16,.15),collide=False))
    scene.add(rss.slab(name=f'floor_joint_y_{i}',half=(1.9,.0006,.00015),at=(0,i*.30,.0102),color=(.15,.16,.15),collide=False))
scene.add(rss.slab(name='door_frame',half=(.9,.022,.025),at=(-.1,.73,.035),color=(.75,.76,.73)))
scene.add(rss.slab(name='door_red_trim',half=(.9,.008,.025),at=(-.1,.705,.035),color=(.51,.025,.02)))
# A dark divider and its exposed wooden side edge beyond the tabletop.
scene.add(rss.slab(name='back_divider',half=(.012,.35,.745),at=(.43,.17,.755),
    color=(.028,.032,.030),finish=Finish(roughness=.8)))
scene.add(rss.slab(name='divider_edge',half=(.016,.008,.745),at=(.427,-.188,.755),
    color=(.19,.115,.055),finish=Finish(roughness=.8)))
# Unmarked free bench area where removed screws can be set, framed on the table's own centre.
scene.add(rss.RegionSpec(name='screws_aside',frame='worktable',
    xy_ranges=(.015,-.12,.16,.05),z_range=(.013,.024)))
# The calibrated first-frame camera. Intrinsics are preserved independently in x and y.
eye=tuple(EYE+np.array([0,0,HEIGHT]))
scene.add(rss.CameraSpec(name='reference',width=1920,height=1080,
    fx=float(K[0,0]),fy=float(K[1,1]),cx=960,cy=540,fov_y=74.9368373815607,
    xform=(*eye,*cal['quat']),near=.01,far=8))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=52,
    eye=(-.08,.90,1.18),look_at=(-.05,-.12,.73)))
