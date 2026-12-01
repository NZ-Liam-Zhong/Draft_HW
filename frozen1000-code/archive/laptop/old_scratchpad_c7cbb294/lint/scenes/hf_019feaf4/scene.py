"""Phone-case assembly workstation reconstructed from the 22-second reference.
All phone cases and liners are free rigid bodies. No task routine is bound.
"""
from dataclasses import replace
import math
from pathlib import Path
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio.specs.physics import backend, SimRequirements, ContactRule, contacts_with
from geometry import make_case, proxies

ROOT=Path(__file__).resolve().parent
scene=rss.Scene(cell='void',name='phone_case_assembly',physics=replace(rss.MUJOCO_500HZ, use_cuda_graph=False, backends=(('bag',backend('superdex',substeps=2,feedback='off',linear_solver='cg',preconditioner='block_jacobi',linear_iterations=200,mirror_threshold=.001,mirror_smoothing=.0003)),('cloth',backend('superdex',substeps=2,feedback='off',linear_solver='cg',preconditioner='block_jacobi',linear_iterations=200,mirror_threshold=.0001,mirror_smoothing=.0001)),('rod',backend('superdex',substeps=2,feedback='off',linear_solver='cg',preconditioner='block_jacobi',linear_iterations=200)),('*',backend('mujoco', nconmax=4096, njmax=16384, iterations=80, enable_multiccd=True, use_mujoco_cpu=True)))),render=replace(LAB,scenery='',key_intensity=1.25,ambient=(1.1,1.1,1.1)))
# The void cell's work frame is the floor; bench top is 750 mm high.
# The thin cloth mat has no force feedback into the rigid cases. Each case is free.
TOP=.75
SEAT=TOP
scene.add(rss.slab(name='worktable',half=(.925,.39,.018),at=(-.105,.015,TOP-.018),color=(.88,.87,.82)))
mat_material=rss.ClothMaterialSpec(shell='membrane',thickness=.0003,areal_density=.18,particle_radius=.00015,shell_young=2.0e7,shell_poisson=.35,friction=.65)
scene.add(rss.sheet(name='assembly_mat',size=(1.40,.69),cells=(48,24),at=(-.98,-.34,TOP+.0003),material=mat_material,sim=SimRequirements(domain='cloth',contacts=(ContactRule(with_='worktable',coupling='one_way'),ContactRule(with_='objects',coupling='off'))),settle_frames=90,color=(1,1,1),finish=Finish(roughness=.72,texture=str(ROOT/'assets/golden_weave_fine.png'),uv_scale=(1/1.4,1/.69))))
# The person stood at the near side; YAM is mounted behind the close edge.
scene.add(rss.slab(name='robot_pedestal',half=(.38,.18,.35),at=(0,-.50,.35),color=(.25,.27,.29)))
scene.add(rss.robot('yam_bimanual',at=(0,-.50,.70,0,0,math.sin(math.pi/4),math.cos(math.pi/4))))

cam=rss.CameraSpec(name='phone',width=1920,height=1080,fx=724.9035034179688,fy=713.6363326910165,cx=960,cy=540,fov_y=74.22870628444026,eye=(.19623389,-.16548095,1.34568609),look_at=(-.09736499,.44983709,.61412378),up=(-.09002686,.74409007,.66198575))
scene.add(cam)
FREE=[]
CASE_POSITIONS={}
COLORS={'clear':(.84,.86,.84),'purple':(.60,.40,.70),'pink':(.78,.43,.47),'grey':(.28,.30,.31),'black':(.005,.007,.009)}
def case(name,x,y,z,yaw=0,color='clear',kind='shell',quat=None):
    finish=Finish(roughness=.32,opacity=.40,ior=1.46) if color=='clear' else Finish(roughness=.48)
    q=quat if quat is not None else (0,0,math.sin(yaw/2),math.cos(yaw/2))
    ref=scene.add(rss.body(name=name,asset=rss.AssetSpec(path=str(make_case(kind)),collision_paths=proxies(kind)),at=(x,y,z),quat=q,mass=.025 if kind=='liner' else .032,friction=.8,contact_gap=.00015,color=COLORS[color],finish=finish))
    FREE.append(name);CASE_POSITIONS[name]=(x,y,z)
    return ref

# Separated next set at the front, ready for bimanual insertion.
case('target_frame',.158,-.035,SEAT+.0001,color='clear')
case('target_liner',.327,.231,SEAT+.0021,yaw=.28,color='black',kind='liner')
# The next liner starts apart; align the camera openings and seat it above
# the shell's 1.5 mm back, leaving 0.2 mm contact clearance.
scene.add(rss.snap('target_liner_snap', 'target_frame', 'target_liner',
                   break_force=15.0, state='separate',
                   mated=(0, 0, .0017, 0, 0, 0, 1)))
