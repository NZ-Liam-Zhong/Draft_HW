"""Rigid electronics disassembly bench, reconstructed from the clip's initial state.

The removable cover is an independent sheet-metal rigid body, not a hinged lid.
All handled objects are free. There are no motion scripts or object attachments.
"""
from dataclasses import replace
from pathlib import Path
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio.robots.embodiments.yam_bimanual import YAM_BIMANUAL
from backdrop import MountedBackdropSpec
from robosimstudio_materials.cloth import ClothMaterialSpec

ASSETS = Path(__file__).parent / "assets"
# The void cell makes the work-surface frame the room floor.
TABLE_Z = .75

def yaw(deg):
    a=math.radians(deg)/2
    return (0.,0.,math.sin(a),math.cos(a))

def body(name, asset, at, quat=(0.,0.,0.,1.), mass=None, **kw):
    return scene.add(rss.body(name=name, asset=str(ASSETS / (asset+'.usda')), at=at,
                              quat=quat, mass=mass, friction=.65, contact_gap=.0002, **kw))

# Camera calibration supplied by the dataset. No camera poses were supplied.
phone_camera = rss.CameraSpec(name="phone_camera",width=1920,height=1080,
    fx=747.580810546875,fy=710.769343748322,cx=960.,cy=540.,fov_y=74.4507901692,
    xform=(0.0, -0.39, 1.013727801733548, 0.9785355098869997, 0.05309590213777631, 0.010788537840235344, -0.1988282890275798),near=.01,far=8.)
physics=replace(rss.MUJOCO_500HZ,
    backends=(("cloth",rss.backend("vbd",rigid_body_contact_buffer_size=1024)),
              ("*",rss.backend("mujoco",nconmax=2048,njmax=2048,enable_multiccd=True))),
    coupling=rss.coupler("one_way"),
    collision=replace(rss.MUJOCO_500HZ.collision,rigid_gap=.0002))
scene=rss.Scene(cell="void",physics=physics,name="electronics_screw_removal",
    render=replace(LAB,scenery="",key_intensity=.95,ambient=(.64,.64,.64)))
scene.add(phone_camera)
scene.add(rss.CameraSpec(name="overview",width=1280,height=720,fov_y=48.,
    eye=(-1.1,-1.25,1.65),look_at=(0.,-.02,.78)))
# Mounted behind the near edge on its own pedestal; arms face +x after yaw.
robot_mount=replace(YAM_BIMANUAL,base_offset=(0.,-.62,.772,0.,0.,.70710678,.70710678))
scene.add(rss.robot(robot_mount))

# White laminate worktop, 1.2 x .75 m; the floor is the cell's surface frame.
scene.add(rss.slab(name="worktable",half=(.6,.375,.0125),at=(-.0317,-.0207,.7375,*yaw(11.522)),color=(.82,.84,.83),
                   finish=Finish(roughness=.72,texture=str(ASSETS/"laminate.png"),uv_scale=(1/1.2,1/.75)),friction=.65))
scene.add(rss.slab(name="robot_pedestal",half=(.37,.13,.386),at=(0.,-.62,.386),color=(.13,.15,.16)))
# Moveable rack chassis and its seated removable cover.
DEVICE=(-.05,.100,.754)
DEVICE_YAW=-60.
q_device=yaw(DEVICE_YAW)
chassis=body("chassis","chassis",DEVICE,q_device)
cover=body("cover","cover",(DEVICE[0],DEVICE[1],DEVICE[2]+.0462),q_device)
# Threaded rear-panel screws seated in the chassis rear bores.
screw_x=[-.185,-.112,-.038,.038,.112,.185]
installed_screws=[]
for i,x in enumerate(screw_x,1):
    a=math.radians(DEVICE_YAW)
    lx,ly=x,.1165*.83
    at=(DEVICE[0]+lx*math.cos(a)-ly*math.sin(a),DEVICE[1]+lx*math.sin(a)+ly*math.cos(a),DEVICE[2]+.0317)
    installed_screws.append(body(f"panel_screw_{i}","panel_screw",at,q_device))
    scene.add(rss.screw(name=f"panel_screw_{i}_screw",part=f"panel_screw_{i}",into="chassis",
                        pitch=.0007,thread_len=.008,crack_torque=.4,axis=(0.,1.,0.)))
