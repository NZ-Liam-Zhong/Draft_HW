"""Printer maintenance twin: passive tray/doors, removable snap-seated toner."""
from dataclasses import replace
from pathlib import Path
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.robots.registry import get_embodiment
from robosimstudio_materials.paper import PAPER
from geometry import build_assets

printer_asset, toner_assets, cabinet_asset, pedestal_asset = build_assets()
scene = rss.Scene(cell='void', physics=rss.MUJOCO_500HZ.with_backend('paper',rss.backend('vbd',iterations=20,rigid_body_particle_contact_buffer_size=2048,particle_self_contact_radius=.00045,particle_self_contact_margin=.001)),
    name='egoinfinity__54e41b59843d4b4f93b686b77d4dede2',
    render=replace(LAB, scenery='', key_intensity=1.4, ambient=(1.1,1.1,1.1)))
# The robot replaces the wearer; its bases stand on a separate rear pedestal.
yam_source=get_embodiment('yam_bimanual')
yam=replace(yam_source,base_offset=(-.45,-.20,.68,0,0,0,1),
    arms=tuple(replace(arm,home_q=((.65 if arm.name=='left' else -.65),*arm.home_q[1:])) for arm in yam_source.arms))
scene.add(rss.robot(yam))
scene.add(rss.articulated(name='robot_pedestal',asset=pedestal_asset,fixed_base=True))
scene.add(rss.articulated(name='printer',asset=printer_asset,joints=(
    rss.JointSpec(name='tray1_slide',q=0,damping=12,friction=2,target_ke=0,target_kd=0),
    rss.JointSpec(name='front_door_hinge',q=0,damping=1.5,friction=.8,target_ke=0,target_kd=0),
    rss.JointSpec(name='feeder_hinge',q=0,damping=1.5,friction=.8,target_ke=0,target_kd=0),
    *tuple(rss.JointSpec(name='lower_tray_'+str(i)+'_slide',q=0,damping=12,friction=2,target_ke=0,target_kd=0) for i in [2,3,4]))))
# Free cartridges and two snap fits for the black cartridge exchange.
for name,y,color in [('old_black_toner',.205,(.25,.27,.27)),('cyan_toner',.068,(.30,.42,.46)),('magenta_toner',-.068,(.48,.30,.34)),('yellow_toner',-.205,(.52,.44,.20))]:
    scene.add(rss.body(name=name,asset=toner_assets[name],at=(.29,y,.811),mass=.45,friction=.6))
    scene.add(rss.snap(name+'_seat','printer/chassis',name,break_force=20))
scene.add(rss.body(name='replacement_black_toner',asset=toner_assets['old_black_toner'],at=(.27,-.825,.843),mass=.45,friction=.6))
scene.add(rss.snap('replacement_seat','printer/chassis','replacement_black_toner',break_force=20,state='separate',mated=(.29,.205,.811,0,0,0,1)))
# Side cabinet: no intersection with printer (60 mm gap), top at 0.800 m.
def slab(name,half,at,color):return scene.add(rss.slab(name=name,half=half,at=at,color=color))
scene.add(rss.articulated(name='side_cabinet',asset=cabinet_asset,joints=tuple(rss.JointSpec(name='drawer_'+str(i+1)+'_slide',q=0,damping=12,friction=2,target_ke=0,target_kd=0) for i in range(3))))
# Three deformable A4 sheets represent the small packet handled together.
for i in range(3):
    scene.add(rss.paper(name='paper_stack_'+str(i+1),size=(.297,.210),cells=(20,14),
        at=(.005,-.671,.8015+i*.0012),material=replace(PAPER,particle_radius=.00045),
        settle_frames=90,color=(.91,.92,.90)))
# Telephone is fixed furniture on the cabinet, behind the paper.
slab('telephone_base',(.095,.095,.030),(.44,-.58,.831),(.025,.028,.03))
slab('telephone_keys',(.07,.062,.004),(.42,-.58,.865),(.07,.075,.077))
slab('telephone_receiver',(.025,.090,.025),(.515,-.58,.887),(.027,.03,.033))
for row in range(4):
    for col in range(3):slab('phone_key_%d_%d'%(row,col),(.007,.008,.003),(.375+row*.021,-.555-col*.025,.872),(.30,.31,.30))
# White walls, glazed window and radiator in the recess behind the printer.
slab('rear_wall',(.045,1.5,1.5),(.82,0,1.5),(.69,.68,.63))
slab('left_wall',(.68,.045,1.5),(.09,1.20,1.5),(.68,.67,.62))
for y in [-.83,.83]:
    slab('window_glass_'+str(y),(.003,.268,.67),(.765,y,1.78),(.39,.49,.51))
for y in [-1.125,-.535,0,.535,1.125]:
    slab('window_vertical_'+str(y),(.028,.020,.695),(.72,y,1.78),(.78,.79,.75))
for z in [1.06,2.5]:
    slab('window_horizontal_'+str(z),(.028,1.145,.019),(.72,0,z),(.78,.79,.75))
slab('window_sill',(.055,1.15,.020),(.705,0,1.015),(.74,.75,.71))
# Radiator on the left seen when the wearer looks down.
for k in range(15):slab('radiator_fin_%02d'%k,(.035,.012,.29),(.57,.36+k*.035,.39),(.65,.68,.65))
slab('radiator_top',(.04,.265,.018),(.57,.61,.70),(.68,.70,.66))
slab('floor', (2.0,2.0,.015),(.1,0,-.017),(.105,.135,.15))
scene.add(rss.RegionSpec(name='old_toner_return_region',frame='',xy_ranges=(.04,-.90,.51,-.75),z_range=(.80,.90)))
scene.add(rss.RegionSpec(name='tray1_loaded_region',frame='',xy_ranges=(.02,-.24,.52,.24),z_range=(.485,.54)))
scene.add(rss.CameraSpec(name='ego',width=896,height=504,fov_y=20.065,eye=(-1.2713,-.0983,1.9246),look_at=(-.377,-.0675,1.4782),up=(.4474,-.0735,.8913)))
scene.add(rss.CameraSpec(name='overview',width=896,height=504,fov_y=55,eye=(-1.55,-1.85,1.75),look_at=(.18,-.20,.65)))
scene.add(rss.CameraSpec(name='side',width=896,height=504,fov_y=60,eye=(-.3,.95,1.35),look_at=(.24,-.15,.65)))
