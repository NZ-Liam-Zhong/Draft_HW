"""Packing-table hangtag sorting twin; coordinates and dimensions in metres.

All individual tags are unpinned rss.paper; white strings are physical rss.rod.
The first frame is reconstructed without the human, per the batch contract.
"""
from dataclasses import replace
import math
from pathlib import Path
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.paper import CARDBOARD
from robosimstudio_materials.cloth import ClothMaterialSpec

ASSETS = Path(__file__).parent / 'assets'
physics = replace(rss.GENERIC, coupling=rss.coupler('one_way',contact_forces=True,slide_feedback=True), collision=rss.CollisionSpec(full_surface_contact=False))
physics = physics.with_backend('*', rss.backend('vbd', iterations=12, friction_epsilon=0.001,
    particle_enable_self_contact=True, particle_self_contact_radius=0.00075, particle_self_contact_margin=0.001,
    rigid_body_contact_buffer_size=1024))
physics = physics.with_backend('rod', rss.backend('superdex',substeps=2))
scene = rss.Scene(cell='void', name='hangtag_packing_table', physics=physics,
    render=replace(LAB, scenery='', key_intensity=1.35, ambient=(1.2,1.2,1.2), quality='final'))

# 450 gsm semi-rigid coated hangtag stock. Contact spacing 0.7 mm, not bonded layers.
stock = replace(CARDBOARD, areal_density=0.45, thickness=0.0004, particle_radius=0.00035,
                edge_ke=500.0, friction=0.6, contact_kd=0.02)
rng = np.random.default_rng(310)
TAG_SIZE = (0.045,0.10)
tag_layout=[]
def tag(name,x,y,z,angle=0,kind='care',size=None):
    size = size or ((.065,.145) if kind in ('black','gray') else TAG_SIZE)
    a=math.radians(angle);c,s=math.cos(a),math.sin(a)
    dx,dy=size[0]/2,size[1]/2
    corner=(x-c*dx+s*dy,y-s*dx-c*dy,z)
    detailed = name.startswith('active') or name in ('white_stack_back','white_stack_left',
        'black_stack_front','gray_stack_middle','black_stack_back')
    geometry = dict(mesh='mesh',asset=rss.AssetSpec(path=str(ASSETS/f'tag_shape_{size[0]:.5f}_{size[1]:.5f}.obj'))) if detailed else {}
    ref=scene.add(rss.paper(name=name,size=size,cells=(3,7),at=corner,**geometry,
       quat=(0,0,math.sin(a/2),math.cos(a/2)),material=stock,
       settle_frames=180, settle_substeps=16, color=(1,1,1), finish=Finish(roughness=0.76,
       texture=str(ASSETS/f'tag_{kind}_v3.png'),uv_scale=(1/size[1],1/size[0]))))
    tag_layout.append((name,x,y,z,angle,kind))
    return ref

# Loose cards form a broad, irregular mound on the centre and right of the blue top.
# Layered spawn heights prevent initial coincident sheets; all remain freely deformable.
for layer in range(4):
    for j in range(6):
        for i in range(7):
            x=-0.18+i*0.092+rng.uniform(-0.027,0.027)
            y=-0.29+j*0.105+rng.uniform(-0.035,0.035)
            if x>0.445 or (i==0 and j in (0,2,3,4,5)): continue
            kind='black' if rng.random()<(.45-.055*i) else 'care'
            tag(f'loose_tag_{layer}_{j}_{i}',x,y,0.751+layer*0.006+(i%3)*0.001+(j%2)*0.003,
                rng.uniform(-85,85),kind)

# Five previously sorted stacks at the left, visible with white edges and dark faces.
stack_specs=[('white_stack_back',-.33483,.14555,6.5366,'white',14,(.09285,.14541)),
 ('white_stack_left',-.42945,-.04654,4.0813,'white',14,(.09875,.14544)),
 ('black_stack_front',-.34032,-.19098,17.981,'black',18,(.05436,.13888)),
 ('gray_stack_middle',-.28014,-.09815,19.442,'gray',18,(.06284,.14799)),
 ('black_stack_back',-.24185,-.0114,21.0366,'black',18,(.06273,.1419))]
for name,x,y,ang,kind,count,size in stack_specs:
    for n in range(count):
        tag(name if n==count-1 else f'{name}_{n:02}',x+rng.uniform(-.001,.001),
            y+rng.uniform(-.001,.001),.751+0.00085*n,ang,kind,size=size)
# The operator's in-progress bundle is initially accessible on the central pile.
# Tags are slightly staggered, leaving squaring and stacking as the task.
for n in range(6):
    tag('active_bundle' if n==0 else f'active_tag_{n}',.072+n*.003,-.017-n*.002,
        .785+n*.00085,8+n*2,'care')

# Thin flexible white hangtag loops: no latch, clamp, attachment, or scripted movement.
for k,(name,x,y,z,angle,kind) in enumerate(tag_layout):
    if name not in ('black_stack_front','gray_stack_middle','black_stack_back'): continue
    a=math.radians(angle)
    for cord in range(2):
        cx=x-math.sin(a)*.086+(cord-.5)*.007
        cy=y+math.cos(a)*.086
        nodes=[]
        for t in np.linspace(0,math.pi*1.85,13):
            nodes.append((cx+(.012+.002*math.sin(3*t))*math.cos(t),
                cy+.020*math.sin(t)+.016,.749+cord*.0014))
        scene.add(rss.rod(name=f'tag_string_{name}_{cord}',nodes=tuple(nodes),radius=.00065,density=550,
            young_modulus=5.0e6,stiffness_damping=.01,contact_gap=.0003,mu_cable=.49,
            color=(.9,.9,.86),finish=Finish(roughness=.8)))