# Transparent receiving stack in front of the purple stock.
for i in range(4):
    case(f'front_clear_{i}',.070-i*.006,-.073+i*.004,SEAT+.0001+i*.00998,yaw=-.045*i)
# Clear and purple stock: several supported piles, with the visible fanned yaw.
for j,(x,y,ang,n) in enumerate([(-.56,-.17,.12,7),(-.56,.025,-.12,8),(-.61,.22,.20,5),(-.39,-.14,-.12,5),(-.37,.07,.1,6)]):
    for i in range(n):
        case(f'clear_{j}_{i}',x+i*(.005 if j<3 else .002),y+i*.004,SEAT+i*.00998,yaw=ang+.030*i+(math.pi if (i+j)%3==1 else 0))
for j,(x,y,ang,n) in enumerate([(-.165,-.18,-.20,8),(-.15,.025,.18,9),(-.14,.215,-.12,6),(-.88,-.08,-.1,4)]):
    for i in range(n):
        dx,dy,da=[(.003,.006,-.035),(-.0075,.005,.025),(-.002,.005,.035),(.001,-.0006,-.01)][j]
        case(f'purple_{j}_{i}',x+i*dx,y+i*dy,SEAT+i*.00998,yaw=ang+i*da+(math.pi if j==0 else 0),color=('pink' if j==3 else 'purple'))
for i in range(6):
    case(f'pink_{i}',-.90,.14,SEAT+i*.00998,yaw=-.35+.012*i,color='pink')
# The grey row stands on its bottom edge, turned slightly toward the camera.
from scipy.spatial.transform import Rotation
row_q=tuple((Rotation.from_euler('z',-.35)*Rotation.from_quat((.5,.5,.5,.5))).as_quat())
row_dx,row_dy=.013*math.cos(.35),-.013*math.sin(.35)
for i in range(11):
    x,y=-.045+i*row_dx,.20+i*row_dy
    case(f'grey_{i}',x,y,SEAT+.0835,color='grey',quat=row_q)
    # Already assembled stock has independent black back plates inside the grey shells.
    case(f'assembled_liner_{i}',x+.0017*math.cos(.35),y-.0017*math.sin(.35),SEAT+.0820,color='black',kind='liner',quat=row_q)
    scene.add(rss.snap(f'assembled_liner_snap_{i}', f'grey_{i}',
                       f'assembled_liner_{i}', break_force=15.0))
# Black back plates to the right.
for j,(x,y,ang) in enumerate([(.215,.245,.10),(.327,.231,.28),(.27,-.22,-.15),(.34,-.025,.20)]):
    for i in range(1 if j==1 else 2):
        case(f'black_{j}_{i}',x,y,SEAT+.0001+i*.0025,yaw=ang,color='black',kind='liner')

# White plaster walls and a small warm wooden window at the upper right.
scene.add(rss.slab(name='back_wall',half=(2,.018,1.0),at=(0,.445,1.2),color=(.67,.74,.77),finish=Finish(roughness=.95,texture='room_plaster')))
scene.add(rss.slab(name='left_wall',half=(.018,.60,1.0),at=(-1.08,-.15,1.2),color=(.71,.74,.74),finish=Finish(roughness=.95)))
scene.add(rss.slab(name='floor',half=(2,2,.025),at=(0,0,-.025),color=(.48,.46,.43)))
# A wooden-framed panel is visible at the extreme right of the capture.
scene.add(rss.slab(name='window_wood',half=(.19,.007,.24),at=(.84,.417,1.08),color=(.43,.25,.075),finish=Finish(roughness=.4,texture='room_oak')))
scene.add(rss.slab(name='window_inset',half=(.165,.004,.214),at=(.84,.407,1.08),color=(.55,.35,.12),finish=Finish(roughness=.38)))
# Table structure below the camera's first-frame view.
for i,(x,y) in enumerate([(-.91,-.29),(.68,-.29),(-.91,.31),(.68,.31)]):
    scene.add(rss.slab(name=f'table_leg_{i}',half=(.022,.022,(TOP-.036)/2),at=(x,y,(TOP-.036)/2),color=(.64,.66,.64)))

# Desk fan: stationary housing, protective wire cage, blades and purple bezel.
fan_q=tuple(Rotation.from_euler('yx',[math.radians(20),math.radians(31)]).as_quat())
fan_at=(.568,.064,TOP+.085)
scene.add(rss.slab(name='fan_base',half=(.040,.045,.009),at=(.568,.064,TOP+.009),color=(.035,.037,.04),finish=Finish(roughness=.4)))
scene.add(rss.post(name='fan_neck',radius=.012,half_height=.032,at=(.568,.072,TOP+.044),color=(.055,.06,.065)))
for name,asset,col in [('fan_housing','fan_black.obj',(.015,.019,.022)),('fan_bezel','fan_purple.obj',(.24,.025,.33))]:
    scene.add(rss.body(name=name,asset=rss.AssetSpec(path=str(ROOT/'assets'/asset),collision_path=str(ROOT/'assets'/('fan_contact.obj' if name=='fan_housing' else 'fan_bezel_contact.obj')),scale=.82),at=fan_at,quat=fan_q,static=True,color=col,finish=Finish(roughness=.35)))
