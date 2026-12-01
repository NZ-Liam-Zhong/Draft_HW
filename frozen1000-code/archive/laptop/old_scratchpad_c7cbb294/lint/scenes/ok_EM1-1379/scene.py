# SPDX-License-Identifier: Apache-2.0
"""Kitchen spoon washing twin. All geometry is in metres; +z is up.

Initial state only. No scripted manipulation or object attachments.
Camera gravity and intrinsics come from ref/camera.json; its SLAM gauge is
aligned with the counter, and absolute scale is triangulated from the fixed drain in six camera poses.
"""
from dataclasses import replace
from pathlib import Path
import json
import numpy as np
from scipy.spatial.transform import Rotation
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.soft import SOFT_FOAM
from robosimstudio_materials.cloth import TERRY_TOWELLING
from kitchen_geometry import KitchenRigidSpec
from metric_scale import metric, SCALE
from robosimstudio.robots.registry import get_embodiment

ROOT = Path(__file__).resolve().parent
A = ROOT / 'assets'
def asset(name):
    return str(A / name)

physics = rss.GENERIC.with_backend('*',rss.backend('vbd',rigid_body_contact_buffer_size=1024,rigid_body_particle_contact_buffer_size=4096))
scene = rss.Scene(cell='void', name='caryx__EM1-1379', physics=physics,
    render=replace(LAB, scenery='', key_intensity=1.0, ambient=(.8,.8,.8), quality='final'))
def add(spec):
    return scene.add(metric(spec))

steel = Finish(metallic=.92, roughness=.26)
chrome = Finish(metallic=.96, roughness=.12)
stone = Finish(roughness=.74, texture=asset('stone.png'), uv_scale=(3,3))

# The handled utensil: concave spoon bowl and a narrow tapered handle.
spoon = add(KitchenRigidSpec(name='spoon',asset=rss.AssetSpec(path=asset('spoon.obj')),
    pose=(-.042,-.034,.6998), quat=tuple((Rotation.from_euler('z',14,degrees=True)*Rotation.from_euler('x',-2.7,degrees=True)).as_quat()),
    boxes=(((0,.034,.009),(.0055,.066,.001),(0,0,0,1)),
           ((0,-.064,.002),(.023,.031,.001),(0,0,0,1))),
    mass=.035, friction=.55, color=(.72,.74,.75), finish=chrome))
# Real volumetric deformable foam, resting on the faucet-side counter.
sponge = add(rss.sponge(name='sponge', asset=rss.AssetSpec(path=asset('sponge_beveled.npz')),
    at=(.312,-.112,.882), material=replace(SOFT_FOAM, young=30000, density=65,
    mass_damping=2.0, stiffness_damping=.008, friction=.8),
    color=(1,1,1), finish=Finish(roughness=.95,texture=asset('sponge_foam.png'),uv_scale=(70,70)), settle_frames=30))

# Open sink: authored pressed-steel visual shell, floor and separate wall hulls.
sink = add(KitchenRigidSpec(name='sink',asset=rss.AssetSpec(path=asset('sink.obj')),
    boxes=tuple((tuple(c),tuple(h),tuple(q)) for c,h,q in json.loads((A/'sink_boxes.json').read_text())),
    static=True, color=(.43,.44,.43), friction=.55,
    finish=Finish(metallic=.75, roughness=.48)))
I=(0,0,0,1)
counter_boxes=((( -.338,.45,.8625),(.102,.85,.0175),I),
               (( .338,.45,.8625),(.102,.85,.0175),I),
               ((0,.778,.8625),(.236,.522,.0175),I),
               ((0,-.328,.8625),(.236,.072,.0175),I))
counter = add(KitchenRigidSpec(name='counter',asset=rss.AssetSpec(path=asset('counter.obj')),
    boxes=counter_boxes,static=True,color=(.75,.70,.59),friction=.7,finish=stone))
# Counter thickness and cream base cabinets, outside the bowl cavity.
for name,x,y,hx,hy in [('front_edge',-.424,.45,.016,.85),('back_edge',.424,.45,.016,.85),
                      ('left_edge',0,-.384,.408,.016),('right_edge',0,1.284,.408,.016)]:
    add(rss.slab(name=name, at=(x,y,.86), half=(hx,hy,.018), color=(.72,.68,.57), finish=stone))
