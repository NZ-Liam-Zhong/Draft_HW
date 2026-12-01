"""Kitchen rice transfer, first-frame twin. Metres; the table top is z=0 in the work frame.

No motion routine. Free black mug; fixed pan and rice bowl; MPM rice.
Camera rotation is the first Record3D pose, with ARKit gravity mapped to z-up.
"""
from pathlib import Path
from dataclasses import replace
import json
import math
import numpy as np
from scipy.spatial.transform import Rotation
import robosimstudio as rss
from rice_visual import kernel_heap
import render_isolation  # Scene-local cache isolation for concurrent batch renders.
from robosimstudio.robots.embodiments.yam_bimanual import YAM_BIMANUAL
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio.specs import AssetSpec, CellSpec, StaticSpec
from robosimstudio.scene import register_cell
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish

ROOT = Path(__file__).parent
ASSETS = ROOT / 'assets'
# Pan diameter is the only metric scale assumption; the camera file supplies K and gravity.
CAL = json.loads((ROOT/'assets/calibration_metric.json').read_text())
OFFSET = np.array([.25,.16])
PAN_XY = np.asarray(CAL['pan'])-OFFSET
BIN_XY = np.asarray(CAL['bin'][:2])-OFFSET
MUG_XY = np.asarray(CAL['mug'][:2])-OFFSET
TABLE_Z = .75
register_cell(CellSpec(name='caryx_kitchen',surface_z=TABLE_Z,center=(0,0,0),half=(.65,.46,.375),provenance='Clip first frame; 280 mm pan scale assumption'))
cam_data=json.loads((ROOT/'ref/camera.json').read_text())
K=np.array(cam_data['K_rgb'])/2
C=np.array(CAL['C'])
cq=Rotation.from_matrix(C).as_quat()
phone=rss.CameraSpec(name='phone',fov_y=math.degrees(2*math.atan(1920/(2*cam_data['K_rgb'][1][1]))),width=720,height=960,fx=K[0,0],fy=K[1,1],cx=K[0,2],cy=K[1,2],xform=(*(-OFFSET),TABLE_Z+CAL['h'],*cq))
scene=rss.Scene(cell='caryx_kitchen',name='caryx__EM1-0956',physics=rss.GRANULAR_60HZ.with_backend('cloth',rss.backend('superdex',substeps=1,threads=2,feedback='off')),render=replace(LAB,scenery='',key_intensity=.9,ambient=(1.65,1.65,1.65),quality='preview'))

scene.cameras.append(phone)
S=np.array([[1,0,0],[0,0,-1],[0,1,0]])
Z=Rotation.from_euler('z',-.519192507).as_matrix()
end_pose=cam_data['poses'][-1]
end_C=Z@S@Rotation.from_quat(end_pose[:4]).as_matrix()@np.diag([1,-1,-1])
end_T=Z@S@(np.array(end_pose[4:])-np.array(cam_data['poses'][0][4:]))
scene.cameras.append(replace(phone,name='phone_end',xform=tuple(np.r_[phone.world_matrix[:3,3]+end_T,Rotation.from_matrix(end_C).as_quat()])))
scene.cameras.append(rss.CameraSpec(name='side',width=960,height=720,eye=(0,-1.6,1.3),look_at=(0,0,.7)))

# Robot stands on its own platform in front of the table, facing the work.
parked_yam=replace(YAM_BIMANUAL,arms=tuple(replace(a,home_q=((2.8 if a.name=='right' else -2.8),1.047,1.047,0,0,0)) for a in YAM_BIMANUAL.arms))
scene.add(rss.robot(parked_yam,at=(-.45,-.55,0,0,0,math.sqrt(.5),math.sqrt(.5))))
scene.add(rss.slab(name='robot_platform',half=(.44,.115,.025),at=(-.45,-.55,-.025),color=(.16,.17,.18)))
for x in [-.80,-.10]:
    for y in [-.63,-.47]:
        scene.add(rss.slab(name=f'platform_leg_{x}_{y}',half=(.025,.025,.348),at=(x,y,-.398),color=(.17,.18,.18)))

