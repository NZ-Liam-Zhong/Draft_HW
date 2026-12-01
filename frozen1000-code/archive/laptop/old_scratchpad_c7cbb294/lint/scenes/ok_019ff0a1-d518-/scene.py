"""A stable starting layout for sealing and displaying hair accessories.
All coordinates are metres in a custom counter surface frame; no routines.
"""
from dataclasses import replace
from pathlib import Path
import math
import robosimstudio as rss
from robosimstudio.core.render import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio.specs import CellSpec, AssetSpec
from robosimstudio.specs.arrangement import backend
from robosimstudio_materials.bag import CANVAS
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio_materials.paper import CARDBOARD
CARDBOARD=replace(CARDBOARD,particle_radius=.001,contact_ke=5e4,contact_kd=.1)
import display_geometry

A=Path(__file__).parent/'assets'
rss.register_cell(CellSpec(name='accessory_counter',surface_z=.75,center=(0,0,0),half=(.95,.38,.375)))
physics=rss.BAG_60HZ.with_backend('*',backend('vbd',rigid_body_contact_buffer_size=256,rigid_body_particle_contact_buffer_size=2048))
scene=rss.Scene(cell='accessory_counter',physics=replace(physics,substeps=2),name='bow_and_comb_display',render=replace(LAB,scenery='',key_intensity=1.15,ambient=(.85,.85,.85)))
# The YAM faces the rack from the operator's side; its bases stand on their own clear plinth.
scene.add(rss.robot('yam_bimanual',at=(0,-.30,.30,0,0,.70710678,.70710678)))
scene.add(rss.slab(name='robot_plinth',half=(.41,.08,.15),at=(0,-.30,.15),color=(.23,.24,.25)))
wood=Finish(texture=str(A/'oak.png'),uv_scale=(1.3,10),roughness=.38)
scene.add(rss.slab(name='counter',half=(1.05,.40,.025),at=(0,-.01,-.025),color=(.65,.40,.18),finish=wood))
# Primary flexible pink pouch, rested rather than held in human hands.
film=replace(CANVAS,thickness=.0003,areal_density=.10,particle_radius=.004,shell_young=2e6,friction=.6)
scene.add(rss.bag(name='pink_bow_pouch',size=(.18,.155),cells=(18,16),at=(.13,-.09,.006),material=film,lip=.030,lip_angle=.06,mass_damping=20,stiffness_damping=.002,entity='filled_hangtab_bag',color=(1,.47,.69),opacity=.15,finish=Finish(texture=str(A/'pouch_print.png'),uv_scale=(5,6.45),roughness=.21,opacity=.15),settle_frames=240,settle_substeps=2))
scene.add(rss.seal('pink_bow_pouch_seal','pink_bow_pouch',break_force=1.5,points=3,state='open'))
# Loose fabric bow placed with its pouch; its floral print is procedural.
fabric=ClothMaterialSpec(shell='membrane',thickness=.0006,areal_density=.20,particle_radius=.0015,tri_ke=1e4,tri_ka=1e4,tri_kd=.02,edge_ke=.15,edge_kd=.001,friction=.6,zero_rest_angle=False)
scene.add(rss.sheet(name='black_floral_bow',mesh='mesh',asset=AssetSpec(path=str(A/'bow.obj')),at=(.13,-.09,.006),entity='pouch_fabric',material=fabric,color=(.12,.11,.13),finish=Finish(texture=str(A/'floral.png'),uv_scale=(12,12),roughness=.75),settle_frames=240,settle_substeps=2))
scene.add(rss.paper(name='purple_comb_card',mesh='mesh',asset=AssetSpec(path=str(A/'comb_card.obj')),at=(.005,.035,.0105),material=CARDBOARD,color=(.96,.94,.90),settle_frames=240,settle_substeps=2))
scene.add(rss.body(name='purple_comb',asset=AssetSpec(path=str(A/'purple_comb.obj'),material_colors=True,approximate='bounding_box'),at=(.075,.125,.0145),mass=.025,friction=.65))
scene.add(rss.CameraSpec(name='phone',width=1920,height=1080,fov_y=75.29523781,fx=741.316345,fy=700.000044,cx=960,cy=540,eye=(.0,-.30,1.23),look_at=(.0,.25,.77)))
FREE_OBJECTS=['pink_bow_pouch','black_floral_bow','purple_comb_card','purple_comb']

