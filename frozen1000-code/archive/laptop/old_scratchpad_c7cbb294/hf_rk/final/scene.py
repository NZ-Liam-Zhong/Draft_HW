"""Leather unclipping station, reconstructed from ref/clip.mp4.

All geometry is authored in this twin; the hide is the shipped cloth membrane.
No routine, object animation, grasp attachment, or simulated person is used.
"""
from pathlib import Path
from dataclasses import replace
import json
import math
import numpy as np
from pxr import Work
# Serial USD reads and immutable stage paths avoid concurrent layer reuse on reload.
Work.SetConcurrencyLimit(1)
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish

ROOT = Path(__file__).resolve().parent
A = ROOT / 'assets'
cam_data = json.loads((A / 'camera.json').read_text())
TABLE_Z = 1.50
for field in ('eye','look_at'):
    cam_data[field][2] += .55
# The raised walkways put the workers 0.63 m above the concrete floor.
rss.register_cell(rss.CellSpec(name='tannery_station', surface_z=TABLE_Z,
    center=(0,0,0), half=(.82,1.32,.75), provenance='clip scale estimated from hands and clips'))

physics = replace(rss.GENERIC,
# Contact buffers sized to this frame (hand fix 2026-11-06): at 4096 MuJoCo-Warp dropped contacts every step (broadphase/narrowphase/nefc overflow), and underside clips fell or were thrown.
                  backends=tuple((domain, backend.with_(nconmax=80000,njmax=40000,iterations=40) if domain=='articulated' else backend) for domain,backend in rss.GENERIC.backends),
                  coupling=rss.coupler('one_way'),
                  collision=rss.CollisionSpec(full_surface_contact=True))
scene = rss.Scene(cell='tannery_station', name='leather_unclipping_station', physics=physics,
                  render=replace(LAB, scenery='', key_intensity=2.8,
                                 ambient=(1.8,1.8,1.8), quality='preview'))

# The handled flexible object: an irregular, freely deforming hide.
leather = rss.ClothMaterialSpec(shell='membrane', thickness=.002,
    areal_density=.85, tri_ke=3.e4, tri_ka=3.e4, tri_kd=.04,
    edge_ke=.8, edge_kd=.004, particle_radius=.001,
    friction=.55, contact_ke=2.e4, contact_kd=.1)
scene.add(rss.sheet(name='hide', mesh='mesh', asset=rss.AssetSpec(path=str(A/'hide.obj')),
    at=(0,0,0), material=leather, color=(.57,.59,.56),
    finish=Finish(roughness=.76,texture=str(A/'leather_grain.png'),uv_scale=(.45,.65)), settle_frames=30, settle_substeps=12))

# All clips are free bodies with a real passive jaw hinge and an open finger ring.
zaxis=np.array(cam_data['look_at'])-np.array(cam_data['eye']);zaxis/=np.linalg.norm(zaxis)
xaxis=np.cross(zaxis,cam_data['up']);xaxis/=np.linalg.norm(xaxis)
yaxis=np.cross(zaxis,xaxis)
R=np.stack([xaxis,yaxis,zaxis],axis=1)
f=540/math.tan(math.radians(cam_data['fov_y']/2))
def point_on_table(pixel, z=TABLE_Z+.003):
    d=R@np.array([(pixel[0]-960)/f,(pixel[1]-540)/f,1.])
    e=np.array(cam_data['eye']); p=e+(z-e[2])/d[2]*d; p[2]-=TABLE_Z; return p

def clip(name, pixel, yaw=0, level=0, jaw=.15):
    p=point_on_table(pixel);p[2]+=.001+level
    # Keep the whole clip on the panel's flat top, clear of its 6 mm-high edge rails.
    c,s=math.cos(yaw),math.sin(yaw)
    corners=[(p[0]+cx*c-cy*s,p[1]+cx*s+cy*c) for cx in (-.0535,.045) for cy in (-.041,.0275)]
    for k,lim in ((0,.756),(1,1.2555)):
        lo=min(q[k] for q in corners);hi=max(q[k] for q in corners)
        if hi>lim: p[k]-=hi-lim
        if lo<-lim: p[k]+=-lim-lo
    scene.add(rss.articulated(name=name, asset=str(A/'edge_clip_final.usda'),
        at=tuple(p), quat=(0,0,math.sin(yaw/2),math.cos(yaw/2)), fixed_base=False,
        joints=(rss.JointSpec(name='jaw_hinge',q=jaw,damping=.015,friction=.012,
                             target_ke=0,target_kd=0),),
        color=(.55,.55,.50), finish=Finish(roughness=.34,metallic=.82,texture=str(A/'cast_metal.png'),uv_scale=(30,30))))

