"""Four large printing-paper reams in a kraft wrapper, before unpacking.

All white paper packets and brown wrappers are free deformable PaperSpec shells.
A packet coarsens 100 physical sheets; no rigid paper cores or hidden supports.
"""
from pathlib import Path
from dataclasses import replace
import robosimstudio as rss
from robosimstudio_materials.paper import PAPER
from robosimstudio_materials.tape import MASKING_TAPE
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish

ROOT = Path(__file__).resolve().parent
physics = replace(rss.GENERIC, substeps=12, coupling=rss.coupler('one_way'),
    collision=rss.CollisionSpec(full_surface_contact=True, soft_contact_margin=.012))
physics = physics.with_backend('*', rss.backend('vbd', iterations=12,
    particle_self_contact_radius=.009, particle_self_contact_margin=.015,
    particle_vertex_contact_buffer_size=64, particle_edge_contact_buffer_size=128,
    friction_epsilon=1.e-3))
physics = physics.with_backend('bag', rss.backend('superdex', substeps=2, feedback_dv_max=20.0))
rss.register_cell(rss.CellSpec(name='print_shop', ground_z=-.05, surface_z=0., provenance='Measured approximately from the egocentric paper-loading clip.'))
scene = rss.Scene(cell='print_shop', physics=physics,
    name='egoinfinity__4ab7e2dabcc84d09bcf1faf08adfc877',
    render=replace(LAB, scenery='', key_intensity=1.6, ambient=(1.2,1.2,1.2)))
# The robot occupies the operator's side of the work area.
for side,ybase in [('left',.25),('right',-.37)]:
    scene.add(rss.slab(name=f'robot_mount_{side}',half=(.07,.07,.37),at=(-.36,ybase,.37),color=(.28,.29,.27)))
scene.add(rss.robot('yam_bimanual',at=(-.36,-.06,.74)))
# Supply trolley: the reams are raised to working height as in the clip.
scene.add(rss.slab(name='supply_platform',half=(.44,.34,.025),at=(.40,.30,.595),color=(.39,.30,.19),friction=.65))
for x in [.04,.76]:
    for y in [.04,.46]:
        scene.add(rss.slab(name=f'supply_leg_{x}_{y}',half=(.025,.025,.285),at=(x,y,.285),color=(.16,.17,.15)))
# Visible wooden separator shelves; they are fixtures, never paper cores.
for level,top in enumerate([.74,.86,.98],start=2):
    scene.add(rss.slab(name=f'supply_rack_shelf_{level}',half=(.44,.34,.008),
        at=(.40,.30,top-.008),color=(.39,.30,.19),friction=.65))
for rx in [-.06,.86]:
    for ry in [0.,.60]:
        scene.add(rss.slab(name=f'supply_rack_post_{rx}_{ry}',half=(.02,.02,.49),
            at=(rx,ry,.49),color=(.29,.23,.16)))
# Large, reddish, laminated wooden work table on the operator's right.
scene.add(rss.slab(name='work_table',half=(.54,.32,.025),at=(.42,-.43,.755),color=(.36,.17,.085),finish=Finish(roughness=.66,texture=str(ROOT/'assets/wood_final.png'),uv_scale=(1.2,1.2)),friction=.6))
for x in [-.03,.87]:
    for y in [-.67,-.19]:
        scene.add(rss.slab(name=f'table_leg_{x}_{y}',half=(.025,.025,.365),at=(x,y,.365),color=(.20,.16,.11)))

paper_packet = replace(PAPER, thickness=.008, particle_radius=.004, areal_density=8.,
    edge_ke=15., friction=.45, yield_angle=.25, contact_ke=2.e4)
kraft = replace(PAPER, thickness=.00025, particle_radius=.0005, areal_density=.12,
    edge_ke=8., zero_rest_angle=False, friction=.55, yield_angle=.18, contact_ke=2.e4)
