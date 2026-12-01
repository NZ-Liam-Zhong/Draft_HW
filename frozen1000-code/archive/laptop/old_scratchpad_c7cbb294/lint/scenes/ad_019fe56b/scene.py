"""Industrial sewing station reconstructed from the first frame of ref/clip.mp4.
All coordinates are metres; void work frame is the floor. No task routine.
"""
from dataclasses import replace
import math
from pathlib import Path
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish

ROOT = Path(__file__).parent
WHITE = (0.83, 0.82, 0.77)
STEEL = (0.45, 0.47, 0.46)
PAINT = Finish(roughness=0.36)
METAL = Finish(roughness=0.25, metallic=0.85)
scene = rss.Scene(cell="void", name="industrial_sewing_station",
    render=replace(LAB, scenery="", key_intensity=.80, ambient=(.50, .50, .50)))
scene.add(rss.CameraSpec(name="phone", width=1920, height=1080,
        fx=751.4357299804688, fy=710.769343748322, cx=960, cy=540, fov_y=74.45079016919966,
        eye=(-0.03,-0.20,1.10), look_at=(-0.03,-0.055,0.75)))

def slab(name, half, at, color=WHITE, finish=PAINT, **kw):
    return scene.add(rss.slab(name=name, half=half, at=at, color=color, finish=finish, **kw))
def cyl(name, radius, half_height, at, color=STEEL, quat=(0,0,0,1), collide=False, **kw):
    return scene.add(rss.post(name=name, radius=radius, half_height=half_height,
        at=(*at,*quat), color=color, finish=METAL, collide=collide, **kw))

# The custom table avoids the starter bench's unrelated proportions.
slab("sewing_table", (.75,.30,.021), (.10,.09,.729), (1,1,1), Finish(roughness=.75, texture=str(ROOT/"assets/laminate.png"), uv_scale=(4,4)))
slab("machine_bed", (.275,.115,.003), (.285,.075,.753), (0.54,.55,.47))
slab("needle_plate", (.040,.031,.0008), (.052,.015,.7568), (.55,.57,.57), METAL)
slab("robot_mount", (.36,.095,.025), (0,-.52,.625), (.13,.13,.13))
from robosimstudio.robots.registry import get_embodiment
yam=get_embodiment("yam_bimanual")
left_q=(-.189371,1.465086,1.235913,-1.341624,0,-1.760167)
right_q=(.509219,1.580791,1.345828,-1.335834,0,-1.061577)
yam=replace(yam,arms=(replace(yam.arms[0],home_q=left_q),replace(yam.arms[1],home_q=right_q)))
scene.add(rss.robot(yam, at=(0,-.52,.65,0,0,math.sin(math.pi/4),math.cos(math.pi/4))))

# A thin woven cotton strip, simulated by robosimstudio_materials.cloth.
cloth_material = rss.ClothMaterialSpec(shell="membrane", thickness=.0008,
    areal_density=.22, particle_radius=.00065, tri_ke=2000, tri_ka=2000,
    tri_kd=.02, edge_ke=.003, edge_kd=.0001, friction=.55,
    contact_ke=1e4, contact_kd=10)
fabric_strip = scene.add(rss.sheet(name="fabric_strip", size=(.31,.032), cells=(60,6),
    at=(-.255,-.040,.7585), quat=(0,0,math.sin(.067),math.cos(.067)), material=cloth_material,
    color=(.86,.86,.84), finish=Finish(roughness=.95,texture=str(ROOT/"assets/weave.png"),uv_scale=(200,200)), settle_frames=120, settle_substeps=16))

# Cast-iron housing; the throat below the bridge is genuinely open.
def mesh(name, file, at, color=WHITE, finish=PAINT, **kw):
    return scene.add(rss.StaticSpec(name=name, asset=rss.AssetSpec(path=str(ROOT/"assets"/file),approximate="bounding_box"),
        xform=(*at,0,0,0,1), color=color, finish=finish, **kw))
