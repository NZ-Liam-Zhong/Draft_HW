"""Open round-device cleaning bench, reconstructed from the first phone frame.

All dimensions are metres.  The camera intrinsics are supplied by the clip;
its pose and the 50 mm table-grid scale are estimated (see REPORT.md).
"""
from dataclasses import replace
from pathlib import Path
import json
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio.specs.physics import ContactRule

HERE = Path(__file__).resolve().parent
A = HERE / "assets"
cal = json.loads((A / "calibration.json").read_text())
TOP = 0.750
physics=replace(rss.CPU,overrides=(
    ('tablecloth',ContactRule(with_='objects',coupling='off')),
    ('tablecloth',ContactRule(with_='hands',coupling='off')),
    ('tablecloth',ContactRule(with_='deformables',coupling='off')),
))
scene = rss.Scene(cell="void", physics=physics, name="round_device_cleaning", render=replace(
    LAB, scenery="", key_intensity=.78, ambient=(.59,.59,.59), quality="preview"))
# The robot occupies the operator side of the table, on its own support.
scene.add(rss.robot("yam_bimanual", at=(0,-.47,.772,0,0,math.sin(math.pi/4),math.cos(math.pi/4))))
scene.add(rss.slab(name="robot_pedestal", half=(.40,.11,.025), at=(0,-.47,.747), color=(.20,.22,.22)))
scene.add(rss.slab(name="pedestal_column",half=(.06,.07,.361),at=(0,-.47,.361),color=(.21,.22,.22)))
scene.add(rss.slab(name="worktable",half=(.66,.51,.016),at=(.05,.23,TOP-.016),color=(.86,.86,.82),
    friction=.55,finish=Finish(roughness=.83)))
for i,(x,y) in enumerate([(-.53,-.16),(.63,-.16),(-.53,.61),(.63,.61)]):
    scene.add(rss.slab(name=f"table_leg_{i}",half=(.025,.025,.36),at=(x,y,.36),color=(.43,.34,.22)))
scene.add(rss.slab(name="room_floor",half=(2.5,2.5,.015),at=(0,0,-.016),color=(.40,.35,.28)))

cover_material=ClothMaterialSpec(thickness=.0004,areal_density=.28,particle_radius=.00045,
    friction=.65,shell_young=2e6,shell_poisson=.3,zero_rest_angle=False)
tablecloth=scene.add(rss.sheet(name='tablecloth',mesh='mesh',
    sim=rss.SimRequirements(domain='cloth',contacts=rss.contacts_with('surface','fixtures'),
        backend=rss.backend('superdex',substeps=2,feedback='off',feedback_alpha=.4)),
    asset=rss.AssetSpec(path=str(A/'tablecloth.obj')),at=(0,0,0),material=cover_material,
    color=(.82,.83,.80),finish=Finish(roughness=.84,texture=str(A/'grid_cloth.png'),
    uv_scale=(2.5,2.5),uv_offset=(.15,.35)),settle_frames=160,settle_substeps=10))

# A free shell plus a passive folding-cover hinge. No drive on the object.
housing = scene.add(rss.articulated(name="housing", asset=str(A/'device.usda'), fixed_base=False,
    at=(0,0,TOP+.0004), joints=(rss.JointSpec(name="cover_hinge",q=0,damping=.03,friction=.002,target_ke=0,target_kd=0),)))

def prop(name, asset, at, mass=.03, yaw=0, friction=.5, scale=1.0):
    spec=rss.AssetSpec(path=str(A/f'{asset}.obj'),material_colors=True,scale=scale,
        collision_paths=tuple(str(p) for p in sorted(A.glob(f'{asset}_col_*.obj'))))
    return scene.add(rss.body(name=name,asset=spec,at=at,mass=mass,friction=friction,
        quat=(0,0,math.sin(yaw/2),math.cos(yaw/2)),ke=1e5,kd=100,contact_gap=.0005))

