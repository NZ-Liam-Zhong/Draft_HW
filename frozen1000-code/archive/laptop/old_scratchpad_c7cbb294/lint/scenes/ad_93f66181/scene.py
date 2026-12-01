"""Flexible paired hang tags on an orange sack; contact-only initial scene."""
from pathlib import Path
from dataclasses import replace
import math
import numpy as np
import robosimstudio as rss
# SuperDex rods preserve the starter YAM fingertips without substitutions.
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.paper import CARDBOARD

physics = replace(rss.GENERIC, substeps=8, collision=rss.CollisionSpec(full_surface_contact=True,force_sdf=True))
physics = physics.with_backend('bag',rss.backend('superdex',substeps=2))
physics = physics.with_backend('rod',rss.backend('superdex',substeps=2))
physics = physics.with_backend('*', rss.backend('vbd', iterations=20,
    rigid_body_contact_buffer_size=512, particle_self_contact_radius=.0006,
    particle_self_contact_margin=.0012))
scene = rss.Scene(cell='bench_075', physics=physics, name='hang_tag_sorting',
    render=replace(LAB, scenery='', key_intensity=1.3, ambient=(1.1,1.1,1.1)))
scene.add(rss.robot('yam_bimanual'))
scene.add(rss.slab(name='white_tabletop', half=(.34,.90,.015), at=(-.025,0,-.007),
    color=(.88,.91,.90), friction=.6))
scene.add(rss.CameraSpec(name='ego', width=1280, height=720, fov_y=58,
    eye=(.13,0,1.43), look_at=(.65,-.025,.76)))
scene.add(rss.CameraSpec(name='side', width=1280, height=720, fov_y=48,
    eye=(.65,-1.1,1.08), look_at=(.62,0,.78)))
card_material = replace(CARDBOARD, particle_radius=.0006, areal_density=.35,
    edge_ke=25, friction=.5, contact_ke=2e4, contact_kd=.1)
leaf_specs=[]
free_names=[]
pair_centers={}

def leaf(name,cx,cy,z,angle,printed=False):
    a=math.radians(angle);q=(0,0,math.sin(a/2),math.cos(a/2))
    v=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])@np.array([.0754,.026])
    at=(cx-v[0],cy-v[1],z)
    leaf_specs.append(rss.paper(name=name,mesh='mesh',asset=rss.AssetSpec(path=str(Path(__file__).parent/'assets/tag.obj'),scale=1.3),
        at=at,quat=q,material=card_material,settle_frames=120,settle_substeps=4,
        color=(.65,.72,.75) if printed else (.025,.033,.038),
        opacity=.90 if printed else 1.,
        finish=Finish(roughness=.6,texture=str(Path(__file__).parent/'assets/tag_print_uv.png'),uv_scale=(1/.1508,1/.052)) if printed else Finish(roughness=.75)))
    free_names.append(name)

def pair(name,x,y,z,angle,delta=15):
    leaf(name+'_black',x,y,z,angle)
    leaf(name+'_clear',x+.003,y+.006,z+.0015,angle+delta,True)
    pair_centers[name]=(x,y,angle)

pair('tag_01', .06,-.22,.010,15,45)
pair('tag_02', .19,-.12,.010,70,-35)
pair('tag_03', .06,.14,.010,-25,20)

# The sack is opened flat: one free cloth skin, supported everywhere by the worktop.
sack_material = rss.ClothMaterialSpec(areal_density=.16, thickness=.0007,
    particle_radius=.00065, tri_ke=1e4,tri_ka=1e4,edge_ke=.04,
    edge_kd=.001,friction=.7,contact_ke=2e4,contact_kd=.1)
leaf_specs.append(rss.sheet(name='orange_sack',size=(.63,1.02),cells=(18,30),
    at=(-.335,-.51,.009),material=sack_material,settle_frames=120,settle_substeps=4,
    color=(.90,.58,.23),finish=Finish(roughness=.55,
        texture=str(Path(__file__).parent/'assets/sack_print.png'),uv_scale=(1/1.02,1/.63),
        roughness_texture=str(Path(__file__).parent/'assets/sack_rough.png'))))
free_names.append('orange_sack')

# Separated clusters preserve the reference's loose arc, without tight interpenetrating piles.
# Three pairs above are the first three members of the loose pile.
for i,(x,y,a) in enumerate([
    (.20,-.34,-25),(.085,-.36,25),(-.055,-.32,-35),
    (.19,.02,85),(.20,.16,-55),(.20,.31,40),(.10,.34,-35),
    (.06,.04,75),(.20,-.23,-75),(.085,-.10,25),
    (.15,.43,55),(.24,-.43,80),(-.04,.36,15),
    (-.06,-.17,-20),(.20,.24,-70),(.00,-.39,55)],4):
    pair(f'tag_{i:02d}',x,y,.0115,a,(-1 if i%2 else 1)*(25+i%3*12))