loose=[((150,510),2.4),((172,572),-1.4),((223,477),.7),((316,449),-1.3),
       ((309,529),2.1),((354,620),1.6),((440,680),3.0),((535,745),.1),
       ((880,780),.5),((1256,410),-.2),((785,637),1.0),((1014,706),.4)]
pile_levels=[0,.020,.038,0,.020,0,0,0,0,0,0,0]
for i,(px,yaw) in enumerate(loose):
    clip(f'loose_clip_{i+1:02}',px,yaw,level=pile_levels[i])
for i,px in enumerate([(1041,375),(1044,477),(906,147),(929,66),(1040,32)]):
    clip(f'edge_clip_{i+1:02}',px,.05,level=.003,jaw=.04)
# Back edge clips are outside the first camera but make the complete station.
for i,(xx,yy,yaw) in enumerate([(-.62,.40,math.pi),(-.60,.77,math.pi),(-.37,1.08,math.pi/2),(.20,1.10,math.pi/2),(.58,.72,0)]):
    scene.add(rss.articulated(name=f'back_clip_{i+1:02}',asset=str(A/'edge_clip_final.usda'),
        at=(xx,yy,.006),quat=(0,0,math.sin(yaw/2),math.cos(yaw/2)),fixed_base=False,
        joints=(rss.JointSpec(name='jaw_hinge',q=.04,damping=.015,friction=.012,target_ke=0,target_kd=0),),
        color=(.55,.55,.50),finish=Finish(roughness=.34,metallic=.82,texture=str(A/'cast_metal.png'),uv_scale=(30,30))))

# A second hide occupies the underside of the two-sided frame. It rests on
# free hooked clips: stems pass through the plate gaps; tabs bear on the top.
# These are contact constraints from solid geometry, with no particle pins.
second_leather = replace(leather, tri_ke=1.e5,tri_ka=1.e5,edge_ke=3.0)
scene.add(rss.sheet(name='second_hide',mesh='mesh',
    asset=rss.AssetSpec(path=str(A/'hide.obj'),scale=.96),
    at=(0,0,-.0175),quat=(1,0,0,0),material=second_leather,
    color=(.52,.54,.52),finish=Finish(roughness=.80,texture=str(A/'leather_grain.png'),uv_scale=(.45,.65)),
    settle_frames=30,settle_substeps=12))
underside_layout=json.loads((A/'underside_layout.json').read_text())
for i,p in enumerate(underside_layout):
    yaw=p['yaw']
    scene.add(rss.articulated(name=f'underside_clip_{i+1:02}',asset=str(A/'underside_clip_final.usda'),
        at=(p['x'],p['y'],-.0255),quat=(0,0,math.sin(yaw/2),math.cos(yaw/2)),
        fixed_base=False,joints=(rss.JointSpec(name='jaw_hinge',q=.04,damping=.02,friction=.025,target_ke=0,target_kd=0),),
        color=(.45,.45,.41),finish=Finish(roughness=.36,metallic=.82,texture=str(A/'cast_metal.png'),uv_scale=(30,30))))

# Support and fixtures: a genuinely tilting, two-sided perforated steel frame.
scene.add(rss.articulated(name='stretching_table',asset=str(A/'stretching_table_plate.usda'),
    at=(0,0,-TABLE_Z),fixed_base=True,
    finish=Finish(roughness=.25,metallic=.72,texture=str(A/'blue_enamel.png')),
    # The frame is held level by its pivot lock (pivot_lock_housing, workshop_props) while hides are clipped on: a
    # holding drive at q=0 stands in for the lock. Friction alone (30 N m) let the loaded panel tip over in Isaac.
    joints=(rss.JointSpec(name='tilt',q=0,damping=10,friction=30,target_ke=2.e5,target_kd=2.e4),)))

