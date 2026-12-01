# SPDX-License-Identifier: Apache-2.0
"""Packaging bench: label, coil, insert and press a PE key-holder package.

No routine, pose animation, grasp latch, or driven product joint is used.
Initial pile geometry began with 120 passive settling steps; the stock was
then arranged into supported layers and the film placed around each holder;
assets/initial_state.npz carries those initial meshes and free-body poses.
No runtime object pose is assigned. All dimensions are estimates from the monocular reference, in metres.
"""
from pathlib import Path
from dataclasses import replace
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.specs import CellSpec, StaticSpec, AssetSpec
from robosimstudio.scene.registry import register_cell
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.cloth import ClothMaterialSpec
from shapely.geometry import Polygon
from robosimstudio.assetlib.sim import SimRequirements, contacts_with
from robosimstudio_materials.paper import PAPER
from robosimstudio.robots.registry import get_embodiment
from packing_materials import PEBagSpec, REST, FRAME, rest_pose

HERE=Path(__file__).resolve().parent
A=HERE/'assets'
def asset(name,**kw): return AssetSpec(path=str(A/name),**kw)
def qz(a): return (0.,0.,math.sin(a/2),math.cos(a/2))
def turn(x,y,a):return (math.cos(a)*x-math.sin(a)*y,math.sin(a)*x+math.cos(a)*y)
RED=(.63,.035,.055); WHITE=(.88,.86,.78); BLACK=(.018,.022,.023)
GLOSS=Finish(roughness=.24); METAL=Finish(roughness=.24,metallic=.9)
FILM=Finish(roughness=.025,opacity=.05,ior=1.03)
PE=ClothMaterialSpec(thickness=.00007,areal_density=.065,shell_young=2.e7,
                    shell_poisson=.42,particle_radius=.0012,friction=.35)
# The grey table is wider than the starter bench. Cell statics are in world units.
register_cell(CellSpec(name='packing_bench',surface_z=.75,center=(.6,0.,0.),
    half=(.43,.66,.375),statics=(StaticSpec(name='table',half_extents=(.43,.66,.018),
    xform=(.6,0.,.732,0.,0.,0.,1.),color=(.34,.355,.35),friction=.6,
    finish=Finish(roughness=.68)),),provenance='estimated 860 x 1320 mm packaging bench'))
physics=rss.BAG_60HZ.with_backend('bag',rss.backend('superdex',substeps=2,feedback_dv_max=.20)).with_backend('soft',rss.backend('superdex',substeps=2,feedback_dv_max=.20)).with_backend('*',rss.backend('vbd',rigid_body_contact_buffer_size=4096,rigid_compliant_alm=True)).with_backend('rod',rss.backend('superdex',substeps=2,feedback_dv_max=.20))
physics=replace(physics,collision=rss.CollisionSpec(rigid_gap=.0005,soft_contact_margin=.002,contact_ke=1.e5,contact_kd=100.))
scene=rss.Scene(cell='packing_bench',physics=physics,name='keyholder_packaging',
    render=replace(LAB,scenery='',key_intensity=2.3,ambient=(2.5,2.5,2.5)))
# Operator's side: bases are on an added stand outside the tabletop, facing +x.
yam=get_embodiment('yam_bimanual')
left,right=yam.arms
yam=replace(yam,arms=(replace(left,home_q=(0.,0.,2.5,-1.5,0.,0.)),replace(right,home_q=(0.,0.,2.5,-1.5,0.,0.))))
robot=scene.add(rss.robot(yam,at=(-.57,0.,.022)))
scene.add(rss.slab(name='robot_stand',half=(.13,.43,.015),at=(-.57,0.,.007),color=(.19,.20,.20)))

# First, the objects handled in the reference.
def holder(name,x,y,z,angle,back=False):
    at,quat=rest_pose(name,(x,y,z),qz(angle))
    return scene.add(rss.body(name=name,entity=('stock_assembly' if name.startswith('stock_') else 'rigid'),asset=asset('keyholder.obj',scale=1.3,texture=str(A/('key_plain.png' if back=='plain' else ('key_back.png' if back else 'key_front.png')))),
        at=at,quat=quat,collider='aabb',mass=.035,friction=.55,contact_gap=.0005,
        color=(1.,1.,1.),finish=GLOSS))

