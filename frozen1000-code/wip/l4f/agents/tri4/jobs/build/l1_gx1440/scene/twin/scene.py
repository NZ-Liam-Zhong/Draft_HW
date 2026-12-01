"""GX011440: rigid stamped brackets and a genuinely deformable clear receiving bag."""
from pathlib import Path
from dataclasses import replace
import numpy as np
import robosimstudio as rss
from robosimstudio.specs import AssetSpec
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.cloth import ClothMaterialSpec
from geometry import CompoundSpec,boxpart,bracket_parts
A=Path(__file__).parent/'assets'
Z=.75
host=rss.backend('superdex',substeps=4,feedback_dv_max=1.0)
physics=rss.BAG_60HZ.with_backend('bag',host).with_backend('soft',host).with_backend('*',rss.backend('vbd',iterations=12,rigid_body_contact_buffer_size=1024,rigid_body_particle_contact_buffer_size=2048,particle_self_contact_radius=.0011,particle_self_contact_margin=.00165))
scene=rss.Scene(cell='void',physics=physics,name='egoinfinity__GX011440_ca0ba802db9d',render=replace(LAB,scenery='',key_intensity=1.8,ambient=(1.1,1.1,1.1)))
scene.add(rss.box(name='workbench',half=(1.02,.47,.02),at=(0,.23,Z-.02),static=True,color=(.10,.075,.055),finish=Finish(roughness=.65,texture=str(A/'duraplex_v2.png'),uv_scale=(1.1,1.1))))
scene.add(rss.box(name='robot_mount',half=(.44,.14,.025),at=(0,-.52,Z-.025),static=True,color=(.12,.12,.12)))
scene.add(rss.robot('yam_bimanual',at=(0,-.55,Z,0,0,.70710678,.70710678)))
scene.add(rss.body(name='pink_basket',asset=AssetSpec(path=str(A/'basket_round.obj')),at=(.14,.055,Z+.0005),static=True,collider='shell',cavity=(-.112,-.162,.004,.112,.162,.080),color=(.66,.32,.39),finish=Finish(roughness=.34)))
steel=Finish(metallic=.9,roughness=.23)
parts=bracket_parts(); rng=np.random.default_rng(44)
# Dense but individually separated free brackets. Three layers settle physically.
BRACKETS=[]
for k in range(60):
 layer=1-k//30; row=(k%30)//6; col=k%6
 x=.14+(col-2.5)*.034; y=.055+(row-2)*.057
 yaw=np.pi/2+float(rng.uniform(-.30,.30))
 name=f'metal_bracket_{k+1:03d}';BRACKETS.append(name)
 scene.add(CompoundSpec(name=name,parts=parts,visual_mesh=str(A/'bracket.obj'),pose=(x,y,Z+.0054+layer*.0129),quat=(0,0,np.sin(yaw/2),np.cos(yaw/2)),mass=.009,friction=.45,contact_gap=.0004,color=(.64,.66,.68),finish=steel))
# The destination is a bag, with an open irregular sewn shell, not a rigid proxy.
poly=ClothMaterialSpec(thickness=.000065,areal_density=.060,shell_young=2.0e8,shell_poisson=.42,tri_ke=4577.,tri_ka=23944.,edge_ke=.000006,edge_kd=.000001,particle_radius=.0011,friction=.32,zero_rest_angle=False)
# user decision 2026-11-13 (fixer 1c, a1 packed bags): a standard sewn rss.bag of the same size, in place of the
# open-walled vbd_open_bag mesh (no top film, so no pocket for bag_pocket); task unchanged
scene.add(rss.bag(name='plastic_bag',size=(.19,.23),cells=(16,20),at=(-.205,-.015,Z+.0018),lip=.047,material=poly,color=(.91,.95,.98),opacity=.22,finish=Finish(roughness=.16,opacity=.22,ior=1.48),settle_frames=240,settle_substeps=16))
for k in range(12):
 layer=k//6; row=k%6//2; col=k%2
 scene.add(CompoundSpec(name=f'bag_bracket_{k+1:03d}',parts=parts,visual_mesh=str(A/'bracket.obj'),pose=(-.205+(col-.5)*.05,-.015+(row-1)*.045,Z+.0038+layer*.0129),mass=.009,friction=.45,contact_gap=.0004,color=(.64,.66,.68),finish=steel))
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=60,eye=(-.03,-.26,1.62),look_at=(.09,-.05,.75),up=(-.15,1,0)))
scene.add(rss.CameraSpec(name='side',width=960,height=540,fov_y=52,eye=(.85,-.8,1.15),look_at=(0,0,.79)))

from background import add_background
add_background(scene)

wrapfilm=replace(poly,thickness=.00004,areal_density=.037,tri_ke=2817.,tri_ka=14735.,edge_ke=.0000014)
for i in range(24):
    layer=i//12; row=(i%12)//3; col=i%3
    yaw=-np.pi/2+float(rng.uniform(-.12,.12))
    scene.add(rss.bag(name=f'clear_wrapper_{i:02d}',size=(.056,.041),cells=(6,4),at=(.063+col*.052,-.055+row*.070,Z+.039+layer*.010),quat=(0,0,np.sin(yaw/2),np.cos(yaw/2)),entity='vbd_wrapper',mesh='mesh',asset=AssetSpec(path=str(A/'bag_open.obj')),lip=.005,lip_angle=.3,material=wrapfilm,color=(.88,.93,.96),opacity=.15,finish=Finish(roughness=.2,opacity=.15),settle_frames=240,settle_substeps=16))
