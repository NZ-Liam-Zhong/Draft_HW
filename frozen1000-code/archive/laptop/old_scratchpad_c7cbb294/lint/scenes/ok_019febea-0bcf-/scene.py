# SPDX-License-Identifier: Apache-2.0
"""Keyboard disassembly / cleaning bench, first-frame stationary reconstruction.

Calibrated intrinsics: ref/camera.json. Pose fit: ref/estimated_camera.json.
No robot routine or scripted motion. Every handled rigid prop is free.
"""
from pathlib import Path
from dataclasses import replace
import math
import json
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio.scene.registry import register_cell
from twin_geometry import compound, box_part, cyl_part, top_decal, FlatBrushSpec, SteelWireSpec

ROOT=Path(__file__).resolve().parent
ASSET=ROOT/'assets'
DARK=(.025,.028,.027)
BLACK=(.014,.017,.017)
METAL=(.42,.45,.44)
SATIN=Finish(roughness=.48)
STEEL=Finish(roughness=.27,metallic=.85)
# Own bench frame: zero is at the tabletop, unlike the native floor.
register_cell(rss.CellSpec(name='keyboard_repair_bench',surface_z=.75,ground_z=0.,center=(0.,0.,0.),half=(.72,.39,.375),statics=(rss.StaticSpec(name='table',half_extents=(.72,.34,.018),xform=(-.22,.06,.732,0.,0.,0.,1.),color=(.19,.22,.22),friction=.7,finish=Finish(roughness=.82,texture=str(ASSET/'bench_wear.png'),uv_scale=(2.,2.))),),provenance='Estimated first-frame repair bench; dimensions inferred from a 445 mm full-size keyboard.'))
PHYSICS=rss.BAG_60HZ.with_backend('*',rss.GENERIC.backend_for('rod').with_(rigid_body_contact_buffer_size=1024,rigid_body_particle_contact_buffer_size=2048))
scene=rss.Scene(cell='keyboard_repair_bench',physics=PHYSICS,name='keyboard_stabilizer_cleaning',render=replace(LAB,scenery='',key_intensity=1.6,ambient=(1.2,1.2,1.2),quality='preview'))
# Rotate the stock pair so the shoulders straddle the near edge like the person's arms.
scene.add(rss.robot('yam_bimanual',at=(0.,-.36,.022,0.,0.,math.sqrt(.5),math.sqrt(.5))))
# Each shoulder has a real stand outside the worktop footprint.
for x in (-.31,.31):
 scene.add(rss.slab(name=f'robot_stand_{"left" if x<0 else "right"}',half=(.075,.07,.375),at=(x,-.36,-.375),color=(.15,.16,.16)))

for x,side in [(-.31,'left'),(.31,'right')]:
 scene.add(rss.slab(name='robot_mount_plate_'+side,half=(.065,.060,.011),at=(x,-.36,.011),color=(.23,.25,.24)))

