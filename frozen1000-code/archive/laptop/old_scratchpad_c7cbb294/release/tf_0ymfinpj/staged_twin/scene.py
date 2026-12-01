"""Hair-accessory bagging workstation. All measurements are in metres.
No routine, poses on free objects, or attachments are used.
"""
from dataclasses import replace
from pathlib import Path
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio_materials.paper import CARDBOARD
from robosimstudio_materials.bag import CANVAS

ROOT=Path(__file__).parent
AS=ROOT/'assets'
S=.75
host=rss.backend('superdex',substeps=2,feedback_dv_max=.02)
physics=replace(rss.BAG_60HZ, collision=rss.CollisionSpec(),coupling=rss.coupler('one_way'))
physics=physics.with_backend('rigid',rss.backend('mujoco')).with_backend('bag',host).with_backend('soft',host)
physics=physics.with_backend('*',rss.backend('vbd',iterations=8,friction_epsilon=1e-3,rigid_body_contact_buffer_size=256,particle_self_contact_radius=.0008,particle_self_contact_margin=.0008))
scene=rss.Scene(cell='void', physics=physics, name='hair_accessory_packaging',
    render=replace(LAB,scenery='',key_intensity=1.25,ambient=(.9,.9,.9)))
# The work frame is the floor because the photographed bench is built explicitly.
robot=scene.add(rss.robot('yam_bimanual',at=(-.10,-.51,S,0,0,math.sqrt(.5),math.sqrt(.5))))
wood=Finish(roughness=.42,texture=str(AS/'wood.png'),uv_scale=(1.0,1.8))
plastic=Finish(roughness=.32)
card_finish=Finish(roughness=.85)
film=replace(CANVAS,thickness=.00008,areal_density=.075,shell_young=3e7,particle_radius=.0015,friction=.5)
fabric=ClothMaterialSpec(shell='membrane',thickness=.0006,areal_density=.25,particle_radius=.0008,
    tri_ke=1e4,tri_ka=1e4,tri_kd=.1,edge_ke=.1,edge_kd=.01,friction=.7,zero_rest_angle=False)
board=replace(CARDBOARD,edge_ke=6,particle_radius=.0008,friction=.6)
free_names=[]

def paper(name,x,y,z,angle=0,size=(.075,.12)):
    c,s=math.cos(angle),math.sin(angle)
    ox=x-c*size[0]/2+s*size[1]/2;oy=y-s*size[0]/2-c*size[1]/2
    r=scene.add(rss.paper(name=name,size=size,cells=(4,6),at=(ox,oy,z),
        quat=(0,0,math.sin(angle/2),math.cos(angle/2)),material=board,settle_frames=150,settle_substeps=16,
        finish=card_finish,color=(1,1,1)))
    free_names.append(name);return r

def bow(name,x,y,z,color=(.32,.13,.68),angle=0,scale=1,mesh='bow.obj',floral=False):
    r=scene.add(rss.sheet(name=name,mesh='mesh',asset=rss.AssetSpec(path=str(AS/mesh),scale=scale),
        at=(x,y,z),quat=(0,0,math.sin(angle/2),math.cos(angle/2)),material=fabric,
        settle_frames=150,settle_substeps=16,color=color,finish=Finish(roughness=.48)))
    free_names.append(name);return r

def bag(name,x,y,z,angle=0,size=(.16,.095),color=(.92,.97,1),alpha=.14,material=None,cells=(8,6)):
    r=scene.add(rss.bag(name=name,size=size,cells=cells,at=(x,y,z),
        quat=(0,0,math.sin(angle/2),math.cos(angle/2)),material=material or film,
        lip=.013,lip_angle=.05,self_contact=True,settle_frames=150,settle_substeps=16,
        opacity=alpha,color=color,finish=Finish(roughness=.20,opacity=alpha,ior=1.46)))
    free_names.append(name);return r

# Handled pieces: paper, molded ornaments, textile tassels and plastic sleeves.
def rigid_prop(name,file,x,y,z,angle=0,mass=.018):
    col={'purple_butterfly.glb':(.48,.22,.78),'purple_comb.glb':(.52,.26,.72),'pink_comb.glb':(.89,.40,.60),'cream_flower.glb':(.92,.88,.63),'pink_flower.glb':(.92,.12,.44),'yellow_flower.glb':(.95,.80,.03)}[file]
    r=scene.add(rss.body(name=name,asset=rss.AssetSpec(path=str(AS/file),material_colors=False),
        at=(x,y,z),quat=(0,0,math.sin(angle/2),math.cos(angle/2)),
        collider='aabb',mass=mass,friction=.8,color=col,finish=Finish(roughness=.38)))
    free_names.append(name);return r


