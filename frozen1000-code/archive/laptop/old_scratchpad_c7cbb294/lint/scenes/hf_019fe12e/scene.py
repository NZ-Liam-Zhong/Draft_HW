"""Badge assembly bench. All supplies are free; no routine is bound.

The human-held workpiece is re-seated on the desk for a stable unattended start.
"""
from pathlib import Path
from dataclasses import replace
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.cloth import ClothSpec, ClothMaterialSpec
from robosimstudio_materials.paper import PAPER
import settling  # registers the same materials with a captured construction settle

ASSETS = Path(__file__).parent / 'assets'
rss.register_cell(rss.CellSpec(name='badge_desk', surface_z=.75,
    center=(0,0,0), half=(.42,.46,.75),
    provenance='Estimated desk and 86 by 54 mm ID insert from the phone clip.'))
physics = replace(rss.GENERIC, substeps=8, collision=rss.CollisionSpec(
    soft_contact_margin=.001,rigid_gap=.0001))
VBD = rss.backend('vbd', iterations=12,
    particle_self_contact_radius=.00035, particle_self_contact_margin=.0007,
    friction_epsilon=.0001, rigid_body_contact_buffer_size=512,
    rigid_body_particle_contact_buffer_size=8192)
physics = physics.with_backend('*', VBD)
scene = rss.Scene(cell='badge_desk', physics=physics, name='badge_clip_assembly',
    render=replace(LAB, scenery='', key_intensity=1.15, ambient=(.7,.7,.7), quality='preview'))
scene.add(rss.robot('yam_bimanual', at=(-.34,0,.022)))
wood = Finish(roughness=.48, texture=str(ASSETS/'walnut_crossgrain.png'), uv_scale=(1.4,1.4))
scene.add(rss.slab(name='desk', half=(.36,.46,.022), at=(.06,0,-.022),
    color=(1,1,1), finish=wood, friction=.45))
for side in [-1,1]:
    scene.add(rss.slab(name=f'robot_mount_{side:+d}', half=(.065,.065,.011),
        at=(-.34,side*.31,.011), color=(.15,.16,.17)))
camera = rss.CameraSpec(name='phone', width=1920,height=1080,
    fov_y=58.339,fx=1289.9158935546875, fy=967.43701171875, cx=960,cy=540,
    eye=(-.12,.015,1.045), look_at=(.035,.015,.75), near=.008, far=8)
scene.add(camera)
PVC = ClothMaterialSpec(shell='membrane', tri_ke=2e4,tri_ka=2e4,tri_kd=.02,
    edge_ke=5,edge_kd=.01,areal_density=.42,thickness=.0006,
    particle_radius=.0003,zero_rest_angle=False,friction=.35,
    contact_ke=2e4,contact_kd=.01)
CARD = replace(PAPER, particle_radius=.0003,thickness=.0006,
    areal_density=.26,edge_ke=30,tri_ke=2e4,tri_ka=2e4,friction=.35)
clear = Finish(roughness=.19, opacity=.035,ior=1.47)
card_finish=Finish(roughness=.85, texture=str(ASSETS/'badge_print.png'),
    uv_scale=(1/.086,1/.054))
metal = Finish(roughness=.35,metallic=.25)
free_names=[]

def print_finish(angle):
    file='badge_print_v.png' if angle >= 0 else 'badge_print_h.png'
    return replace(card_finish,texture=str(ASSETS/file))

def yaw(deg):
    a=math.radians(deg)/2
    return (0,0,math.sin(a),math.cos(a))

def point(x,y,z,dx,dy,angle):
    a=math.radians(angle)
    return (x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a),z)

def sleeve(name,x,y,z,angle=0,filled=True):
    scene.add(ClothSpec(name=name,entity='twin_pvc_shell',mesh='mesh',asset=rss.AssetSpec(path=str(ASSETS/'sleeve.obj')),
        pose=(x,y,z),quat=yaw(angle),material=PVC,color=(.78,.83,.94),finish=clear,
        settle_frames=60,settle_substeps=8))
    free_names.append(name)
    if filled:
        n=name+'_card'
        scene.add(rss.paper(name=n,entity='twin_card',size=(.054,.086),cells=(6,10),
            at=point(x,y,z+.0014,-.031,-.043,angle),quat=yaw(angle),material=CARD,
            color=(1,1,1),finish=print_finish(angle),settle_frames=60,settle_substeps=8))
        free_names.append(n)

def clip(name,x,y,z,angle=0,hinged=True):
    if hinged:
        # Distinct USD root paths keep repeated articulated props independent.
        folder=ASSETS/'clips'
        folder.mkdir(exist_ok=True)
        asset=folder/f'{name}.usda'
        if not asset.exists():
            asset.write_text((ASSETS/'clip_hinged.usda').read_text().replace('Clip',name))
        scene.add(rss.articulated(name=name,asset=str(asset),
            at=(x,y,z),quat=yaw(angle),fixed_base=False,
            joints=(rss.JointSpec(name='jaw_hinge',damping=.00002,armature=.0000002),),
            sim=rss.SimRequirements(domain='articulated',backend=VBD),
            color=(.68,.71,.74), finish=metal))
    else:
        scene.add(rss.body(name=name,asset=str(ASSETS/'clip_closed.usda'),
            at=(x,y,z),quat=yaw(angle),mass=.0042,friction=.45,
            color=(.68,.71,.74),finish=metal,contact_gap=.00015))
    free_names.append(name)