# Full-size keyboard with physical key tops on the one rigid housing.
labels=json.load(open(ASSET/'legends.json'))
legends=str(ASSET/'legends.png');atlas_h=math.ceil(len(labels)/8)*128
parts=[]
key_records=[]
def key(x,y,w,label,h=.014,z=.010):
 parts.append(box_part((x,y,z),(w/2,h/2,.003),(.035,.038,.036),label='key_'+label,finish=SATIN))
 if label in labels:
  i=labels.index(label);u=(i%8)/8;v=1-(i//8+1)*128/atlas_h
  parts.append(top_decal(x,y,z+.00303,w*.90,h*.90,legends,uv=((u,v),(u+1/8,v),(u+1/8,v+128/atlas_h),(u,v+128/atlas_h))))
 key_records.append((x,y,w,label))
# Full-size 15-unit typing block, then separate navigation and number pads.
for i,label in enumerate(['Esc']+[f'F{i}' for i in range(1,13)]):
 key(-.207+i*.021,.059,.016,label,h=.010)
rows=[
 (.036,[('`',1)]+[(c,1) for c in '1234567890-=']+[('Back',2)]),
 (.017,[('Tab',1.5)]+[(c,1) for c in 'QWERTYUIOP[]']+[('\\',1.5)]),
 (-.002,[('Caps',1.75)]+[(c,1) for c in "ASDFGHJKL;'"]+[('Enter',2.25)]),
 (-.021,[('Shift',2.25)]+[(c,1) for c in 'ZXCVBNM,./']+[('Shift',2.75)]),
 (-.042,[('Ctrl',1.25),('Win',1.25),('Alt',1.25),('SPACE',6.25),('Alt',1.25),('Fn',1.25),('Menu',1.25),('Ctrl',1.25)])]
for y,row in rows:
 left=-.216
 for label,units in row:
  width=units*.019
  if label!='SPACE':key(left+width/2,y,width-.002,label)
  left+=width
# Missing spacebar: the elastic stabilizer rests freely in the exposed slot.
parts.append(box_part((-.0854,-.042,.007),(.061,.008,.001),(.012,.013,.012),label='spacebar_recess'))
for x in (-.150,-.020):
 parts.append(box_part((x,-.042,.009),(.0015,.004,.002),(.34,.35,.30),label='stabilizer_seat'))
for y,row in [(.036,['Ins','Home','PgUp']),(.017,['Del','End','PgDn']),(-.021,['','↑','']),(-.042,['←','↓','→'])]:
 for c,label in enumerate(row):
  if label:key(.086+c*.0185,y,.0165,label)
for y,row in [(.036,['Num','/','*','-']),(.017,['7','8','9','+']),(-.002,['4','5','6','+']),(-.021,['1','2','3','Enter']),(-.042,['0','0','.','Enter'])]:
 for c,label in enumerate(row):key(.151+c*.019,y,.017,label)
i=labels.index('AOC');u=(i%8)/8;v=1-(i//8+1)*128/atlas_h
parts.append(top_decal(.108,-.003,.0131,.028,.009,legends,uv=((u,v),(u+1/8,v),(u+1/8,v+128/atlas_h),(u,v+128/atlas_h))))
# Rounded front lip is represented by two stepped bars rather than a flat front rectangle.
parts.extend([box_part((0.,-.069,.004),(.211,.007,.003),DARK,label='palm_lip',finish=Finish(roughness=.32)),box_part((0.,.074,.005),(.216,.003,.003),DARK,label='rear_rim')])
keyboard=scene.add(compound('keyboard',(.2225,.0775,.005),at=(0.,.010,.0056),color=DARK,parts=parts,mass=.62,friction=.65,contact_gap=.0005,finish=SATIN))

# Detached black rear shell, still free so it can be lifted as in seconds 4-8.
tray_parts=[box_part((0.,-.090,.008),(.235,.003,.010),BLACK,label='front_rim'),box_part((0.,.090,.008),(.235,.003,.010),BLACK,label='rear_rim'),box_part((-.233,0.,.008),(.0025,.087,.010),BLACK,label='left_rim'),box_part((.233,0.,.008),(.0025,.087,.010),BLACK,label='right_rim')]
for x in np.linspace(-.195,.195,9):
 tray_parts.append(cyl_part((float(x),.052,.003),.003,.003,(.045,.048,.045),label='screw_post'))
tray=scene.add(compound('keycap_tray',(.235,.087,.002),at=(.002,.255,.0025),color=(.018,.022,.021),parts=tray_parts,mass=.18,friction=.65,contact_gap=.0003,finish=Finish(roughness=.4)))
# Individually disconnected volumetric silicone switch cups, one native soft actor.
switches=scene.add(rss.SoftSpec(name='silicone_switches',asset=rss.AssetSpec(path=str(ASSET/'silicone_domes.npz')),pose=(.002,.255,.0048),material=rss.SoftMaterialSpec(young=4.e5,poisson=.40,density=1100.,mass_damping=.8,stiffness_damping=.003,friction=.65,contact_penalty=1.e9,particle_radius=.0003,sdf_resolution=.0015),settle_frames=40,settle_substeps=4,color=(.82,.84,.80),finish=Finish(roughness=.65)))

# Spring-steel stabilizer: free native elastic rod, seated on the front film for rest stability.
# The video holds it above the keyboard; the unattended twin supplies the broad film as support.
wire_nodes=[(-.156,-.110,.0012),(-.156,-.104,.0012),(-.043,-.104,.0012),(-.043,-.110,.0012)]
wire=scene.add(SteelWireSpec(name='stabilizer_wire',nodes=tuple(wire_nodes),radius=.00065,density=7800.,bend_ke=.3,bend_kd=.02,stretch_ke=2.e5,stretch_kd=.5,contact_ke=1.e5,contact_kd=.5,contact_gap=.0003,mu_base=1.,mu_cable=1.,allow_grasp_latch=False,filter_fingertip_scenery=False,color=(.56,.58,.55),finish=STEEL))
# Printed PET contact membrane lies flat at the front of the keyboard.
pet=rss.ClothMaterialSpec(tri_ke=2.e4,tri_ka=2.e4,edge_ke=.004,edge_kd=.0003,areal_density=.20,particle_radius=.00045,thickness=.0003,friction=.6,contact_ke=2.e4,contact_kd=.1)
membrane=scene.add(rss.sheet(name='keyboard_membrane',size=(.430,.115),cells=(58,16),at=(-.281,-.159,.0006),material=pet,settle_frames=40,settle_substeps=4,color=(.64,.69,.63),opacity=.62,finish=Finish(roughness=.39,opacity=.70,texture=str(ASSET/'membrane_traces.png'),uv_scale=(1/.430,1/.115))))
# Native brush material, laid on its side at the left of the workspace.
brush=scene.add(FlatBrushSpec(name='cleaning_brush',at=(-.530,-.060,.0062),sole=(.030,.0025,.002),rows=2,columns=16,bristle_length=.025,bristle_radius=.00033,bristle_segments=4,flare=.12,grip_length=.126,grip_radius=.004,color=(.72,.74,.69),handle_color=(.015,.019,.018),handle_density=650.,material=rss.brush(material='nylon').material))

# Clear violet-handled screwdriver on the membrane; shaft points to the right.
parts=[cyl_part((.030,0.,0.),.0014,.032,(.50,.53,.52),quat=(0.,math.sqrt(.5),0.,math.sqrt(.5)),label='shaft',finish=STEEL),box_part((-.035,0.,0.),(.007,.006,.006),(.65,.025,.015),label='red_end_cap')]
purple=scene.add(compound('violet_screwdriver',(.023,.007,.006),at=(.017,-.103,.007),color=(.30,.20,.40),parts=parts,mass=.036,friction=.65,contact_gap=.0003,finish=Finish(roughness=.22,opacity=.60)))

# Calibrated camera: no poses were supplied, so solvePnP on the keyboard corners.
cal=json.load(open(ROOT/'ref'/'estimated_camera.json'))
eye=np.array(cal['eye_surface'])+np.array((0.,0.,.75))
forward=np.array(cal['forward'])
scene.add(rss.CameraSpec(name='phone',width=1920,height=1080,fov_y=75.29523781003185,fx=718.716552734375,fy=700.0000438319317,cx=960.,cy=540.,eye=tuple(eye),look_at=tuple(eye+forward),up=tuple(cal['up'])))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=47.,eye=(.90,-.55,1.13),look_at=(-.08,.08,.77)))
FREE_OBJECTS=['keyboard','keycap_tray','silicone_switches','stabilizer_wire','keyboard_membrane','cleaning_brush','violet_screwdriver']

