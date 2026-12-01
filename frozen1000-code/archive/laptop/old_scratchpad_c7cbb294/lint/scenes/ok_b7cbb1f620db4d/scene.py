"""Printer beside an office windowsill, at the start of the supplied 45 s clip."""
from dataclasses import replace
from pathlib import Path
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.paper import PAPER
from asset_builder import make_printer, make_toner

HERE=Path(__file__).parent
# Rigid mechanisms use MuJoCo; genuine paper membranes use VBD.
physics=rss.MUJOCO_500HZ.with_backend('paper',rss.backend('vbd',iterations=12,rigid_body_contact_buffer_size=4096))
scene=rss.Scene(cell='void',name='egoinfinity__b7cbb1f620db4d5fa2f3e4293a04c9ec',physics=physics,
    render=replace(LAB,scenery='',key_intensity=1.25,ambient=(1.1,1.1,1.1)))
scene.add(rss.robot('yam_bimanual',at=(0,-.88,.70,0,0,math.sqrt(.5),math.sqrt(.5))))
scene.add(rss.slab(name='robot_pedestal',half=(.40,.19,.35),at=(0,-.92,.35),color=(.17,.18,.18)))
scene.add(rss.articulated(name='printer',asset=make_printer(),fixed_base=True,
    joints=tuple(rss.JointSpec(name=n,q=0,target_ke=0,target_kd=0,damping=d,friction=f) for n,d,f in
    [('scanner_hinge',.2,1.0),('toner_hinge',.3,1.8)]+[(f'paper_slide_{i}',8.,2.) for i in range(1,5)])))
# Separate panel body is static, allowing a physical sleep-key mechanism.
PANEL_ANGLE=math.radians(22)
PANEL_QUAT=(math.sin(PANEL_ANGLE/2),0,0,math.cos(PANEL_ANGLE/2))
def panel_pose(p):
    x,y,z=p; y+=.298; z-=1.074
    return (x,-.298+y*math.cos(PANEL_ANGLE)-z*math.sin(PANEL_ANGLE),1.074+y*math.sin(PANEL_ANGLE)+z*math.cos(PANEL_ANGLE))

scene.add(rss.box(name='control_panel',static=True,half=(.170,.088,.017),at=panel_pose((.118,-.298,1.074)),quat=PANEL_QUAT,color=(.018,.024,.027),finish=Finish(texture=str(HERE/'assets/control_print.png'),uv_scale=(1/.340,1/.176),roughness=.30)))
scene.add(rss.box(static=True,name='display',half=(.090,.063,.001),at=panel_pose((.077,-.300,1.092)),quat=PANEL_QUAT,color=(.083,.070,.057)))
for row in range(4):
    for col in range(3):
        scene.add(rss.box(static=True,name=f'key_{row}_{col}',half=(.009,.006,.0015),at=panel_pose((.192+col*.024,-.249-row*.025,1.093)),quat=PANEL_QUAT,color=(.15,.17,.18)))
for name,x,c in [('stop_key',.199,(.62,.04,.04)),('start_key',.248,(.01,.42,.64))]:
    scene.add(rss.box(static=True,name=name,half=(.014,.009,.0015),at=panel_pose((x,-.361,1.093)),quat=PANEL_QUAT,color=c))
scene.add(rss.cylinder(name='sleep_cap',radius=.009,half_height=.002,at=panel_pose((.278,-.233,1.094)),quat=PANEL_QUAT,mass=.005,color=(.16,.13,.45)))
scene.add(rss.button('sleep_button','sleep_cap',on='control_panel',travel=.003,press_force=3.5))
scene.add(rss.cylinder(name='home_cap',radius=.010,half_height=.002,at=panel_pose((-.030,-.247,1.094)),quat=PANEL_QUAT,mass=.005,color=(.22,.42,.70)))
scene.add(rss.button('wake_button','home_cap',on='control_panel',travel=.003,press_force=3.5))
scene.add(rss.latch('printer_power',sets={'wake_button':'awake','sleep_button':'asleep'},screen='display',looks={'asleep':None,'awake':(.80,.85,.90)}))
scene.add(rss.slab(name='card_reader',half=(.069,.059,.012),at=(.147,-.146,1.054),color=(.72,.74,.72),finish=Finish(texture=str(HERE/'assets/card_reader.png'),uv_scale=(1/.138,1/.118))))
# Sill is 50 mm clear of the printer side. Nothing is buried in the chassis.
scene.add(rss.slab(name='windowsill',half=(.43,.40,.025),at=(.78,.02,.905),color=(.69,.70,.68)))
scene.add(rss.slab(name='sill_wall',half=(.055,.41,.43),at=(1.155,.02,.45),color=(.80,.80,.75)))
# Sparse paper layers stand for the observed stack, with no fixed particles.
for i in range(3):
    scene.add(rss.paper(name='paper_stack' if i==0 else f'paper_layer_{i}',size=(.21,.297),cells=(20,28),
        at=(.73,-.17,.931+i*.0011),material=PAPER,settle_frames=20))
scene.add(rss.paper(name='paper_in_drawer',size=(.21,.297),cells=(20,28),at=(-.105,-.14,.497),material=PAPER,settle_frames=20))
# Flat undersides on the toner end collars prevent rolling on the sill.
scene.add(rss.body(name='replacement_toner',asset=make_toner(),at=(.617,.005,.9645),mass=.48,color=(.025,.029,.025),friction=.5))
# Boxes seen at the left/back of the windowsill are rigid packed cartons.
for name,at,half,color in [
    ('black_toner_box',(.477,.255,1.000),(.09,.13,.07),(.52,.36,.16)),
    ('magenta_toner_box',(.487,.250,1.116),(.10,.12,.045),(.53,.38,.19)),
    ('yellow_toner_box',(.487,.250,1.206),(.10,.12,.045),(.68,.52,.26))]:
    scene.add(rss.box(name=name,at=at,half=half,mass=.4,color=color))
scene.add(rss.slab(name='back_wall',half=(1.1,.045,1.4),at=(-.1,.49,1.4),color=(.81,.80,.74)))
scene.add(rss.slab(name='left_cabinet',half=(.25,.31,.61),at=(-.59,.04,.61),color=(.54,.55,.49)))
scene.add(rss.slab(name='window_frame',half=(.43,.035,.46),at=(.78,.43,1.42),color=(.42,.27,.12)))
scene.add(rss.slab(name='window_glass',half=(.38,.009,.39),at=(.78,.387,1.42),color=(.77,.85,.89)))
scene.add(rss.slab(name='floor',half=(2,2,.025),at=(0,0,-.027),color=(.13,.14,.12)))
scene.cameras.extend([
    rss.CameraSpec(name='ego',width=896,height=504,fov_y=49,eye=(-.11,-.66,1.45),look_at=(.17,-.15,1.13)),
    rss.CameraSpec(name='overview',width=896,height=504,fov_y=58,eye=(1.65,-2.15,1.85),look_at=(.2,-.03,.78)),
    rss.CameraSpec(name='side',width=896,height=504,fov_y=55,eye=(1.85,-.6,1.4),look_at=(.2,0,.82)),
])
