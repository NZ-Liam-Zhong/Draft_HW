"""First-frame reconstruction of the small-fan disassembly bench.

All dimensions are metres. The custom cell has its work frame at the table top.
No routine, object pose writes, grasp latch or animated motion is used.
"""
from pathlib import Path
from dataclasses import replace
import math
import robosimstudio as rss
from robosimstudio.scene.registry import register_cell
from robosimstudio.specs import CellSpec, AssetSpec
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.cloth import ClothSpec, ClothMaterialSpec
from robosimstudio_materials.rod import rod

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets'
register_cell(CellSpec(name='fan_repair_bench', surface_z=.75, center=(.16,.10,0), half=(.16,.75,.015)))
physics = (rss.GENERIC
    .with_backend('*', rss.backend('vbd', rigid_body_contact_buffer_size=4096))
    .with_backend('rod', rss.backend('superdex', substeps=2, feedback='off')))
scene = rss.Scene(cell='fan_repair_bench', name='fan_disassembly', physics=physics,
    render=replace(LAB, scenery='', key_intensity=1.8, ambient=(2.2,2.2,2.2), quality='preview'))
def work(p):
    """Convert surveyed world x/y and height above the top into the centered cell frame."""
    return (p[0]-.16, p[1]-.10, *p[2:])

WHITE=(.83,.82,.76)
METAL=(.43,.46,.46)

def slab(name, half, at, color, **kw):
    kw.setdefault('finish', Finish(roughness=.83))
    return scene.add(rss.slab(name=name,half=half,at=work(at),color=color,**kw))

def mesh(name, at, mass=.05, quat=(0,0,0,1), collider='aabb', **kw):
    return scene.add(rss.body(name=name,asset=AssetSpec(path=str(ASSETS/f'{name}.obj'), material_colors=True),
        at=work(at),quat=quat,mass=mass,collider=collider,friction=.6,ke=1e5,kd=100,**kw))

# Things touched by the operator: a rigid molded shell with open cavities.
fan_proxies=tuple(str(p) for p in sorted(ASSETS.glob('fan_collision_*.obj')))
fan_housing=scene.add(rss.body(name='fan_housing',
    asset=AssetSpec(path=str(ASSETS/'fan_housing.obj'),material_colors=True,collision_paths=fan_proxies),
    at=work((.201,-.169,.052)),mass=.22,friction=.65,ke=1e5,kd=100,finish=Finish(roughness=.32)))
base_cover=mesh('base_cover',(.245,.092,0),.024)
battery_pack=mesh('battery_pack',(.237,.181,.009),.038,quat=(0,0,.7071068,.7071068))
# The board is at the rim, partly withdrawn at t=0, as seen between the hands.
circuit_board=mesh('circuit_board',(.235,-.104,.073),.007)
switch_board=mesh('switch_board',(.255,-.076,.066),.003)
screwdriver=scene.add(rss.body(name='screwdriver',asset=AssetSpec(path=str(ASSETS/'screwdriver.obj'),material_colors=True,
    collision_paths=tuple(str(ASSETS/p) for p in ['driver_handle_collision.obj','driver_shaft_collision.obj','driver_tip_collision.obj'])),
    at=work((.23,-.225,.087)),mass=.020,quat=(0,0,.3826834,.9238795),friction=.6,ke=1e5,kd=100))
pry_tool=mesh('pry_tool',(.23,-.345,.004),.012,quat=(0,0,-.48,.877))
# Insulated leads use the rod material's Cosserat centerline on SuperDex.
wire_nodes=tuple((.235+.025*math.sin(math.pi*t), -.10+.075*t, .075+.020*math.sin(math.pi*t)) for t in [i/16 for i in range(17)])
wire_assembly=scene.add(rod(name='wire_assembly',nodes=tuple(work(p) for p in wire_nodes),radius=.0013,color=(.025,.018,.014),
    young_modulus=2e6,axial_stiffness=200,stiffness_damping=.02,mu_cable=.49,contact_gap=.001,
    allow_grasp_latch=False,filter_fingertip_scenery=False))
# Tiny loose white connector beside the detached base cover.
connector=scene.add(rss.box(name='connector',half=(.006,.004,.003),at=work((.185,.09,.003)),mass=.001,color=(.9,.88,.8)))
# Loose screws already removed earlier in the recording.
for i,(x,y) in enumerate([(.20,.025),(.213,.018),(.228,.024)]):
    scene.add(rss.cylinder(name=f'loose_screw_{i+1}',radius=.0016,half_height=.004,at=work((x,y,.0017)),
        quat=(0,.7071068,0,.7071068),mass=.0004,color=METAL))
# The screw still being worked on is an independent rigid part; thread engagement is not modeled.
internal_screw=scene.add(rss.cylinder(name='internal_screw',radius=.0015,half_height=.0035,
    at=work((.13,-.1805,.104)),quat=(0,.7071068,0,.7071068),mass=.0004,color=METAL))