# Surrounding repair tools. All tools that a person could lift remain dynamic.
qz=lambda a:(0.,0.,math.sin(a/2),math.cos(a/2))
ydriver_parts=[cyl_part((-.101,0.,0.),.0018,.060,(.48,.51,.49),quat=(0.,math.sqrt(.5),0.,math.sqrt(.5)),label='steel_shaft',finish=STEEL),box_part((-.041,0.,0.),(.006,.012,.010),(.70,.65,.022),label='yellow_collar'),box_part((.040,0.,0.),(.005,.010,.008),(.70,.65,.022),label='yellow_end')]
for y in (-.0108,.0108):ydriver_parts.append(box_part((0.,y,.003),(.030,.0012,.002),(.68,.62,.035),label='yellow_rubber_grip'))
scene.add(compound('yellow_screwdriver',(.038,.011,.009),(.279,.360,.0095),(.055,.065,.048),ydriver_parts,mass=.078,friction=.6,contact_gap=.0003,finish=Finish(roughness=.43)))
# Rounded ivory utility scraper, rivets and short exposed steel blade.
scrape_parts=[cyl_part((0.,-.034,0.),.013,.0054,(.64,.60,.40),label='rounded_end'),cyl_part((0.,.034,0.),.013,.0054,(.64,.60,.40),label='rounded_top'),box_part((0.,.057,-.002),(.012,.015,.0013),(.40,.43,.43),label='blade',finish=STEEL)]
for y in (-.022,.024):scrape_parts.append(cyl_part((0.,y,.0056),.0016,.0002,(.18,.19,.15),collide=False,label='rivet',finish=STEEL))
scene.add(compound('ivory_scraper',(.013,.034,.0054),(-.414,.021,.0058),(.64,.60,.40),scrape_parts,mass=.032,friction=.65,contact_gap=.0003,quat=qz(-.12),finish=Finish(roughness=.65)))
# Clear test screwdriver and metal straightedge, separated in depth on the tabletop.
clear_parts=[cyl_part((.064,0.,0.),.0014,.035,(.43,.46,.44),quat=(0.,math.sqrt(.5),0.,math.sqrt(.5)),label='shaft',finish=STEEL),box_part((-.027,0.,0.),(.003,.009,.007),(.40,.45,.39),label='handle_end')]
scene.add(compound('clear_screwdriver',(.027,.008,.007),(-.354,.025,.0081),(.55,.60,.50),clear_parts,mass=.025,friction=.6,contact_gap=.0003,quat=qz(.80),finish=Finish(roughness=.23,opacity=.52)))
scene.add(rss.box(name='steel_straightedge',half=(.044,.0035,.0006),at=(-.333,-.017,.0009),quat=qz(.63),color=(.48,.54,.53),finish=STEEL,mass=.008,friction=.6,contact_gap=.0003))
# Slim exposed controller PCB with gold edge contacts and three components.
pcbparts=[box_part((0.,-.007,.0012),(.037,.001,.0008),(.46,.32,.065),label='copper_edge',finish=STEEL)]
for x in (-.022,0.,.022):pcbparts.append(box_part((x,0.,.002),(.005,.003,.0013),(.012,.017,.013),label='IC'))
for x in np.linspace(-.032,.032,14):pcbparts.append(box_part((float(x),-.006,.0022),(.0006,.002,.0002),(.63,.50,.16),collide=False,label='gold_contact',finish=STEEL))
scene.add(compound('controller_pcb',(.038,.007,.001),(-.243,.113,.0014),(.05,.19,.12),pcbparts,mass=.008,friction=.65,contact_gap=.0003,quat=qz(.10)))
scene.add(rss.cylinder(name='round_metal_lid',radius=.045,half_height=.0022,at=(-.460,.255,.0025),color=(.31,.35,.32),finish=Finish(roughness=.47,metallic=.65),mass=.025,friction=.6,contact_gap=.0003))
# Phone at the left edge; the black glass is a non-colliding surface on its free case.
phoneparts=[box_part((0.,0.,.0041),(.030,.058,.0003),(.008,.012,.013),collide=False,label='glass_screen',finish=Finish(roughness=.12)),cyl_part((0.,-.064,.004),.0028,.0003,(.08,.09,.09),collide=False,label='button')]
scene.add(compound('spare_phone',(.034,.070,.004),(-.565,.034,.0045),(.035,.030,.026),phoneparts,mass=.16,friction=.7,contact_gap=.0003,quat=qz(-.15),finish=Finish(roughness=.38)))
# Paper is a plastic-hinge sheet, and the thin plastic bag is the native two-layer bag.
paper_mat=rss.PaperMaterialSpec(tri_ke=1.e4,tri_ka=1.e4,edge_ke=.002,edge_kd=.0002,areal_density=.085,particle_radius=.00035,thickness=.00015,friction=.65,contact_ke=2.e4,contact_kd=.1,yield_angle=.3)
scene.add(rss.paper(name='white_tissue',size=(.115,.090),cells=(16,12),at=(-.375,.220,.0005),material=paper_mat,settle_frames=40,settle_substeps=4,color=(.78,.80,.75),finish=Finish(roughness=.95)))
scene.add(rss.paper(name='green_paper',size=(.076,.052),cells=(12,8),at=(-.401,.062,.0005),material=paper_mat,settle_frames=40,settle_substeps=4,color=(.54,.66,.45),finish=Finish(roughness=.85,texture=str(ASSET/'green_paper.png'),uv_scale=(1/.076,1/.052))))
scene.add(rss.paper(name='white_label',size=(.032,.025),cells=(6,5),at=(-.103,.113,.0005),material=paper_mat,settle_frames=40,settle_substeps=4,color=(.86,.87,.83)))
# A tiny torn-paper scrap beside the keyboard.
scene.add(rss.paper(name='paper_scrap',size=(.021,.012),cells=(5,3),at=(-.265,.038,.0005),material=paper_mat,settle_frames=40,settle_substeps=4,color=(.82,.83,.78),quat=qz(.4)))
bag_mat=replace(rss.bags.CANVAS,thickness=.00025,areal_density=.06,shell_young=2.e5,particle_radius=.0012,friction=.55)
scene.add(rss.bag(name='clear_parts_bag',size=(.22,.16),cells=(18,12),at=(-.664,.260,.0015),quat=qz(.2),material=bag_mat,lip=.052,lip_angle=1.3,self_contact=True,mass_damping=12.,stiffness_damping=.004,settle_frames=40,settle_substeps=4,color=(.72,.78,.74),opacity=.36,finish=Finish(roughness=.37,opacity=.36)))
FREE_OBJECTS += ['yellow_screwdriver','ivory_scraper','clear_screwdriver','steel_straightedge','controller_pcb','round_metal_lid','spare_phone','white_tissue','green_paper','white_label','paper_scrap','clear_parts_bag']

