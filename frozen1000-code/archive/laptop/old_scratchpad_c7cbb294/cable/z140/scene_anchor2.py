"""White GLADOM tray-table disassembly, at the clip's initial state.

All six table parts and the hex key are free rigid bodies. No routine is bound.
The two central fasteners use rss.screw mechanisms; see REPORT.md.
"""
from dataclasses import replace
from pathlib import Path
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from components import CompoundSpec, cylinder, box, rod, lathe, annulus, ring_parts, leg_frame, pleated_mesh

ROOT = Path(__file__).resolve().parent
WHITE=(.84,.825,.79)
PAINT=Finish(roughness=.28,metallic=.0)
METAL=Finish(roughness=.25,metallic=.9)
MATTE=Finish(roughness=.95)
physics=replace(rss.MUJOCO_500HZ, backends=(("*",rss.backend("mujoco",nconmax=4096,njmax=8192,enable_multiccd=True)),("cloth",rss.backend("vbd",rigid_body_contact_buffer_size=1024)),("rod",rss.backend("superdex",substeps=2,feedback_dv_max=20.0)),("bag",rss.backend("superdex",substeps=2,feedback_dv_max=20.0))), coupling=rss.coupler("one_way"), collision=replace(rss.MUJOCO_500HZ.collision,rigid_gap=.0002))
rss.register_cell(rss.CellSpec(name="gladom_round",surface_z=.75,center=(0,0,0),half=(.49,.49,.012)))
scene=rss.Scene(cell="gladom_round", physics=physics, name="gladom_disassembly", render=replace(LAB, scenery="", key_intensity=.45, ambient=(1.7,1.7,1.7),quality="preview"))

# Manipulated objects first. The large table's top is world z=.75 m.
base=(0.0,0.0,.750)
def compound(name,parts,at,mass,color=WHITE,finish=PAINT,static=False,quat=(0,0,0,1)):
    return scene.add(CompoundSpec(name=name,parts=tuple(parts),pose=(at[0],at[1],at[2]-.75),mass=mass,color=color,finish=finish,static=static,quat=quat,friction=.65,ke=6e4,kd=100,contact_gap=.0001))

# Two welded tube rectangles are independent parts, crossed diagonally.
def frame_parts(top,bottom):
    return [dict(p,pos=tuple(np.array(p.get("pos",(0,0,0)))-np.array((0,0,.26)))) for p in leg_frame(top,bottom)]
frame_center=(base[0],base[1],base[2]+.26)
frame_a=compound("leg_frame_a",frame_parts(.470,.037),frame_center,.65,quat=(0,0,math.sin(math.radians(35)/2),math.cos(math.radians(35)/2)))
frame_b=compound("leg_frame_b",frame_parts(.474,.033),frame_center,.65,quat=(0,0,math.sin(math.radians(122.5)/2),math.cos(math.radians(122.5)/2)))
ring=compound("support_ring",ring_parts(.211,.004,0),(0,0,base[2]+.482),.24)

# The shallow pressed-steel tray has a rolled rim, a narrow shoulder and a flat inside.
# Its visual is smoothly lathed; colliders retain the open interior.
tray_profile=[(.0,-.001),(.216,-.001),(.222,.001),(.225,.005),(.225,.026),(.2245,.027),(.2235,.027),(.223,.0255),(.223,.006),(.220,.003),(.218,.0027),(.217,.0015),(.216,.0015),(.215,.002),(.214,.001),(.0,.001)]
tray_parts=[lathe(tray_profile,192,collision=False),cylinder(.220,.002,visible=False)]
# Convex rim segments; invisible to avoid faceting the rolled sheet-metal visual.
for i in range(96):
    a=2*math.pi*(i+.5)/96
    tray_parts.append(box((.001, .225*math.tau/96/2, .012),(.224*math.cos(a),.224*math.sin(a),.014),quat=(0,0,math.sin(a/2),math.cos(a/2)),visible=False))
for a in [math.radians(-104),math.radians(76)]:
    tray_parts.append(rod((.224*math.cos(a),.224*math.sin(a),.013),(.226*math.cos(a),.226*math.sin(a),.013),.0017,collision=False,color=(.91,.90,.87)))
