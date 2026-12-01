# SPDX-License-Identifier: Apache-2.0
"""Initial state of caryx:EM1-0681: scoop rice with a mug into a saucepan.
The camera is the first calibrated Record3D camera, rigidly aligned to the table.
Only the cup is a free rigid tool. No routine is authored for this batch.
"""
from dataclasses import replace
from pathlib import Path
import json
import math
import numpy as np
from scipy.spatial.transform import Rotation
import robosimstudio as rss
from robosimstudio.specs import CellSpec, ShapeSpec
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from geometry import lathe, tube_loop, box_mesh, export, CompoundSpec, radial_boxes

ROOT=Path(__file__).parent
rss.register_cell(CellSpec(name='caryx_table',surface_z=.75,center=(0,0,0),half=(.45,.415,.02),ground_z=0,provenance='Metric scale assumed from 280 mm rice-bowl rim; custom glass dining table'))
# Larger capacity for the measured rice bed, retaining the granular solver.
PHYSICS=rss.GRANULAR_60HZ.with_backend('granular',rss.GRANULAR_60HZ.backend_for('granular').with_(max_active_cell_count=131072,max_leaf_node_count=8192))
scene=rss.Scene(cell='caryx_table',name='caryx__EM1-0681',physics=PHYSICS,render=replace(LAB,scenery='',key_intensity=1.6,ambient=(.85,.85,.85),quality='preview'))

# Hand-contact objects, in the work-surface frame (tabletop z=0).
BOWL=(-.12,-.14)
CUP=(-.0896,-.3431)
POT=(.059,-.2815)
CUP_YAW=-2.32
POT_YAW=1.37

# Black ceramic mug with a pale glazed interior and a genuine open loop handle.
outer=lathe([(0,0),(.033,0),(.037,.003),(.039,.012),(.045,.083),(.0505,.09),(.0505,.092)])
inner=lathe([(.0505,.092),(.048,.0925),(.0465,.088),(.040,.015),(.035,.010),(0,.010)])
handle=tube_loop((.059,0,.048),(.024,.031),tube=.0065,yaw=CUP_YAW)
cup_parts=export('cup', [('outer',outer,(.035,.038,.04),.27,0),('inner',inner,(.90,.89,.82),.22,0),('handle',handle,(.027,.029,.031),.24,0)])
cup_walls=radial_boxes(.039,.047,.008,.089,thick=.009,n=24)
# The cup's true loop also has ordinary rigid collision pieces.
handle_boxes=[]
for a in np.linspace(0,2*np.pi,16,endpoint=False):
    center=( (.059+.024*np.cos(a))*np.cos(CUP_YAW),(.059+.024*np.cos(a))*np.sin(CUP_YAW),.048+.031*np.sin(a))
    tangent=np.array([-.024*np.sin(a)*np.cos(CUP_YAW),-.024*np.sin(a)*np.sin(CUP_YAW),.031*np.cos(a)])
    tangent/=np.linalg.norm(tangent)
    rot,_=Rotation.align_vectors([tangent],[np.array([0,0,1])])
    handle_boxes.append(((.006,.006,.0075),center,tuple(rot.as_quat())))
cup=scene.add(CompoundSpec(name='cup',shape=ShapeSpec(kind='box',half_extents=(.026,.026,.001)),pose=(*CUP,.001),mass=.29,friction=.65,visual_parts=cup_parts,boxes=cup_walls+tuple(handle_boxes),cylinders=((.039,.004,(0,0,.004)),)))

# Static rice cooker insert: dark aluminium body, double rolled silver lip.
bowl_outer=lathe([(0,0),(.099,0),(.105,.006),(.110,.018),(.126,.095),(.131,.105),(.139,.111),(.140,.115),(.138,.118),(.132,.118)])
bowl_inner=lathe([(.132,.118),(.128,.112),(.125,.106),(.121,.095),(.103,.015),(.098,.011),(0,.011)])
bowl_parts=export('rice_bowl',[('outer',bowl_outer,(.28,.29,.29),.35,.65),('inner',bowl_inner,(.49,.50,.52),.29,.75)])
scene.add(CompoundSpec(name='rice_bowl',shape=ShapeSpec(kind='box',half_extents=(.035,.035,.001)),pose=(*BOWL,.001),static=True,visual_parts=bowl_parts))

# Saucepan: pale exterior, charcoal nonstick interior, thin silver edge and long handle.
pot_outer=lathe([(0,0),(.079,0),(.085,.004),(.089,.014),(.096,.071),(.097,.075),(.095,.077)])
pot_inner=lathe([(.095,.077),(.093,.076),(.091,.071),(.084,.014),(.078,.009),(0,.009)])
pot_rim=lathe([(.096,.075),(.097,.076),(.096,.0775),(.094,.0775),(.093,.076)])
# Handle tapers towards its end and has an open rectangular hanging hole.
parts_handle=[]
def hbox(half,center):
    c=(center[0]*np.cos(POT_YAW)-center[1]*np.sin(POT_YAW),center[0]*np.sin(POT_YAW)+center[1]*np.cos(POT_YAW),center[2]);return box_mesh(half,c,POT_YAW)