# Bench structure and room, built as geometry that also holds up from the side camera.
for x in (-.88,.44):
 for y in (-.22,.34):
  scene.add(rss.slab(name=f'bench_leg_{x}_{y}',half=(.023,.023,.357),at=(x,y,-.393),color=(.17,.18,.16)))
scene.add(rss.slab(name='bench_rear_rail',half=(.72,.012,.018),at=(-.22,.393,.012),color=(.20,.20,.17)))
scene.add(rss.slab(name='room_wall',half=(2.,.025,1.25),at=(-.1,1.90,.50),color=(.54,.57,.52)))
scene.add(rss.slab(name='room_floor',half=(2.,2.,.012),at=(0.,.40,-.762),color=(.24,.22,.18)))
scene.add(rss.slab(name='wall_skirting',half=(2.,.035,.12),at=(0.,1.85,-.63),color=(.23,.13,.10)))
# Cream plastic chair beyond the left side of the table.
chair_parts=[box_part((0.,.105,.245),(.15,.022,.205),(.59,.59,.46),label='back'),box_part((0.,.102,.15),(.11,.025,.065),(.49,.51,.40),label='back_inset')]
for x in (-.115,.115):
 for y in (-.095,.095):chair_parts.append(box_part((x,y,-.235),(.018,.018,.235),(.52,.51,.40),label='leg'))
