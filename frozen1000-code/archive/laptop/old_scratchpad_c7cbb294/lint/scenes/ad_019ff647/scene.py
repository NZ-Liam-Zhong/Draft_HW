"""Phone-view clothing hangtag sorting bench. No scripted motion or grasp attachment."""
import json
import math
from pathlib import Path
from dataclasses import replace
import numpy as np
from scipy.spatial.transform import Rotation
import robosimstudio as rss
from robosimstudio.scene.registry import register_cell
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.paper import CARDBOARD

ROOT = Path(__file__).parent
# Scale from a 60 x 110 mm unobscured tag; camera intrinsics are measured.
K = np.array(json.loads((ROOT/'ref/camera.json').read_text())['K_rgb'])
R = np.array([[0.982566, -0.114377, 0.146544], [0.053686,0.942319,0.330384], [0.177992,0.316532,-0.931733]])
# Recompute the orthogonal basis from the saved calibration, not rounded numbers.
cal = json.loads((ROOT/'assets/calibration_desk.json').read_text())
R = np.array(cal['R'])
SHIFT = np.array([0., 0., .75])
EYE = np.array(cal['eye']) + SHIFT

def plane(u,v,z=.0):
    d=R.T@np.linalg.solve(K,[u,v,1.])
    return EYE + d*((.75+z-EYE[2])/d[2]) - np.array([0,0,.75])

register_cell(rss.CellSpec(name='tag_sorting_desk',surface_z=.75,center=(0,0,0),half=(.59,.248,.375),provenance='Phone clip; 60 x 110 mm tag scale assumed.'))
physics = rss.GENERIC.with_backend('*',rss.backend('vbd',iterations=10,rigid_body_contact_buffer_size=512,particle_self_contact_radius=.00045,particle_self_contact_margin=.0006)).with_backend('rod',rss.backend('superdex',substeps=2))
scene = rss.Scene(cell='tag_sorting_desk',name='clothing_tag_sorting',physics=physics,render=replace(LAB,scenery='',key_intensity=1.4,ambient=(1.,1.,1.),quality='preview'))
# The robot replaces the operator, mounted behind the near table edge, facing +y.
scene.add(rss.robot('yam_bimanual',at=(.04,-.36,.022,0,0,math.sqrt(.5),math.sqrt(.5))))
scene.add(rss.slab(name='robot_mount',half=(.40,.08,.028),at=(.04,-.36,-.006),color=(.18,.19,.19),finish=Finish(roughness=.5,metallic=.5)))
# Work surface center shifted toward the right to include the cropped desk extent.
scene.add(rss.slab(name='desktop',half=(.59,.248,.015),at=(.24,.0152,-.015),color=(1,1,1),friction=.5,finish=Finish(roughness=.72,texture=str(ROOT/'assets/ash_laminate.png'),uv_scale=(1.2,2.0))))
# Thin individual paper sheets, freely deformable and unpinned.
card = replace(CARDBOARD,particle_radius=.00045,friction=.45,edge_ke=80.,edge_kd=.005,contact_ke=2.e4,contact_kd=.1)
FREE=[]
def tag(name,u,v,angle=0,z=.001,style='front',size=(.060,.110)):
    c=plane(u,v,z)
    a=math.radians(angle)
    # Card local x is short width; local y is its length.
    q=(0,0,math.sin(a/2),math.cos(a/2))
    off=np.array([math.cos(a)*size[0]/2-math.sin(a)*size[1]/2,math.sin(a)*size[0]/2+math.cos(a)*size[1]/2,0])
    at=c-off
    scene.add(rss.paper(name=name,size=size,cells=(4,8),at=tuple(at),quat=q,material=card,settle_frames=0,settle_substeps=16,color=(1,1,1),finish=Finish(roughness=.9,texture=str(ROOT/f'assets/tag_{style}.png'),uv_scale=(1/size[1],-1/size[0]),uv_offset=(0,1))))
    FREE.append(name)

# Four sorted groups; layer offsets reveal each sheet's edge.
rng=np.random.default_rng(157)
for stack,(u,v,style) in enumerate([(750,720,'front'),(925,715,'back'),(1100,720,'back'),(1260,720,'front')],1):
    for j in range(7):
        # Keep the top of stack 1 clear of the lower sheet's contact skin.
        # Its former 0.45 mm gap overlapped the two 0.45 mm contact radii.
        clearance = .0005 if stack == 1 and j == 6 else 0.
        tag(f'stack_{stack}_tag_{j+1:02}',u+float(rng.uniform(-9,9)),v+float(rng.uniform(-10,10)),float(rng.uniform(-3,3)),.0005+j*.00045+clearance,style)
# Loose source pile, each sheet separately represented.
for j in range(28):
    group,layer=divmod(j,7)
    u,v,angle=[(865,210,30),(1145,200,-30),(865,435,18),(1160,430,-18)][group]
    style=['front','back','front','black','back'][j%5]
    tag(f'unsorted_tag_{j+1:02}',u+float(rng.uniform(-.5,.5)),v+float(rng.uniform(-.5,.5)),angle,.0005+layer*.00045,style)