parts_handle.extend([hbox((.064,.012,.007),(.150,0,.067)),hbox((.015,.004,.007),(.229,.009,.067)),hbox((.015,.004,.007),(.229,-.009,.067)),hbox((.004,.009,.007),(.240,0,.067))])
import trimesh
pot_parts=export('saucepan',[('outer',pot_outer,(.40,.40,.38),.33,.40),('inner',pot_inner,(.070,.065,.065),.65,.03),('rim',pot_rim,(.56,.56,.55),.26,.8),('handle',trimesh.util.concatenate(parts_handle),(.43,.40,.37),.43,.05),('rivets',trimesh.load(ROOT/'assets'/'pot_rivets.obj'),(.42,.42,.42),.30,.7)])
scene.add(CompoundSpec(name='saucepan',shape=ShapeSpec(kind='box',half_extents=(.035,.035,.001)),pose=(*POT,.001),static=True,visual_parts=pot_parts))

# MPM walls are actual fixed slabs, hidden behind the curved vessel skins.
container_names=['cup']
def fixed_vessel(prefix,xy,r0,r1,z0,z1):
    floor=prefix+'_floor';container_names.append(floor)
    scene.add(rss.post(name=floor,radius=r0+.004,half_height=.006,at=(*xy,.007),visible=False))
    for i,(half,c,q) in enumerate(radial_boxes(r0,r1,z0,z1,thick=.009,n=24)):
        name=f'{prefix}_wall_{i:02d}';container_names.append(name)
        scene.add(rss.slab(name=name,half=half,at=(xy[0]+c[0],xy[1]+c[1],c[2],*q),visible=False))
fixed_vessel('rice_bowl',BOWL,.106,.128,.010,.113)
fixed_vessel('saucepan',POT,.087,.096,.010,.075)
# An initial frustum of rice, beneath the silver rim; all of it is live MPM matter.
rice_seed=lathe([(0,0),(.100,0),(.118,.082),(0,.082),(0,0)])
rice_seed.export(ROOT/'assets'/'rice_seed.obj')
rice=scene.add(rss.heap(name='rice',shape='mesh',asset=rss.AssetSpec(path=str(ROOT/'assets'/'rice_seed.obj')),at=(*BOWL,.014),material='rice',particle_spacing=.0025,settle_frames=35,containers=tuple(container_names),container_margin=.004,color=(.78,.68,.48),render='points'))

# Table and robot support. The operator's side lies beyond the wooden strip.
scene.add(rss.slab(name='glass_table',half=(.285,.415,.011),at=(.060,-.075,-.011),visible=False))
scene.add(rss.StaticSpec(name='glass_surface',asset=rss.AssetSpec(path=str(ROOT/'assets'/'glass_surface.obj')),collide=False,color=(.64,.67,.63),finish=Finish(roughness=.20)))
scene.add(rss.slab(name='wood_table_strip',half=(.16,.415,.018),at=(-.385,-.075,-.018),color=(1,1,1),finish=Finish(roughness=.43,texture=str(ROOT/'assets'/'oak_grain.png'),uv_scale=(2.2,1.1))))
# A narrow join across the oak panels, visible in the first frame.
scene.add(rss.slab(name='wood_join',half=(.16,.0007,.0005),at=(-.385,-.055,.0005),color=(.22,.13,.065)))
for i,(x,y) in enumerate([(-.46,-.42),(.28,-.42),(-.46,.27),(.28,.27)]):
    scene.add(rss.slab(name=f'table_leg_{i}',half=(.025,.025,.357),at=(x,y,-.393),color=(.37,.27,.17)))
scene.add(rss.slab(name='robot_mount',half=(.06,.365,.011),at=(-.49,-.075,.011),color=(.22,.23,.24)))
scene.add(rss.robot('yam_bimanual',at=(-.49,-.075,.022)))
# Orange upholstered dining bench beyond the table's far edge.
scene.add(rss.slab(name='orange_bench_seat',half=(.61,.26,.06),at=(.10,.72,-.32),color=(.58,.16,.035),finish=Finish(roughness=.55)))
scene.add(rss.slab(name='orange_bench_back',half=(.61,.055,.27),at=(.10,.99,-.04),color=(.60,.17,.037),finish=Finish(roughness=.55)))
for i,x in enumerate([-.20,.39]):
    scene.add(rss.slab(name=f'bench_cushion_{i}',half=(.285,.245,.025),at=(x,.71,-.235),color=(.64,.20,.045),finish=Finish(roughness=.5)))
scene.add(rss.slab(name='room_floor',half=(3,3,.025),at=(0,0,-.775),color=(.51,.46,.40)))
scene.add(rss.slab(name='room_wall',half=(3,.04,1.4),at=(0,1.35,.65),color=(.79,.77,.71)))
# Distant pale chair, visible as the phone pans right; approximated as rigid upholstery.
scene.add(rss.slab(name='chair_seat',half=(.23,.22,.04),at=(.70,.03,-.29),color=(.38,.37,.32),finish=Finish(roughness=.8)))
scene.add(rss.slab(name='chair_back',half=(.05,.23,.23),at=(.94,.03,-.06),color=(.38,.37,.32),finish=Finish(roughness=.8)))

# Preserve the calibrated phone intrinsics, including the principal point and roll.
cal=json.loads((ROOT/'assets'/'calibration.json').read_text())
camera_data=json.loads((ROOT/'ref'/'camera.json').read_text())
K=np.array(camera_data['K_rgb']);eye=np.array(cal['eye']);eye[2]+=.75
scene.add(rss.CameraSpec(name='phone',width=720,height=960,fx=K[0,0]/2,fy=K[1,1]/2,cx=K[0,2]/2,cy=K[1,2]/2,xform=(*eye,*cal['quaternion'])))
scene.add(rss.CameraSpec(name='side',width=960,height=720,eye=(.65,-1.25,1.14),look_at=(-.05,-.20,.80)))