scene.add(compound('cream_chair',(.15,.13,.021),(-.67,1.02,-.28),(.61,.60,.47),chair_parts,static=True,finish=Finish(roughness=.6)))
# Pink wire storage crate; the open grid is geometry, rather than a photograph.
crate_parts=[]
for x in np.linspace(-.185,.185,13):
 for y in (-.16,.16):crate_parts.append(box_part((float(x),y,.14),(.0016,.0016,.14),(.43,.13,.19),label='wire_vertical'))
for z in np.linspace(.02,.27,10):
 for y in (-.16,.16):crate_parts.append(box_part((0.,y,float(z)),(.19,.0017,.0017),(.43,.13,.19),label='wire_horizontal'))
for y in np.linspace(-.16,.16,11):
 for x in (-.19,.19):crate_parts.append(box_part((x,float(y),.14),(.0016,.0016,.14),(.43,.13,.19),label='side_wire'))
for x in (-.19,.19):crate_parts.append(box_part((x,0.,.28),(.004,.16,.004),(.46,.15,.21),label='top_rail'))
crate_parts.append(box_part((0.,0.,.28),(.19,.16,.005),(.26,.17,.17),label='lid'))
scene.add(compound('pink_storage_crate',(.19,.16,.008),(-.16,1.03,-.18),(.37,.12,.17),crate_parts,static=True))
# Grey case and a red object resting on that crate (unhandled background fixtures).
scene.add(compound('grey_case',(.15,.115,.035),(-.175,1.03,.140),(.21,.23,.22),[box_part((0.,0.,.029),(.13,.105,.012),(.29,.31,.30),label='top_pad')],static=True,finish=Finish(roughness=.95)))
scene.add(compound('red_helmet',(.070,.065,.055),(-.23,1.03,.236),(.45,.035,.028),[box_part((-.055,0.,.028),(.010,.065,.008),(.61,.55,.17),label='stripe')],static=True,finish=Finish(roughness=.4)))
# The rear service table, covered by real cloth with its top edge fixed to the table.
scene.add(compound('rear_table',(.40,.24,.018),(.43,1.19,.14),(.15,.17,.15),[box_part((-.33,.15,-.45),(.025,.025,.43),(.20,.21,.18),label='leg_l'),box_part((.33,.15,-.45),(.025,.025,.43),(.20,.21,.18),label='leg_r')],static=True))
cloth_mat=rss.ClothMaterialSpec(tri_ke=2.e5,tri_ka=2.e5,tri_kd=.1,edge_ke=.1,edge_kd=.02,areal_density=.24,particle_radius=.0008,thickness=.0005,friction=.6,contact_ke=2.e4,contact_kd=.1)
scene.add(rss.sheet(name='teal_tablecloth',size=(.775,.30),cells=(32,16),at=(.055,.935,-.14),quat=(math.sqrt(.5),0.,0.,math.sqrt(.5)),material=cloth_mat,held_by='rear_table',particle_sets=(('held',lambda p:p[:,2]>.157),),settle_frames=40,settle_substeps=4,color=(.025,.21,.18),finish=Finish(roughness=.94)))
# A black office chair on the right, with broad upholstered back and arm loops.
blackchair_parts=[box_part((0.,.11,.22),(.135,.025,.19),(.015,.022,.020),label='padded_back',finish=Finish(roughness=.86)),box_part((0.,0.,-.21),(.020,.020,.20),(.04,.045,.042),label='column')]
for x in (-.17,.17):
 blackchair_parts.extend([box_part((x,0.,.12),(.014,.13,.015),(.02,.025,.023),label='armrest'),box_part((x,.095,.06),(.012,.012,.06),(.02,.025,.023),label='arm_post')])
