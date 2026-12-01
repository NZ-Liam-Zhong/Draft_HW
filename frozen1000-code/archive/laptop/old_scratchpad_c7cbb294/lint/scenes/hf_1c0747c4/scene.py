"""Orange tag snap assembly station. All dimensions are metres in the bench frame."""
from pathlib import Path
from dataclasses import replace
import math
import os
import robosimstudio as rss
import rendering  # Keep the twin-local renderer importable after the scene file loads.
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB

# Keep native CPU physics and a material-coloured native ray-traced preview.
os.environ['ROBOSIMSTUDIO_RENDERER'] = 'rendering.MaterialTiled'
BUILD = {'device': 'cpu'}
ROOT = Path(__file__).resolve().parent
ORANGE = (.98, .64, .15)
YELLOW = (.98, .73, .015)
PLASTIC = Finish(roughness=.4)
METAL = Finish(roughness=.27, metallic=.9)

def asset(name):
    return rss.AssetSpec(path=str(ROOT/'assets'/f'{name}.obj'), collision_paths=tuple(str(p) for p in sorted((ROOT/'assets').glob(f'{name}_c*.obj'))))
def yaw(a):
    return (0, 0, math.sin(a/2), math.cos(a/2))

scene = rss.Scene(cell='bench_075', name='egoinfinity__raw_1c0747c41ba5', physics=rss.MUJOCO_500HZ,
    render=replace(LAB, scenery='', key_intensity=1.3, ambient=(1.05,1.05,1.05)))
scene.add(rss.CameraSpec(name='ego', width=1280, height=720, fov_y=52.08,
        eye=(.45,.11533,1.85), look_at=(.628,.08535,.75), up=(.98547,.06295,.15774)))
scene.add(rss.robot('yam_bimanual', at=(-.66,0,0)))
# Broad red worktop and an extension supporting the robot's two bases.
scene.add(rss.slab(name='red_worktop', half=(.595,.70,.012), at=(.075,0,.012), color=(.72,.33,.26), finish=Finish(roughness=.75, texture=str(ROOT/'assets'/'red_laminate.png'), uv_scale=(1.0,1.0))))
scene.add(rss.slab(name='robot_mount', half=(.16,.44,.025), at=(-.66,0,-.025), color=(.20,.21,.22)))
FREE = []
def part(name, kind, at, angle=0, mass=.006, color=ORANGE, finish=PLASTIC):
    scene.add(rss.body(name=name, asset=asset(kind), at=at, quat=yaw(angle), mass=mass, friction=.65, contact_gap=.00025, color=color, finish=finish))
    FREE.append(name)

# Three new pairs, all separate. The first pair is set on the bench instead of
# suspended in the absent human's fingers. A disc's post mates with a tab's eye.
TAG_LAYOUT = [
    ((-.24099,-.07228),(-.25791,-.01573),.3,.3),
    ((-.16347,.02323),(-.23117,.12822),-.5,0.0),
    ((-.17302,-.08285),(-.22881,.08565),.5,-.8),
]
for i,(disc_xy,tab_xy,disc_yaw,tab_yaw) in enumerate(TAG_LAYOUT,1):
    part(f'disc_{i}', 'disc', (*disc_xy,.0255),disc_yaw)
    part(f'tab_{i}', 'tab', (*tab_xy,.0255),tab_yaw)
    scene.add(rss.snap(f'tag_snap_{i}', f'disc_{i}', f'tab_{i}', break_force=8.0,
        state='separate', mated=(0,0,.0055,0,0,0,1)))
# The left box already contains orange stock in the first frame.
part('receiving_box','orange_box',(-.36,.40,.024),mass=.11,color=(.74,.70,.61))
for i in range(96):
    layer,slot=divmod(i,24)
    row,col=divmod(slot,4)
    part(f'box_blank_{i:02}', 'blank',(-.475+.045*row,.275+.068*col,.0275+.01125*layer), math.pi/2, .004)
scene.add(rss.RegionSpec(name='box_interior',frame='receiving_box',xy_ranges=(-.143,-.148,.143,.148),z_range=(.003,.07)))

# Fixtures and stock surrounding the manipulation area.
# Cardboard boxes are rigid folded shells; their walls and interiors are open.
for name,x,y in [('yellow_box_left',.235,.22),('yellow_box_right',.285,-.34),('empty_box',.34,-.595)]:
    part(name,'white_box',(x,y,.024),mass=.07,color=(.83,.81,.76))
    if name!='empty_box':
        for i in range(30 if 'left' in name else 18):
            row,col=divmod(i,6)
            part(f'{name}_fitting_{i:02}','yellow_fitting',(x-.079+row*.034,y-.084+col*.033,.0335),mass=.006,color=YELLOW)
# Loose fittings between the two white trays, deliberately spaced on the top.
for i in range(12):
    row,col=divmod(i,6)
    part(f'loose_fitting_{i:02}','yellow_fitting',(.225+row*.033,-.24+col*.033,.0315),mass=.006,color=YELLOW)