wood=Finish(roughness=.84,texture=str(A/'old_planks.png'),uv_scale=(1,1))
blue=Finish(roughness=.35,metallic=.55,texture=str(A/'blue_enamel.png'),uv_scale=(1,1))
# Raised wooden walkways surround the machine; each plank is a separate solid.
for side in [-1,1]:
    for j in range(23):
        scene.add(rss.slab(name=f'walkway_{"left" if side<0 else "right"}_{j:02}',
            half=(.43,.074,.035),at=(side*1.45,-1.65+j*.15,.595-TABLE_Z),
            color=(.44,.38,.29),finish=replace(wood,uv_offset=(.13*j,.07*j)),friction=.65))
    for k,yy in enumerate([-1.20,1.20]):
        scene.add(rss.slab(name=f'walkway_beam_{side}_{k}',half=(.43,.055,.16),
            at=(side*1.45,yy,.40-TABLE_Z),color=(.22,.18,.13),finish=wood))
for j in range(7):
    scene.add(rss.slab(name=f'near_walkway_{j}',half=(.92,.080,.035),
        at=(0,-1.44-j*.163,.595-TABLE_Z),color=(.31,.26,.20),finish=wood))
# Stable robot mount just behind the near rail, facing into the work area.
scene.add(rss.slab(name='robot_pedestal',half=(.38,.17,.425),
    at=(.12,-1.69,1.055-TABLE_Z),color=(.13,.15,.16),finish=Finish(roughness=.55,metallic=.6)))
scene.add(rss.robot('yam_bimanual',at=(.12,-1.69,1.48-TABLE_Z,0,0,math.sqrt(.5),math.sqrt(.5))))

# Concrete workshop floor and distant walls are geometry, never a projected frame.
scene.add(rss.slab(name='workshop_floor',half=(6,6,.025),at=(0,0,-.026-TABLE_Z),
    color=(.34,.29,.22),finish=Finish(roughness=.96)))
scene.add(rss.slab(name='rear_wall',half=(4,.045,1.6),at=(0,3.3,1.6-TABLE_Z),
    color=(.29,.29,.26),finish=Finish(roughness=.96)))
scene.add(rss.slab(name='side_wall',half=(.045,4,1.6),at=(-4.2,0,1.6-TABLE_Z),
    color=(.33,.31,.28),finish=Finish(roughness=.96)))

# The second blue panel seen beside the main machine, and a bench for removed hides.
scene.add(rss.slab(name='side_bench',half=(.5,1.1,.04),at=(2.40,.65,.70-TABLE_Z),
    color=(.28,.23,.17),finish=wood))
for i,xx in enumerate([2.0,2.8]):
    for j,yy in enumerate([-.2,1.5]):
        scene.add(rss.slab(name=f'side_bench_leg_{i}_{j}',half=(.045,.045,.33),
            at=(xx,yy,.33-TABLE_Z),color=(.23,.19,.14),finish=wood))
scene.add(rss.slab(name='side_machine_column',half=(.09,.10,.55),at=(1.75,.65,.55-TABLE_Z),
    color=(.04,.17,.28),finish=blue))
scene.add(rss.slab(name='side_machine_panel',half=(.40,.025,.56),
    at=(2.05,.69,1.15-TABLE_Z,0,0,.12,.9928),color=(.055,.20,.31),finish=blue))

from workshop_props import add_workshop
add_workshop(scene,A,TABLE_Z)

scene.add(rss.CameraSpec(name='reference',**cam_data))
scene.add(rss.CameraSpec(name='overview',width=1280,height=720,fov_y=55,
    eye=(3.3,-3.8,3.8),look_at=(0,0,1.20)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=50,
    eye=(3.2,-.3,2.1),look_at=(0,0,1.0)))

# Settle only the initial arrangement by normal gravity and contact. Nothing is
# attached or posed after construction; no task motion is scripted.
sim = scene.build(control_mode='joint_position')
sim.run(150).sync()