# Packing table and surrounding support surfaces.
scene.add(rss.slab(name='packing_table',half=(.50,.37,.016),at=(0,0,.732),
 color=(.008,.30,.64),friction=.55,finish=Finish(roughness=.42,texture=str(ASSETS/'table_print_v3.png'),roughness_texture=str(ASSETS/'blue_roughness.png'),uv_scale=(1,1/.74),uv_offset=(.5,.5))))
for x in [-.45,.45]:
 for y in [-.31,.31]:
    scene.add(rss.slab(name=f'table_leg_{x}_{y}',half=(.018,.018,.358),at=(x,y,.358),color=(.045,.05,.045)))
scene.add(rss.slab(name='rear_wood_trim',half=(.50,.010,.006),at=(0,.38,.747),color=(.66,.50,.24)))
scene.add(rss.slab(name='side_table',half=(.20,.37,.018),at=(.705,0,.728),color=(.87,.85,.78)))
scene.add(rss.sheet(name='white_table_cover',size=(.395,.735),cells=(12,22),
    at=(.505,-.3675,.748),material=ClothMaterialSpec(areal_density=.22,
        particle_radius=.0006,edge_ke=.15,friction=.55),
    settle_frames=180,settle_substeps=16,color=(.82,.81,.76),finish=Finish(roughness=.95)))
scene.add(rss.slab(name='back_wall',half=(1.5,.025,.80),at=(0,.435,.8),color=(.92,.91,.88)))
scene.add(rss.slab(name='left_wall',half=(.025,.32,.8),at=(-.62,.115,.8),color=(.72,.75,.73)))
scene.add(rss.slab(name='floor',half=(2,2,.006),at=(0,0,-.006),color=(.36,.36,.31)))
scene.add(rss.slab(name='carton',half=(.17,.12,.22),at=(.82,.26,.970),color=(.46,.34,.20)))
# Desktop fan, on the adjoining white surface: mesh housing, purple rim, guard spokes.
scene.add(rss.slab(name='fan_base',half=(.105,.085,.018),at=(.59,-.09,.767),color=(.025,.026,.029)))
scene.add(rss.post(name='fan_stand',radius=.022,half_height=.038,at=(.59,-.05,.823),color=(.035,.035,.04)))
# Fan axis tilted toward the operator, actual three-dimensional guard geometry.
fan_center=np.array([.59,-.085,.87]);normal=np.array([0,-.55,.835]);u=np.array([1.,0,0]);v=np.cross(normal,u)
for part,color in [('rim',(.20,.025,.24)),('guard',(.045,.045,.05)),('blades',(.07,.07,.075))]:
 scene.add(rss.StaticSpec(name=f'fan_{part}',asset=rss.AssetSpec(path=str(ASSETS/f'fan_{part}.obj')),
     xform=(-.09,-.12,0,0,0,0,1),collide=False,color=color,finish=Finish(roughness=.48)))
qaxis=np.r_[np.cross([0,0,1],normal),1+normal[2]];qaxis=qaxis/np.linalg.norm(qaxis)
scene.add(rss.post(name='fan_hub',radius=.028,half_height=.009,at=tuple(fan_center)+tuple(qaxis),color=(.055,.05,.068),collide=False))
scene.add(rss.post(name='fan_back_housing',radius=.098,half_height=.005,
    at=tuple(fan_center-normal*.014)+tuple(qaxis),color=(.025,.026,.03),collide=False))
scene.add(rss.slab(name='left_cabinet',half=(.15,.20,.40),at=(-.83,-.43,.40),color=(.28,.39,.37)))
for x in [-.31,.31]:
 scene.add(rss.slab(name=f'robot_mount_leg_{x}',half=(.024,.024,.3625),at=(x,-.47,.3625),color=(.10,.11,.12)))
scene.add(rss.rod(name='fan_power_cable',nodes=((.70,-.10,.751),(.72,-.15,.751),(.80,-.14,.751),
    (.85,-.20,.751),(.81,-.27,.751),(.76,-.30,.751),(.78,-.35,.751),(.87,-.36,.751)),
    radius=.0013,density=1000,young_modulus=5.0e6,stiffness_damping=.01,
    contact_gap=.0003,mu_cable=.49,color=(.025,.025,.028)))
# Robot mounts outside the near edge; mounting bar does not intersect the tabletop.
scene.add(rss.slab(name='robot_mount',half=(.40,.07,.025),at=(0,-.47,.75),color=(.1,.11,.12)))
# Native parked posture leaves the tag layout visible; both arms can reach its centre.
scene.add(rss.robot('yam_bimanual',at=(0,-.47,.775,0,0,math.sin(math.pi/4),math.cos(math.pi/4))))
scene.add(rss.CameraSpec(name='reference',width=1920,height=1080,fov_y=64.39,
 eye=(-.0873,-.3495,1.3558),look_at=(-.00386,.00636,.748),up=(-.11357,.86410,.49033)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=50,
 eye=(1.15,.10,1.18),look_at=(0,0,.75)))