scene.add(compound('black_office_chair',(.16,.15,.030),(.55,.70,-.29),(.025,.031,.029),blackchair_parts,static=True,quat=qz(-.35)))
# White tall appliance and red/brown panels at the right of the room.
scene.add(compound('white_cabinet',(.17,.22,.51),(1.12,1.14,-.20),(.65,.69,.65),[box_part((0.,-.224,.20),(.008,.008,.25),(.16,.18,.16),label='door_seam'),box_part((-.13,-.23,.23),(.012,.012,.14),(.36,.39,.35),label='handle')],static=True,quat=qz(-.12),finish=Finish(roughness=.52)))
scene.add(rss.slab(name='brown_wall_panel',half=(.24,.025,.40),at=(1.10,.86,-.35),color=(.26,.09,.055)))
scene.add(rss.slab(name='red_storage_case',half=(.105,.16,.31),at=(1.03,.58,-.20),color=(.47,.025,.023)))
scene.add(rss.slab(name='violet_wall_strip',half=(.07,.02,.55),at=(.72,1.77,.14),color=(.31,.26,.35)))
scene.add(rss.slab(name='orange_folder',half=(.034,.025,.13),at=(.65,1.52,.18,*qz(-.08)),color=(.61,.20,.014)))
# Distant clutter on the rear table is represented as individual solid objects.
rng=np.random.default_rng(12)
for i in range(24):
 x=float(rng.uniform(.11,.73));y=float(rng.uniform(.96,1.30));h=float(rng.uniform(.008,.042))
 col=[(.13,.16,.14),(.53,.51,.43),(.55,.55,.50),(.28,.17,.10)][i%4]
 scene.add(rss.box(name=f'rear_spare_{i:02d}',half=(float(rng.uniform(.010,.026)),float(rng.uniform(.010,.030)),h),at=(x,y,.159+h),static=True,color=col,quat=qz(float(rng.uniform(-.9,.9)))))
