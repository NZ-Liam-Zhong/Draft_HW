"""Printer maintenance twin. Metres, +y toward printer back, z from floor.
Observed clip: sleep/wake exploration and upper-cassette paper loading.
Toner replacement geometry/mechanisms follow dataset notes, not visible footage.
"""
from pathlib import Path
from dataclasses import replace
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.paper import PAPER
from robosimstudio.robots.registry import get_embodiment

ASSETS=Path(__file__).resolve().parent/'assets'
scene=rss.Scene(cell='void', name='egoinfinity__2f3fae437ce645f38f0e52d40a35e9db', physics=rss.MUJOCO_500HZ.with_backend("paper", rss.backend("vbd", iterations=10, particle_self_contact_radius=.0005, particle_self_contact_margin=.0005)),
 render=replace(LAB, scenery='', key_intensity=.90, ambient=(.90,.90,.90)))
scene.add(rss.CameraSpec(name='ego', width=896,height=504,fov_y=43.0644,eye=(-.01384,-.84604,1.37664),look_at=(.09184,.02465,.89629),up=(.05738,.47691,.87708)))
scene.add(rss.CameraSpec(name='overview',width=896,height=504,fov_y=58,eye=(1.65,-2.1,1.8),look_at=(.10,-.05,.65)))
yam=get_embodiment('yam_bimanual')
yam=replace(yam,arms=tuple(replace(arm,home_q=(0,.3,1.7,0,0,0)) for arm in yam.arms))
scene.add(rss.robot(yam,at=(0,-.69,.58,0,0,math.sin(math.pi/4),math.cos(math.pi/4))))
scene.add(rss.slab(name='robot_stand',half=(.39,.13,.21),at=(0,-.70,.21),color=(.16,.17,.18)))
for side,x in [('left',-.31),('right',.31)]:
 scene.add(rss.slab(name=f'{side}_robot_mount',half=(.045,.05,.08),at=(x,-.69,.50),color=(.16,.17,.18)))
scene.add(rss.articulated(name='printer',asset=str(ASSETS/'printer.usda')))
scene.add(rss.articulated(name='paper_drawer',asset=str(ASSETS/'paper_drawer.usda'),joints=(rss.JointSpec(name='slide',q=0,damping=8,friction=3,target_ke=0,target_kd=0),)))
scene.add(rss.articulated(name='front_cover',asset=str(ASSETS/'front_cover.usda'),joints=(rss.JointSpec(name='hinge',q=0,damping=.8,friction=.65,target_ke=0,target_kd=0),)))
scene.add(rss.cylinder(name='sleep_key',radius=.008,half_height=.002,at=(.316,-.259,.980),mass=.006,color=(.14,.23,.43),friction=.7))
scene.add(rss.button('sleep_mode_key','sleep_key',on='printer',travel=.003,press_force=3.5))
scene.add(rss.slab(name='sleep_lcd',half=(.0656,.0397,.0003),at=(.1501,-.3283,.9818),color=(.20,.22,.23)))
scene.add(rss.latch('sleep_mode',button='sleep_mode_key',screen='sleep_lcd',looks={'asleep': None, 'awake': (.45,.78,.95)}))

# Both cartridges dynamic. The old is seated in the leftmost bay, the new on the sill.
scene.add(rss.body(name='old_black_cartridge',asset=str(ASSETS/'cartridge.usda'),at=(-.172,.035,.664),mass=.22,friction=.6))
scene.add(rss.body(name='new_black_cartridge',asset=str(ASSETS/'cartridge.usda'),at=(.64,-.18,.858),quat=(0,0,.70710678,.70710678),mass=.22,friction=.6))
scene.add(rss.box(name='black_toner_socket',half=(.048,.009,.037),at=(-.172,.201,.674),static=True,color=(.08,.09,.08)))
scene.add(rss.snap('old_cartridge_seat','black_toner_socket','old_black_cartridge',break_force=22))
scene.add(rss.snap('new_cartridge_seat','black_toner_socket','new_black_cartridge',break_force=22,state='separate',mated=(0,-.166,-.010,0,0,0,1)))
# Three unused toner modules are fixed fixtures; this task does not operate them.
for i,(x,col) in enumerate(((-.056,(.13,.24,.32)),(.060,(.38,.11,.24)),(.176,(.52,.45,.12)))):
 scene.add(rss.box(name=f'fixed_color_toner_{i}',half=(.043,.157,.025),at=(x,.035,.664),static=True,color=col))