# White polypropylene bins: open interiors, separate slab walls.
def bin_tray(name,cx,cy,w,d,h):
    scene.add(rss.slab(name=name,half=(w/2,d/2,.005),at=(cx,cy,.005),color=(.88,.90,.88),finish=Finish(roughness=.4)))
    for tag,x,y,hx,hy in [('front',cx,cy-d/2+.005,w/2,.005),('back',cx,cy+d/2-.005,w/2,.005),('left',cx-w/2+.005,cy,.005,d/2-.011),('right',cx+w/2-.005,cy,.005,d/2-.011)]:
        scene.add(rss.slab(name=f'{name}_{tag}',half=(hx,hy,h/2),at=(x,y,h/2+.010),color=(.91,.92,.90),finish=Finish(roughness=.35)))
    for tag,y in [('front',cy-d/2),('back',cy+d/2)]:
        scene.add(rss.slab(name=f'{name}_{tag}_rim',half=(w/2+.006,.008,.005),at=(cx,y,h+.012),color=(.95,.95,.92)))
bin_tray('accessory_bin',.16,.14,.43,.29,.115)
bin_tray('stock_bin',.635,.14,.43,.29,.115)
# Slatwall is actual oak panels, with dark horizontal joints.
for k in range(9):
    z=.06+k*.145
    scene.add(rss.slab(name=f'wood_wall_{k:02}',half=(1.05,.018,.0715),at=(0,.345,z),color=(.65,.40,.18),finish=wood))
for x in [-.87,.89]:
    scene.add(rss.slab(name=f'rack_standard_{"left" if x<0 else "right"}',half=(.006,.011,.63),at=(x,.315,.61),color=(.06,.055,.05)))
scene.add(rss.slab(name='display_rail',half=(1.02,.012,.012),at=(0,.300,.66),color=(.035,.034,.032),finish=Finish(roughness=.3,metallic=.7)))
# Rack pegs, all physical rods pointing out from the slatwall.
def hook(name,x):
    scene.add(rss.post(name=name,radius=.0035,half_height=.104,at=(x,.201,.674,.70710678,0,0,.70710678),color=(.035,.032,.030),finish=Finish(roughness=.28,metallic=.75)))
    scene.add(rss.post(name=name+'_tip',radius=.0035,half_height=.012,at=(x,.098,.684),color=(.035,.032,.03)))
    scene.add(rss.slab(name=name+'_mount',half=(.023,.005,.007),at=(x,.282,.704),color=(.04,.035,.03)))
for name,x in [('display_left_hook',-.69),('bow_hook',-.12),('comb_hook',.14),('display_right_hook',.62)]:hook(name,x)
# Small timer fixed to the slatwall, beneath the old bow stock.
scene.add(rss.slab(name='timer',half=(.038,.012,.044),at=(-.62,.307,.32),color=(.88,.87,.89)))
scene.add(rss.slab(name='timer_lcd',half=(.028,.002,.021),at=(-.62,.293,.329),color=(.13,.16,.16)))
for k in range(3):scene.add(rss.slab(name=f'timer_button_{k}',half=(.007,.003,.007),at=(-.642+.022*k,.292,.289),color=(.08,.55,.76)))
# Existing display stock hangs by a punched tab on real rods.
from display_geometry import HangtabBag
hang_q=(-.5,-.5,-.5,.5)
for i,(x,col) in enumerate([(-.69,(1,.55,.74)),(-.43,(.95,.52,.69)),(.62,(.96,.85,.79))]):
    name=f'hanging_pouch_{i}'
    scene.add(rss.bag(name=name,entity='filled_hangtab_bag',size=(.18,.155),cells=(18,16),at=(x-.0048,.16,.569),quat=hang_q,lip=.030,lip_angle=0,mass_damping=20,stiffness_damping=.002,material=film,color=col,opacity=.75,settle_frames=240,settle_substeps=2))
    FREE_OBJECTS.append(name)
# An extra peg for the central old stock; the target hooks remain empty.
hook('display_middle_hook',-.43)