# Dusting target regions are metadata for later task evaluation; neither constrains the props.
scene.add(rss.RegionSpec(name='wire_rest_area',frame='',xy_ranges=(-.27,.08,-.13,.16),z_range=(.001,.04)))
scene.add(rss.RegionSpec(name='keyboard_cleaning_area',frame='',xy_ranges=(-.20,-.05,.20,.06),z_range=(.01,.05)))

FREE_OBJECTS += ['teal_tablecloth']

# The orange-lidded jar at the far-left edge of the reference is a closed, unhandled prop.
scene.add(compound('orange_lidded_jar',(.030,.030,.060),(-.842,.350,.065),(.53,.53,.42),[cyl_part((0.,0.,0.),.042,.065,(.53,.53,.42),label='jar_body'),cyl_part((0.,0.,.078),.044,.012,(.61,.20,.075),label='closed_cap'),cyl_part((0.,0.,-.018),.0425,.020,(.35,.13,.075),label='label_band')],static=True,finish=Finish(roughness=.55)))
# A second plastic storage bag rests on the cream chair seat for stationary support.
scene.add(rss.bag(name='white_storage_bag',size=(.22,.18),cells=(14,10),at=(-.67,1.02,-.2575),material=bag_mat,lip=.035,lip_angle=1.2,self_contact=True,mass_damping=12.,stiffness_damping=.004,settle_frames=40,settle_substeps=4,color=(.80,.82,.77),opacity=.85,finish=Finish(roughness=.67,opacity=.85)))
FREE_OBJECTS += ['white_storage_bag']

# Observation previews need not render every physics tick on this stationary twin.
BUILD = {'render_every': 60}

# The background crate is raised on a closed storage plinth; its underside is supported.
scene.add(rss.slab(name='crate_storage_base',half=(.17,.14,.281),at=(-.16,1.03,-.469),color=(.24,.10,.13)))

# Solid front panel behind the rear table's covering supplies contact support.
scene.add(rss.slab(name='rear_table_front_panel',half=(.3875,.005,.15),at=(.4425,.941,-.01),color=(.04,.15,.13),friction=.7))

scene.add(rss.post(name='office_chair_base',radius=.16,half_height=.025,at=(.55,.70,-.725),color=(.025,.031,.029)))
