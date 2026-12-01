"""Small folding cartons on the packing bench; all carton roots are free."""
from dataclasses import replace
from pathlib import Path
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from layout import CARTONS, FREE_OBJECTS, FLAT_ANGLE, RIGHT_REGION

ASSETS=Path(__file__).parent/'assets'
FOLD_NAMES=('sleeve_left','sleeve_top','sleeve_right','end_a_fold','end_a_tuck','dust_a_left_fold','dust_a_right_fold','end_b_fold','end_b_tuck','dust_b_left_fold','dust_b_right_fold')

def carton(name,at,flat=False,closed=False,angle=0):
    q={n:0.0 for n in FOLD_NAMES}
    if not flat and not closed:
        # Seat the erected sleeve just past balance, against its free crease stops.
        q.update(sleeve_left=math.radians(1), sleeve_top=-math.radians(1), sleeve_right=math.radians(1))
    if flat:q.update(sleeve_left=-FLAT_ANGLE,sleeve_top=FLAT_ANGLE,sleeve_right=-FLAT_ANGLE)
    if closed:
        for n in FOLD_NAMES:
            if n.startswith(('end_','dust_')):q[n]=math.pi/2
    return rss.articulated(name=name,asset=str(ASSETS/'folding_carton.usda'),at=at,fixed_base=False,self_collide=True,
        quat=(0,0,math.sin(angle/2),math.cos(angle/2)),
        joints=tuple(rss.JointSpec(name=n,q=q[n],friction=.015 if n.startswith('sleeve') else .0008,damping=.00003,armature=.00000001) for n in FOLD_NAMES))

scene=rss.Scene(cell='bench_075',name='carton_folding',physics=rss.MUJOCO_500HZ.with_backend('*', rss.backend('mujoco', nconmax=8192, njmax=8192, enable_multiccd=True)),
    render=replace(LAB,scenery='',key_intensity=.85,ambient=(.45,.45,.45)))
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=58,eye=(.18,0,1.10),look_at=(.76,0,.92)))
scene.add(rss.CameraSpec(name='side',width=960,height=720,fov_y=48,eye=(.64,-.7,1.04),look_at=(.6,0,.78)))
scene.add(rss.robot('yam_bimanual'))
scene.add(rss.slab(name='worktop',half=(.2975,.65,.012),at=(0,0,-.012),color=(.105,.14,.133),friction=.65,finish=Finish(roughness=.8)))
scene.add(rss.slab(name='back_wall',half=(.025,1.3,1),at=(.325,0,.25),color=(1,1,1),finish=Finish(roughness=.95,texture=str(ASSETS/'plaster.png'),uv_scale=(.8,.8))))
# The arm's base collider extends 17 mm below its declared mount.
# This rail clears it by 1 mm and clears the existing table by 10 mm.
scene.add(rss.slab(name='robot_rail',half=(.040,.39,.020),at=(-.3475,0,-.016),color=(.15,.17,.17)))
for y in (-.36,.36):
    scene.add(rss.slab(name='rail_leg_'+('left' if y>0 else 'right'),half=(.025,.025,.357),at=(-.3475,y,-.393),color=(.13,.15,.15)))
for item in CARTONS:
    scene.add(carton(**item))
# A named evaluation region is geometry-free and does not support the cartons.
scene.add(rss.RegionSpec(name='right_pile',frame='',xy_ranges=tuple(RIGHT_REGION['ranges']),z_range=tuple(RIGHT_REGION['z_range'])))