# Thermos and black phone on the blue work cloth.
part('thermos','flask',(-.045,-.46,.024),mass=.32,color=(.64,.66,.67),finish=METAL)
part('thermos_lid','flask_lid',(-.045,-.46,.229),mass=.045,color=(.67,.69,.70),finish=METAL)
scene.add(rss.snap('thermos_lid_snap','thermos','thermos_lid',break_force=12,state='snapped'))
scene.add(rss.box(name='phone',half=(.055,.027,.0045),at=(-.072,-.54,.030),mass=.12,friction=.7,color=(.025,.028,.032),finish=Finish(roughness=.38)))
FREE.append('phone')
# Inactive sealing fixture, with metal press bars and its dark rectangular base.
scene.add(rss.slab(name='sealer_base',half=(.075,.14,.012),at=(.24,.51,.036),color=(.035,.06,.065),finish=Finish(roughness=.45)))
scene.add(rss.slab(name='sealer_housing',half=(.05,.115,.035),at=(.25,.51,.083),color=(.38,.25,.20),finish=METAL))
scene.add(rss.slab(name='sealer_bar',half=(.012,.155,.007),at=(.23,.51,.13),color=(.65,.68,.69),finish=METAL))
scene.add(rss.slab(name='sealer_rail',half=(.01,.135,.006),at=(.265,.51,.13),color=(.80,.81,.81),finish=METAL))
scene.add(rss.slab(name='sealer_end_support',half=(.030,.009,.012),at=(.25,.64,.118),color=(.45,.47,.48),finish=METAL))
# Phone belonging to the other worker, beyond the central boxes.
scene.add(rss.box(name='far_phone',half=(.045,.025,.006),at=(.37,.36,.030),static=True,color=(.035,.045,.065),finish=Finish(roughness=.25)))
# Background black headset: a real open toroidal silhouette, resting on the bench.
scene.add(rss.body(name='headset',asset=asset('headset'),at=(.365,-.04,.0165),static=True,color=(.017,.018,.020),finish=Finish(roughness=.55)))
# Silver fastener stock on the cloth, laid flat without overlapping neighbours.
for i in range(28):
    row,col=divmod(i,7)
    scene.add(rss.capsule(name=f'silver_pin_{i:02}',radius=.003,half_height=.010,at=(.07+row*.029,-.59+col*.014,.028),quat=(0,math.sin(math.pi/4),0,math.cos(math.pi/4)),mass=.003,friction=.55,color=(.49,.52,.53),finish=METAL))
    FREE.append(f'silver_pin_{i:02}')

# The actual kinds for flexible background items: a cloth, film bags and rods.
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio_materials.bag import CANVAS
from robosimstudio.specs.arrangement import backend
HOST = backend('superdex', substeps=2, feedback='off')
scene.physics = rss.MUJOCO_500HZ.with_backend('*',backend('mujoco', nconmax=4096, njmax=16384, iterations=60, enable_multiccd=True)).with_backend('cloth',HOST).with_backend('bag',HOST).with_backend('rod',HOST)
CLOTH = ClothMaterialSpec(shell='membrane', thickness=.0008, areal_density=.18, shell_young=3e5, shell_poisson=.3, particle_radius=.0007, friction=.6)
scene.add(rss.sheet(name='blue_cloth',size=(.46,.40),cells=(23,20),at=(-.15,-.66,.026),material=CLOTH,color=(.43,.62,.85),settle_frames=60))
FILM = replace(CANVAS,thickness=.0002,areal_density=.16,shell_young=2e5,particle_radius=.001,friction=.5)
for name,x,y,sx,sy,color in [('small_parts_bag',.015,.19,.12,.10,(.85,.77,.62)),('tiny_parts_bag',-.09,.10,.06,.044,(.85,.77,.62)),('rear_clear_bag',.53,-.20,.15,.17,(.9,.87,.81)),('rear_red_bag',.55,-.48,.17,.18,(.60,.025,.02))]:
    scene.add(rss.bag(name=name,size=(sx,sy),cells=(max(5,int(sx/.012)),max(4,int(sy/.012))),at=(x,y,.027),material=FILM,lip=.012,lip_angle=.35,color=color,opacity=.25 if 'red' not in name else .72,settle_frames=70))
# Coiled fastening cords. Each loop is a free rod, never pinned or a rigid prop.
for i in range(10):
    rx=.018+i*.008;ry=.027+i*.012
    pts=[]
    for j in range(49):
        t=2*math.pi*j/48
        pts.append((.10+rx*math.cos(t),-.11+ry*math.sin(t),.026))
    # Open ends stop short of the first end; the adjacent loops have clearance.
    pts=pts[:-2]
    scene.add(rss.rod(name=f'black_cord_{i:02}',nodes=tuple(pts),radius=.002,density=900,young_modulus=2e6,skin_segments=6,color=(.009,.008,.01),mu_base=.6,contact_gap=.0005,contact_threshold=.0003,contact_smoothing=.0001,stiffness_damping=.005,self_contact=False))
    FREE.append(f'black_cord_{i:02}')
FREE += ['blue_cloth','small_parts_bag','tiny_parts_bag','rear_clear_bag','rear_red_bag']

# Pale floor, cream wall and the visible glazing/frame at the bench's left.
scene.add(rss.slab(name='room_floor',half=(2,2,.005),at=(0,0,-.755),color=(.69,.67,.60),finish=Finish(roughness=.85)))
scene.add(rss.slab(name='cream_wall',half=(1.8,.025,1.2),at=(.5,.98,.44),color=(.74,.73,.68),finish=Finish(roughness=.9)))
scene.add(rss.slab(name='window_sill',half=(.65,.025,.025),at=(.10,.80,-.12),color=(.07,.31,.39),finish=METAL))
scene.add(rss.slab(name='window_post',half=(.018,.022,.65),at=(-.45,.80,-.07),color=(.23,.28,.28),finish=METAL))
scene.add(rss.slab(name='table_leg_left',half=(.028,.028,.35),at=(-.32,.60,-.38),color=(.10,.10,.10)))
scene.add(rss.slab(name='table_leg_right',half=(.028,.028,.35),at=(.32,-.60,-.38),color=(.10,.10,.10)))
DEFORMABLES = ['blue_cloth','small_parts_bag','tiny_parts_bag','rear_clear_bag','rear_red_bag'] + [f'black_cord_{i:02}' for i in range(10)]