# Turquoise wiping cloth, modeled as a wrinkled deformable mesh, no pins.
towel=scene.add(ClothSpec(name='towel',mesh='mesh',asset=AssetSpec(path=str(ASSETS/'towel.obj')),
    pose=work((.065,-.65,0)), color=(.42,.62,.60),material=ClothMaterialSpec(
        tri_ke=2500,tri_ka=2500,tri_kd=.05,edge_ke=.08,edge_kd=.002,
        areal_density=.12,particle_radius=.0015,friction=.7,zero_rest_angle=False),
    settle_frames=90,settle_substeps=10,finish=Finish(roughness=.95,opacity=.85)))

# White laminate worktop and red front shelf rails.
slab('table',(.16,.75,.0125),(.16,.10,-.0125),(.70,.68,.65),friction=.6)
slab('red_front_rail',(.018,.75,.020),(-.018,.10,-.035),(.46,.055,.10),finish=Finish(roughness=.45))
slab('front_silver_strip',(.004,.75,.004),(-.040,.10,-.018),METAL)
slab('rear_shelf_rail',(.014,.75,.014),(.334,.10,-.014),(.56,.58,.56))
# Bench legs, visible in side views; kept clear of the arms' supports.
for x in [.03,.29]:
 for y in [-.61,.81]:slab(f'table_leg_{x}_{y}',(.018,.018,.36),(x,y,-.385),(.50,.52,.51))
# Side brackets are distinct flat strips.
for y in [.45,-.65]:slab(f'shelf_bracket_{y}',(.16,.011,.004),(.16,y,.004),(.42,.45,.44))
# Perforated white steel backboard, with dark circular recesses on its face.
scene.add(rss.body(name='pegboard',asset=AssetSpec(path=str(ASSETS/'pegboard.obj'),material_colors=True,
    collision_path=str(ASSETS/'pegboard_collision.obj')),at=work((.322,.10,.145)),static=True,finish=Finish(roughness=.85)))
slab('pegboard_top_rail',(.010,.76,.006),(.323,.10,.281),(.62,.65,.63))
for y in [.45,-.65]:
 slab(f'peg_upright_{y}',(.002,.018,.125),(.398,y,.125),(.47,.50,.49))
 for sign in [-1,1]:
  slab(f'peg_flange_{y}_{sign}',(.018,.002,.125),(.380,y+sign*.016,.125),(.47,.50,.49))
slab('right_shelf_cheek',(.07,.008,.14),(.25,-.665,.14),(.81,.82,.77))
# Pale wall and dark tiled floor are actual geometry.
slab('back_wall',(.025,2,1.30),(.49,0,.40),(.88,.89,.86),finish=Finish(roughness=.98))
slab('floor', (2.5,2.5,.008), (0,0,-.742), (.08,.085,.077),finish=Finish(roughness=.65))
for i in range(-5,6):
 slab(f'floor_joint_x_{i}',(.0008,2.4,.0003),(i*.30,0,-.7335),(.18,.18,.16))
 slab(f'floor_joint_y_{i}',(2.4,.0008,.0003),(0,i*.30,-.7335),(.18,.18,.16))
# Packaged goods on the adjoining shelf at image left (simplified rigid stock).
for i,(x,y) in enumerate([(.23,.62),(.10,.66)]):
 scene.add(rss.body(name=f'packaged_stock_{i}',asset=AssetSpec(path=str(ASSETS/'bread_loaves.obj'),material_colors=True),
     at=work((x,y,.011)),static=True,collider='aabb',finish=Finish(roughness=.3)))
for i,(x,y) in enumerate([(.23,.62),(.10,.66)]):
 scene.add(rss.body(name=f'clear_tray_{i}',asset=AssetSpec(path=str(ASSETS/'clear_tray.obj'),material_colors=True,
     collision_paths=tuple(str(ASSETS/f'tray_collision_{j}.obj') for j in range(6))),
     at=work((x,y,.005)),static=True,finish=Finish(roughness=.16,opacity=.10)))
# Open waste bins beyond the right-hand end of the bench.
for i,(x,y) in enumerate([(.145,-1.1025),(.012,-1.1685)]):
 scene.add(rss.body(name=f'waste_bin_{i}',asset=AssetSpec(path=str(ASSETS/'waste_bin.obj'),material_colors=True),
     at=work((x,y,-.557)),static=True,finish=Finish(roughness=.5)))
# Bimanual YAM occupies the operator side and stands on two separate steel pedestals.
scene.add(rss.robot('yam_bimanual',at=work((-.38,-.164,.022))))
for y in [-.474,.146]:
 slab(f'robot_pedestal_{y}',(.065,.065,.375),(-.38,y,-.375),(.20,.23,.24))

# Camera uses the supplied iPhone intrinsics; head pose inferred from first-frame shelf geometry.
scene.add(rss.CameraSpec(name='phone',width=1920,height=1080,
    fx=737.3003540039062,fy=704.5454478934528,cx=960,cy=540,fov_y=74.9368373815607,
    eye=(.02975574,-.15417935,1.36624973),look_at=(.35720425,-.09405017,.75048845),
    up=(.88123893,.03101521,.47165241)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=49,
    eye=(-.15,-1.12,1.20),look_at=(.16,-.1,.80)))
