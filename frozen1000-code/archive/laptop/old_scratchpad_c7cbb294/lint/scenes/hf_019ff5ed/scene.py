"""A packaging bench with free devices, real deformable PE bags and paper label stock.

Reference dimensions are estimated from hand/device ratios. No task motion is scripted.
"""
from pathlib import Path
from dataclasses import replace
import math
import json
import numpy as np
import robosimstudio as rss
from robosimstudio.scene.registry import register_cell
from robosimstudio.specs import CellSpec, AssetSpec, StaticSpec
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.bag import CANVAS
from package_geometry import StockBagSpec
from device_geometry import DeviceSpec

ROOT=Path(__file__).parent
A=ROOT/'assets'
_PREPARED=json.loads((A/'settled_initial.json').read_text())['object_poses']
def initial_pose(name,at,quat):
    saved=_PREPARED.get(name)
    return (tuple(saved[:3]),tuple(saved[3:])) if saved else (at,quat)
def yaw(a): return (0,0,math.sin(a/2),math.cos(a/2))
def turn(a,back=False):
    if not back: return yaw(a)
    return (math.cos(a/2),math.sin(a/2),0,0)

register_cell(CellSpec(name='packaging_cell',surface_z=.75,center=(0,0,0),half=(.76,.46,.025)))
bag_backend=rss.backend('superdex',substeps=4,feedback_dv_max=.18,feedback_alpha=.15)
stock_backend=rss.backend('superdex',substeps=4,feedback_dv_max=.05,feedback_alpha=.15)
physics=(rss.TAPE_60HZ.with_backend('bag',bag_backend).with_backend('soft',bag_backend)
    .with_backend('stock_film',stock_backend))
scene=rss.Scene(cell='packaging_cell',physics=physics,name='label_and_bag_devices',
    render=replace(LAB,scenery='',key_intensity=1.8,ambient=(1.35,1.35,1.35),quality='preview'))
# Both arms approach the bench from the operator's side, on a separate support.
scene.add(rss.robot('yam_bimanual',at=(0,-.71,-.10,*yaw(math.pi/2))))

# The handled things come first. Each device is a single freely moving rigid body.
plastic=Finish(roughness=.29)
film=Finish(roughness=.035,opacity=.018,ior=1.0)
pe=replace(CANVAS,thickness=.00015,areal_density=.10,shell_young=2e6,particle_radius=.0025,friction=.28)

def add_device(name,at,angle,back=False,labelled=False):
    asset=AssetSpec(path=str(A/('device_labelled.obj' if labelled else 'device.obj')),
        texture=str(A/'device_colors_v3.png'),approximate='bounding_box',keep_visual=True)
    at,q=initial_pose(name,at,turn(angle,back))
    return scene.add(rss.body(name=name,asset=asset,at=at,quat=q,mass=.065,
        friction=.55,ke=2e5,kd=300,finish=plastic))

def add_stock(n,x,y,z,angle,back=False,labelled=False):
    add_device(n,(x,y,z),angle,back,labelled)
    scene.add(StockBagSpec(name=n+'_bag',size=(.142,.085),cells=(12,8),pose=(x,y,z+.001),
        quat=yaw(angle),material=pe,bulge=.0175,lip=.014,lip_angle=.13,seed=len(n),
        color=(.88,.94,.96),finish=film,opacity=.018,settle_frames=0,mass_damping=18))

# The human-held package is prepared at rest on the stock in this body-free reconstruction.
add_stock('current_package',.085,-.115,.100,-.08,True,True)
# A separate, unlabelled device is the target for a complete subsequent cycle.
device_at,device_q=initial_pose('device',(.17,-.275,.012),yaw(-.12))
scene.add(DeviceSpec(name='device',pose=device_at,quat=device_q,mass=.065,friction=.55,ke=6e4,kd=500))
scene.add(rss.bag(name='pe_bag',size=(.145,.085),cells=(20,12),at=(.53,-.27,.005),
    quat=yaw(.08),material=pe,lip=.018,lip_angle=0,color=(.9,.95,.97),
    finish=film,opacity=.018,settle_frames=12,mass_damping=18))
scene.add(rss.tape(name='label',on='device',size=(.057,.027),cells=(12,6),at=(-.06,-.275,.0005),
    tab=0,stuck=False,material=rss.tapes.LABEL,settle_frames=0,
    color=(.95,.95,.9),finish=Finish(roughness=.8,texture=str(A/'label.png'),uv_scale=(17.54,37.04))))