# The closed black desk folio is a rigid fixture; no opening is visible.
scene.add(rss.slab(name='binder_pages',half=(.077,.09,.006),at=(.553,.2715,TOP+.006),color=(.73,.70,.59)))
scene.add(rss.slab(name='black_binder',half=(.081,.094,.002),at=(.553,.2715,TOP+.014),color=(.012,.014,.016),finish=Finish(roughness=.8)))
# Power strip and visible socket wells, on the near right of the bench.
scene.add(rss.slab(name='power_strip',half=(.032,.105,.010),at=(.425,-.04,TOP+.010),color=(.84,.84,.79),finish=Finish(roughness=.5)))
for j in range(3):
    for k,dx in enumerate([-.007,.007]):
        scene.add(rss.slab(name=f'socket_{j}_{k}',half=(.002,.007,.0008),at=(.425+dx,-.105+j*.063,TOP+.0208),color=(.04,.045,.047)))

# A front-facing completed case gives the receiving stack its visible black face.
front_q=tuple(Rotation.from_euler('x',math.pi/2).as_quat())
case('finished_stack',.1739,.1359,SEAT+.0835,color='grey',quat=front_q)
case('finished_stack_liner',.1739,.1342,SEAT+.0820,color='black',kind='liner',quat=front_q)
scene.add(rss.snap('finished_stack_liner_snap', 'finished_stack',
                   'finished_stack_liner', break_force=15.0))

# Thin plastic packing pouches. They settle on the bench and local stock; no pins.
# Distant stock is excluded from passive-film mirrors to keep construction tractable.
BAG_SUPPORT_NAMES=[n for n in CASE_POSITIONS if n.startswith(('clear_','pink_','purple_3_'))]
BAG_SUPPORT_NAMES += [f'white_bag_stock_{i}' for i in range(5)] + [f'right_bag_stock_{i}' for i in range(4)]
film=rss.ClothMaterialSpec(shell='membrane',thickness=.00025,areal_density=.055,particle_radius=.004,shell_young=2.0e7,shell_poisson=.35,friction=.65)
for name,xy,size,zz,color,opacity in [
    ('red_packing_bag',(-.50,.21),(.22,.23),TOP+.105,(.60,.012,.018),.93),
    ('clear_packing_bag',(-.86,.33),(.18,.16),TOP+.09,(.86,.87,.83),.32),
    ('right_packing_bag',(.70,.29),(.19,.13),TOP+.06,(.89,.88,.80),.36),
]:
    scene.add(rss.bag(name=name,size=size,cells=(round(size[0]/.01),round(size[1]/.01)),at=(*xy,zz),quat=(0,0,-math.sin(math.pi/4),math.cos(math.pi/4)),material=film,sim=SimRequirements(domain='bag',self_contact=True,contacts=contacts_with('surface','fixtures',*BAG_SUPPORT_NAMES,coupling='one_way')),lip=.035,lip_angle=1.3,mass_damping=15.0,friction_falloff=.001,settle_frames=120,color=color,finish=Finish(roughness=.38,opacity=opacity,ior=1.45)))
    FREE.append(name)
FREE.append('assembly_mat')

# Loose electrical leads use the shipped deformable cable material.
from scipy.interpolate import CubicSpline
for name,control,color,radius in [
 ('white_power_cable',[(.425,-.16),(.52,-.20),(.66,-.15),(.65,-.02),(.62,.08),(.62,.17)],(.84,.85,.81),.0025),
 ('black_power_cable',[(.62,-.08),(.73,-.20),(.76,.05),(.72,.22)],(.014,.016,.018),.0020),
]:
    points=np.asarray(control); t=np.arange(len(points)); tt=np.linspace(0,len(points)-1,36)
    curve=CubicSpline(t,points,axis=0)(tt)
    nodes=tuple((float(x),float(y),TOP+radius+.0003) for x,y in curve)
    scene.add(rss.rod(name=name,nodes=nodes,radius=radius,sim=SimRequirements(domain='rod',contacts=contacts_with('surface','fixtures','fan_housing','fan_bezel',coupling='one_way')),density=1100,young_modulus=1.5e7,stiffness_damping=.004,contact_penalty=1.0e10,contact_threshold=.0005,mu_base=.8,mu_surface=.7,mu_cable=.7,mu_gripper=.8,surface_labels=('worktable',),color=color,skin=True))
    FREE.append(name)

# Occluded stock inside the packing pouches gives them physical volume.
for prefix,x,y,n in [('white_bag_stock',-.86,.33,5),('right_bag_stock',.70,.29,4)]:
    for i in range(n):
        case(f'{prefix}_{i}',x,y,SEAT+i*.00998,color='clear')