# Drill rests on its side with the bit pointed towards the enclosure.
drill=scene.add(rss.articulated(name="power_drill",asset=str(ASSETS/"drill_jointed.usda"),
    at=(.110,-.238,.7503),quat=yaw(130),fixed_base=False,
    joints=(rss.JointSpec(name="bit_spin",damping=.003,friction=.015),
            rss.JointSpec(name="trigger_slide",damping=.2,friction=.02))))
phone=body("smartphone","phone",(.35904726,-.04778892,.7502),yaw(9.98824464))
extension=body("driver_extension","driver_extension",(-.2979,-.2417,.7502),yaw(13.5))
tray=body("bit_tray","bit_tray",(-.447,-.220,.7502),yaw(-4))
loose_screws=[]
for i,(x,y,angle) in enumerate([(-.2377,-.0255,20),(-.3906,-.1424,-10),(-.2269,-.1344,80),(-.2419,-.1879,-30),(-.0269,-.1795,0),(.1278,-.1063,-20),(-.3409,-.3179,65),(-.198,-.250,15)],1):
    loose_screws.append(body(f"loose_screw_{i}","loose_screw",(x,y,.7502),yaw(angle)))

washer=body("red_washer","washer",(-.239,-.250,.7502))

# Table frame and feet, below its top. Each leg meets the floor.
for i,(x,y) in enumerate([(-.53,-.30),(.53,-.30),(-.53,.30),(.53,.30)],1):
    a=math.radians(11.522)
    tx=-.0317+x*math.cos(a)-y*math.sin(a)
    ty=-.0207+x*math.sin(a)+y*math.cos(a)
    scene.add(rss.slab(name=f"table_leg_{i}",half=(.022,.022,.3625),at=(tx,ty,.3625,*yaw(11.522)),color=(.64,.66,.66)))
scene.add(rss.slab(name="table_apron",half=(.55,.018,.035),at=(-.0916,.2732,.69,*yaw(11.522)),color=(.67,.69,.68)))
# Room details are added after the manipulated objects have passed rest checks.

scene.add(rss.slab(name="carpet_floor",half=(2.,2.,.004),at=(0.,0.,-.004),
    color=(.66,.66,.65),finish=Finish(roughness=1.,texture=str(ASSETS/"carpet.png"),uv_scale=(2.,2.))))
scene.add(rss.slab(name="right_wall",half=(.025,.75,1.2),at=(.79,.8,1.2),color=(.54,.56,.55),finish=Finish(roughness=.88)))
for i in range(40):
    scene.add(rss.slab(name=f"blind_slat_{i+1}",half=(.009,.012,1.05),at=(.755,.05+i*.04,1.25),
        color=(.41,.44,.43),finish=Finish(roughness=.85)))

# Green fabric backdrop seen as the head camera tilts upward later in the clip.
# A shipped cloth membrane with all vertices clamped to its background frame.
scene.add(MountedBackdropSpec(name="green_backdrop",mesh="mesh",
    asset=rss.AssetSpec(path=str(ASSETS/"backdrop.obj")),pose=(-.90,.525,.30),
    quat=(.7071067812,0.,0.,.7071067812),settle_frames=0,
    material=ClothMaterialSpec(tri_ke=10000.,tri_ka=10000.,edge_ke=.05,areal_density=.2),
    color=(.018,.22,.043),finish=Finish(roughness=.95)))
scene.add(rss.slab(name="backdrop_top_rail",half=(.94,.012,.012),at=(0.,.545,1.71),color=(.35,.37,.36)))
for side in [-1,1]:
    scene.add(rss.slab(name="backdrop_post_left" if side<0 else "backdrop_post_right",
        half=(.015,.015,.85),at=(side*.925,.545,.85),color=(.35,.37,.36)))
scene.add(rss.slab(name="back_wall",half=(1.6,.025,1.2),at=(0.,.62,1.2),color=(.65,.67,.65),finish=Finish(roughness=.95)))
