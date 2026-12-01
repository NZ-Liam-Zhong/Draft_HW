"""Upside-down keyboard disassembly on the round reception table.

All movable items are free rigid bodies. No routine or object drive is bound.
Coordinates are metres in a custom 0.75 m high work-surface frame.
"""
from dataclasses import replace
import math
import robosimstudio as rss
from robosimstudio.specs import CellSpec
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio.specs.arrangement import backend
from robosimstudio_materials.mpm.physics import with_particles_on
from parts import compound, B, C, R, S, part, BLACK, METAL, MATTE

rss.register_cell(CellSpec(name='keyboard_round_table',surface_z=.75,center=(0,0,0),ground_z=-.01,half=(.45,.45,.375),provenance='Estimated 900 mm round cafe table in the clip.'))
PHYSICS=with_particles_on(rss.MUJOCO_500HZ.with_backend('*',backend('mujoco',nconmax=2048,njmax=4096,enable_multiccd=True)).with_backend('bag',rss.BAG_60HZ.backend_for('bag')),backend('mpm',project_outside=True,project_gap=.02,voxel_size=.003,step_hz=100.))
scene=rss.Scene(cell='keyboard_round_table',name='keyboard_disassembly',physics=PHYSICS,render=replace(LAB,scenery='',key_intensity=1.6,ambient=(1.,1.,1.),quality='preview'))
# Work is in +y from the robot, like the operator's position at the near edge.
scene.add(rss.robot('yam_bimanual',at=(0,-.46,0,0,0,math.sin(math.pi/4),math.cos(math.pi/4))))
for x in [-.31,.31]:
    scene.add(rss.slab(name='robot_pedestal_'+('left' if x<0 else 'right'),half=(.095,.095,.375),at=(x,-.46,-.375),color=(.2,.21,.22)))

# The handled assembly: upside-down key bed, internal metal sheet, removable cover.
keyparts=[B((.2225,.073,.003),(0,0,.012))]
# Key faces lie on the tabletop and support the inverted assembly.
for row in range(6):
    for col in range(23):
        keyparts.append(B((.0078,.008,.004),(-.207+col*.0188,-.057+row*.022,.004),color=(.038,.039,.04),collision=False))
keyparts += [B((.025,.012,.004),(x,y,.004)) for x in [-.18,.18] for y in [-.05,.05]]
keyparts += [B((.2225,.002,.004),(0,-.073,.012)),B((.2225,.002,.004),(0,.073,.012))]
keyboard=scene.add(compound('keyboard',(-.025,-.145,.0002),keyparts,mass=.66))
plateparts=[B((.215,.067,.0012),color=(.54,.56,.57),finish=METAL)]
# The exposed underside is a silver sheet with dark fastener ports and traces.
for row in range(5):
    for col in range(20):
        x=-.197+col*.0205; y=-.049+row*.024
        plateparts.append(C(.003,.00015,(x,y,.00135),(.62,.63,.62),False,finish=METAL))
        plateparts.append(B((.007,.00015,.00005),(x+.005,y+.005,.0014),(.75,.76,.73),False))
for x,y in [(-.195,.05),(-.11,.01),(.01,-.01),(.10,.01),(.19,-.04)]:
    plateparts.append(C(.0027,.0002,(x,y,.0014),(.012,.014,.015),False))
metal_plate=scene.add(compound('metal_plate',(-.025,-.145,.0166),plateparts,mass=.18))
coverparts=[B((.224,.075,.0015),color=(.032,.034,.036))]
# Raised perimeter, moulded rubber pads, fold-flat feet and battery hatch.
coverparts += [B((.224,.0018,.002),(0,-.073,.0035)),B((.224,.0018,.002),(0,.073,.0035)),B((.0018,.073,.002),(-.222,0,.0035)),B((.0018,.073,.002),(.222,0,.0035))]
for x in [-.184,.184]:
    coverparts += [B((.012,.006,.0006),(x,-.060,.0021),(.014,.015,.016),False)]
coverparts += [B((.033,.024,.00025),(.115,-.023,.0018),(.027,.029,.031),False)]
for j in range(3):
    coverparts.append(B((.025,.0003,.00025),(-.105,-.012+j*.004,.0018),(.018,.019,.02),False))
SCREW_XY=[(-.194,.055),(-.125,.055),(-.04,.055),(.055,.055),(.15,.055),(.208,.015),(-.205,-.015),(-.12,-.054),(-.025,-.054),(.07,-.054),(.162,-.054),(.206,-.054),(-.105,.005),(.075,.005)]
for x,y in SCREW_XY:
    coverparts += [C(.0031,.00008,(x,y,.0016),(.007,.008,.009),False),R(.0037,.0027,.00025,(x,y,.00185),(.045,.048,.05))]