mesh("machine_head", "head.obj", (.066,.070,.918))
mesh("machine_arm", "arm.obj", (.307,.105,.974))
mesh("machine_column", "column.obj", (.535,.105,.876))
mesh("head_faceplate", "face.obj", (.014,.070,.918), (.77,.77,.71))
# Dark seams, screws, thread guides and needle assembly.
slab("faceplate_seam", (.0008,.060,.095), (.017,.070,.918), (.16,.16,.14))
for i,(y,z) in enumerate(((.019,.843),(.118,.843),(.019,.988),(.118,.988))):
    cyl(f"face_screw_{i}",.004,.001,(.009,y,z),quat=(0,math.sqrt(.5),0,math.sqrt(.5)))
scene.add(rss.articulated(name="needle",asset=str(ROOT/"assets/needle_slide.usda"),
    at=(.052,.015,.790),fixed_base=True,
    joints=(rss.JointSpec(name="stroke",q=0,damping=.1,friction=.01,armature=.001,target_ke=0,target_kd=0),)))
# Passive presser slide and handwheel: no drives on either joint.
scene.add(rss.articulated(name="presser_foot", asset=str(ROOT/"assets/presser_foot.usda"),
    at=(.052,.015,.757), fixed_base=True,
    joints=(rss.JointSpec(name="lift", q=0, damping=2, friction=.1, target_ke=0, target_kd=0),)))
scene.add(rss.articulated(name="handwheel", asset=str(ROOT/"assets/handwheel.usda"),
    at=(.60,.105,.948), fixed_base=True,
    joints=(rss.JointSpec(name="turn", q=0, damping=.1, friction=.01, target_ke=0, target_kd=0),)))
# The small thread snips move in the video, so their base stays free.
thread_snips = scene.add(rss.articulated(name="thread_snips", asset=str(ROOT/"assets/thread_snips.usda"),
    at=(.185,-.005,.7585), quat=(0,0,math.sin(.18),math.cos(.18)), fixed_base=False,
    joints=(rss.JointSpec(name="snip_pivot", q=0, damping=.05, friction=.02, target_ke=0, target_kd=0),)))
# Maker mark on the housing front, and the table's printed ruler.
scene.add(rss.slab(name="ruler", half=(.60,.025,.0001), at=(.18,-.145,.75015), color=(1,1,1),
    finish=Finish(roughness=.8, texture=str(ROOT/"assets/ruler.png"),uv_scale=(1/1.2,1/.05),uv_offset=(.5,.5)),collide=False))
scene.add(rss.body(name="maker_label",asset=rss.AssetSpec(path=str(ROOT/"assets/brand.obj"),texture=str(ROOT/"assets/brand.png")),
    at=(.34,.0368,.97),quat=(math.sqrt(.5),0,0,math.sqrt(.5)),static=True,color=(1,1,1),finish=PAINT))
for i,x in enumerate((.06,.12,.42,.52)):
    cyl(f"top_oil_cap_{i}",.007 if i%2 else .009,.003,(x,.105,1.034),(.12,.13,.12))
scene.add(rss.articulated(name="pressure_adjuster",asset=str(ROOT/"assets/tension_dial.usda"),
    at=(.063,.11,1.035),quat=(-math.sqrt(.5),0,0,math.sqrt(.5)),fixed_base=True,
    joints=(rss.JointSpec(name="tension_turn",q=0,damping=.03,friction=.01,target_ke=0,target_kd=0),)))
# Front tension discs and ribbed knobs.
for i,(x,z) in enumerate(((.122,.945),(.125,.829))):
    cyl(f"tension_disc_{i}",.015,.003,(x,-.001,z),quat=(math.sqrt(.5),0,0,math.sqrt(.5)))


mesh("thread_guard","guard.obj",(0,0,0),WHITE,collide=False)
slab("plate_engraving_0",(.00018,.021,.00006),(0.062,.01,.75766),(.18,.19,.18),collide=False)
slab("plate_engraving_1",(.00018,.021,.00006),(0.066,.01,.75766),(.18,.19,.18),collide=False)
slab("plate_engraving_2",(.00018,.021,.00006),(0.07,.01,.75766),(.18,.19,.18),collide=False)
slab("plate_engraving_3",(.00018,.021,.00006),(0.074,.01,.75766),(.18,.19,.18),collide=False)
slab("plate_engraving_4",(.00018,.021,.00006),(0.078,.01,.75766),(.18,.19,.18),collide=False)