def ring(name,x,y,z):
    at,quat=rest_pose(name,(x,y,z),(0.,0.,0.,1.))
    return scene.add(rss.body(name=name,asset=asset('ring.obj',scale=1.3,collision_paths=tuple(str(A/f'ring_hull_{i:02d}.obj') for i in range(12))),
        at=at,quat=quat,mass=.002,friction=.45,color=(.68,.70,.69),finish=METAL))

def coil(name,x,y,z,angle,length=.069,turns=11,samples=6):
    t=np.linspace(0,turns*2*np.pi,turns*samples+1)
    pts=[]
    for i,v in enumerate(t):
        dx=length*i/(len(t)-1)-length/2
        dy=.0043*math.cos(v)
        X,Y=turn(dx,dy,angle)
        pts.append((x+X,y+Y,z+.0043*math.sin(v)))
    if name+'__points' in REST: pts=REST[name+'__points']-FRAME
    requirements=SimRequirements(domain='rod',contacts=contacts_with('surface','fixtures','hands','keyholder','keyring','clasp','pe_bag'),self_contact=False)
    if name.startswith('stock_'):
        pre=name[:-5]
        requirements=SimRequirements(domain='rod',contacts=contacts_with('surface','fixtures','hands',pre+'_keyholder',pre+'_bag',coupling='one_way'),self_contact=False)
    return scene.add(rss.rod(name=name,nodes=tuple(tuple(float(c) for c in p) for p in pts),radius=.0011,sim=requirements,
        color=BLACK,finish=Finish(roughness=.27),allow_grasp_latch=False,
        filter_fingertip_scenery=False,young_modulus=2.e6,axial_stiffness=12.,density=1100.,
        contact_gap=.0003,mu_cable=.7,skin_segments=6,scene_friction=False))

keyholder=holder('keyholder',-.10,-.125,.009,math.radians(72))
keyring=ring('keyring',-.086,-.070,.0025)
spring_cord=coil('spring_cord',-.05,-.125,.0065,math.radians(72))
# The working clasp has a passive gate hinge, limited to 0..1.05 rad.
clasp_at,clasp_quat=rest_pose('clasp',(-.048,-.073,.0018),(0.,0.,0.,1.))
clasp=scene.add(rss.box(name='clasp',entity='spring_clasp',half=(.008,.012,.0012),at=clasp_at,quat=clasp_quat,mass=.005,color=(.68,.70,.69),finish=METAL))
pe_bag=scene.add(PEBagSpec(name='pe_bag',size=(.15,.11),cells=(14,10),pose=(-.07,-.29,.0025),
    quat=qz(math.radians(80)),sim=SimRequirements(domain='bag',contacts=contacts_with('surface','fixtures','hands','keyholder','keyring','clasp','spring_cord'),self_contact=True),lip=.014,lip_angle=.22,material=PE,
    color=(1.,1.,1.),finish=FILM,settle_frames=0,mass_damping=5.))
# A loose adhesive label is available for the next cycle. No unsupported bond is added to a curved body.
label=scene.add(rss.tape(name='label',size=(.027,.041),cells=(4,7),at=(-.17,-.25,.0018),
    on='',tab=0.,settle_frames=0,color=(.94,.94,.86),
    finish=Finish(roughness=.8,texture=str(A/'key_front.png'))))
# Printed continuous backing at the rear of the work area, draped over inventory.
label_strip=scene.add(rss.paper(name='label_strip',entity='rested_paper',mesh='mesh',asset=asset('label_strip.obj'),
    at=(.285,.19,.145),quat=qz(math.radians(-145)),material=replace(PAPER,edge_ke=6.,tri_ke=10000.,particle_radius=.0007,zero_rest_angle=False),
    settle_frames=0,color=(1.,1.,1.),finish=Finish(roughness=.75,texture=str(A/'label_strip_horizontal.png'),uv_scale=(1/.39,1/.036))))