add(rss.slab(name='cabinet_front',at=(-.403,.45,.434),half=(.018,.825,.406),color=(.79,.77,.70)))
add(rss.slab(name='cabinet_back',at=(.403,.45,.434),half=(.018,.825,.406),color=(.80,.79,.73)))
for y in [-.37,1.27]:
    add(rss.slab(name='cabinet_side_'+str(y),at=(0,y,.434),half=(.385,.018,.406),color=(.18,.18,.16)))
# Four short dark overflow slots in the sink's rear wall.
for j in range(4):
    add(rss.box(name=f'overflow_{j}',half=(.001,.0022,.006),at=(.205,[-.029,-.017,.008,.020][j],.821),
        static=True,color=(.015,.018,.018),finish=Finish(roughness=.8)))
add(rss.sphere(name='overflow_screw',radius=.0025,at=(.203,-.0045,.821),static=True,color=(.67,.68,.65),finish=steel))
# Stamped drain basket with real radial openings and a rolled steel rim.
add(rss.body(name='drain_outer',asset=asset('drain_rim.obj'),at=(.060,.008,.705),
    static=True,color=(.64,.63,.57),finish=steel))
add(rss.cylinder(name='drain_dark',radius=.052,half_height=.0005,at=(.060,.008,.702),
    static=True,color=(.035,.037,.033),finish=Finish(roughness=.8)))
add(KitchenRigidSpec(name='drain_basket',asset=rss.AssetSpec(path=asset('drain_basket.obj')),
    pose=(.060,.008,.7025),static=True,color=(.62,.60,.51),finish=Finish(metallic=.92,roughness=.24)))
add(rss.cylinder(name='drain_knob',radius=.0055,half_height=.003,at=(.060,.008,.706),
    static=True,color=(.57,.56,.47),finish=steel))

# The mixer is genuinely articulated: a passive lever, 0--32 degrees, no drive.
faucet = add(rss.articulated(name='faucet',asset=asset('faucet_metric.usda'),at=(.326,-.005,.882),
    fixed_base=True,joints=(rss.JointSpec(name='lever',q=0,friction=.2,damping=.2,target_ke=0,target_kd=0),),
    color=(.74,.76,.77),finish=chrome))

# Dish detergent bottle and pink hand-soap dispenser. The detergent is free
# because the operator lifts it; hand soap is also a free rigid countertop prop.
dish_soap = add(rss.articulated(name='dish_soap',asset=asset('dish_soap_metric.usda'),
    at=(.285,.188,.8795),quat=tuple(Rotation.from_euler('z',-90,degrees=True).as_quat()),
    fixed_base=False,joints=(rss.JointSpec(name='cap',q=1.92,friction=.003,damping=.003,target_ke=0,target_kd=0),),
    finish=Finish(roughness=.24)))
hand_soap = add(rss.articulated(name='hand_soap',asset=asset('hand_soap_metric.usda'),
    at=(.334,-.267,.8795),quat=tuple(Rotation.from_euler('z',-90,degrees=True).as_quat()),
    fixed_base=False,joints=(rss.JointSpec(name='pump',q=-.008999,friction=.3,damping=.2,target_ke=0,target_kd=0),),
    finish=Finish(roughness=.26)))

# Towel is a thick cloth slab with a woven diffuse map, free on the stone.
towel = add(rss.sheet(name='towel',mesh='mesh',asset=rss.AssetSpec(path=asset('towel.obj')),
    at=(-.263,.240,.885),quat=tuple(Rotation.from_euler('z',8.13,degrees=True).as_quat()),
    material=replace(TERRY_TOWELLING,friction=.8,zero_rest_angle=False,tri_kd=.05,core_damping=.03,edge_kd=.001),
    color=(1,1,1),finish=Finish(roughness=.95,texture=asset('towel_weave.png'),uv_scale=(1.85,4.16)),
    settle_frames=150,settle_substeps=16))

# Local kitchen background, not a camera-facing photographic plane.
add(rss.slab(name='backsplash',half=(.012,.81,.36),at=(.47,0,1.22),
    color=(.86,.84,.75),finish=Finish(roughness=.85)))
add(rss.slab(name='backsplash_seam',half=(.001,.0015,.35),at=(.456,.38,1.22),color=(.70,.69,.63)))
add(rss.slab(name='floor',half=(2.2,2.2,.01),at=(0,0,-.012),color=(.18,.18,.17)))
# Far-counter objects visible when the phone turns toward the towel.
spare_spoon = add(KitchenRigidSpec(name='spare_spoon',asset=rss.AssetSpec(path=asset('spoon.obj')),
    pose=(-.170,.726,.8778),quat=tuple((Rotation.from_euler('z',78,degrees=True)*Rotation.from_euler('x',-2.7,degrees=True)).as_quat()),
    boxes=(((0,.034,.009),(.0055,.066,.001),(0,0,0,1)),
           ((0,-.064,.002),(.023,.031,.001),(0,0,0,1))),
    static=True,color=(.72,.74,.75),finish=chrome))