# Wound and loose lengths of white webbing, all real cloth membranes.
# Curved rest angles represent the creased/coiled stock visible in the clip.
stock_material = replace(cloth_material, edge_ke=1.0, edge_kd=.01, zero_rest_angle=False)
stock_names=[]
for i in range(3):
    name=f"fabric_roll_{i}";stock_names.append(name)
    scene.add(rss.ClothSpec(name=name,mesh="mesh",asset=rss.AssetSpec(path=str(ROOT/f"assets/coil_{i}.obj")),
        material=stock_material,color=(.86,.86,.84),settle_frames=120,settle_substeps=16,
        sim=rss.SimRequirements(domain="cloth",self_contact=True)))
for i in range(9):
    name=f"loose_strip_{i}";stock_names.append(name)
    scene.add(rss.ClothSpec(name=name,mesh="mesh",asset=rss.AssetSpec(path=str(ROOT/f"assets/loose_{i}.obj")),
        material=replace(stock_material,edge_ke=.03,edge_kd=.005),color=(.86,.86,.84),settle_frames=120,settle_substeps=16,
        sim=rss.SimRequirements(domain="cloth",self_contact=True)))

# Flat printed accessories page; paper uses plastic bending, not rigid geometry.
accessories_page=scene.add(rss.paper(name="accessories_page",size=(.23,.15),cells=(23,15),
    at=(.43,-.205,.75065),material=rss.papers.PAPER,color=(.68,.62,.65),
    finish=Finish(roughness=.8,texture=str(ROOT/"assets/catalog_page.png"),uv_scale=(1/.23,1/.15)),
    settle_frames=120,settle_substeps=16))
scissors=scene.add(rss.articulated(name="scissors",asset=str(ROOT/"assets/scissors.usda"),
    at=(.32,.005,.7586),fixed_base=False,
    joints=(rss.JointSpec(name="opening",q=.12,damping=.03,friction=.03,target_ke=0,target_kd=0),)))
green_comb=scene.add(rss.box(name="green_comb",half=(.045,.018,.004),at=(.465,-.062,.755),
    mass=.035,friction=.6,color=(.035,.12,.08),finish=Finish(roughness=.5)))
blue_snips=scene.add(rss.articulated(name="blue_snips",asset=str(ROOT/"assets/blue_snips.usda"),
    at=(.67,-.105,.7535),fixed_base=False,
    joints=(rss.JointSpec(name="snip_pivot",q=.04,damping=.05,friction=.02,target_ke=0,target_kd=0),)))

# Freely seated cones of thread; their thread is represented as wound rigid stock.
for i,x in enumerate((.235,.365)):
    scene.add(rss.body(name=f"black_thread_spool_{i}",asset=str(ROOT/"assets/black_spool.usda"),
        at=(x,.265,.751),mass=.12,friction=.6))
cyl("spool_tray",.049,.0035,(.722,.17,.7535),(.65,.65,.60),collide=True)
scene.add(rss.body(name="white_thread_spool",asset=str(ROOT/"assets/white_spool.usda"),
    at=(.722,.17,.758),mass=.25,friction=.6))
slab("thread_stand_base",(.055,.035,.009),(.77,.32,.759),(.30,.32,.30))
cyl("thread_stand_post",.006,.32,(.77,.32,1.088),(.46,.48,.46))
slab("thread_stand_crossbar",(.17,.006,.006),(.60,.32,1.40),(.45,.47,.46),METAL)

# The two front tension knobs turn freely on real bearings.
for i,(x,z) in enumerate(((.122,.945),(.125,.829))):
    scene.add(rss.articulated(name=f"tension_adjuster_{i}",asset=str(ROOT/"assets/tension_dial.usda"),
        at=(x,-.004,z),fixed_base=True,
        joints=(rss.JointSpec(name="tension_turn",q=0,damping=.03,friction=.01,target_ke=0,target_kd=0),)))