# Sill supporting toner boxes and paper, clear of printer and its drawer.
scene.add(rss.slab(name='windowsill',half=(.29,.28,.024),at=(.655,.00,.809),color=(.74,.75,.73)))
scene.add(rss.slab(name='sill_pedestal',half=(.025,.25,.39),at=(.91,0,.395),color=(.80,.81,.78)))
for name,at,half in (
 ('black_toner_box',(.57,.055,.875),(.19,.064,.042)),
 ('yellow_toner_box',(.63,.180,.875),(.19,.059,.042)),
 ('magenta_toner_box',(.57,.141,.959),(.19,.111,.040)),
 ('spare_yellow_box',(.566,.295,1.041),(.19,.060,.040))):
 scene.add(rss.box(name=name,half=half,at=at,static=True,color=(.60,.46,.29)))
# A small stack represented by three physically deformable paper layers, not a rigid white brick.
# 1.5 mm spacing avoids initial soft/soft overlap in PhysX.
for i in range(3):
 scene.add(rss.paper(name=('paper_stack' if i==0 else f'paper_layer_{i}'),size=(.297,.21),cells=(28,20),
  at=(.421,.036,1.0005+i*.0015),material=replace(PAPER,particle_radius=.0005),color=(.94,.94,.92)))

# Narrow copier alcove, cabinet on left, pale wall and window surround on right.
scene.add(rss.slab(name='floor',half=(1.7,1.4,.025),at=(.2,-.3,-.025),color=(.20,.21,.18)))
scene.add(rss.slab(name='back_wall',half=(1.1,.03,.9),at=(.1,.39,.90),color=(.75,.76,.72)))
scene.add(rss.slab(name='left_cabinet',half=(.25,.34,.95),at=(-.545,.02,.95),color=(.69,.71,.66)))
scene.add(rss.slab(name='cabinet_seam',half=(.001,.002,.58),at=(-.55,-.322,.65),color=(.37,.39,.35)))
scene.add(rss.post(name='cabinet_handle',radius=.008,half_height=.075,at=(-.36,-.339,.65),color=(.54,.56,.52)))
scene.add(rss.slab(name='wood_panel',half=(.272,.012,.24),at=(-.005,.352,1.33),color=(.56,.32,.11)))
scene.add(rss.slab(name='window_reveal',half=(.032,.10,.72),at=(.34,.19,1.02),color=(.85,.85,.81)))
scene.add(rss.slab(name='window_pane',half=(.31,.012,.45),at=(.68,.315,1.55),color=(.86,.89,.89)))
scene.add(rss.slab(name='window_frame_left',half=(.02,.026,.45),at=(.36,.299,1.55),color=(.88,.88,.84)))
scene.add(rss.slab(name='window_frame_bottom',half=(.32,.026,.022),at=(.67,.299,1.106),color=(.88,.88,.84)))

scene.add(rss.paper(name='existing_paper',size=(.297,.21),cells=(28,20),at=(-.1735,-.109,.4995),material=replace(PAPER,particle_radius=.0005),color=(.92,.92,.90)))

FREE_OBJECTS=['existing_paper','paper_drawer','front_cover','sleep_key','old_black_cartridge','new_black_cartridge','paper_stack','paper_layer_1','paper_layer_2']

# Original printed artwork lies on its own surfaces, and has no collision thickness.
def print_surface(name,asset,at):
 scene.add(rss.StaticSpec(name=name,asset=rss.AssetSpec(path=str(ASSETS/(asset+'.usda'))),xform=at,collide=False))
print_surface('card_reader_print','card_reader_label',(.166,-.220,1.0142,0,0,0,1))
print_surface('control_panel_print','console_print',(.194,-.321,.9812,0,0,0,1))
# Front carton faces stand vertically; the lettering turns with their own surfaces.
print_surface('black_box_print','black_box_print',(.57,-.0092,.875,.70710678,0,0,.70710678))
print_surface('magenta_box_print','magenta_box_print',(.57,.0298,.959,.70710678,0,0,.70710678))
print_surface('yellow_box_print','yellow_box_print',(.566,.2348,1.041,.70710678,0,0,.70710678))

# Radiator under the side sill, visible in the clip's lower-looking phases.
scene.add(rss.slab(name='radiator_back',half=(.23,.025,.23),at=(.64,.22,.51),color=(.70,.72,.69)))
for i in range(9):
 scene.add(rss.slab(name=f'radiator_fin_{i}',half=(.013,.045,.22),at=(.425+i*.054,.155,.51),color=(.76,.77,.73)))
scene.add(rss.post(name='radiator_pipe',radius=.012,half_height=.22,at=(.84,-.21,.42),color=(.61,.63,.59)))
scene.add(rss.cylinder(name='radiator_valve',radius=.032,half_height=.04,at=(.84,-.262,.55),quat=(.70710678,0,0,.70710678),static=True,color=(.82,.82,.77)))
