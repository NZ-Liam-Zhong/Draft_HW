"""Initial packing bench; all stationery and mailers are free, with no task routine."""
from dataclasses import replace
from pathlib import Path
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.bag import CANVAS

ROOT=Path(__file__).resolve().parent
# One rigid engine for robot, packs and supports; independent SuperDex bag shells.
rigid=rss.backend("mujoco",nconmax=2048,njmax=4096,iterations=80,ls_iterations=64)
physics=rss.BAG_60HZ.with_backend("*",rigid).with_backend("articulated",rigid)
physics=physics.with_backend("cloth",physics.backend_for("bag"))
physics=replace(physics,collision=replace(physics.collision,contact_ke=1.0e5,contact_kd=500.0))
scene=rss.Scene(cell="bench_075",physics=physics,
    name="egoinfinity__0c35d268dcbc46cf9ee5d81e10c6cf56",
    render=replace(LAB,scenery="",key_intensity=1.6,ambient=(1.2,1.2,1.2)))
from robosimstudio.robots.registry import get_embodiment
yam=get_embodiment("yam_bimanual")
left,right=yam.arms
yam=replace(yam,arms=(replace(left,home_q=(-0.39830222725868225, 2.17671537399292, 2.345832109451294, -1.5707999467849731, -1.4533289686369244e-05, -0.39828699827194214)),replace(right,home_q=(0.3983023762702942, 2.17671537399292, 2.345832347869873, -1.5707999467849731, 1.4440566701523494e-05, 0.3982873558998108))))
scene.add(rss.robot(yam,at=(-.53,0,0)))
scene.add(rss.slab(name="robot_mount",half=(.13,.36,.025),at=(-.53,0,-.025),color=(.28,.28,.29)))
# Free protective table covering. Fully supported inside the bench edge; no pinned nodes.
cover_material=replace(CANVAS,thickness=.0005,areal_density=.18,shell_young=2.0e5,
                       particle_radius=.002,friction=.65)
scene.add(rss.sheet(name="ivory_cover",size=(.585,1.29),cells=(12,26),
    at=(-.2925,-.645,.004),material=cover_material,settle_frames=0,settle_substeps=16,
    color=(.90,.88,.81),finish=Finish(roughness=.93)))

# Sealed retail packs have stiff cardboard backings. Each imported visual has one box collider.
for i in range(7):
    angle=[-.12,.10,-.07,.07,-.16,.13,-.06][i]
    scene.add(rss.body(name=f"stationery_{i+1}",
        asset=rss.AssetSpec(path=str(ROOT/f"assets/pack_{i+1}.obj"),
            texture=str(ROOT/f"assets/pack_{i+1}.png"),approximate="bounding_box",keep_visual=True),
        at=(.035+[-.022,.024,0][i%3],[0,.014,-.012][i%3],.0061+i*.00405),
        quat=(0,0,math.sin(angle/2),math.cos(angle/2)),
        mass=.045,friction=.7,color=(1,1,1),finish=Finish(roughness=.55)))
# Effective film: compliant membrane, three sewn edges, a free mouth and 34 mm flap.
# Contact thickness is inflated to resolve two faces; no pins, welds, rigid cores or attachments.
poly=replace(CANVAS,thickness=.0008,areal_density=.12,shell_young=1.0e6,
             particle_radius=.004,friction=.6)
turn=(0,0,math.sqrt(.5),math.sqrt(.5))
MAILERS=[]
for i in range(7):
    name=f"mailer_{i+1}";MAILERS.append(name)
    scene.add(rss.bag(name=name,size=(.34,.28),cells=(16,12),
        at=(.045+(i%3-1)*.0015,-.450+(i%3-1)*.002,.014+i*.012),quat=turn,
        material=poly,lip=.034,lip_angle=0,self_contact=True,mass_damping=8,stiffness_damping=.001,
        settle_frames=0,color=(.19+.003*i,.215+.003*i,.245+.003*i),finish=Finish(roughness=.43)))
# Yellow cardboard receiving tray, with physically separate floor and rim walls.
scene.add(rss.slab(name="yellow_tray",half=(.22,.19,.005),at=(.025,.435,.011),color=(.95,.68,.045)))
for suffix,half,at in [
    ("front",(.005,.195,.035),(-.20,.435,.046)),
    ("back",(.005,.195,.035),(.25,.435,.046)),
    ("left",(.22,.005,.035),(.025,.630,.046)),
    ("right",(.22,.005,.035),(.025,.240,.046))]:
    scene.add(rss.slab(name="tray_"+suffix,half=half,at=at,color=(.95,.68,.055)))
# Existing left-hand stack: four separate, free bag shells, not a static pile-shaped block.
for i in range(4):
    name=f"packed_mailer_{i+1}";MAILERS.append(name)
    scene.add(rss.bag(name=name,size=(.34,.40),cells=(16,12),
        at=(.025+(i%2)*.002,.435+(i%2)*.003,.024+i*.012),
        quat=(0,0,-math.sqrt(.5),math.sqrt(.5)),material=poly,lip=.034,lip_angle=2.6,
        self_contact=True,mass_damping=8,stiffness_damping=.001,settle_frames=240 if i==3 else 0,
        color=(.18+.007*i,.205+.007*i,.235+.007*i),finish=Finish(roughness=.43)))
# Real near-field background, authored as geometry rather than a photographed backdrop.
scene.add(rss.slab(name="back_wall",half=(.012,1.1,.68),at=(.315,0,.675),
    color=(1,1,1),finish=Finish(roughness=.95,texture=str(ROOT/'assets/plaster.png'),uv_scale=(2,2))))
# Wall panel seams and a few worn marks visible over the far bench edge.
for j,y in enumerate([-.45,.22,.72]):
    scene.add(rss.slab(name=f"wall_seam_{j}",half=(.0006,.0005,.65),at=(.302,y,.65),color=(.49,.49,.47),collide=False))
scene.add(rss.slab(name="right_carton",half=(.21,.065,.20),at=(.08,-.725,.206),color=(.57,.36,.18)))
scene.add(rss.slab(name="red_cart_rail",half=(.29,.02,.018),at=(-.005,-.677,-.018),color=(.64,.008,.025)))
scene.add(rss.slab(name="red_cart_leg",half=(.025,.025,.32),at=(.20,-.68,-.375),color=(.58,.008,.025)))
scene.add(rss.slab(name="floor",half=(2.4,2.4,.015),at=(0,0,-.765),color=(.42,.42,.40)))
scene.add(rss.slab(name="chair_seat",half=(.20,.18,.025),at=(-.53,.62,-.29),color=(.20,.18,.16)))
scene.add(rss.slab(name="chair_back",half=(.035,.18,.17),at=(-.73,.62,-.16),color=(.29,.18,.095)))
for j,(x,y) in enumerate([(-.68,.47),(-.38,.47),(-.68,.77),(-.38,.77)]):
    scene.add(rss.slab(name=f"chair_leg_{j}",half=(.013,.013,.2175),at=(x,y,-.5325),color=(.07,.07,.07)))
scene.add(rss.CameraSpec(name="ego",width=1280,height=720,fov_y=52,
    eye=(.16,-.025,1.48),look_at=(.46,0,.756),up=(0,.05,1)))
scene.add(rss.CameraSpec(name="side",width=1280,height=720,fov_y=47,
    eye=(1.2,-1.4,1.05),look_at=(.6,0,.78)))