def asset(name): return str(ASSETS/name)
def rigid_mesh(name,file,xy,z=0,**kw):
    return scene.add(rss.body(name=name,asset=AssetSpec(path=asset(file+'.obj'),material_colors=True,collision_path=asset('mug_floor.obj')),at=(*xy,z),static=True,**kw))
# The hand touches the outer cylindrical body, not the handle, in both scoops.
proxies=[asset('mug_floor.obj')]+[asset(f'mug_wall_{i:02}.obj') for i in range(24)]+[asset(f'mug_handle_{i:02}.obj') for i in range(12)]
mug=scene.add(rss.body(name='mug',asset=AssetSpec(path=asset('mug.obj'),material_colors=True,collision_paths=tuple(proxies)),at=(*MUG_XY,.001),mass=.30,friction=.7,ke=1e6,kd=2000,finish=Finish(roughness=.24)))

# Stationary pan and bowl: smooth visual meshes, real slab floors and radial walls.
def visual_mesh(name,file,xy,z=0,color=None,finish=None):
    return scene.add(StaticSpec(name=name,asset=AssetSpec(path=asset(file+'.obj')),xform=(*xy,z,0,0,0,1),collide=False,color=color,finish=finish))
# Material sections on the rigid meshes retain the inner/outer/rim colour separation.
pan=rigid_mesh('pan','pan',PAN_XY,finish=Finish(roughness=.25))
visual_mesh('pan_handle','pan_handle',PAN_XY,finish=Finish(roughness=.4,texture=asset('caryx_EM1_0956_handle_v3.jpg'),uv_scale=(6,3)),color=(.1,.04,.02))
visual_mesh('pan_neck','pan_neck',PAN_XY,color=(.48,.49,.49),finish=Finish(roughness=.24,metallic=.85))
rice_container=rigid_mesh('rice_container','rice_container',BIN_XY,finish=Finish(roughness=.26,metallic=.2))
container_names=['mug']
def radial_container(prefix,xy,floor_radius,top_radius,z0,z1,n=40):
    # Slab floors and segmented walls are the MPM contact boundaries.
    scene.add(rss.slab(name=prefix+'_floor',half=(floor_radius/math.sqrt(2),floor_radius/math.sqrt(2),.005),at=(*xy,.005),visible=False,friction=.6))
    container_names.append(prefix+'_floor')
    # floor tessellation covers a circle without a solid bounding box projecting beyond its rim.
    for i in range(n):
        a=2*math.pi*i/n
        mid=(floor_radius+top_radius)/2; h=(z1-z0)/2
        # Tangential box tilted outwards along its radial axis.
        slope=math.atan2(top_radius-floor_radius,z1-z0)
        R=Rotation.from_euler('z',a)*Rotation.from_euler('y',slope)
        q=R.as_quat()
        name=f'{prefix}_wall_{i:02}'
        scene.add(rss.slab(name=name,half=(.005,top_radius*math.tan(math.pi/n)+.001,h/math.cos(slope)),at=(xy[0]+mid*math.cos(a),xy[1]+mid*math.sin(a),(z0+z1)/2,*q),visible=False,friction=.6))
        container_names.append(name)
    # A thin circular rigid floor stays within the round bowl's outline.
    scene.add(rss.post(name=prefix+'_base',radius=floor_radius+.004,half_height=.005,at=(*xy,.005),visible=False))
    container_names.append(prefix+'_base')
radial_container('pan',PAN_XY,.113,.143,.008,.045)
radial_container('bin',BIN_XY,.101,.121,.010,.075)
rice=scene.add(kernel_heap(rss.heap(name='rice',shape='mesh',asset=AssetSpec(path=asset('rice_fill.obj')),at=(*BIN_XY,.017),material='rice',particle_spacing=.0025,jitter=.3,settle_frames=180,containers=tuple(container_names),container_margin=.003,color=(.82,.73,.57))))

