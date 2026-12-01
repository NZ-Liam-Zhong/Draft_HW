"""Packing-bench twin: loose string, adhesive labels and paper hangtags.

All movable items are free. No routines or scripted object motion.
Coordinates are metres in a floor-frame cell; the work surface is at Z=0.75.
"""
from pathlib import Path
from dataclasses import replace
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio.specs import ContactRule

ROOT = Path(__file__).resolve().parent
Z = 0.752
WHITE = (0.92, 0.925, 0.90)
METAL = Finish(roughness=0.26, metallic=0.97)
PAPER_FINISH = Finish(roughness=0.9)
# Match the native contact skin to PhysX's minimum 0.5 mm deformable rest offset.
# A settled card must not be exported 0.25 mm inside its support contact layer.
TAG_STOCK=replace(rss.papers.CARDBOARD,particle_radius=.0005,edge_ke=1.0,edge_kd=.0001,tri_ke=2000,tri_ka=2000,zero_rest_angle=False)
from visual_surface import PackingVisual  # registers the non-contact decorative static

scene = rss.Scene(cell="void", name="packing_white_string", physics=replace(rss.GENERIC.with_backend("*",rss.backend("vbd",rigid_body_contact_buffer_size=256,particle_self_contact_radius=.00035,particle_self_contact_margin=.00035)).with_backend("bag",rss.backend("superdex",substeps=2)),overrides=(("clear_packaging_bag",ContactRule(with_="deformables",coupling="off")),)), render=replace(LAB, scenery="", key_intensity=1.5, ambient=(1.1,1.1,1.1)))
scene.add(rss.CameraSpec(name="phone", width=1920, height=1080, fx=719.2883911132812, fy=720.779233384697, cx=960, cy=540, fov_y=73.6803074557996, eye=(-0.098,-0.338,1.108), look_at=(0,0.104,0.750), up=(0,0,1)))
# The bimanual base faces the work from the operator's side, with a separate mount.
scene.add(rss.robot("yam_bimanual", at=(0.08,-0.425,0.798,0,0,math.sin(math.pi/4),math.cos(math.pi/4))))
scene.add(rss.slab(name="robot_mount", half=(0.37,0.070,0.012), at=(0.08,-0.425,0.764), color=(0.12,0.13,0.14)))
# Smooth support is 0.2 mm above the highest visual tread; relief has no contacts.
scene.add(rss.slab(name="packing_bench", half=(0.90,0.50,0.025), at=(0,0,0.727), color=(0.36,0.39,0.41), finish=METAL, friction=0.55, visible=False))

FREE=[]
def add(spec):
    FREE.append(spec.name)
    return scene.add(spec)
def yaw(a):
    return (0,0,math.sin(a/2),math.cos(a/2))
def paper(name, center, size=(.08,.12), angle=0, material=None, color=WHITE):
    if "hangtag" in name: size=(.096,.144)
    x,y,z=center;w,h=size;c,s=math.cos(angle),math.sin(angle)
    extra = {"mesh":"mesh", "asset":rss.AssetSpec(path=str(ROOT/"assets/hangtag.obj"),scale=1.2), "finish":Finish(roughness=.9,texture=str(ROOT/"assets/tag_print.png"),uv_scale=(1/.144,1/.096))} if "hangtag" in name else {"finish":PAPER_FINISH}
    return add(rss.paper(name=name,size=size,cells=(2,6),at=(x-c*w/2+s*h/2,y-s*w/2-c*h/2,z),quat=yaw(angle),material=material or TAG_STOCK,color=color,settle_frames=0,**extra))
# Main string to be wrapped is isolated at the edge of the loose pile.
nodes=[(.045+.13*math.cos(t),-.158+.17*math.sin(t),Z+.0009) for t in np.linspace(-.8,5.1,31)]
add(rss.rod(name="white_string",nodes=tuple(nodes),radius=.00065,color=WHITE,density=700,stretch_ke=300,stretch_kd=.03,bend_ke=.000025,bend_kd=.00006,contact_gap=.0003,allow_grasp_latch=False,filter_fingertip_scenery=False))
# Loose adhesive strips and separate release liners. No invented rigid pull tab.
TAPE=replace(rss.tapes.LABEL,particle_radius=.00035,areal_density=.16,edge_ke=.008,tri_ke=2000,tri_ka=2000)
strip_layout = [(-.028,.073,.04)]
for row,y in enumerate((.012,.057,.102,.147)):
    for col,x in enumerate((-.092,-.070,-.048,.018)):
        strip_layout.append((x,y,(-1 if (row+col)%2 else 1)*.12))
for i,(x,y,a) in enumerate(strip_layout):
    add(rss.tape(name="adhesive_strip" if i==0 else f"adhesive_strip_{i:02d}",on="",size=(.009,.032),cells=(2,6),at=(x,y,Z+.0004),quat=yaw(a),tab=0,stuck=False,material=TAPE,color=WHITE,finish=PAPER_FINISH))
LINER=replace(rss.papers.PAPER,particle_radius=.0005,areal_density=.08,edge_ke=.01,edge_kd=.0001,tri_ke=1000,tri_ka=1000,tri_kd=.01,zero_rest_angle=False)
for i,(x,y,a) in enumerate([(-.009,.089,0),(-.113,.065,-.1),(-.011,.144,.1)]):
    paper("release_backing" if i==0 else f"release_backing_{i:02d}",(x,y,Z+.0004),(.009,.032),a,material=LINER)
