"""A passive copier paper-loading and black-toner exchange cell.

All geometry is authored in metres. The printer shell is hollow around its
moving paper trays and toner bottles. No routines or object pose scripts.
"""
from dataclasses import replace
from pathlib import Path
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.paper import PAPER

HERE = Path(__file__).parent
CREAM=(.69,.68,.61)
LIGHT=(.77,.77,.72)
DARK=(.035,.041,.043)
GRAY=(.27,.29,.28)
GREEN=(.46,.50,.17)

scene = rss.Scene(
    cell='void', name='egoinfinity__c1026f6a5784477bac6d6815ca2d7899',
    physics=rss.MUJOCO_500HZ.with_backend("paper", rss.backend("vbd", rigid_body_contact_buffer_size=256, rigid_body_particle_contact_buffer_size=8192, particle_self_contact_radius=.0005, particle_self_contact_margin=.0005, iterations=10)),
    render=replace(LAB, scenery='', key_intensity=1.25, ambient=(.85,.85,.85)),
)
scene.add(rss.CameraSpec(name="ego", width=896, height=504, fov_y=42.80168, eye=(-0.15579538407980076, -0.9510163446511072, 1.5055200565260718), look_at=(-0.03487020079391977, -0.21476256952329356, 0.7), up=(0.21841736379927795, 0.7037581615977373, 0.676031290086152)))
scene.add(rss.CameraSpec(name="side", width=896, height=504, fov_y=53, eye=(-1.8,-1.45,1.55), look_at=(.18,0,.65)))
# The operator is represented only by the required bimanual robot.
scene.add(rss.robot('yam_bimanual', at=(.10,-.82,.738,0,0,math.sin(math.pi/3),math.cos(math.pi/3))))
# The stock base capsules extend 17 mm below the robot origin. A root
# height of 738 mm clears the 720 mm supports by 1 mm. Separate shoulder
# supports leave the full 400 mm drawer sweep clear.
scene.add(rss.slab(name='left_robot_pedestal',half=(.065,.065,.36),at=(-.168468,-.975,.36),color=(.12,.14,.15)))
scene.add(rss.slab(name='right_robot_pedestal',half=(.065,.065,.36),at=(.368468,-.665,.36),color=(.12,.14,.15)))

joints=tuple(rss.JointSpec(name=f'paper_tray_{i}',q=0,damping=15,friction=3,target_ke=0,target_kd=0) for i in range(1,5))
joints += (rss.JointSpec(name='front_cover',q=0,damping=2,friction=1.4,target_ke=0,target_kd=0),)
scene.add(rss.articulated(name='printer', asset=str(HERE/'assets/printer_v2.usda'),
                         joints=joints, self_collide=True))
# Adhesive labels are separate light rigid bodies joined to the moving cover.
for label_name, center, half, image_name in [
    ('service_label',(-.213,-.3645,.823),(.0385,.0005,.0175),'service'),
    ('dealer_label',(-.185,-.3645,.675),(.065,.0005,.0125),'faigle'),
]:
    scene.add(rss.box(name=label_name,half=half,at=center,mass=.002,friction=.4,
                      color=(1,1,1),finish=Finish(roughness=.7,texture=str(HERE/'assets'/f'{image_name}.png'),
                                               uv_scale=(1/(2*half[0]),1/(2*half[2])))))
    scene.add(rss.join(label_name+'_adhesive','printer/toner_cover',label_name,break_force=None))

# Snap seats model the seated replaceable toner modules. Barrel centers are
# behind the closed front cover; clearance is left around every bottle.
for name,x,col in [('old_black',-.207,None),('cyan_toner',-.069,(.18,.30,.33)),
                   ('magenta_toner',.069,(.35,.22,.26)),('yellow_toner',.207,(.44,.39,.14))]:
    scene.add(rss.body(name=name, asset=str(HERE/'assets/toner.usda'), at=(x,-.06,.80),
                       mass=.55, friction=.6, color=col))
    scene.add(rss.snap(name+'_seat','printer/chassis',name,break_force=22))

# Adjacent cabinet is a hollow, three-drawer passive articulation too.
scene.add(rss.articulated(name='cabinet',asset=str(HERE/'assets/cabinet.usda'),
                          at=(.535,-.10,0),self_collide=True,
                          joints=tuple(rss.JointSpec(name=f'cabinet_drawer_{i}',q=0,
                                      damping=10,friction=3,target_ke=0,target_kd=0)
                                      for i in range(1,4))))