tub_boxes=(((0,0,.001),(.060,.080,.001),I),
    ((-.059,0,.0335),(.001,.080,.0325),I),((.059,0,.0335),(.001,.080,.0325),I),
    ((0,-.079,.0335),(.058,.001,.0325),I),((0,.079,.0335),(.058,.001,.0325),I))
storage_tub=add(KitchenRigidSpec(name='storage_tub',asset=rss.AssetSpec(path=asset('storage_tub.obj')),
    pose=(.015,1.00,.881),boxes=tub_boxes,static=True,color=(.83,.86,.84),finish=Finish(roughness=.18,opacity=.28,ior=1.48)))
add(rss.box(name='small_appliance',half=(.07,.13,.12),at=(.20,1.055,1.00),
    static=True,color=(.025,.029,.028),finish=Finish(roughness=.25)))
add(rss.slab(name='far_wood_cabinet',half=(.05,.30,.45),at=(-.53,1.17,.45),color=(.43,.23,.09)))
# Counter-height cantilever mount clears the stone by 23.5 mm after metric scaling. The shoulder
# bases sit nearer the work than on the starter's default bench mounting.
add(rss.slab(name='robot_pedestal',half=(.06,.47,.454),at=(-.55,0,.454),color=(.19,.21,.22)))
# The central opening keeps the original phone's view past the mount clear.
add(rss.slab(name='robot_mount',half=(.1053571429,.47,.012),at=(-.5046428571,0,.920),color=(.19,.21,.22)))
for label,y in [('left',.31/SCALE),('right',-.31/SCALE)]:
    add(rss.slab(name='robot_mount_'+label,half=(.075/SCALE,.065/SCALE,.012),
        at=(-.31,y,.920),color=(.19,.21,.22)))
yam=get_embodiment('yam_bimanual')
parked=(2.8,1.047,1.047,0.,0.,0.)
yam=replace(yam,arms=tuple(replace(arm,home_q=parked) for arm in yam.arms))
add(rss.robot(yam,at=(-.31,0,.932)))
# Named task target, over the striped towel, in the void cell's metre frame.
add(rss.RegionSpec(name='drying_area',frame='',xy_ranges=(-.20,.29,.18,.49),z_range=(.881,.935)))

# Record3D ARKit camera-to-world -> gravity-aligned RSS camera (+z forward).
cal = json.loads((ROOT/'ref/camera.json').read_text())
R = Rotation.from_quat(cal['poses'][0][:4]).as_matrix()
up = R[:,1]; world_y=np.array([up[0],0,up[2]]);world_y/=np.linalg.norm(world_y)
world_z=np.array([0.,1.,0.]);world_x=np.cross(world_y,world_z)
gauge=np.stack([world_x,world_y,world_z])
Rcv=gauge@R@np.diag([1.,-1.,-1.])
qcam=Rotation.from_matrix(Rcv).as_quat()
K=np.array(cal['K_rgb']);W,H=cal['rgb_size']; camera_eye=(-.323,.005,1.350)
phone = rss.CameraSpec(name='phone',width=W,height=H,fx=float(K[0,0]),fy=float(K[1,1]),
    cx=float(K[0,2]),cy=float(K[1,2]),fov_y=66.3929349,
    xform=(*camera_eye,*qcam),eye=camera_eye,look_at=(0,.01,.85),up=tuple(-Rcv[:,1]))
add(phone)
add(rss.CameraSpec(name='side',width=1200,height=900,eye=(-1.25,-1.45,1.38),
    look_at=(0,0,.79),fov_y=54))

end_pose=np.asarray(cal['poses'][264])
end_eye=np.asarray(camera_eye)+gauge@(end_pose[4:]-np.asarray(cal['poses'][0][4:]))/SCALE
end_R=gauge@Rotation.from_quat(end_pose[:4]).as_matrix()@np.diag([1.,-1.,-1.])
add(replace(phone,name='drying_view',eye=tuple(end_eye),
    xform=(*end_eye,*Rotation.from_matrix(end_R).as_quat())))