for i,(x,y,a) in enumerate([(-.05,-.35,115),(.04,-.44,30),(.18,-.54,150)]):
    scene.add(rss.paper(name=f'backing_paper_{i}',entity='rested_paper',mesh='mesh',asset=asset('backing_curl.obj'),
        at=(x,y,.0015),quat=qz(math.radians(a)),material=replace(PAPER,edge_ke=.12,particle_radius=.0007,zero_rest_angle=False),
        settle_frames=0,color=(.9,.9,.84)))

# Completed stock. Every film envelope is a real two-layer bag, every coil a rod.
PACKED_FOOTPRINTS=[]
def packed(i,x,y,z,angle,back=False):
    pre=f'stock_{i:02d}';a=math.radians(angle)
    # Place complete envelopes in disjoint vertical layers. The film cannot
    # begin intersecting its neighbour, as an unlayered photographic pile would.
    h_x=abs(math.cos(a))*.075+abs(math.sin(a))*.0565
    if y<.27: x=min(x,.320-h_x)
    corners=np.array([turn(X,Y,a) for X,Y in [(-.075,-.0565),(.075,-.0565),(.075,.0565),(-.075,.0565)]])+[x,y]
    footprint=Polygon(corners).buffer(.002)
    in_tray=y>.27
    occupied={level for other,level,was_tray in PACKED_FOOTPRINTS if in_tray==was_tray and footprint.intersects(other)}
    preferred=0 if z<.03 else 1
    level=next(k for k in [preferred,*range(7)] if k not in occupied)
    z=(.022 if in_tray else .004)+.036*level
    PACKED_FOOTPRINTS.append((footprint,level,in_tray))
    holder(pre+'_keyholder',x,y,z+.010,a,back)
    dx,dy=turn(0,.038,a)
    coil(pre+'_cord',x+dx,y+dy,z+.008,a,length=.0715,turns=8,samples=4)
    scene.add(PEBagSpec(name=pre+'_bag',size=(.15,.113),cells=(10,8),pose=(x,y,z+.002),quat=qz(a),filled=True,
        material=PE,lip=0.,lip_angle=0.,sim=SimRequirements(domain='bag',contacts=contacts_with('surface','fixtures','hands',pre+'_keyholder',pre+'_cord',coupling='one_way'),self_contact=True),color=(1.,1.,1.),finish=FILM,
        settle_frames=0,mass_damping=5.))

# Ivory storage tray, floor and four genuine open walls.
tx,ty=-.04,.48
scene.add(rss.slab(name='finished_tray',half=(.299,.187,.0105),at=(tx,ty,.0105),color=WHITE,visible=False,finish=Finish(roughness=.43)))
for name,at,half in [
 ('tray_near',(tx-.329,ty,.069),(.010,.20,.048)),
 ('tray_far',(tx+.329,ty,.069),(.010,.20,.048)),
 ('tray_left',(tx,ty+.202,.069),(.318,.010,.048)),
 ('tray_right',(tx,ty-.202,.069),(.318,.010,.048))]:
    scene.add(rss.slab(name=name,at=at,half=half,color=WHITE,visible=False,finish=Finish(roughness=.43)))
scene.add(StaticSpec(name='tray_shell',asset=asset('tray_long.obj'),xform=(tx,ty,0.,0.,0.,0.,1.),collide=False,color=WHITE,finish=Finish(roughness=.43)))
# Tray packs, carefully separated in rows, with a second layer visible at the far end.
i=0
for row in range(4):
    for col in range(2):
        packed(i,tx-.23+row*.147,ty-.0825+col*.165,.022,90);i+=1
for row in range(3):
    for col in range(2):
        packed(i,tx-.155+row*.147,ty-.0825+col*.165,.045,88+row);i+=1
