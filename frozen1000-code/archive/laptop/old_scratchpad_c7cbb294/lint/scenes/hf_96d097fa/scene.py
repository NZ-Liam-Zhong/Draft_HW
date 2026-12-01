"""Printer service twin. All dimensions in metres; no motion script."""
from pathlib import Path
from dataclasses import replace
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.robots.embodiments.yam_bimanual import YAM_BIMANUAL
from geometry import make_assets
make_assets()
HERE=Path(__file__).parent
scene=rss.Scene(cell='void',name='egoinfinity__96d097fa0fb94922b8287f894bbd18c7',physics=rss.MUJOCO_500HZ,
    render=replace(LAB,scenery='',key_intensity=0.85,ambient=(.75,.75,.75)))
# Registered YAM geometry and hands; rotated to face the printer from the operator side.
robot_spec=replace(YAM_BIMANUAL,base_offset=(.05,-.88,.68,0,0,math.sin(math.pi/4),math.cos(math.pi/4)))
scene.add(rss.robot(robot_spec))
scene.add(rss.slab(name='robot_pedestal',half=(.40,.16,.32),at=(.05,-.88,.32),color=(.18,.19,.20)))
scene.add(rss.articulated(name='printer',asset=str(HERE/'assets/printer.usda'),self_collide=True,
    joints=(rss.JointSpec(name='paper_slide',q=0,friction=3.,damping=2.,target_ke=0.,target_kd=0.),
            rss.JointSpec(name='cover_hinge',q=0,friction=1.2,damping=2.,target_ke=0.,target_kd=0.))))
scene.add(rss.body(name='old_black_toner',asset=str(HERE/'assets/toner.usda'),at=(-.192,0,.854),mass=.55,friction=.65))
scene.add(rss.body(name='spare_black_toner',asset=str(HERE/'assets/toner.usda'),at=(.43,-.025,.979),mass=.55,friction=.65))
scene.add(rss.snap('installed_toner_seat','printer/chassis','old_black_toner',break_force=20.))
scene.add(rss.snap('replacement_toner_seat','printer/chassis','spare_black_toner',break_force=20.,state='separate',mated=(-.192,0,.854,0,0,0,1)))
scene.add(rss.snap('cover_latch','printer/chassis','printer/toner_cover',break_force=75.))
# Rigid stack is the benchmark's explicitly requested single-unit paper bundle.
scene.add(rss.box(name='paper_stack',half=(.105,.1485,.012),at=(.695,-.135,.953),mass=.60,color=(.94,.94,.91),friction=.6))
scene.add(rss.slab(name='side_cabinet',half=(.245,.310,.460),at=(.575,.005,.460),color=(.44,.46,.42)))
scene.add(rss.slab(name='cabinet_top',half=(.252,.317,.010),at=(.575,.005,.930),color=(.73,.74,.70)))
for i in range(4):
    scene.add(rss.slab(name=f'cabinet_drawer_{i}',half=(.226,.007,.103),at=(.575,-.313,.125+i*.223),color=(.61,.64,.29)))
    scene.add(rss.slab(name=f'cabinet_pull_{i}',half=(.030,.011,.008),at=(.42,-.331,.160+i*.223),color=(.12,.13,.12)))
scene.add(rss.articulated(name='telephone',asset=str(HERE/'assets/phone.usda'),at=(.66,.190,.94),fixed_base=True))
# A static console with one dynamic sleep/wake key, spring-return and electronic latch.
scene.add(rss.slab(name='control_panel',half=(.170,.088,.015),at=(.160,-.339,1.085),color=(.025,.036,.045)))
scene.add(rss.slab(name='sleeping_display',half=(.082,.058,.001),at=(.100,-.343,1.101),color=(.055,.074,.083)))
for iy in range(5):
    for ix in range(3):
        scene.add(rss.slab(name=f'console_key_{ix}_{iy}',half=(.008,.006,.002),at=(.221+ix*.025,-.400+iy*.028,1.102),color=(.11,.13,.14)))
scene.add(rss.box(name='sleep_key',half=(.008,.008,.002),at=(.311,-.272,1.102),mass=.004,color=(.13,.22,.36)))
scene.add(rss.button('printer_power','sleep_key',on='control_panel',travel=.003,press_force=3.5,latch=True))
scene.add(rss.slab(name='status_led',half=(.011,.003,.001),at=(.013,-.420,1.101),color=(.95,.01,.04)))
scene.add(rss.slab(name='console_support',half=(.10,.045,.040),at=(.16,-.285,1.030),color=(.42,.43,.40)))
scene.add(rss.slab(name='card_reader',half=(.075,.058,.010),at=(.16,-.155,1.018),color=(.60,.61,.57)))
# Room geometry, built independently of the camera.
scene.add(rss.slab(name='office_floor',half=(2.5,2.5,.025),at=(0,0,-.027),color=(.065,.11,.14)))
scene.add(rss.slab(name='back_wall',half=(2,.035,1.35),at=(0,.52,1.35),color=(.69,.67,.59)))
for x in (-.65,.71):
    scene.add(rss.slab(name=f'window_{x}',half=(.32,.009,.48),at=(x,.476,1.54),color=(.70,.82,.85)))
    for dx in (-.34,.34): scene.add(rss.slab(name=f'frame_{x}_{dx}',half=(.020,.025,.52),at=(x+dx,.45,1.54),color=(.84,.83,.75)))
    for z in (1.02,2.06): scene.add(rss.slab(name=f'sill_{x}_{z}',half=(.36,.035,.02),at=(x,.45,z),color=(.84,.83,.75)))
    for i in range(18): scene.add(rss.slab(name=f'radiator_{x}_{i}',half=(.012,.045,.26),at=(x-.30+i*.035,.420,.67),color=(.77,.78,.71)))
scene.add(rss.CameraSpec(name='reference',width=896,height=504,fov_y=57,eye=(.18,-.56,1.49),look_at=(.17,.08,1.075)))
scene.add(rss.CameraSpec(name='overview',width=896,height=504,fov_y=58,eye=(1.75,-2.30,1.90),look_at=(.20,0,.70)))
