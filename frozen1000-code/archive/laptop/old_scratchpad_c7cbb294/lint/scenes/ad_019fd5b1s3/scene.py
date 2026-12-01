"""Packing bench at the first frame; all tags, cords, and clips remain free."""
import math
from pathlib import Path
ASSETS = Path(__file__).resolve().parent / "assets"
import numpy as np
from dataclasses import replace
import robosimstudio as rss
from robosimstudio.core.render import Finish
from robosimstudio.core.render.room import LAB

Z = .75
host = rss.backend('superdex', substeps=2, feedback_dv_max=20.0,
    linear_solver='cg', preconditioner='block_jacobi', linear_iterations=150)
physics = rss.GENERIC.with_backend('*', rss.backend('vbd',
    rigid_body_contact_buffer_size=256, particle_self_contact_radius=.0005,
    particle_self_contact_margin=.001)).with_backend('rod', host).with_backend('bag', host)
scene = rss.Scene(cell='void', name='tag_string_packing', physics=physics,
    render=replace(LAB, scenery='', key_intensity=1.6, ambient=(1.45,1.45,1.45)))
# The operator is replaced by the required reachable two-arm embodiment.
scene.add(rss.robot('yam_bimanual', at=(-.53, 0, Z)))
cam = rss.CameraSpec(name='phone', width=1920, height=1080,
    fx=719.2883911132812, fy=720.779233384697, cx=960, cy=540,
    fov_y=73.6803074557996, eye=(-.34,0,1.31), look_at=(.22,0,.75),
    up=(0,-.075,1), near=.01, far=8)
scene.add(cam)
# The camera calibration contains intrinsics only. Intersect reference rays
# with the table to estimate locations, keeping every prop three dimensional.
def on_table(u,v,z=Z):
    k=cam.intrinsics; m=cam.world_matrix
    ray=m[:3,:3] @ np.array([(u-k[0,2])/k[0,0],(v-k[1,2])/k[1,1],1.])
    eye=m[:3,3]; p=eye+ray*((z-eye[2])/ray[2]);return tuple(p)
def yaw(a):return (0,0,math.sin(a/2),math.cos(a/2))
white=(.94,.94,.91)
free_names=[]
# Touch objects first: a paper hangtag, rigid plastic lock, and flexible cords.
# The collision skin must agree with the inter-sheet spacing, including at export.
# A 2 mm skin on cards settled only 0.8 mm apart makes an intersecting pile.
paper_mat=replace(rss.papers.CARDBOARD, particle_radius=.0005, friction=.5, contact_ke=1.e5, contact_kd=.1)
def tag(name,u,v,angle=0,z=Z+.0006,printed=True):
    c=np.array(on_table(u,v,z));a=angle
    size=(.185,.082)
    dx=np.array([math.cos(a),math.sin(a),0])*size[0]/2
    dy=np.array([-math.sin(a),math.cos(a),0])*size[1]/2
    mesh_args = dict(mesh='mesh',asset=rss.AssetSpec(path=str(ASSETS/'working_tag.obj')),at=tuple(c)) if name=='working_tag' else dict(at=tuple(c-dx-dy))
    scene.add(rss.paper(name=name,size=size,cells=(8,5),**mesh_args,quat=yaw(a),
        material=paper_mat,color=white,settle_frames=90,settle_substeps=16,
        finish=Finish(roughness=.82,texture=str(ASSETS / 'tag_print_rotated.png'),uv_scale=(1/.185,1/.082)) if printed else Finish(roughness=.82)))
    free_names.append(name)
tag('working_tag',1090,648, .03)
# Fasteners are separate free rigid polymer tabs, seated on the steel.
def fastener(name,u,v,angle=0):
    x,y,_=on_table(u,v)
    scene.add(rss.box(name=name,half=(.004,.0016,.0012),at=(x,y,Z+.0012),
        quat=yaw(angle),mass=.00012,friction=.6,contact_gap=.0001,color=white,
        finish=Finish(roughness=.4)))
    free_names.append(name)