for i,(xx,yy,a) in enumerate([(-.021,-.034,-7),(-.018,-.03,7),(-.016,-.027,-2),(-.013,-.024,2)]):
    sleeve(f'front_badge_{i+1}',xx,yy,.00035+i*.0034,a)
sleeve('active_holder',.079,-.025,.00035,-12)
clip('active_clip',.06,-.105,.00015,18,hinged=True)
for i in range(5):
    a=-16+i*6
    x=.015+i*.002; y=.112+i*.001
    scene.add(rss.paper(name=f'loose_card_{i+1}',entity='twin_card',size=(.054,.086),cells=(6,10),
        at=point(x,y,.0003+i*.0007,-.027,-.043,a),quat=yaw(a),material=CARD,
        color=(1,1,1),finish=print_finish(a),settle_frames=60,settle_substeps=8))
    free_names.append(f'loose_card_{i+1}')
sleeve('empty_holder',.079,.10,.00035,16,False)

# Clear snap strap, separate and unpinned until assembly.
scene.add(rss.sheet(name='active_strap',entity='twin_pvc_shell', size=(.044,.011),cells=(10,3),
    at=(.08,-.10,.00032),material=replace(PVC,zero_rest_angle=True,edge_ke=.06),
    color=(.79,.82,.87),finish=Finish(roughness=.2,opacity=.22),
    settle_frames=60,settle_substeps=8))
free_names.append('active_strap')

for i,(xx,yy,a) in enumerate([(-.021,-.034,-7),(-.018,-.03,7),(-.016,-.027,-2),(-.013,-.024,2)]):
    clip(f'front_clip_{i+1}',-.10,.012+i*.028,.00015,a)

# Existing completed badges at the back left of the clip pile.
for i in range(5):
    sleeve(f'back_badge_{i+1}',.226+i*.005,.107-i*.002,.00035+i*.0034,-10+i*4)
    clip(f'back_clip_{i+1}',.32,.065+i*.02,.00015,-10+i*4)

# Loose clips are spread in a close, non-intersecting first layer. Their visual
# punched plates and rivets are compound geometry, not a reflective photo patch.
for row in range(4):
    for col in range(9):
        k=row*9+col
        x=.13+row*.034
        y=-.13+col*.0205
        a=(-1 if (row+col)%2 else 1)*(5+(k*7)%10)
        clip(f'loose_clip_{k+1:02d}',x,y,.00015,a)

# Right-hand stock of empty PVC pockets.
for i in range(8):
    sleeve(f'stock_holder_{i+1}',.06+i*.001,-.195+i*.001,.00035+i*.0034,
        -8+i*1.5,False)

# Each bound stack is represented by six free thick paper sections.
BUNDLE = replace(CARD,shell='membrane',thickness=.0007,areal_density=1.9,
    particle_radius=.00035,tri_ke=2e5,tri_ka=2e5,edge_ke=100,
    edge_kd=.01,zero_rest_angle=False,yield_angle=0,friction=.7)
for i,(xx,yy,a) in enumerate([(.205,-.215,-6),(.218,-.315,7)]):
    for layer in range(6):
        name=f'card_bundle_{i+1}_{layer+1}'
        scene.add(rss.paper(name=name,entity='twin_card',mesh='mesh',
            asset=rss.AssetSpec(path=str(ASSETS/'paper_section.obj')),
            at=(xx,yy,.00385+layer*.0077),quat=yaw(a),
            material=BUNDLE,color=(1,1,1),finish=print_finish(a),
            settle_frames=60,settle_substeps=8))
        free_names.append(name)

# The glass and closed black jar are stationary fixtures in this excerpt.
scene.add(rss.body(name='fluted_glass',asset=str(ASSETS/'fluted_glass.obj'),
    at=(.14,.265,0),scale=1.1,static=True,color=(.64,.64,.62),
    finish=Finish(roughness=.18,opacity=.22,ior=1.51)))
scene.add(rss.box(name='black_jar',half=(.032,.033,.047),
    at=(.22,.22,.047),static=True,color=(.018,.019,.019),finish=Finish(roughness=.25)))
scene.add(rss.cylinder(name='black_jar_lid',radius=.035,half_height=.012,
    at=(.22,.22,.106),static=True,color=(.015,.016,.016),finish=Finish(roughness=.23)))
scene.add(rss.body(name='red_supply_basket',asset=str(ASSETS/'red_basket.obj'),
    at=(.33,.30,0),static=True,color=(.57,.018,.025),finish=Finish(roughness=.3)))
scene.add(rss.slab(name='back_wall',half=(.012,.85,1),at=(.434,0,.25),
    color=(.69,.73,.72),finish=Finish(roughness=.95)))
for xx in [-.24,.31]:
    for yy in [-.37,.37]:
        scene.add(rss.slab(name=f'desk_leg_{xx}_{yy}',half=(.025,.025,.353),
            at=(xx,yy,-.397),color=(.12,.10,.08),finish=Finish(roughness=.6)))
scene.add(rss.RegionSpec(name='finished_stack',frame='',
    xy_ranges=(-.045,.06,.055,.19),z_range=(0,.10)))
scene.add(rss.RegionSpec(name='assembly_area',frame='',
    xy_ranges=(-.03,-.10,.09,.04),z_range=(0,.12)))