packing_tape = replace(MASKING_TAPE, contact_ke=2.e4, friction=.55, edge_ke=.1)
FREE_OBJECTS=[]
REAM_CENTERS=[]
# A compact four-level supply rack keeps each free paper ream independently
# supported and within the work area. The separator shelves are an explicit
# departure from the reference's unsupported pile, documented in REPORT.md.
for i in range(4):
    x,y,z=.40,.30,.625+i*.12
    REAM_CENTERS.append((x,y,z))
    for j in range(5):
        name=f'paper_stack_{i+1}' if j==4 else f'paper_stack_{i+1}_packet_{j+1}'
        scene.add(rss.paper(name=name,size=(.60,.43),cells=(16,11),
            at=(x-.30,y-.215,z+.009+j*.009),material=paper_packet,
            settle_frames=0,settle_substeps=12,color=(.93,.93,.90)))
        FREE_OBJECTS.append(name)
    name=f'wrapped_ream_{i+1}'
    scene.add(rss.paper(name=name,mesh='mesh',asset=rss.AssetSpec(path=str(ROOT/'assets/kraft_wrap.obj')),
        at=(x,y,z),material=kraft,sim=rss.SimRequirements(domain='paper',self_contact=True),settle_frames=0,settle_substeps=12,color=(.52,.36,.18),finish=Finish(roughness=.9,texture=str(ROOT/'assets/kraft.png'),uv_scale=(1/.62,1/.454))))
    FREE_OBJECTS.append(name)
    name=f'packing_tape_{i+1}'
    scene.add(rss.tape(name=name,on='',size=(.04,.38),cells=(2,19),tab=0.,
        at=(x-.255,y-.19,z+.085),material=packing_tape,color=(.48,.32,.13),opacity=.75,
        finish=Finish(roughness=.35,opacity=.75)))
    FREE_OBJECTS.append(name)
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=60,
    eye=(-.32,-.08,1.48),look_at=(.10,.45,.55),up=(.8,.6,0.)))
scene.add(rss.CameraSpec(name='overview',width=1280,height=720,fov_y=57,
    eye=(-1.7,-1.7,2.2),look_at=(.28,.0,.65)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=52,
    eye=(.25,-2.1,1.05),look_at=(.18,.30,.76)))


# A concrete shop floor, the green printing-machine casing, wooden pallets,
# a feeder bed and its existing sheet pile. These are real 3-D supports.
scene.add(rss.slab(name='shop_floor',half=(2.6,2.6,.025),at=(.3,0,-.025),color=(.43,.45,.39),finish=Finish(roughness=.95,texture=str(ROOT/'assets/concrete_final.png'),uv_scale=(.5,.5)),friction=.65))
scene.add(rss.slab(name='rear_wall',half=(2.5,.035,1.25),at=(.4,2.0,1.25),color=(.69,.71,.60)))
scene.add(rss.slab(name='machine_casing',half=(.58,.22,.36),at=(.02,1.48,.36),color=(.40,.45,.32),finish=Finish(roughness=.55)))
scene.add(rss.slab(name='machine_top',half=(.61,.34,.025),at=(.02,1.48,.745),color=(.51,.54,.41)))
for i in range(5):
    scene.add(rss.slab(name=f'machine_vent_{i}',half=(.014,.002,.10),at=(-.33+i*.068,1.258,.48),color=(.06,.075,.045)))
scene.add(rss.slab(name='machine_access_panel',half=(.21,.004,.25),at=(.27,1.256,.37),color=(.37,.42,.29)))
scene.add(rss.slab(name='machine_panel_handle',half=(.055,.012,.014),at=(.25,1.240,.52),color=(.07,.08,.06)))
for i in range(4):
    scene.add(rss.post(name=f'green_conduit_{i}',radius=.009,half_height=.51,
        at=(-.65+i*.025,1.02,.51),color=(.12,.43,.22)))
# Empty wooden pallets beyond the paper pile.
for pidx,(px,py) in enumerate([(1.25,.55),(1.25,1.36)]):
    for k in range(5):
        scene.add(rss.slab(name=f'pallet_{pidx}_slat_{k}',half=(.46,.062,.013),
            at=(px,py+(k-2)*.135,.115),color=(.44,.35,.22),finish=Finish(roughness=.88,texture=str(ROOT/'assets/wood_final.png'),uv_scale=(1.,1.))))
    for k in [-1,1]:
        scene.add(rss.slab(name=f'pallet_{pidx}_runner_{k}',half=(.46,.035,.051),at=(px,py+k*.22,.051),color=(.35,.29,.19)))