# Stock is deliberately loose, with gaps between cards instead of a tightly packed pile.
card_finish=Finish(texture=str(A/'card_print.png'),uv_scale=(7.14,5.56),roughness=.68)
for i,(x,y) in enumerate([(-.57,-.12),(-.39,-.12),(-.48,.115)]):
    n=f'loose_bow_card_{i}'
    scene.add(rss.paper(name=n,size=(.16,.18),cells=(8,9),at=(x-.08,y-.09,.001),material=CARDBOARD,color=(.98,.96,.94),finish=card_finish,settle_frames=240,settle_substeps=2))
    FREE_OBJECTS.append(n)
# Two more bows, the plain black one and a pale patterned one from the spill on the left.
for i,(x,y,col) in enumerate([(-.57,-.12,(.025,.025,.03)),(-.48,.115,(.86,.83,.77))]):
    n=f'loose_bow_{i}'
    scene.add(rss.sheet(name=n,entity='pouch_fabric',mesh='mesh',asset=AssetSpec(path=str(A/'bow.obj'),scale=.9),at=(x,y,.003),material=fabric,color=col,settle_frames=240,settle_substeps=2))
    FREE_OBJECTS.append(n)
for i,(x,y) in enumerate([(.44,.015),(.57,.015),(.70,.015),(.44,.15),(.57,.15),(.70,.15)]):
    n=f'stock_card_{i}'
    scene.add(rss.paper(name=n,size=(.112,.115),cells=(7,7),at=(x,y,.011),material=CARDBOARD,color=(.98,.96,.93),finish=card_finish,settle_frames=240,settle_substeps=2))
    FREE_OBJECTS.append(n)
    n=f'stock_comb_{i}'
    scene.add(rss.body(name=n,asset=AssetSpec(path=str(A/'purple_comb.glb'),scale=.48,approximate='bounding_box'),at=(x+.056,y+.055,.0122),mass=.012,friction=.5,color=[(.65,.41,.77),(.94,.60,.72),(.43,.72,.70)][i%3]))
    FREE_OBJECTS.append(n)
# Flat unused pink pouches to the left of the working cards.
for i,(x,y) in enumerate([(-.77,-.16),(-.76,.07)]):
    n=f'empty_pink_pouch_{i}'
    scene.add(rss.bag(name=n,entity='hangtab_bag',size=(.18,.155),cells=(12,10),at=(x,y,.005),material=film,lip=.030,lip_angle=0,color=(.98,.39,.64),opacity=.85,settle_frames=240,settle_substeps=2))
    FREE_OBJECTS.append(n)

# Real cloth bows within the already hanging merchandise envelopes.
for i,(x,col) in enumerate([(-.69,(.12,.11,.13)),(-.43,(.40,.035,.11)),(.62,(.90,.80,.67))]):
    n=f'display_bow_{i}'
    scene.add(rss.sheet(name=n,entity='pouch_fabric',mesh='mesh',asset=AssetSpec(path=str(A/'bow.obj'),scale=.9),at=(x-.0048,.161,.55),quat=(-.70710678,0,0,.70710678),material=fabric,color=col,finish=(Finish(texture=str(A/'floral.png'),uv_scale=(12,12),roughness=.75) if i==0 else None),settle_frames=240,settle_substeps=2))
    FREE_OBJECTS.append(n)

# Additional loose accessory cards and bows inside the mixed bin.
for i,(y,col) in enumerate([(.025,(.52,.76,.84)),(.155,(.96,.67,.75))]):
    n=f'bin_bow_card_{i}'
    scene.add(rss.paper(name=n,size=(.12,.11),cells=(8,7),at=(.185,y,.0105),material=CARDBOARD,color=(.98,.96,.94),finish=card_finish,settle_frames=240,settle_substeps=2))
    FREE_OBJECTS.append(n)
    n=f'bin_bow_{i}'
    scene.add(rss.sheet(name=n,entity='pouch_fabric',mesh='mesh',asset=AssetSpec(path=str(A/'bow.obj'),scale=.65),at=(.245,y+.055,.013),material=fabric,color=col,settle_frames=240,settle_substeps=2))
    FREE_OBJECTS.append(n)
# A solid cabinet base supports the counter down to the floor; its unseen interior is unspecified.
scene.add(rss.slab(name='counter_base',half=(1.05,.39,.35),at=(0,-.01,-.40),color=(.49,.29,.12),finish=wood))