paper('purple_card',.08,.04,S+.0088)
rigid_prop('purple_butterflies','purple_butterfly.glb',-.035,.065,S+.011,mass=.004)
rigid_prop('purple_lower_butterfly','purple_butterfly.glb',-.035,.012,S+.011,mass=.004)
for k,(x,y) in enumerate([(.060,.060),(.095,.060)]):
    n='purple_tassel_%d'%k
    scene.add(rss.sheet(name=n,size=(.013,.055),cells=(2,7),at=(x-.0065,y-.055,S+.017),
        material=fabric,settle_frames=150,settle_substeps=16,color=(.52,.35,.72),finish=Finish(roughness=.42)))
    free_names.append(n)
# Hand fix 2026-11-08: the Isaac export holds a seal with 2 g rigid strips attached to the lip nodes. On the 8x6
# mesh each strip hung on 4 nodes of a 2.3 g film sleeve and the PhysX attachment threw the sleeve 0.25-70 m
# at rest. A coarser sleeve (6x4 cells, heavier nodes) closed by one seal point across the whole mouth rests
# in Isaac (43 mm); same film, size, place and break force.
bag('clear_bag',-.36,.07,S+.007,math.pi/2,cells=(6,4))
scene.add(rss.seal('clear_bag_seal','clear_bag',break_force=2.0,points=1,state='open'))
paper('yellow_card',.08,.04,S+.0104)
rigid_prop('yellow_flower','yellow_flower.glb',.18,.035,S+.011,mass=.004)
bag('yellow_package',-.13,-.22,S+.005,math.pi/2,size=(.145,.10))

# Their supports are collision solids with a real open interior.
scene.add(rss.slab(name='worktop',half=(.85,.37,.018),at=(0,0,S-.018),color=(1,1,1),finish=wood,friction=.7))

def tray(name,x,y,w=.40,d=.31,h=.075):
    scene.add(rss.slab(name=name,half=(w/2,d/2,.004),at=(x,y,S+.004),color=(.88,.89,.86),finish=plastic))
    for suffix,at,half in [
        ('front',(x,y-d/2+.004,S+h/2), (w/2,.004,h/2)),
        ('back',(x,y+d/2-.004,S+h/2), (w/2,.004,h/2)),
        ('left',(x-w/2+.004,y,S+h/2),(.004,d/2-.009,h/2)),
        ('right',(x+w/2-.004,y,S+h/2),(.004,d/2-.009,h/2))]:
        scene.add(rss.slab(name=name+'_'+suffix,half=half,at=at,color=(.92,.93,.91),finish=plastic))
tray('left_tray',.025,.035)
tray('right_tray',.455,.045)
# An actual support for both robot bases, outside the table, with a clear gap.
scene.add(rss.slab(name='robot_mount',half=(.38,.17,.035),at=(-.10,-.54,S-.035),color=(.12,.13,.14)))
scene.add(rss.CameraSpec(name='phone',width=1920,height=1080,fx=741.3163452148438,fy=700.0000438319317,cx=960,cy=540,
    fov_y=75.29523781,eye=(-0.22969678913207145, -0.15851036002100313, 1.3162181937904611),look_at=(-0.016201649249964034, 0.41282900142946244, 0.5237592615396511),up=(0.04934696905755355, 0.8038187766449787, 0.5928239628741427)))

# Combs are actual rigid objects, also supporting parts of the loose card pile.
rigid_prop('purple_comb','purple_comb.glb',.065,.14,S+.012,0)
rigid_prop('pink_comb','pink_comb.glb',.035,-.065,S+.012,0)
rigid_prop('cream_flower_clip','cream_flower.glb',.17,.12,S+.013)
rigid_prop('pink_flower_clip','pink_flower.glb',-.12,.035,S+.013)

stock=[(-.115,-.055,-.10),(-.115,.115,.10),(.08,.04,0),(.08,.04,0),(.08,.04,0)]
for i,(x,y,a) in enumerate(stock):
    paper('source_card_%02d'%i,x,y,S+.011 if i<2 else S+.0120+(i-2)*.0016,a,size=(.065,.080))
# Three loose bows in the tray, alongside the target.
bow('cream_bow',-.105,.10,S+.022,color=(.92,.89,.67),scale=.72,angle=.2)
bow('blue_bow',-.105,-.05,S+.022,color=(.34,.64,.76),scale=.72,angle=-.3)
bow('pink_bow',.135,-.045,S+.022,color=(.86,.38,.57),scale=.68,angle=.3)