tray=compound("tray",tray_parts,(0,0,base[2]+.487),.8)
# The tray rests freely on the ring; no attachment or hidden support is used.

# Each fastener has a real socket recess formed by an annulus, and a free shank.
def screw_parts():
    return [cylinder(.0025,.009,(0,0,-.0045)),annulus(.0045,.0017,.0018,.0018),cylinder(.0017,.0008,(0,0,.0004))]
screw_top=compound("screw_top",screw_parts(),(0,0,base[2]+.476),.005,color=(.46,.48,.49),finish=METAL)
screw_bottom=compound("screw_bottom",screw_parts(),(0,0,base[2]+.039),.005,color=(.46,.48,.49),finish=METAL)
scene.add(rss.screw("screw_top_joint","screw_top","leg_frame_a",pitch=.0008,thread_len=.006,crack_torque=.3))
scene.add(rss.screw("screw_bottom_joint","screw_bottom","leg_frame_b",pitch=.0008,thread_len=.006,crack_torque=.3))
# Not visible in the first frame: the key is on the work surface, to the right.
hex_key=compound("hex_key",[box((.0275,.0013,.0013),(.0275,0,0)),box((.0013,.0085,.0013),(.055,.0085,0))],(.30,-.03,.7515),.012,color=(.52,.54,.55),finish=METAL)

# The fixed round white workbench seen beneath the GLADOM.
worktable=scene.add(rss.cylinder(name="worktable",radius=.49,half_height=.012,at=(.055,.16,-.012),static=True,color=(.78,.77,.72),finish=Finish(roughness=.38),friction=.7,ke=1e6))
scene.add(rss.post(name="worktable_pedestal",radius=.07,half_height=.344,at=(.055,.16,-.368),color=(.40,.41,.40)))
scene.add(rss.post(name="worktable_base",radius=.30,half_height=.012,at=(.055,.16,-.724),color=(.27,.28,.28)))

# Bimanual replacement for the wearer, immediately behind the camera, facing +y.
# Its stand is separate from the round worktable, with a 170 mm clearance.
scene.add(rss.robot("yam_bimanual",at=(0,-.62,.05,0,0,math.sin(math.pi/4),math.cos(math.pi/4))))
scene.add(rss.slab(name="robot_stand",half=(.34,.12,.384),at=(0,-.62,-.354),color=(.18,.19,.20)))

# Dark, fine-grained room carpet. This texture is synthetic, not a reference crop.
carpet_path=ROOT/"assets/carpet.png"
if not carpet_path.exists():
    from PIL import Image
    rng=np.random.default_rng(18)
    noise=rng.normal(0,5,(768,768,1))
    rgb=np.clip(np.array([45,48,43])[None,None,:]+noise,0,255).astype(np.uint8)
    Image.fromarray(rgb).save(carpet_path)
scene.add(rss.slab(name="carpet_floor",half=(4,4,.006),at=(0,1,-.744),color=(1,1,1),finish=Finish(roughness=1,texture=str(carpet_path),uv_scale=(1.3,1.3))))

# The background curtain is the shipped cloth kind with every vertex pinned;
# it is a distant room fixture and cannot enter the manipulation workspace.
curtain_mesh=ROOT/"assets/curtain.obj"
if not curtain_mesh.exists():
    vs,fs=pleated_mesh()
    curtain_mesh.write_text("\n".join(["v %.7f %.7f %.7f"%v for v in vs]+["f %d %d %d"%tuple(i+1 for i in f) for f in fs])+"\n")
curtain=scene.add(rss.ClothSpec(name="curtain",entity="gladom_fixed_drape",mesh="mesh",asset=rss.AssetSpec(path=str(curtain_mesh)),pose=(-1.35,3.30,-.75),settle_frames=0,color=(.27,.21,.17),material=rss.ClothMaterialSpec(zero_rest_angle=False),finish=MATTE))
scene.add(rss.slab(name="back_wall",half=(3.4,.035,1.5),at=(0,4.20,.75),color=(.035,.043,.039),finish=MATTE))