# Distinct next tags to sort. The first tag is supported instead of suspended in human fingers.
tag('tag_plastic',450,780,0,.0005,'back')
tag('tag_barcode',1450,425,0,.001,'back')
tag('tag_printed',685,325,0,.001,'front',(.058,.095))
tag('fashion_tag',1480,175,0,.001,'fashion',(.065,.081))
# Removable plastic pieces are separate dynamic rigid bodies, initially loose on their tag.
p=plane(450,765,.0012)
scene.add(rss.box(name='plastic_piece',half=(.012,.033,.0006),at=tuple(p),mass=.0015,friction=.7,contact_gap=.0001,ke=20000.,kd=.1,color=(.9,.91,.86),finish=Finish(roughness=.25,opacity=.55,ior=1.47)))
FREE.append('plastic_piece')
p=plane(1450,425,.0012)
scene.add(rss.box(name='barcode_piece',half=(.011,.029,.0006),at=tuple(p),mass=.0015,friction=.7,contact_gap=.0001,ke=20000.,kd=.1,color=(1,1,1),finish=Finish(roughness=.6,texture=str(ROOT/'assets/barcode_piece.png'),uv_scale=(1/.022,1/.058),uv_offset=(.5,.5))))
FREE.append('barcode_piece')
# Camera uses the supplied full-resolution anisotropic intrinsics.
quat=Rotation.from_matrix(R.T).as_quat()
scene.add(rss.CameraSpec(name='phone',width=1920,height=1080,fx=float(K[0,0]),fy=float(K[1,1]),cx=960,cy=540,fov_y=75.29523781003185,xform=tuple(EYE)+tuple(quat)))

# Pale laminated partition panels with aluminium edging.
metal=Finish(roughness=.42,metallic=.72)
scene.add(rss.slab(name='back_partition',half=(.60,.012,.30),at=(.24,.286,.295),color=(.73,.74,.69),finish=Finish(roughness=.48)))
scene.add(rss.slab(name='left_partition',half=(.012,.254,.30),at=(-.375,.015,.295),color=(.78,.76,.67),finish=Finish(roughness=.78)))
scene.add(rss.slab(name='back_rail',half=(.60,.011,.009),at=(.24,.269,.009),color=(.45,.47,.45),finish=metal))
scene.add(rss.slab(name='left_rail',half=(.010,.254,.009),at=(-.360,.015,.009),color=(.45,.47,.45),finish=metal))
scene.add(rss.slab(name='corner_upright',half=(.014,.014,.30),at=(-.36,.269,.30),color=(.42,.44,.43),finish=metal))
for x in [-.30,.75]:
    for y in [-.18,.22]:
        scene.add(rss.slab(name=f'desk_leg_{x}_{y}',half=(.018,.018,.36),at=(x,y,-.39),color=(.23,.24,.22),finish=metal))
scene.add(rss.slab(name='floor',half=(2,2,.008),at=(0,0,-.758),color=(.63,.62,.56),finish=Finish(roughness=.9)))
# Fixed round cable grommets fitted in the worktop.
for name,u,v,radius in [('left_grommet',520,215,.032),('right_grommet',1810,260,.025)]:
    pt=plane(u,v,.0015)
    scene.add(rss.post(name=name,radius=radius,half_height=.0015,at=tuple(pt),color=(.63,.65,.53),finish=Finish(roughness=.7)))
    pt=pt.copy();pt[2]+=.0016
    scene.add(rss.post(name=name+'_inset',radius=radius*.87,half_height=.00015,at=tuple(pt),color=(.66,.67,.56),finish=Finish(roughness=.85)))
    if name=='right_grommet':
        pt[0]-=.008;pt[2]+=.0002
        scene.add(rss.slab(name='grommet_opening',half=(.004,.009,.0001),at=tuple(pt),color=(.055,.06,.045),finish=Finish(roughness=.95),collide=False))

# Loose nylon tagging cords: actual Cosserat rods, with no anchors or holding constraints.
from robosimstudio_materials.rod import rod
def cord(name,pixels,radius=.00045):
    nodes=tuple(tuple(plane(u,v,radius+.0002)) for u,v in pixels)
    scene.add(rod(name=name,nodes=nodes,segments=len(nodes)-1,length=sum(float(np.linalg.norm(np.array(b)-a)) for a,b in zip(nodes,nodes[1:])),radius=radius,density=1100.,young_modulus=5.e6,stiffness_damping=.005,contact_gap=.0001,contact_penalty=8.e7,contact_threshold=.00025,friction_falloff=.001,mu_cable=.5,color=(.87,.87,.78),skin=True))
    FREE.append(name)
# Detached loop visible to the left of the stacks.
cord('loose_fastener_cord',[(500,577),(520,578),(545,574),(560,563),(574,547),(586,532),(602,529),(611,536),(614,546),(608,554),(594,559),(580,557),(568,550),(563,540),(567,530),(580,519),(595,508)])
# Unattached cords lying beside the right stack, separated to avoid initial crossings.
for i in range(6):
    u=1350+i*9;v=610+i*30
    cord(f'stack_right_cord_{i+1}',[(u,v),(u+18,v+8),(u+28,v+22),(u+30,v+42),(u+24,v+52),(u+12,v+54),(u+6,v+49)])
# The small moulded stop at the end of the loose cord.
p=plane(493,578,.0017)
scene.add(rss.box(name='loose_fastener_stop',half=(.0025,.003,.0015),at=tuple(p),mass=.00015,friction=.5,color=(.87,.87,.76)))
FREE.append('loose_fastener_stop')

# A free-standing metal support carries the robot mounting beam.
for i,x in enumerate([-.27,.35]):
    scene.add(rss.slab(name=f'robot_stand_{i}',half=(.035,.040,.358),at=(x,-.36,-.392),color=(.21,.22,.21),finish=metal))