from pathlib import Path
coverparts.append(B((.030,.018,.00006),(.115,-.023,.0021),(1,1,1),False,finish=Finish(roughness=.65,texture=str(Path(__file__).parent/'assets/keyboard_label.png'),uv_scale=(16.67,27.78),uv_offset=(.5,.5))))
back_cover=scene.add(compound('back_cover',(-.025,-.145,.0195),coverparts,mass=.22,feet=True))
# Five remaining screws: supported heads; thread/shank geometry is visual only.
for i,(x,y) in enumerate([SCREW_XY[k] for k in [3,5,9,10,11]]):
    ps=[C(.00225,.0007,color=(.06,.065,.07),finish=METAL),C(.001,.002,(0,0,-.0027),(.04,.045,.05),False,finish=METAL),B((.0015,.00022,.00008),(0,0,.00076),(.006,.007,.008),False),B((.00022,.0015,.00008),(0,0,.00076),(.006,.007,.008),False)]
    scene.add(compound(f'cover_screw_{i+1}',(x-.025,y-.145,.022),ps,mass=.001))
# Removed screws form a loose cluster rather than an unstable overlapping pile.
for i in range(12):
    x=-.228+(i%4)*.0052+.0003*math.sin(i*2.1); y=.033+(i//4)*.0058+.0003*math.cos(i*1.7)
    scene.add(compound(f'removed_screw_{i+1:02d}',(x,y,.001),[B((.0018,.001,.0008),color=(.035,.038,.04)),C(.0014,.001,(.002,0,.0002),(.04,.043,.045),False,finish=METAL)],mass=.001,quat=(0,0,math.sin(i*.81),math.cos(i*.81))))
# Precision aluminium driver; rests where the hand holds it in the reference.
axis=(0,math.sin(math.pi/4),0,math.cos(math.pi/4))
driverparts=[part('hidden_box',(.047,.0045,.0045),color=(.47,.49,.5)),C(.0045,.047,(0,0,0),(.47,.49,.5),False,axis,METAL),C(.0048,.004,(-.049,0,0),(.5,.52,.54),False,axis,METAL),C(.0017,.017,(.064,0,0),(.56,.58,.6),False,axis,METAL)]
for x in [-.025,-.020,-.015,-.010,-.005]:
    driverparts.append(C(.0046,.00035,(x,0,0),(.31,.33,.34),False,axis,METAL))
screwdriver=scene.add(compound('screwdriver',(.09,-.12,.0262),driverparts,mass=.045,quat=(0,0,.20,.979795897)))

# Support and nearby fixtures.
scene.add(compound('round_table',(0,.05,-.012),[part('disk',(.45,.012),color=(.89,.87,.79),collision=False,finish=Finish(roughness=.3))],static=True))
for i in range(19):
    x=(i-9)*.046
    half_y=math.sqrt(.45**2-(abs(x)+.023)**2)
    scene.add(rss.slab(name=f'table_support_{i}',half=(.023,half_y,.012),at=(x,.05,-.012),color=(.89,.87,.79),visible=False))
scene.add(rss.post(name='table_column',radius=.055,half_height=.349,at=(0,.05,-.373),color=(.65,.65,.61),finish=METAL))
scene.add(rss.post(name='table_foot',radius=.23,half_height=.014,at=(0,.05,-.736),color=(.5,.5,.47),finish=METAL))
# Black 24-bit insert with a lip and four divided rows.
tray=[B((.0285,.077,.0025)),B((.002,.077,.006),(-.0285,0,.0035)),B((.002,.077,.006),(.0285,0,.0035)),B((.0285,.002,.006),(0,-.077,.0035)),B((.0285,.002,.006),(0,.077,.0035))]
for row in range(4):
    y=-.055+row*.0367
    tray.append(B((.026,.001,.003),(0,y+.014,.003),(.045,.047,.048)))
    for col in range(6):
        x=-.021+col*.0084
        tray += [C(.0014,.004,(x,y,.006),(.6,.62,.64),False,quat=(.70710678,0,0,.70710678),finish=METAL),C(.0007,.002,(x,y+.005,.006),(.65,.67,.68),False,quat=(.70710678,0,0,.70710678),finish=METAL)]
bit_tray=scene.add(compound('bit_tray',(-.14,.093,.0027),tray,mass=.085,quat=(0,0,.04997917,.99875026)))
from dressing import dress, room
FREE_DRESSING=dress(scene)
room(scene)
scene.add(rss.RegionSpec(name='screw_setdown',frame='',xy_ranges=(-.27,.015,-.18,.10),z_range=(0,.012)))
scene.add(rss.RegionSpec(name='cover_setdown',frame='',xy_ranges=(-.28,-.04,.23,.16),z_range=(0,.05)))

# First-frame head camera and a wider inspection view.
scene.add(rss.CameraSpec(name='clip',width=1920,height=1080,fov_y=60,eye=(.035,-.34,1.08),look_at=(.025,.025,.75),up=(.08,0,1)))
scene.add(rss.CameraSpec(name='overview',width=1280,height=720,fov_y=52,eye=(.62,-.8,1.38),look_at=(0,0,.77)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=45,eye=(.76,-.25,.91),look_at=(0,-.08,.77)))
FREE_NAMES=['keyboard','metal_plate','back_cover','screwdriver','bit_tray']+[f'cover_screw_{i}' for i in range(1,6)]+[f'removed_screw_{i:02d}' for i in range(1,13)]+FREE_DRESSING
