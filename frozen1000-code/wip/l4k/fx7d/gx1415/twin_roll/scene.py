"""Caster fastening bench, reconstructed from GX011415 0–14.5 seconds."""
from dataclasses import replace
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from geometry import compound,caster_parts,nut_parts,driver_parts,qaxis,box,cyl,PITCH,ring_parts,loose_supply

scene=rss.Scene(cell='void',name='egoinfinity__GX011415_6e6b451c4f07',physics=replace(rss.MUJOCO_500HZ,backends=(("rod",rss.backend("superdex",substeps=2)),("*",rss.backend("mujoco",nconmax=16384,njmax=32768,enable_multiccd=True,use_mujoco_cpu=True)),),collision=replace(rss.MUJOCO_500HZ.collision,rigid_gap=.0002)),render=replace(LAB,scenery='',key_intensity=2.0,ambient=(1.7,1.7,1.7)))
BUILD={'use_cuda_graph':False}
# Work coordinates are world coordinates in the void cell; tabletop is 0.75 m.
scene.add(rss.robot('yam_bimanual',at=(0,-.48,.75,0,0,.70710678,.70710678)))
first_caster=scene.add(compound('first_caster',(-.08,-.20,.8355),caster_parts(),mass=.65,wheels=True,quat=qaxis((0,0,1),2.1)))
second_caster=scene.add(compound('second_caster',(.27,.14,.8025),caster_parts(),mass=.65,wheels=True,quat=qaxis((1,0,0),math.pi/2)))
pneumatic_driver=scene.add(compound('pneumatic_driver',(.08,-.25,.773),driver_parts(),mass=.65,quat=qaxis((1,0,0),math.pi/2)))
free_names=['first_caster','second_caster','pneumatic_driver']
for i,(x,y) in enumerate(((.04,.01),(.065,.01),(.09,.01),(.115,.01))):
    name=f'nut_{i+1}'
    scene.add(compound(name,(x,y,.75465),nut_parts(),mass=.008,friction=.5))
    free_names.append(name)
for name,sx,sz,ax,q in (
    ('nut_1',-.073,.0715,(0,0,1),(0,0,0,1)),
    ('nut_2',.073,.0715,(0,0,1),(0,0,0,1)),
    ('nut_3',-.073,-.0715,(0,0,-1),(1,0,0,0)),
    ('nut_4',.073,-.0715,(0,0,-1),(1,0,0,0)),
):
    scene.add(rss.screw(f'{name}_screw',name,'second_caster',pitch=PITCH,thread_len=.009,crack_torque=.5,axis=ax,state='loose',mated=(sx,0.,sz,*q)))
scene.add(rss.slab(name='first_caster_rest',half=(.10,.04,.009),at=(-.08,-.20,.759),color=(.09,.13,.08)))
# The objects are free; only the bench and conveyor frame are fixed.
scene.add(rss.slab(name='parts_bench',half=(.43,.47,.018),at=(.26,.08,.732),color=(.12,.25,.12),finish=Finish(roughness=.65,texture='assets/worn_green.png',uv_scale=(1.16,1.06))))
scene.add(rss.slab(name='conveyor_belt',half=(.30,.90,.025),at=(-.49,.52,.725),color=(.025,.19,.12),finish=Finish(roughness=.85)))
for x in (-.795,-.185):scene.add(rss.slab(name=f'belt_rail_{x}',half=(.005,.90,.025),at=(x,.52,.735),color=(.43,.46,.44)))
for x in (-.15,.67):
    for y in (-.36,.52):scene.add(rss.slab(name=f'bench_leg_{x}_{y}',half=(.016,.016,.355),at=(x,y,.355),color=(.5,.51,.48)))
scene.add(rss.slab(name='robot_pedestal',half=(.40,.09,.375),at=(0,-.48,.375),color=(.25,.27,.26)))
scene.add(rss.slab(name='floor',half=(3,3,.03),at=(0,0,-.035),color=(.32,.37,.32)))
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=50,eye=(.04,-.61,1.32),look_at=(.04,-.14,.78),up=(0,0,1)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=50,eye=(1.25,-1.05,1.18),look_at=(.0,.04,.80)))

# Separate rigid supply nuts laid in one loose layer, not fused or static.
rng=np.random.default_rng(23)
supply_parts=tuple(ring_parts(n=6,inner=.00585))
supply_positions=[]
for iy in range(26):
    for ix in range(29):
        x=.018+ix*.022+(iy%2)*.011
        y=-.32+iy*.022
        if x>.665 or (x<.16 and y<-.09) or (x>.44 and y>-.10) or (.13<x<.41 and y>.05) or (x>.61 and y<-.10):continue
        if .025<x<.13 and -.006<y<.026:continue
        if rng.random()>.60:continue
        supply_positions.append((x+float(rng.uniform(-.001,.001)),y+float(rng.uniform(-.001,.001)),.75465))
scene.add(loose_supply(supply_positions,[float(rng.uniform(0,6.28)) for p in supply_positions]))
free_names.append('supply_nuts')
for n,p in (('rear_caster',(.54,.34,.8025)),('staged_caster',(.59,.015,.8025)),('conveyor_caster_1',(-.49,.55,.8025)),('conveyor_caster_2',(-.53,-.13,.8025))):
    scene.add(compound(n,p,caster_parts(threaded=False),mass=.65,wheels=True,quat=qaxis((1,0,0),math.pi/2)))
    free_names.append(n)
# Upright aerosol can, free, with a procedural label.
scene.add(rss.cylinder(name='lubricant_can',radius=.024,half_height=.065,at=(.65,-.28,.8152),mass=.16,color=(.9,.55,.04),finish=Finish(texture='assets/lubricant_label.png',uv_scale=(5.,5.),roughness=.4)))
free_names.append('lubricant_can')
scene.add(compound('utility_knife',(.65,-.17,.7582),(box((.014,.045,.008),color=(.95,.22,.025)),box((.009,.018,.002),(0,.048,0),(.55,.57,.57))),mass=.10))
free_names.append('utility_knife')

# The visible pneumatic hose is a Cosserat rod from the shipped materials kind.
# It hangs vertically from a genuine fixed overhead fixture, without attaching
# or exerting a task-assisting force on the free driver.
scene.add(rss.slab(name='overhead_hose_bracket',half=(.06,.018,.015),at=(.08,-.355,1.45),color=(.48,.49,.47)))
scene.add(rss.rod(name='air_hose',at=(.08,-.355,1.43),along=(0,0,-1),length=.63,radius=.0045,segments=20,density=900.,anchors=('start',),young_modulus=5e6,axial_stiffness=2e5,stiffness_damping=.002,color=(.57,.48,.22),allow_grasp_latch=False,filter_fingertip_scenery=False,contact_gap=.0003))
free_names.append('air_hose')

scene.add(rss.slab(name='factory_back_wall',half=(2.,.025,1.15),at=(0,1.8,1.15),color=(.70,.73,.68)))
scene.add(rss.slab(name='factory_ceiling',half=(2.,2.,.025),at=(0,-.2,2.325),color=(.85,.85,.79)))