# Pale rounded tabletop and surrounding kitchen/dining furniture.
scene.add(StaticSpec(name='table',asset=AssetSpec(path=asset('tabletop.obj')),xform=(0,0,0,0,0,0,1),color=(.72,.735,.68),finish=Finish(roughness=.26)))
for x in [-.7,.24]:
    for y in [-.12,.50]:
        scene.add(rss.slab(name=f'table_leg_{x}_{y}',half=(.022,.022,.3605 if y<.09 else .3625),at=(x,y,-.3855 if y<.09 else -.3875),color=(.55,.51,.43)))
wood=Finish(roughness=.42,texture=asset('caryx_EM1_0956_oak_v3.jpg'),uv_scale=(2,2))
# Wood strip is behind the work area; its seam follows the top right diagonal in the photo.
scene.add(rss.slab(name='wood_counter',half=(.72,.1715,.018),at=(-.20,.4685,.018),color=(.56,.32,.13),finish=wood))
for x in [-.4,-.02,.36]:
    scene.add(rss.slab(name='wood_seam_'+str(x),half=(.0006,.1715,.0004),at=(x,.4685,.0364),color=(.12,.075,.04)))
scene.add(rss.slab(name='room_wall',half=(1.5,.025,1.1),at=(-.2,.67,.35),color=(.79,.78,.74),finish=Finish(roughness=.9)))
scene.add(rss.slab(name='wood_floor',half=(2,2,.008),at=(0,0,-.758),color=(.34,.13,.04),finish=Finish(roughness=.5,texture=asset('caryx_EM1_0956_floor_v4.jpg'),uv_scale=(.8,.8))))
rug=scene.add(rss.sheet(name='rug',size=(1.70,1.30),cells=(40,34),at=(-.95,-1.21,-.746),material=ClothMaterialSpec(areal_density=1.1,friction=.8,particle_radius=.002,thickness=.004,shell_young=3e5,shell_poisson=.3),settle_frames=180,settle_substeps=16,color=(.3,.3,.29),finish=Finish(roughness=1,texture=asset('caryx_EM1_0956_rug_v3.jpg'),uv_scale=(1.4,1.3))))
# Two orange upholstered chairs beyond the table's right edge.
for i,y in enumerate([-.12,.47]):
    scene.add(rss.slab(name=f'chair_{i}_seat',half=(.23,.24,.035),at=(.69,y,-.28),color=(.80,.32,.055),finish=Finish(roughness=.6)))
    scene.add(rss.slab(name=f'chair_{i}_back',half=(.035,.24,.24),at=(.94,y,-.08),color=(.82,.34,.06),finish=Finish(roughness=.6)))
    for sy in [-1,1]:
        scene.add(rss.slab(name=f'chair_{i}_arm_{sy}',half=(.25,.018,.025),at=(.70,y+sy*.258,-.10),color=(.42,.20,.065),finish=wood))
    for sy in [-1,1]:
        scene.add(rss.slab(name=f'chair_{i}_front_arm_post_{sy}',half=(.018,.018,.075),at=(.50,y+sy*.258,-.20),color=(.42,.20,.065),finish=wood))
    for x in [.52,.87]:
        for dy in [-.18,.18]:
            scene.add(rss.slab(name=f'chair_{i}_leg_{x}_{dy}',half=(.02,.02,.218 if x<.75 and y+dy<.09 else .22),at=(x,y+dy,-.528 if x<.75 and y+dy<.09 else -.53),color=(.28,.12,.035)))

# Build on the page, with a local stack log if material construction takes unusually long.
import faulthandler
with (ROOT/'run/build_stack.log').open('w') as build_log:
    faulthandler.dump_traceback_later(90,repeat=True,file=build_log)
    try:
        sim=scene.build(control_mode='joint_position')
    finally:
        faulthandler.cancel_dump_traceback_later()