# The existing finished bundles are three stacks of paired leaves.
for col,y in enumerate([.27,.335,.40],1):
    for layer in range(3):
        pair(f'existing_{col}_{layer+1}',-.18+layer*.001,y+layer*.0007,
             .0115+layer*.003,0,0)

# Free strands with a nearly closed U outline. No latch or attachment to the cards.
for name,(x,y,angle) in pair_centers.items():
    # The strand lies just past the upper short edge, clear of the card surfaces.
    rx,ry=.012,.008
    if name.startswith('existing_'):
        layer=int(name.rsplit('_',1)[1])-1
        x-=layer*.001
        y-=layer*.0007
        rx,ry=.010+.003*layer,.006+.003*layer
    theta=np.linspace(-math.pi*.85,math.pi*.85,11)
    # Loop lies in the table plane with a 2 mm open gap at the eyelet side.
    a=math.radians(angle)
    nodes=tuple((float(x+math.cos(a)*(.092+rx*math.cos(t))-math.sin(a)*ry*math.sin(t)),
                 float(y+math.sin(a)*(.092+rx*math.cos(t))+math.cos(a)*ry*math.sin(t)),.0098) for t in theta)
    # Keep every strand fully on the original bench, including its collision skin.
    shift=max(0.0,max(p[0] for p in nodes)-.286)
    nodes=tuple((px-shift,py,pz) for px,py,pz in nodes)
    scene.add(rss.rod(name=name+'_string',nodes=nodes,radius=.00045,
        density=800,young_modulus=2e6,poisson_ratio=.35,
        contact_gap=.0002,contact_penalty=1e10,contact_threshold=.0005,
        friction_falloff=.001,mu_cable=.6,
        color=(.91,.92,.88)))
    free_names.append(name+'_string')

# Paper is declared after cords so its settled rest is restored after rod reset.
for spec in leaf_specs:
    scene.add(spec)

# Invisible evaluation regions: two destinations alongside the existing bundles.
scene.add(rss.RegionSpec(name='bundle_left',frame='',xy_ranges=(-.265,.175,-.055,.235),z_range=(.008,.060)))
scene.add(rss.RegionSpec(name='bundle_right',frame='',xy_ranges=(-.265,.11,-.055,.17),z_range=(.008,.060)))

# The back wall and the stationary water bottle stand behind the tag area.
scene.add(rss.slab(name='back_wall',half=(.012,1.15,.65),at=(.345,0,.53),
    color=(.72,.81,.81),finish=Finish(roughness=.94)))
scene.add(rss.StaticSpec(name='water_bottle',asset=rss.AssetSpec(path=str(Path(__file__).parent/'assets/bottle.obj')),
    xform=(.285,-.545,.008,0,0,0,1),color=(.87,.93,.92),
    finish=Finish(roughness=.12,opacity=.23,ior=1.46)))
scene.add(rss.post(name='bottle_label',radius=.0342,half_height=.046,
    at=(.285,-.545,.072),color=(1,1,1),collide=False,
    finish=Finish(roughness=.63,texture=str(Path(__file__).parent/'assets/bottle_label.png'),
        uv_scale=(1/(2*math.pi*.0342),1/.092))))
scene.add(rss.post(name='red_bottle_cap',radius=.014,half_height=.011,
    at=(.285,-.545,.248),color=(.55,.018,.041),finish=Finish(roughness=.4)))
# Background shopping bags are actual sewn two-layer bag shells on SuperDex.
from robosimstudio_materials.bag import CANVAS
bag_material=replace(CANVAS,areal_density=.10,thickness=.0005,particle_radius=.0007,
    shell_young=2e5,friction=.65)
scene.add(rss.bag(name='white_shopping_bag',size=(.17,.19),cells=(8,8),
    at=(.16,-.69,.009),material=bag_material,lip=0.,lip_angle=0.,
    color=(.88,.89,.85),mass_damping=8,settle_frames=120,settle_substeps=4,
    finish=Finish(roughness=.53)))
scene.add(rss.bag(name='black_shopping_bag',size=(.23,.20),cells=(9,8),
    at=(.075,.68,.009),material=bag_material,lip=0.,lip_angle=0.,
    color=(.025,.030,.032),mass_damping=8,settle_frames=120,settle_substeps=4,
    finish=Finish(roughness=.48)))
free_names.extend(['white_shopping_bag','black_shopping_bag'])
scene.add(rss.slab(name='turquoise_folder',half=(.12,.075,.006),at=(.19,-.81,.014),
    color=(.16,.57,.59),finish=Finish(roughness=.7)))

# Freestanding mounting posts keep the arms' real mounting plates clear of the tabletop.
for side,y in [('left',.31),('right',-.31)]:
    scene.add(rss.slab(name=side+'_mount_post',half=(.030,.050,.3795),
        at=(-.425,y,-.3705),color=(.20,.22,.23),finish=Finish(roughness=.65)))
    scene.add(rss.slab(name=side+'_mount_plate',half=(.051,.065,.006),
        at=(-.3865,y,.015),color=(.25,.27,.28),finish=Finish(roughness=.5)))