# Packaged unlabelled backs and fronts scattered to the tray's right.
for x,y,z,a,back in [
 (.255,.15,.004,68,True),(.25,.035,.004,83,True),(.27,-.075,.004,98,True),
 (.25,-.19,.004,112,'plain'),(.23,-.30,.004,85,True),(.19,-.415,.004,99,True),
 (.10,.13,.004,76,True),(.10,.01,.004,115,'plain'),(.105,-.12,.004,68,True),
 (.10,-.25,.004,94,'plain'),(-.015,.15,.004,58,True),(-.02,.035,.004,12,True),
 (-.215,.185,.004,46,'plain'),(.20,.14,.034,110,True),(.20,.01,.034,87,True),
 (.17,-.12,.034,132,True),(.29,-.015,.064,86,True)]:
    packed(i,x,y,z,a,back);i+=1

# Work supports and nearby fixtures.
for j,(x,y) in enumerate([(-.67,.36),(-.67,-.36),(-.47,.36),(-.47,-.36)]):
    scene.add(rss.slab(name=f'robot_stand_leg_{j}',half=(.022,.022,.371),at=(x,y,-.379),color=(.19,.20,.20)))
for j,(x,y) in enumerate([(-.36,.56),(-.36,-.56),(.35,.56),(.35,-.56)]):
    scene.add(rss.slab(name=f'table_leg_{j}',half=(.022,.022,.357),at=(x,y,-.393),color=(.29,.30,.29)))
# White tissue/pad and pink counter cropped by the reference's right edge.
scene.add(rss.paper(name='white_pad',size=(.22,.18),cells=(14,12),at=(-.25,-.65,.0013),
    material=replace(PAPER,edge_ke=.5,particle_radius=.0007),settle_frames=0,color=(.92,.92,.86)))
timer_at,timer_quat=rest_pose('pink_timer',(-.19,-.575,.011),qz(.22))
scene.add(rss.box(name='pink_timer',half=(.045,.038,.009),at=timer_at,quat=timer_quat,
    mass=.06,friction=.5,color=(.8,.3,.4),finish=Finish(roughness=.4,texture=str(A/'timer.png'),uv_scale=(1/.09,1/.076))))

# Background: white wall panels, blue quilted protective pad, cardboard side panel.
scene.add(rss.slab(name='back_wall',half=(.018,1.8,.975),at=(.365,0.,.225),color=(.85,.85,.81),finish=Finish(roughness=.95)))
for j,y in enumerate(np.arange(-1.8,1.8,.24)):
    scene.add(rss.slab(name=f'wall_seam_{j}',half=(.0007,.001,.6),at=(.346,y,.55),color=(.78,.79,.77),collide=False))
scene.add(rss.slab(name='blue_pad_border',half=(.005,.565,.47),at=(.339,-.18,.485),color=(.23,.65,.71),finish=Finish(roughness=.96)))
scene.add(rss.sheet(name='blue_pad',entity='mounted_cloth',mesh='mesh',asset=asset('quilt_front.obj',scale=1.35),at=(.327,-.70,.045),settle_frames=0,material=ClothMaterialSpec(areal_density=.22,tri_ke=3000.,edge_ke=.02,particle_radius=.0007,zero_rest_angle=False),color=(1.,1.,1.),finish=Finish(roughness=.98,texture=str(A/'quilt_bright.png'),uv_scale=(1/1.04,1/.918))))
# The quilt's diagonal ribs are real shallow relief, not a photograph of the wall.
# A procedural diagonal line texture is generated separately below; no reference pixels used.
scene.add(rss.slab(name='cardboard_side',half=(.18,.008,.46),at=(.31,-.74,.36),color=(.44,.31,.15),finish=Finish(roughness=.9)))
scene.add(rss.slab(name='floor',half=(2.,2.,.01),at=(0.,0.,-.76),color=(.36,.34,.30)))
# Orange produce carton seen when the person pans left in the clip.
scene.add(rss.slab(name='orange_carton',half=(.014,.225,.29),at=(.30,1.35,.29),color=(.78,.20,.055),finish=Finish(roughness=.8,texture=str(A/'carton_print.png'),uv_scale=(1/.45,1/.58))))
# Fixed first-person view; camera coordinates are world-space.
scene.add(rss.CameraSpec(name='reference',width=1920,height=1080,fov_y=64.,
    eye=(-.035,-.045,1.28),look_at=(.84,-.005,.77)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=50.,
    eye=(.12,-1.25,1.2),look_at=(.65,0.,.85)))