rear_cover=prop('rear_cover','rear_cover',(-.109,.179,TOP+.0004),.065,scale=1.10)
screw_bowl=prop('screw_bowl','screw_bowl',(.028,.298,TOP+.0004),.09,friction=.55,scale=1.07)
screwdriver=prop('screwdriver','screwdriver',(.166,.101,TOP+.0004),.035,yaw=-.025)
voltage_tester=prop('voltage_tester','voltage_tester',(.215,.170,TOP+.0004),.028,yaw=.025)
utility_tool=prop('utility_tool','utility_tool',(.43,.305,TOP+.0004),.04,yaw=-.1)
cotton_swab=prop('cotton_swab','cotton_swab',(-.055,-.004,TOP+.0033),.001,yaw=-.12,friction=.65)
for i,(x,y,yaw) in enumerate([(.017,.300,.5),(.024,.308,-.5),(.027,.293,1.2)]):
    prop(f'screw_{i+1}','screw',(x,y,TOP+.0068),.001,yaw=yaw)

wipe_material=ClothMaterialSpec(tri_ke=1800,tri_ka=1800,tri_kd=.02,edge_ke=.00003,
    edge_kd=.0001,areal_density=.10,particle_radius=.00065,thickness=.0006,
    friction=.55,contact_ke=1e4,contact_kd=.1,shell_young=1e7,shell_poisson=.3,zero_rest_angle=False)
cleaning_wipe=scene.add(rss.sheet(name='cleaning_wipe',mesh='mesh',asset=rss.AssetSpec(path=str(A/'cleaning_wipe.obj')),
    at=(.099,.137,TOP+.0005),material=wipe_material,settle_frames=160,settle_substeps=10,
    color=(.86,.85,.79),finish=Finish(roughness=.95)))

# A flexible printed wrapper around the compressed wipe stack.
from packet import PacketSpec
from robosimstudio_materials.bag import CANVAS
packet_contents = prop('packet_contents','packet_contents',(.310,.363,TOP+.0004),.12)
packet_material = replace(CANVAS,thickness=.0002,particle_radius=.00045,
    areal_density=.07,shell_young=2e5,friction=.55)
wipe_packet = scene.add(PacketSpec(name='wipe_packet',size=(.218,.121),cells=(20,12),
    height=.034,pose=(.310,.363,TOP+.0008),material=packet_material,lip=0,
    color=(.63,.78,.59),finish=Finish(roughness=.65,texture=str(A/'packet_print.png'),
    uv_scale=(1/.218,1/.121)),settle_frames=160,settle_substeps=10,
    mass_damping=4,stiffness_damping=.003))
swab_supply_box=prop('swab_supply_box','swab_supply_box',(.480,.420,TOP+.0004),.045,yaw=.10)

# Fine electrical leads are free deformable rods, resting in the cavity.
def wire(name,points,color):
    return scene.add(rss.rod(name=name,nodes=tuple((1.12*x,1.12*y,TOP+1.12*z) for x,y,z in points),
        radius=.00065,density=1100,young_modulus=2e6,mu_cable=.6,mu_surface=.55,
        color=color,contact_gap=.0003,contact_threshold=.0003,contact_penalty=1e10,
        allow_grasp_latch=False,filter_fingertip_scenery=False))
black_lead=wire('black_lead',[(.052,.018,.012),(.039,.040,.0045),(.016,.057,.0045),
    (-.007,.055,.0045),(-.020,.035,.0045),(-.024,.012,.0045),(-.037,-.003,.0045)],(.025,.023,.020))
white_lead=wire('white_lead',[(.052,-.015,.011),(.043,-.031,.0045),(.025,-.046,.0045),
    (.007,-.047,.0045),(-.001,-.035,.0045)],(.82,.82,.76))
red_lead=wire('red_lead',[(.042,.015,.012),(.029,.022,.005),(.017,.029,.005)],(.40,.08,.055))

scene.add(rss.CameraSpec(name='phone',width=1920,height=1080,
    fx=737.4637451171875,fy=700.0000438319317,cx=960.,cy=540.,fov_y=75.29523781003185,
    xform=tuple(cal['eye']+cal['rotation'])))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=47,
    eye=(.65,-.65,1.25),look_at=(.04,.1,.77)))
FREE_OBJECTS=['tablecloth','housing','rear_cover','screw_bowl','screwdriver','voltage_tester','utility_tool',
    'cotton_swab','screw_1','screw_2','screw_3','cleaning_wipe','packet_contents',
    'wipe_packet','swab_supply_box','black_lead','white_lead','red_lead']