paper("hangtag",(.188,.107,Z+.0007),(.080,.120),-.15)
paper("hangtag_02",(.290,.080,Z+.0015),(.080,.120),.15)
paper("hangtag_03",(.240,-.025,Z+.0023),(.080,.120),-.5)
# Metal fixtures and the actual raised tread, geometry rather than a photographed surface.
scene.add(rss.slab(name="rear_splash",half=(.90,.008,.115),at=(0,.278,.867),color=(.36,.39,.41),finish=METAL))
scene.add(rss.slab(name="right_splash",half=(.008,.385,.115),at=(.678,-.107,.867),color=(.50,.51,.52),finish=METAL))
# side tread's local x runs down the table and its normal points toward the work.
scene.add(rss.slab(name="plaster_wall",half=(1.5,.025,.65),at=(0,.34,1.63),color=(.76,.75,.71),finish=Finish(roughness=.95)))
for x in (-.78,.58):
    for y in (-.40,.20):
        scene.add(rss.slab(name=f"bench_leg_{x}_{y}",half=(.025,.025,.35),at=(x,y,.35),color=(.16,.17,.18),finish=METAL))
# Blue folded mask/cloth at the left of the backing pile.
# A shallow fabric fold preserves the footprint and gives the cloth a real rest curvature.
# Leave 1.2 mm above the contact skin for a free gravity settle on the bench.
add(rss.sheet(name="blue_mask",mesh="mesh",asset=rss.AssetSpec(path=str(ROOT/"assets/blue_mask.obj")),size=(.075,.039),cells=(8,4),at=(-.175,.120,Z+.0017),material=rss.ClothMaterialSpec(shell="membrane",tri_ke=1000,tri_ka=1000,tri_kd=.01,edge_ke=.01,edge_kd=.0001,particle_radius=.0005,areal_density=.08,zero_rest_angle=False),color=(.28,.48,.78),settle_frames=0))
# Nested open loops preserve the loose pile's silhouette with actual flexible rods.
# They are deliberately separated by 2 mm rather than starting as an intersecting tangle.
for i in range(18):
    rx=.026+.0023*i; ry=.040+.0030*i
    theta=np.linspace(-.9+.015*math.sin(i),4.95+.015*math.cos(i),18)
    nodes=tuple((.045+rx*math.cos(t),-.158+ry*math.sin(t),Z+.00085) for t in theta)
    add(rss.rod(name=f"string_{i:02d}",nodes=nodes,radius=.00060,color=WHITE,density=700,stretch_ke=300,stretch_kd=.03,bend_ke=.000025,bend_kd=.00006,contact_gap=.00025,allow_grasp_latch=False,filter_fingertip_scenery=False))
    # Separate loose plastic clasp, a short flat white piece beside the string end.
    x,y,_=nodes[0]
    add(rss.box(name=f"fastener_{i:02d}",half=(.0032,.0013,.00065),at=(.185+.011*(i%4),-.26+.015*(i//4),Z+.00075),mass=.0002,color=WHITE,friction=.55))
# Longer loose C-shaped strands round the main pile, without crossings.
for i in range(5):
    rx=.087+.004*i; ry=.123+.006*i
    theta=np.linspace(-1.22,4.96,24)
    nodes=tuple((.045+rx*math.cos(t),-.158+ry*math.sin(t),Z+.00085) for t in theta)
    add(rss.rod(name=f"long_string_{i:02d}",nodes=nodes,radius=.00060,color=WHITE,density=700,stretch_ke=300,stretch_kd=.03,bend_ke=.000025,bend_kd=.00006,contact_gap=.00025,allow_grasp_latch=False,filter_fingertip_scenery=False))
# The right pile is represented as paper sheets, each free and able to bend.
# Separate the sheets' two 0.5 mm exported contact skins, with 0.2 mm clearance.
for i in range(12):
    x=.445+.007*i; y=.060-.008*i
    paper(f"stacked_hangtag_{i:02d}",(x,y,Z+.0007+.0012*i),(.08,.12),-.18-.018*i)
# Transparent packaging pocket, built as the shipped two-layer bag material.
BAGFILM=replace(rss.bags.CANVAS,thickness=.00012,areal_density=.10,particle_radius=.001,shell_young=8.e5,friction=.5)
add(rss.bag(name="clear_packaging_bag",size=(.15,.11),cells=(12,10),at=(.51,-.17,Z+.0013),material=BAGFILM,lip=.005,lip_angle=.1,settle_frames=0,color=(.88,.90,.93),finish=Finish(roughness=.23,opacity=.20,ior=1.47)))
# The yellow elastic ring seen above the blue cloth. An open rod leaves a submillimetre gap.
theta=np.linspace(0,2*math.pi-.55,16)
add(rss.rod(name="yellow_band",nodes=tuple((-.133+.008*math.cos(t),.202+.005*math.sin(t),Z+.0008) for t in theta),radius=.0006,color=(.67,.53,.12),density=900,stretch_ke=100,stretch_kd=.02,bend_ke=.00001,bend_kd=.00005,contact_gap=.00025,allow_grasp_latch=False,filter_fingertip_scenery=False))

# Authored 3D relief is visible in every renderer; only the smooth support collides.
scene.add(rss.slab(name="bench_plate_visual",half=(.90,.50,.025),at=(0,0,.7257),entity="packing_visual",collide=False,color=(.36,.39,.41),finish=METAL))
for name,filename,position,quat,color in [
    ("bench_tread","tread_top.obj",(0,0,.7507),(0,0,0,1),(.50,.53,.55)),
    ("rear_tread","tread_back.obj",(0,.269,.867),(math.sqrt(.5),0,0,math.sqrt(.5)),(.45,.47,.49)),
    ("right_tread","tread_side.obj",(.669,-.107,.867),(.5,-.5,-.5,.5),(.60,.61,.62)),
]:
    scene.add(rss.StaticSpec(name=name,entity="packing_visual",asset=rss.AssetSpec(path=str(ROOT/"assets"/filename)),xform=(*position,*quat),collide=False,color=color,finish=METAL))