x,y,_=on_table(1165,540)
scene.add(rss.body(name='working_fastener',asset=rss.AssetSpec(path=str(ASSETS/'lock_sleeve.obj'),
    collision_paths=tuple(str(ASSETS/f'lock_wall_{i}.obj') for i in range(4))),
    at=(x,y,Z+.0012),quat=yaw(.3),mass=.00012,friction=.6,color=white,contact_gap=.0001))
free_names.append('working_fastener')
for i,(u,v) in enumerate([(978,530),(996,530),(1014,530),(978,553),(996,553),(1014,553)]):
    fastener(f'fastener_{i:02}',u,v,.8*i)
# Long, open, unanchored cotton strings with measured thin silhouettes.
def cord(name,uv,phase=0,height=0):
    center=np.array(on_table(*uv));t=np.linspace(0,1,35)
    pts=[]
    for s in t:
        x=center[0]+(s-.5)*.43
        y=center[1]+.024*math.sin(2*math.pi*s+phase)+.014*math.sin(4*math.pi*s+phase)
        pts.append((x,y,Z+.0008+height))
    scene.add(rss.rod(name=name,nodes=tuple(pts),radius=.00075,density=650,
        young_modulus=2.e6,poisson_ratio=.35,axial_stiffness=15.,stiffness_damping=.002,
        contact_penalty=8.e7,contact_gap=.00005,contact_threshold=.00015,friction_falloff=.0005,mu_cable=.36,
        color=(.93,.93,.90)))
    free_names.append(name)
for i in range(16):
    n='working_string' if i==0 else f'loose_string_{i:02}'
    uv=(1190+(i%5)*17,800+(i%3)*20)
    cord(n,uv,i*.7,i*.0016)
for i in range(8):
    t=np.linspace(-1.4,4.65,52)
    pts=[on_table(1220+(80+i*9)*math.cos(a)+16*math.sin(3*a+i),
                  825+(155+i*8)*math.sin(a),Z+.0008+(i+16)*.0016) for a in t]
    n=f'loop_string_{i:02}'
    scene.add(rss.rod(name=n,nodes=tuple(pts),radius=.00065,density=650,
        young_modulus=2.e6,poisson_ratio=.35,axial_stiffness=15.,stiffness_damping=.002,
        contact_penalty=8.e7,contact_gap=.00005,contact_threshold=.00015,friction_falloff=.0005,mu_cable=.36,color=(.94,.94,.92)))
    free_names.append(n)