# Bench structure, floor and the furniture visible below/alongside the worktop.
slab("workshop_floor",(2,2,.004),(.1,.2,0),(.30,.31,.29),Finish(roughness=.94))
for i,x in enumerate((-.53,.73)):
    for j,y in enumerate((-.12,.30)):
        slab(f"table_leg_{i}_{j}",(.019,.020,.3525),(x,y,.3775),(.38,.39,.36))
    slab(f"table_foot_{i}",(.065,.28,.012),(x,.09,.016),(.16,.17,.16))
slab("under_table_rail",(.63,.016,.018),(.10,.28,.36),(.18,.19,.18))
for i,x in enumerate((-.28,.28)):
    slab(f"robot_pedestal_{i}",(.026,.075,.298),(x,-.52,.302),(.14,.15,.14))
# Wooden drawer frame at the left edge of the sewing station.
slab("left_side_apron",(.13,.015,.065),(-.60,-.16,.65),(.35,.19,.075))
slab("left_side_rail",(.018,.26,.025),(-.72,.055,.68),(.37,.21,.08))
slab("left_side_bracket",(.045,.009,.008),(-.60,-.182,.65),(.10,.10,.09))
# Red plastic stool, geometrically separate from table and robot platform.
slab("red_stool_seat",(.16,.16,.022),(.85,-.40,.45),(.55,.016,.025),Finish(roughness=.32))
for i,x in enumerate((.73,.97)):
    for j,y in enumerate((-.52,-.28)):
        slab(f"stool_leg_{i}_{j}",(.018,.018,.212),(x,y,.216),(.47,.015,.024),Finish(roughness=.35))
slab("stool_back",(.16,.018,.19),(.85,-.56,.64),(.55,.016,.025),Finish(roughness=.32))
# Window at the right side of the station, revealed by the moving phone at 14 s.
slab("window_sill",(.045,.55,.025),(1.08,.18,.77),(.58,.60,.58))
slab("window_pane",(.004,.52,.39),(1.09,.18,1.18),(.55,.69,.70),Finish(roughness=.1,opacity=.32),collide=False)
for j,y in enumerate((-.37,.73)):
    slab(f"window_upright_{j}",(.018,.018,.43),(1.08,y,1.19),(.17,.19,.19),METAL)
slab("window_top",(.018,.56,.018),(1.08,.18,1.62),(.17,.19,.19),METAL)
slab("window_midrail",(.018,.55,.012),(1.08,.18,1.17),(.17,.19,.19),METAL)
slab("exterior_wall",(.025,1.4,.9),(1.9,.3,1.1),(.60,.64,.59))

# Larger rigid-contact storage for the detailed fixtures and robot geometry.
scene.physics=replace(rss.GENERIC,collision=replace(rss.GENERIC.collision,rigid_gap=.0001,soft_contact_margin=.002),backends=tuple(
    (domain,rss.backend("vbd",rigid_body_contact_buffer_size=1024,rigid_body_particle_contact_buffer_size=32768,particle_self_contact_radius=.00065,particle_self_contact_margin=.0015,particle_vertex_contact_buffer_size=128,particle_edge_contact_buffer_size=128)) if domain=="*" else (domain,backend)
    for domain,backend in rss.GENERIC.backends))
FREE_OBJECTS=["fabric_strip",*stock_names,"accessories_page","thread_snips","scissors","blue_snips","green_comb",
    "black_thread_spool_0","black_thread_spool_1","white_thread_spool"]

# The face badge is a label on the machine, with no frame/background projection.
scene.add(rss.StaticSpec(name="head_badge",asset=rss.AssetSpec(path=str(ROOT/"assets/brand.obj"),
    texture=str(ROOT/"assets/brand.png"),scale=.45),xform=(.0095,.072,.950,0,-math.sqrt(.5),0,math.sqrt(.5)),
    color=(1,1,1),finish=PAINT,collide=False))

scene.add(rss.CameraSpec(name="inspection",width=1280,height=720,fov_y=55,
    eye=(-.70,-.65,1.20),look_at=(.10,.07,.79)))
