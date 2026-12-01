"""A complete pad / release-paper / thermos packaging cycle, without a robot routine."""
from pathlib import Path
from dataclasses import replace
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.paper import PAPER
from robosimstudio_materials.bag import CANVAS

HERE=Path(__file__).resolve().parent
scene=rss.Scene(cell='void', name='egoinfinity__GX011526_83140aaf8abb', physics=rss.SEAL_500HZ,
    render=replace(LAB, scenery='', key_intensity=1.3, ambient=(.85,.85,.85)))
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=61,
        eye=(0,-.42,1.55),look_at=(0,.10,.75)))
# The photographed operator is replaced by the starter's two arms, reaching from the near side.
scene.add(rss.robot('yam_bimanual',at=(0,-.62,.75,0,0,math.sqrt(.5),math.sqrt(.5))))
scene.add(rss.slab(name='robot_plinth',half=(.43,.18,.375),at=(0,-.65,.375),color=(.23,.25,.25)))
# Worktop, conveyor and open liner-disposal box.
scene.add(rss.slab(name='worktop',half=(.95,.34,.025),at=(0,-.08,.725),color=(.025,.20,.12),finish=Finish(roughness=.32)))
scene.add(rss.slab(name='conveyor',half=(1.05,.20,.035),at=(0,.46,.725),color=(.025,.23,.14),finish=Finish(roughness=.45)))
for y in (.249,.671):
 scene.add(rss.slab(name=f'rail_{int(y*1000)}',half=(1.05,.01,.009),at=(0,y,.765),color=(.62,.65,.65),finish=Finish(metallic=.8,roughness=.28)))
scene.add(rss.slab(name='orange_box',half=(.125,.15,.004),at=(.30,-.055,.754),color=(.90,.23,.025)))
for name,x,y,h in [('box_left',.171,-.055,(.004,.154,.035)),('box_right',.429,-.055,(.004,.154,.035)),('box_front',.30,-.209,(.125,.004,.035)),('box_back',.30,.099,(.125,.004,.035))]:
 scene.add(rss.slab(name=name,half=h,at=(x,y,.789),color=(.95,.29,.035)))
# A squat rigid thermos. Cap remains integral because it is never operated in the clip.
for name,x,y in [('bottle',-.40,.45),('queued_bottle',.54,.45)]:
 scene.add(rss.body(name=name,asset=rss.AssetSpec(path=str(HERE/'assets/bottle.obj')),at=(x,y,.761),mass=.28,friction=.65,color=(.73,.76,.67),finish=Finish(roughness=.24,metallic=.5)))
# The shape-retaining rubber pad is a free 2 mm rigid composite disc. Its release liner is flexible.
scene.add(rss.cylinder(name='adhesive_pad',radius=.031,half_height=.001,at=(-.085,-.035,.7515),mass=.004,friction=.65,color=(.36,.39,.40)))
liner_mat=replace(PAPER,shell_young=2e7,shell_poisson=.3,particle_radius=.0004,friction=.35)
scene.add(rss.sheet(name='release_liner',mesh='mesh',asset=rss.AssetSpec(path=str(HERE/'assets/liner.obj')),
    at=(-.085,-.035,.7529),material=liner_mat,settle_frames=0,color=(.93,.93,.89)))
scene.add(rss.stick('liner_adhesion','release_liner','adhesive_pad',break_force=.05,hold=1200,reach=.002))
# Assembly starts apart. The pad's upper face mates against the thermos's bottom.
scene.add(rss.snap('pad_bottle_adhesion','bottle','adhesive_pad',state='separate',
    mated=(0,0,-.0014,0,0,0,1),break_force=8.0,pos_tol=.002,rot_tol=.08))
film=replace(CANVAS,thickness=.00015,areal_density=.14,particle_radius=.0015,shell_young=8e6,friction=.45)
scene.add(rss.bag(name='pad_bag',size=(.30,.30),cells=(18,18),at=(-.38,-.015,.754),
    material=film,lip=.05,lip_angle=1.1,settle_frames=70,color=(.86,.89,.87),opacity=.30))
# Loose spare pads staged beside the bag mouth; spacing avoids unstable initial packing.
for i in range(3):
 scene.add(rss.cylinder(name=f'spare_pad_{i}',radius=.030,half_height=.001,at=(-.18,.07+i*.066,.7513),mass=.004,friction=.6,color=(.38,.41,.42)))
# A few flexible discarded liners in the orange tray, rather than a fused rigid pile.
for i in range(6):
 x=.218+(i%3)*.077; y=-.15+(i//3)*.115
 scene.add(rss.sheet(name=f'discarded_liner_{i}',mesh='mesh',asset=rss.AssetSpec(path=str(HERE/'assets/liner.obj')),
  at=(x,y,.7585),material=liner_mat,settle_frames=40,color=(.93,.92,.87)))
# Background appliances, conveyor divider, floor and wall.
scene.add(rss.cylinder(name='pitcher',radius=.049,half_height=.055,at=(.57,-.08,.805),mass=.35,friction=.6,color=(.78,.76,.63)))
scene.add(rss.slab(name='divider',half=(.012,.20,.015),at=(-.14,.46,.780),color=(.84,.85,.68)))
scene.add(rss.slab(name='floor',half=(2,2,.015),at=(0,0,-.015),color=(.38,.40,.36)))
scene.add(rss.slab(name='wall',half=(1.3,.015,.55),at=(0,.85,1.1),color=(.66,.66,.64)))
for x in (-.9,.9):
 scene.add(rss.slab(name=f'leg_{x}',half=(.025,.25,.35),at=(x,-.05,.35),color=(.45,.48,.47)))