# Completed tag pile to the right and loose unassembled cards at the rear.
for i in range(18):
    u=1495+(i%6)*39;v=500+(i//6)*104+(i%3)*15
    tag(f'finished_tag_{i:02}',u,v,(i%4-1.5)*.16,Z+.004+i*.0011)
for i,(u,v,a) in enumerate([(1064,427,.1),(1116,449,-.1),(1250,440,-.6)]):tag(f'blank_tag_{i:02}',u,v,a,z=Z+.0006+i*.0011,printed=i==1)
# A representative set of loose paper backing strips left of the hands.
for i in range(12):
    u=825+(i%4)*33;v=500+(i//4)*43
    c=np.array(on_table(u,v,Z+.0006+i*.0011));a=i*1.71
    sz=(.060,.012);dx=np.array([math.cos(a),math.sin(a),0])*sz[0]/2;dy=np.array([-math.sin(a),math.cos(a),0])*sz[1]/2
    n=f'paper_strip_{i:02}'
    scene.add(rss.paper(name=n,size=sz,cells=(4,1),at=tuple(c-dx-dy),quat=yaw(a),material=paper_mat,
        color=white,settle_frames=90,settle_substeps=16))
    free_names.append(n)
# Broad, continuous support, then tread and the fixtures beyond it.
blacksteel=Finish(roughness=.30,metallic=.35)
tread_finish=Finish(roughness=.25,metallic=.65)
scene.add(rss.slab(name='packing_table',half=(.565,1.6,.025),at=(.165,0,Z-.025),color=(.12,.14,.15),friction=.5,finish=blacksteel))
scene.add(rss.slab(name='robot_mount',half=(.12,.43,.035),at=(-.55,0,Z-.035),color=(.12,.13,.14)))
scene.add(rss.StaticSpec(name='table_tread',asset=rss.AssetSpec(path=str(ASSETS / 'tread.obj')),xform=(0,0,Z+.00002,0,0,0,1),collide=False,color=(.32,.35,.37),finish=tread_finish))
scene.add(rss.slab(name='backsplash',half=(.012,1.175,.115),at=(.73,.425,Z+.115),color=(.12,.14,.15),finish=blacksteel))
scene.add(rss.slab(name='wall',half=(.025,2.5,.8),at=(.78,0,1.77),color=(.61,.62,.60),finish=Finish(roughness=.9)))
# Blue plastic channel seen beside the scraps: fixed in the footage.
c=np.array(on_table(766,490))
scene.add(rss.slab(name='blue_tray_base',half=(.028,.078,.003),at=(c[0],c[1],Z+.003),color=(.40,.58,.79)))
for s in (-1,1):scene.add(rss.slab(name=f'blue_tray_wall_{s}',half=(.028,.002,.005),at=(c[0],c[1]+s*.078,Z+.008),color=(.48,.65,.84)))

# A clear polyethylene pouch, visible under the right-hand tag fan.
pouch_mat=replace(rss.bags.CANVAS,thickness=.00012,areal_density=.11,
    shell_young=2.e7,particle_radius=.0005,friction=.4)
p=on_table(1455,620,Z+.0011)
scene.add(rss.bag(name='clear_pouch',size=(.23,.18),cells=(12,10),at=p,
    material=pouch_mat,lip=.019,lip_angle=.18,color=(.86,.89,.93),opacity=.24,
    finish=Finish(roughness=.16,opacity=.24),settle_frames=90,settle_substeps=16))
free_names.append('clear_pouch')
# Back and right bench returns are actual metal geometry.
scene.add(rss.StaticSpec(name='back_tread',asset=rss.AssetSpec(path=str(ASSETS/'back_tread.obj')),
    xform=(.716,0,Z,0,0,0,1),collide=False,color=(.32,.35,.37),finish=tread_finish))
scene.add(rss.slab(name='silver_return',half=(.014,.425,.115),at=(.714,-1.175,Z+.115),
    color=(.68,.71,.73),finish=Finish(roughness=.25,metallic=.55)))
scene.add(rss.StaticSpec(name='silver_tread',asset=rss.AssetSpec(path=str(ASSETS/'silver_tread.obj')),
    xform=(.699,0,Z,0,0,0,1),collide=False,color=(.78,.80,.81),finish=Finish(roughness=.23,metallic=.65)))
# Support legs and floor complete the bench from side views.
for x in (-.23,.65):
    for y in (-.75,.75):
        scene.add(rss.slab(name=f'leg_{x}_{y}',half=(.025,.025,.35),at=(x,y,.35),color=(.12,.13,.14)))
scene.add(rss.slab(name='room_floor',half=(2,2,.025),at=(0,0,-.025),color=(.38,.39,.39)))
# Small tan elastic ring lying behind the blue channel.
c=np.array(on_table(743,439,Z+.00065))
pts=tuple(tuple(c+np.array([.010*math.cos(a),.007*math.sin(a),0])) for a in np.linspace(0,2*math.pi,32,endpoint=False))
scene.add(rss.rod(name='elastic_ring',nodes=pts,closed=True,radius=.00065,density=1000,
    young_modulus=1.5e6,poisson_ratio=.49,contact_penalty=8.e7,contact_gap=.00005,contact_threshold=.0001,
    friction_falloff=.0005,mu_cable=.49,color=(.48,.40,.19)))
free_names.append('elastic_ring')

scene.add(rss.slab(name='robot_pedestal',half=(.15,.35,.34),at=(-.53,0,.34),color=(.18,.19,.20)))