# Scrap support lies to the left of the active supply pile.
scene.add(rss.slab(name='scrap_shelf',half=(.44,.34,.025),at=(.38,.85,.675),color=(.42,.32,.20),friction=.7))
for k in range(5):
    name=f'discarded_kraft_{k+1}'
    scene.add(rss.paper(name=name,size=(.55,.36),cells=(14,9),
        at=(.975,1.18,.130+k*.009),material=kraft,settle_frames=0,settle_substeps=12,
        color=(.50+.012*k,.35+.01*k,.17+.006*k)))
    FREE_OBJECTS.append(name)
for sx in [.10,.66]:
    for sy in [.74,1.08]:
        scene.add(rss.slab(name=f'scrap_leg_{sx}_{sy}',half=(.022,.022,.325),at=(sx,sy,.325),color=(.19,.18,.13)))
# The printer's feeder is distinct from the work table, initially carrying
# existing sheets; none of the four new white reams is inside its goal region.
scene.add(rss.slab(name='feeder_pedestal',half=(.34,.245,.36),at=(.08,-1.03,.36),color=(.40,.44,.35)))
scene.add(rss.slab(name='feeder_bed',half=(.335,.24,.022),at=(.08,-1.03,.742),color=(.40,.33,.23),friction=.7))
for y in [-1.275,-.785]:
    scene.add(rss.slab(name=f'feeder_guide_{y}',half=(.33,.009,.045),at=(.08,y,.809),color=(.21,.24,.20)))
for k in range(6):
    name='existing_feeder_pile' if k==5 else f'existing_feeder_packet_{k+1}'
    scene.add(rss.paper(name=name,size=(.60,.43),cells=(16,11),
        at=(-.22,-1.245,.769+k*.009),material=paper_packet,
        settle_frames=0,settle_substeps=12,color=(.85,.84,.77)))
    FREE_OBJECTS.append(name)
scene.add(rss.RegionSpec(name='feeder_region',frame='',xy_ranges=(-.235,-1.255,.395,-.805),z_range=(.77,1.13)))
# A phone on a separate narrow operator ledge, as visible beside the feeder.
scene.add(rss.slab(name='operator_ledge',half=(.13,.18,.015),at=(-.40,-1.05,.75),color=(.36,.32,.23)))
scene.add(rss.slab(name='operator_ledge_leg',half=(.025,.025,.3675),at=(-.40,-1.05,.3675),color=(.20,.22,.17)))
scene.add(rss.slab(name='phone',half=(.035,.073,.004),at=(-.40,-1.05,.769),color=(.013,.015,.018),finish=Finish(roughness=.3)))
# Physical opening and frame of the bright window beyond the pile.
scene.add(rss.slab(name='window_pane',half=(.45,.012,.46),at=(.40,1.953,1.66),color=(.82,.88,.80),finish=Finish(roughness=.5)))
for x in [-.07,.87]:
    scene.add(rss.slab(name=f'window_upright_{x}',half=(.018,.025,.48),at=(x,1.92,1.66),color=(.64,.67,.59)))
for z in [1.18,2.14]:
    scene.add(rss.slab(name=f'window_rail_{z}',half=(.48,.025,.018),at=(.40,1.92,z),color=(.64,.67,.59)))

# Soft canvas carry bag below the work table, without an inserted rigid form.
scene.add(rss.bag(name='black_bag',size=(.28,.24),cells=(14,12),at=(.46,-.40,.006),
    lip=.02,lip_angle=.2,settle_frames=0,color=(.025,.027,.025)))
FREE_OBJECTS.append('black_bag')

# Physical construction settle through the captured solver. This is gravity
# and contact only; no paper or wrapper is pinned or assigned a target pose.
print('[twin] compile scene', flush=True)
sim = scene.build(control_mode="joint_position")
print('[twin] settle 600 steps by gravity and contact', flush=True)
sim.run(600).sync()
# The tape implementation normally relays a label to its authored grid at reset.
# For these loose strips, the physical settled mesh is the authored reset shape.
# This changes only the reset baseline, never a live particle or body pose.
for free_name in FREE_OBJECTS:
    entity = sim[free_name].entity
    if entity.domain == 'tape' and not entity.spec.on:
        entity.built = sim[free_name].particle_q.copy()
    entity.snapshot_rest(sim.pipeline)
# A hosted bag also owns an engine state, beside the Newton particle mirror.
sim['black_bag'].entity.bridge.capture_rest()
sim.reset()
print('[twin] settled reset ready', flush=True)
