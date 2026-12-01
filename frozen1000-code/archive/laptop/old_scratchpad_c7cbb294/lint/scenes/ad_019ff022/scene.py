"""A bobby-pin packing station, first frame of the 25 second reference.

All coordinates in metres in the bench work frame. No scripted motion.
"""
from dataclasses import replace
from pathlib import Path
import json
import math
import numpy as np
import robosimstudio as rss
import stock_rigid  # registers the stock pins' shared contact proxy
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.paper import CARDBOARD
from robosimstudio.robots.registry import get_embodiment

ROOT=Path(__file__).parent
A=ROOT/'assets'
# Small contact margins are necessary for millimetre-scale wire and cards.
physics=replace(rss.GENERIC, substeps=8, use_cuda_graph=False, coupling=rss.coupler('one_way',contact_forces=True,slide_feedback=True), collision=rss.CollisionSpec(rigid_gap=.0001, soft_contact_margin=.001,contact_ke=6.e4,contact_kd=500.))
physics=physics.with_backend('rod',rss.backend('superdex',substeps=2,feedback='off'))
physics=physics.with_backend('bag',rss.backend('superdex',substeps=2,feedback='off'))
# Double precision native MuJoCo avoids ill-conditioning of the tiny free pins.
rigid_solver=rss.backend('mujoco',use_mujoco_cpu=True,use_mujoco_contacts=True,enable_multiccd=True,
    nconmax=4096,njmax=8192,iterations=40)
physics=physics.with_backend('rigid',rigid_solver).with_backend('articulated',rigid_solver)
physics=physics.with_backend('*', rss.backend('vbd', iterations=10, rigid_body_contact_buffer_size=512, rigid_body_particle_contact_buffer_size=16384,
    particle_enable_self_contact=True,
    particle_self_contact_radius=.0007, particle_self_contact_margin=.0010))
scene=rss.Scene(cell='bench_075', physics=physics, name='bobby_pin_card_station',
    render=replace(LAB,scenery='',key_intensity=1.6,ambient=(1.2,1.2,1.2)))
# Rotate the two arms to face the back of the packing table, like the operator.
yam=get_embodiment('yam_bimanual')
left,right=yam.arms
yam=replace(yam,arms=(replace(left,home_q=(1.50,*left.home_q[1:])),
                     replace(right,home_q=(-1.50,*right.home_q[1:]))))
scene.add(rss.robot(yam,at=(.10,-.50,.025,0,0,math.sin(math.pi/4),math.cos(math.pi/4))))
scene.add(rss.slab(name='worktop',half=(.72,.61,.0125),at=(0,0,.0125),
    color=(.49,.51,.50),friction=.45,finish=Finish(roughness=.55)))
pin_bin=scene.add(rss.StaticSpec(name='pin_bin',asset=rss.AssetSpec(path=str(A/'bin.xml')),xform=(0,0,.025,0,0,0,1),
    color=(.86,.89,.87),finish=Finish(roughness=.35)))
# The cards are independent unpinned paper membranes, not rigid plaques.
card_material=replace(CARDBOARD,particle_radius=.00035,edge_ke=15.,edge_kd=.003,friction=.4)
free_names=[]
for i in range(12):
    angle=math.radians((-1)**i*(i%4)*7)
    x=.220+(i%3-1)*.010;y=.138+(i%4-1.5)*.009
    c,s=math.cos(angle),math.sin(angle)
    corner=(x-c*.0375+s*.055,y-s*.0375-c*.055,.02535+i*.00072)
    name='display_card' if i==11 else f'blank_card_{i:02d}'
    scene.add(rss.paper(name=name,mesh='mesh',asset=rss.AssetSpec(path=str(A/'card_slots.obj')),
        at=corner,quat=(0,0,math.sin(angle/2),math.cos(angle/2)),material=card_material,
        settle_frames=60,settle_substeps=8,color=(.91,.93,.90),
        finish=(Finish(roughness=.9,texture=str(A/'openaoe019ff022_card_print_landscape.png'),uv_scale=(1/.110,1/.075))
                if name=='display_card' else Finish(roughness=.9))))
    free_names.append(name)