# Sorted stock in the right tray, individually laid on the tray floor.
for row,y in enumerate([-.045,.075]):
    for col,x in enumerate([.315,.405,.495,.585]):
        i=4*row+col
        paper('sorted_card_%02d'%i,x,y,S+.011,0,size=(.07,.10))
        if i%2==0:
            bow('sorted_bow_%02d'%i,x,y+.005,S+.018,
                color=[(.74,.42,.59),(.26,.57,.76),(.80,.76,.52),(.30,.68,.52)][i//2],scale=.56)

# Large patterned fabric bows and their loose display cards on the bench at left.
paper('black_bow_card',-.31,-.115,S+.004,-.23,size=(.15,.14))
bow('black_satin_bow',-.345,-.115,S+.011,color=(.017,.016,.024),scale=1.5,angle=-.2)
bow('black_floral_bow',-.235,-.14,S+.011,color=(.055,.05,.065),scale=1.25,angle=.25,floral=True)
paper('floral_bow_card',-.30,-.265,S+.004,.20,size=(.13,.12))
bow('white_floral_bow',-.29,-.265,S+.011,color=(.92,.90,.85),scale=1.25,angle=.2,floral='white')

from robosimstudio_materials.rod.band import band, RUBBER
physics = physics.with_backend('rod',host)
scene.physics = physics
for i,(x,y) in enumerate([(.405,-.045),(.585,-.045),(.405,.075),(.585,.075)]):
    n='hair_tie_%d'%i
    scene.add(band(name=n,diameter=.036,segments=16,at=(x,y,S+.009),material=replace(RUBBER,cord_radius=.0015),
        color=(.055,.025,.018),allow_grasp_latch=False,filter_fingertip_scenery=False))
    free_names.append(n)

# Workstation surround: wood shelf backing, timer, display cards, phone and floor.
for i in range(4):
    scene.add(rss.slab(name='wood_back_%d'%i,half=(1.02,.014,.149),
        at=(0,.275,S+.15+i*.30),color=(.93,.88,.80),finish=wood))
for x in [-.78,.78]:
    for y in [-.30,.25]:
        scene.add(rss.slab(name='table_leg_%s_%s'%(x,y),half=(.026,.026,.365),at=(x,y,.365),color=(.18,.14,.10),finish=wood))
scene.add(rss.slab(name='floor',half=(2,2,.01),at=(0,0,-.012),color=(.30,.29,.27)))
# Timer mounted on the left part of the backing board.
scene.add(rss.slab(name='timer',half=(.033,.009,.040),at=(-.67,.250,.94),color=(.92,.91,.92),finish=plastic))
scene.add(rss.slab(name='timer_screen',half=(.024,.001,.016),at=(-.67,.240,.951),color=(.11,.17,.16),finish=Finish(roughness=.25)))
for k in range(3):
    scene.add(rss.slab(name='timer_button_%d'%k,half=(.006,.0015,.005),at=(-.687+k*.017,.239,.919),color=(.04,.46,.73)))
# Pink display headers at the top edge of the frame: fixed paper fixtures.
# Only their header cards are represented; these are mounted, not manipulated stock.
import numpy as np
for i in range(5):
    x=-.61+i*.085
    scene.add(rss.paper(name='hanging_header_%d'%i,size=(.075,.12),cells=(2,4),
        at=(x,.248,1.10),quat=(-math.sqrt(.5),0,0,math.sqrt(.5)),
        material=board,settle_frames=150,settle_substeps=16,color=(.89,.49,.64),
        particle_sets=(('mounted',lambda p: p[:,2]>1.099),),pinned='mounted'))
# The black phone leans against the backing at the right edge.
scene.add(rss.slab(name='phone_stand',half=(.035,.012,.075),at=(.72,.245,S+.075),color=(.018,.019,.022),finish=Finish(roughness=.24)))
# Packing supplies at left: flexible pink mailers and transparent bags.
for i in range(2):
    bag('pink_mailer_%d'%i,-.55,-.12+i*.012,S+.006+i*.008,.05+i*.07,size=(.25,.17),color=(.88,.40,.58),alpha=.82)
# Blue ribbon trails out of the source tray onto the near table edge.
scene.add(rss.sheet(name='blue_ribbon',mesh='mesh',asset=rss.AssetSpec(path=str(AS/'ribbon.obj')),at=(0,0,0),
    material=fabric,settle_frames=150,settle_substeps=16,color=(.43,.59,.70)))
free_names.append('blue_ribbon')