# Real paper membranes; six sparse leaves represent the much thicker ream.
# Each leaf starts clear of the next. All are unpinned and movable.
PAPER_NAMES=[]
for i in range(6):
    name='load_paper' if i==5 else f'cabinet_paper_{i+1}'
    PAPER_NAMES.append(name)
    scene.add(rss.paper(name=name,size=(.420,.297),cells=(28,20),
                       at=(.325+(i%2)*.001,-.392+(i%3)*.001,.7772+i*.0013),
                       material=PAPER,color=(.91,.91,.89),settle_frames=25))
scene.add(rss.paper(name='tray_paper',size=(.420,.297),cells=(28,20),
                   at=(-.210,-.27,.5176),material=PAPER,color=(.92,.92,.90)))
PAPER_NAMES.append('tray_paper')

# Spare lies behind the paper, on the cabinet top, with a visible air gap
# between its collider and the paper rather than intersecting the paper stack.
scene.add(rss.body(name='spare_black',asset=str(HERE/'assets/toner.usda'),
                   at=(.535,-.045,.8105),quat=(0,0,math.sin(math.pi/4),math.cos(math.pi/4)),mass=.55,friction=.6))
scene.add(rss.snap('replacement_seat','printer/chassis','spare_black',break_force=22,
                   state='separate',mated=(-.207,-.06,.80,0,0,0,1)))

FREE_NAMES=['service_label','dealer_label','old_black','cyan_toner','magenta_toner','yellow_toner','spare_black']+PAPER_NAMES

# Telephone is loose on the worktop. Its receiver is a second dynamic body,
# retained by a light cradle snap rather than being fixed to the world.
scene.add(rss.body(name='telephone',asset=str(HERE/'assets/telephone.usda'),
                   at=(.555,.120,.799),mass=.8,friction=.6))
scene.add(rss.body(name='handset',asset=str(HERE/'assets/handset.usda'),
                   at=(.491,.120,.856),mass=.15,friction=.6))
scene.add(rss.snap('handset_cradle','telephone','handset',break_force=8))
FREE_NAMES += ['telephone','handset']
# Small desktop stapler; the clip never operates its lever, so it is modeled
# as a single loose rigid silhouette and documented as a simplification.
scene.add(rss.box(name='stapler',half=(.017,.057,.018),at=(.711,.105,.7945),
                  mass=.18,friction=.6,color=(.16,.18,.17)))
FREE_NAMES += ['stapler']

# Room architecture. The distant window and near radiator are actual geometry.
scene.add(rss.slab(name='office_floor',half=(2,2,.002),at=(0,0,.001),
                   color=(.075,.13,.18),collide=False,finish=Finish(roughness=.8)))
scene.add(rss.slab(name='floor_mat',half=(.50,.50,.001),at=(.30,-.58,.004),
                   color=(.13,.14,.13),collide=False))
scene.add(rss.slab(name='rear_wall',half=(1.5,.025,.55),at=(.1,.53,.55),color=(.54,.57,.49)))
scene.add(rss.slab(name='window_sill',half=(1.4,.08,.025),at=(.1,.46,1.125),color=(.73,.75,.70)))
scene.add(rss.slab(name='window_glass',half=(1.4,.01,.65),at=(.1,.58,1.78),color=(.49,.64,.70),collide=False))
for i,x in enumerate([-.96,-.20,.63,1.42]):
    scene.add(rss.slab(name=f'window_mullion_{i}',half=(.021,.025,.65),at=(x,.55,1.80),color=(.68,.71,.67)))
for i,x in enumerate([-.78,-.75,-.72,-.69,-.66,-.63,-.60,-.57,-.54,-.51,-.48,-.45,-.42,-.39,-.36]):
    scene.add(rss.slab(name=f'radiator_fin_{i}',half=(.010,.043,.292),at=(x-.15,.403,.43),color=(.74,.76,.70)))
for i,z in enumerate([.224,.836]):
    scene.add(rss.slab(name=f'radiator_header_{i}',half=(.23,.029,.014),at=(-.72,.403,z-.10),color=(.73,.75,.70)))
# Assumed office fixture geometry. Illumination comes from the LAB panel
# and dome; its direction and intensity could not be matched without RTX.
scene.add(rss.slab(name='ceiling_light',half=(.50,.18,.018),at=(.15,-.05,2.50),color=(.95,.95,.90),collide=False))

scene.add(rss.slab(name='window_jamb',half=(.03,.035,.55),at=(-.42,.465,.55),color=(.61,.65,.60)))