# Three active pins are flexible Cosserat rods on SuperDex. Rest curvature is the U.
# The wire is enlarged to 1.1 mm, and its U gap to 2.8 mm, for resolved contact.
for k in range(3):
    line=[]
    x0=-.095+k*.085;y0=-.083
    for x in np.linspace(.028,-.028,9):line.append((x0+x,y0,.0281))
    for a in np.linspace(math.pi,0,5)[1:]:line.append((x0-.028-.0014*math.sin(a),y0+.0014+.0014*math.cos(a),.0281))
    for x in np.linspace(-.021,.028,8):line.append((x0+x,y0+.0028+.0003*math.sin(x*480),.0281))
    name='hair_pin' if k==0 else f'hair_pin_{k+1}'
    scene.add(rss.rod(name=name,nodes=tuple(line),radius=.00055,density=7800,
        young_modulus=2.e9,contact_penalty=1.e10,contact_threshold=.00015,friction_falloff=.001,
        contact_gap=.0001,
        mu_cable=.5,
        allow_grasp_latch=False,filter_fingertip_scenery=False,
        color=(.008,.011,.014),finish=Finish(roughness=.27,metallic=.5)))
    free_names.append(name)
# Bulk stock remains individually free. Thin flat AABB collision proxies keep
# the stock stack stable; three active pins above retain flexible U contact.
stock_names=[]
for layer in range(3):
    for row in range(13):
        for column in range(3):
            idx=layer*39+row*3+column
            name=f'stock_pin_{idx:03d}'
            yaw=math.radians((1 if layer%2 else -1)*(3+(row%3)))
            x=(column-1)*.085+(row%2-.5)*.002
            y=-.062+row*.0114
            z=.02804+layer*.00110
            scene.add(rss.body(name=name,asset=str(A/'stock_pin.obj'),entity='stock_pin_rigid',at=(x,y,z),
                quat=(0,0,math.sin(yaw/2),math.cos(yaw/2)),collider='aabb',mass=.0008,
                friction=.4,ke=6.e4,kd=500.,contact_gap=.00005,color=(.006,.009,.012),
                finish=Finish(roughness=.26,metallic=.45)))
            free_names.append(name);stock_names.append(name)

# Packing fixtures around the active bin. All are stationary in the clip.
wall_yaw=math.radians(10)
wall_q=(0,0,math.sin(wall_yaw/2),math.cos(wall_yaw/2))
scene.add(rss.slab(name='grey_back_panel',half=(1.15,.010,.64),at=(0,.26,.665,*wall_q),
    color=(.65,.67,.65),finish=Finish(roughness=.94)))
# A faint old tape stain is geometry on the same panel, with its own flat colour.
scene.add(rss.slab(name='old_tape_mark',half=(.018,.00015,.085),at=(.13,.272,.28,*wall_q),
    color=(.56,.58,.49),collide=False,finish=Finish(roughness=.98,opacity=.19)))
# Open corrugated shipping carton: separate walls and floor, a real open top.
kraft=Finish(roughness=.92)
scene.add(rss.slab(name='carton_floor',half=(.225,.22,.003),at=(-.495,-.12,.028),color=(.75,.58,.38),finish=kraft))
scene.add(rss.slab(name='printed_carton_side',half=(.003,.22,.185),at=(-.267,-.12,.213),color=(.78,.61,.40),
    finish=Finish(roughness=.93,texture=str(A/'openaoe019ff022_carton_ink.png'),uv_scale=(1/.44,1/.37),uv_offset=(.5,.5))))
scene.add(rss.slab(name='carton_outer_side',half=(.003,.22,.185),at=(-.723,-.12,.213),color=(.7,.53,.34),finish=kraft))
scene.add(rss.slab(name='carton_back',half=(.225,.003,.185),at=(-.495,.103,.213),color=(.71,.55,.36),finish=kraft))
scene.add(rss.slab(name='carton_near_end',half=(.225,.003,.185),at=(-.495,-.343,.213),color=(.72,.56,.37),finish=kraft))
# Subtle corrugation on the visible upper cut edge.
for j in range(50):
    scene.add(rss.slab(name=f'carton_flute_{j:02d}',half=(.00035,.0024,.0011),at=(-.267,-.333+j*.0087,.399),
        color=(.53,.39,.25),collide=False))