# Left: mobile monitor/utility stand, its shelf, five spokes and casters.
stand=[box((.022,.022,.83),(.08,0,.92)),box((.18,.14,.009),(-.05,-.03,.98)),box((.14,.020,.24),(.08,.025,1.65))]
for a in np.linspace(0,math.tau,5,endpoint=False):
    end=(.29*math.cos(a),.29*math.sin(a),.055)
    stand += [rod((0,0,.11),end,.021),cylinder(.031,.030,(end[0],end[1],.037),quat=(math.sqrt(.5),0,0,math.sqrt(.5)),color=(.075,.078,.074))]
compound("monitor_cart",stand,(-1.41,2.73,.006),20,color=(.50,.52,.51),finish=Finish(roughness=.4,metallic=.4),static=True)

# Right: narrow metal shelving/ladder, AV rack and equipment case.
ladder=[]
for x in [-.23,.23]:
    ladder.append(rod((x,-.10,.035),(x,.14,1.85),.012))
for z in [.14,.38,.63,.88,1.13,1.38,1.63,1.82]:
    y=-.10+.24*z/1.85
    ladder.append(rod((-.23,y,z),(.23,y,z),.009))
compound("metal_ladder",ladder,(1.014,3.524,0),8,color=(.42,.45,.44),finish=METAL,static=True)
rack=[box((.30,.24,.014),(0,0,z)) for z in [.12,.40,.74,1.10,1.48]]
for x in [-.285,.285]:
    for y in [-.225,.225]:
        rack.append(rod((x,y,.05),(x,y,1.78),.012))
for z in [.20,.49,.83]:
    rack.append(box((.26,.20,.07),(0,0,z),color=(.035,.038,.034)))
compound("equipment_rack",rack,(1.12,2.887,0),20,color=(.10,.12,.11),static=True)
case=[box((.24,.17,.18)),box((.245,.175,.018),(0,0,.19)),box((.055,.012,.015),(0,-.185,.22)),box((.047,.018,.0004),(0,-.045,.2085),color=(.77,.77,.71),collision=False),box((.021,.012,.006),(.10,.05,.215),color=(.45,.035,.02))]
for x in np.linspace(-.034,.034,11):
    case.append(box((.0008,.012,.0002),(float(x),-.045,.2091),color=(.05,.05,.05),collision=False))
for x in [-.17,.17]:
    case.append(box((.014,.006,.032),(x,-.176,.10),color=(.40,.28,.25)))
compound("equipment_case",case,(1.728,2.917,.20),12,color=(.016,.019,.018),static=True)
# Far-right canvas equipment bag, packed around a rigid load as assumed from the clip.
from robosimstudio_materials.bag import BagSpec
compound("bag_load",[box((.115,.025,.30))],(2.02,2.55,.412),4,color=(.34,.25,.15),static=True)
scene.add(BagSpec(name="tan_bag",entity="gladom_room_bag",size=(.80,.34),cells=(24,12),lip=.0,lip_angle=0,pose=(2.02,2.55,-.338),quat=(-.5,-.5,-.5,.5),settle_frames=10,color=(.45,.32,.22)))

# Real cable kind: its installed route is fixed to the monitor cart as a room fixture.
nodes=[]
for t in np.linspace(0,1,21):
    nodes.append((-1.28+.035*math.sin(math.pi*t),2.70-.09*math.sin(math.pi*t),1.40-1.24*t-.75))
scene.add(rss.RodSpec(name="monitor_cable",entity="gladom_room_cable",nodes=tuple(nodes),radius=.0028,anchors=("start","end"),allow_grasp_latch=False,filter_fingertip_scenery=False,scene_friction=False,contact_gap=.001,color=(.20,.21,.19)))


rack_nodes=tuple((1.64+.045*math.sin(t*math.pi*3),3.0-.02*math.sin(t*math.pi),1.72-1.56*t-.75) for t in np.linspace(0,1,28))
scene.add(rss.RodSpec(name="rack_cable",entity="gladom_room_cable",nodes=rack_nodes,radius=.0022,anchors=("start","end"),allow_grasp_latch=False,filter_fingertip_scenery=False,contact_gap=.001,color=(.56,.56,.51)))

scene.add(rss.CameraSpec(name="ego",width=896,height=504,fov_y=40,eye=(.003,-.520731,1.500122),look_at=(.003,-.020731,1.294353)))
scene.add(rss.CameraSpec(name="side",width=896,height=504,fov_y=48,eye=(1.35,-1.1,1.15),look_at=(0,.05,1.02)))