# The white peel backing is a creasable paper mesh, not a rigid decoration.
scene.add(rss.paper(name='label_backing',mesh='mesh',asset=AssetSpec(path=str(A/'settled_label_backing.obj')),
    at=(-.17,-.22,.017),material=replace(rss.papers.PAPER,edge_ke=20.0,particle_radius=.0008,zero_rest_angle=False),
    color=(.93,.93,.87),settle_frames=0,
    finish=Finish(roughness=.85,texture=str(A/'label.png'),uv_scale=(17.24,37.0))))

scene.add(rss.paper(name='label_roll',mesh='mesh',asset=AssetSpec(path=str(A/'label_roll_v2.obj')),
    at=(-.225,.32,.0005),material=replace(rss.papers.PAPER,zero_rest_angle=False,edge_ke=8.0),
    color=(.86,.9,.86),settle_frames=0,
    finish=Finish(roughness=.85,texture=str(A/'label.png'),uv_scale=(17.2,37))))

# Stock: these nominal layouts identify the bags' local frames; prepared poses come from gravity settling.
positions=[
 (-.13,.33,.026,-.15),(.02,.34,.025,.2),(.18,.32,.025,-.4),(.34,.29,.025,-.2),
 (-.14,.22,.026,1.3),(.00,.23,.027,-.12),(.15,.22,.026,1.5),(.29,.19,.026,-.5),(.42,.18,.026,.1),
 (-.16,.08,.026,1.4),(-.025,.08,.026,1.65),(.115,.07,.026,1.5),(.25,.05,.026,-.2),(.4,.04,.026,1.2),
 (-.16,-.07,.026,1.5),(-.03,-.07,.027,1.4),(.24,-.10,.026,1.4),(.40,-.11,.026,-.5),
 (-.12,-.21,.027,.15),(.025,-.24,.027,1.45),(.30,-.21,.027,.1),
 (-.085,.28,.064,-.5),(.075,.27,.064,.3),(.235,.27,.064,1.3),
 (-.08,.14,.066,.1),(.075,.13,.067,1.2),(.24,.13,.066,-.6),(.36,.13,.067,.2),
 (-.10,-.005,.067,.3),(.05,-.01,.067,1.5),(.20,-.02,.067,-.6),(.34,-.04,.067,1.2),
 (-.065,-.15,.066,1.45),(.18,-.16,.066,-.5),(.36,-.17,.066,1.5),
 (.0,.21,.105,-.3),(.17,.18,.106,1.3),(.06,.035,.106,.6),(.28,.07,.106,-.15)]
for i,(x,y,z,a) in enumerate(positions):
    add_stock(f'stock_{i:02d}',x,y,z,a,bool(i%3==0),bool(i%6==0))
# Three additional packages at the padded wall; both the device and film are free.
from scipy.spatial.transform import Rotation
for i,x in enumerate([-.11,.16,.36]):
    q=tuple((Rotation.from_euler('z',math.pi/2)*Rotation.from_euler('y',-1.4)).as_quat())
    n=f'rear_{i:02d}'
    asset=AssetSpec(path=str(A/'device.obj'),texture=str(A/'device_colors_v3.png'),approximate='bounding_box')
    body_at,body_q=initial_pose(n,(x,.428,.053),q)
    scene.add(rss.body(name=n,asset=asset,at=body_at,quat=body_q,mass=.065,friction=.65,finish=plastic))
    scene.add(StockBagSpec(name=n+'_bag',size=(.142,.085),cells=(12,8),pose=(x,.4304,.067),quat=q,
        material=pe,bulge=.0175,lip=.014,lip_angle=.13,seed=i,color=(.88,.94,.96),
        finish=film,opacity=.018,settle_frames=0,mass_damping=18))

# Six completed devices sit in the left tray.
for i in range(6):
    add_stock(f'finished_{i:02d}',-.405, -.25+i*.097,.033,.10*(-1)**i,True,True)