scene.add(rss.slab(name='carton_shipping_sticker',half=(.0002,.039,.025),at=(-.2635,-.25,.115),
    color=(.94,.93,.86),collide=False,finish=Finish(roughness=.95,texture=str(A/'openaoe019ff022_shipping_label.png'),
    uv_scale=(1/.078,1/.05),uv_offset=(.5,.5))))
# Contents glimpsed at the carton opening: unmoved retail packets.
for k in range(3):
    scene.add(rss.box(name=f'carton_packet_{k}',half=(.072,.050,.020),at=(-.50+k*.030,-.08+k*.020,.0511+k*.0401),
        mass=.08,color=(.35+.19*k,.12+.23*k,.14+.24*k),friction=.5,contact_gap=.0001))
    free_names.append(f'carton_packet_{k}')
# White foam packing box and its broad flat lid, to the right of the cards.
lid_yaw=math.radians(-10);lid_q=(0,0,math.sin(lid_yaw/2),math.cos(lid_yaw/2))
scene.add(rss.slab(name='foam_packing_box',half=(.15,.153,.05),at=(.45,.07,.075,*lid_q),
    color=(.86,.88,.83),finish=Finish(roughness=.94)))
scene.add(rss.slab(name='white_packing_lid',half=(.165,.17,.006),at=(.45,.07,.131,*lid_q),
    color=(.89,.91,.87),finish=Finish(roughness=.8)))
# Finished example cards lie on the lid; the pin groups are free rigid stock.
for k in range(3):
    cx=.397+k*.015;cy=-.018+k*.080
    c,s=math.cos(lid_yaw),math.sin(lid_yaw)
    corner=(cx-c*.0375+s*.055,cy-s*.0375-c*.055,.13735+k*.00072)
    name=f'finished_card_{k}'
    scene.add(rss.paper(name=name,mesh='mesh',asset=rss.AssetSpec(path=str(A/'card_slots.obj')),
        at=corner,quat=lid_q,material=card_material,settle_frames=60,settle_substeps=8,
        color=(.94,.95,.91),finish=Finish(roughness=.9,texture=str(A/'openaoe019ff022_card_print_landscape.png'),uv_scale=(1/.110,1/.075))))
    free_names.append(name)
    for j in range(5):
        name=f'finished_pin_{k}_{j}'
        localy=.023+j*.0042
        x=cx-s*localy;y=cy+c*localy
        scene.add(rss.body(name=name,asset=str(A/'stock_pin.obj'),entity='stock_pin_rigid',at=(x,y,.13815+k*.00072),quat=lid_q,
            collider='aabb',mass=.0008,friction=.4,ke=6.e4,kd=500.,contact_gap=.00005,color=(.006,.009,.012),
            finish=Finish(roughness=.26,metallic=.45)))
        free_names.append(name)
# Two translucent loose packing sleeves, each a sewn two-layer bag material.
from robosimstudio_materials.bag import CANVAS
film=replace(CANVAS,thickness=.00008,areal_density=.075,particle_radius=.0004,
    shell_young=2.e7,friction=.3)
for k in range(2):
    name=f'clear_sleeve_{k}'
    scene.add(rss.bag(name=name,size=(.115,.145),cells=(8,10),at=(.205+k*.045,-.120-k*.1525,.0260),
        material=film,lip=.006,lip_angle=.03,self_contact=True,settle_frames=90,settle_substeps=8,
        mass_damping=10.,stiffness_damping=.001,friction_falloff=.001,
        color=(.92,.94,.91),finish=Finish(roughness=.20,opacity=.19,ior=1.46)))
    free_names.append(name)

calibration=json.loads((A/'calibration.json').read_text())
scene.add(rss.CameraSpec(name='phone',width=1920,height=1080,fx=735.2205200195312,fy=700.0000438319317,
    cx=960,cy=540,fov_y=75.29523781003185,xform=tuple(calibration['xform'])))