# Surfaces and fixtures.
scene.add(rss.slab(name='worktop',half=(.76,.46,.018),at=(0,0,-.018),color=(.53,.54,.54),finish=Finish(roughness=.72)))
# The tray's open cavity is made of an actual base and four walls.
scene.add(StaticSpec(name='finished_tray',asset=AssetSpec(path=str(A/'tray.obj')),xform=(-.51,.035,0,0,0,0,1),collide=False,color=(.94,.94,.87),finish=Finish(roughness=.32)))
scene.add(rss.slab(name='tray_floor',half=(.21,.31,.007),at=(-.51,.035,.007),visible=False))
for name,x,y,h in [
 ('tray_left',-.751,.035,(.006,.347,.042)),('tray_right',-.269,.035,(.006,.347,.042)),
 ('tray_front',-.51,-.306,(.235,.006,.042)),('tray_back',-.51,.376,(.235,.006,.042))]:
    scene.add(rss.slab(name=name,half=h,at=(x,y,.043),visible=False))
scene.add(rss.RegionSpec(name='tray_interior',frame='',xy_ranges=(-.705,-.260,-.315,.325),z_range=(.014,.100)))
# A small digital counter rests on the tissue at the right edge.
counter_at,counter_q=initial_pose('pink_counter',(.655,-.19,.015),yaw(-.3))
scene.add(rss.body(name='pink_counter',asset=AssetSpec(path=str(A/'pink_counter.obj'),
    texture=str(A/'device_colors_v3.png'),approximate='bounding_box'),at=counter_at,quat=counter_q,mass=.05,friction=.5))
scene.add(rss.paper(name='tissue',mesh='mesh',asset=AssetSpec(path=str(A/'settled_tissue.obj')),at=(.55,-.32,.0015),
    material=replace(rss.papers.PAPER,edge_ke=.03),settle_frames=0,color=(.91,.92,.88)))
# A loose label roll/backing curl at the rear left of the stock.
# Each of these narrow loops is creasable paper with no hidden pin.

# Robot support is separate from the worktop and clears the arm bases.
scene.add(rss.slab(name='robot_support',half=(.46,.09,.025),at=(0,-.71,-.125),color=(.23,.25,.26)))
for x in [-.36,.36]:
    scene.add(rss.slab(name='robot_leg_'+str(x),half=(.027,.045,.30),at=(x,-.71,-.45),color=(.20,.22,.23)))
for x in [-.68,.68]:
 for y in [-.37,.37]:
    scene.add(rss.slab(name=f'table_leg_{x}_{y}',half=(.025,.025,.357),at=(x,y,-.393),color=(.43,.44,.43)))

# Room and light. The prominent blue pad is geometry with an authored quilt texture.
scene.add(rss.slab(name='back_wall',half=(1.15,.025,.75),at=(0,.492,.48),color=(.88,.88,.85),finish=Finish(roughness=.9)))
scene.add(rss.slab(name='blue_pad',half=(.65,.009,.44),at=(.23,.454,.45),color=(.53,.79,.85),
    finish=Finish(roughness=.91,texture=str(A/'padded_wall_v3.png'),uv_scale=(6.0,6.0))))
for x in [-.80,-.57,.64,.86]:
 scene.add(rss.slab(name=f'wall_seam_{x}',half=(.0015,.001,.75),at=(x,.465,.48),color=(.64,.66,.64)))
scene.add(rss.slab(name='carton_right',half=(.15,.13,.70),at=(1.10,.30,-.034,0,math.sin(.11),0,math.cos(.11)),color=(.45,.32,.17),finish=Finish(roughness=.95)))
scene.add(rss.slab(name='carton_seam',half=(.004,.001,.68),at=(1.10,.168,-.034,0,math.sin(.11),0,math.cos(.11)),color=(.30,.22,.12)))
# Plain blue binding around the quilted panel and a horizontal join.
for label,x in [('left',-.39),('right',.85)]:
    scene.add(rss.slab(name='pad_binding_'+label,half=(.03,.001,.44),at=(x,.443,.45),
        color=(.36,.68,.77),collide=False,finish=Finish(roughness=.88)))
scene.add(rss.slab(name='pad_horizontal_join',half=(.59,.001,.001),at=(.23,.443,.52),
    color=(.48,.74,.81),collide=False))
# The overhead source is outside the clip crop; LAB supplies its soft illumination.
scene.add(rss.CameraSpec(name='reference',width=1920,height=1080,fov_y=60,
    eye=(.01,-.52,1.45),look_at=(.025,.10,.88),up=(-.06,0,1)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=55,
    eye=(1.15,-.95,1.35),look_at=(0,.03,.80)))

# Prepared geometry revision 2: gravity-only stock preparation and manifold label roll.
