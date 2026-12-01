"""An accessory-shop packaging bench. Dimensions are inferred from the clip."""
from pathlib import Path
from dataclasses import replace
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio_materials.soft import SoftMaterialSpec
from robosimstudio_materials.rod.band import band, RUBBER
A=Path(__file__).parent/'assets'
scene=rss.Scene(cell='bench_075', name='egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e', physics=rss.SEAL_500HZ.with_backend('rod',rss.backend('superdex',substeps=2,feedback_dv_max=20.0)), render=replace(LAB,scenery='',key_intensity=1.4,ambient=(1.0,1.0,1.0)))
scene.add(rss.robot('yam_bimanual'))
white=(.92,.93,.89);pink=(.90,.43,.64)
film=ClothMaterialSpec(thickness=.00006,areal_density=.055,shell_young=2e8,shell_poisson=.35,particle_radius=.0012,friction=.25,edge_ke=.00002)
card=ClothMaterialSpec(thickness=.0004,areal_density=.30,shell_young=1.5e9,shell_poisson=.3,particle_radius=.0012,friction=.4,edge_ke=.03)
fabric=ClothMaterialSpec(thickness=.001,areal_density=.25,shell_young=2e6,shell_poisson=.3,particle_radius=.0015,friction=.5,zero_rest_angle=False,edge_ke=.0002)
rubber=SoftMaterialSpec(young=1.5e6,poisson=.45,density=1000,friction=.6,particle_radius=.001,contact_padding=.001,stiffness_damping=.003)
print_finish=Finish(texture=str(A/'card_print.png'),roughness=.8)
# The two open task bags are separate pocket shells, sewn on three edges.
for i,x in enumerate([-.10,.105],1):
 scene.add(rss.bag(name=f'clear_bag_{i}',size=(.145,.105),cells=(14,10),at=(x,.365,.004),material=film,lip=.02,lip_angle=.15,color=(.96,.98,1),opacity=.20,finish=Finish(roughness=.12,opacity=.20),settle_frames=50,settle_substeps=0))
 scene.add(rss.seal(f'bag_seal_{i}',f'clear_bag_{i}',state='open',break_force=14.4,points=3))  # fx7c TEST: zip inner opening 6.178 N/15 mm (BB/T 0014-2011) x mouth .105 m / 3 points; was .8
# Bunched wiping cloth, all mesh vertices participate in cloth dynamics.
scene.add(rss.sheet(name='blue_cloth',mesh='mesh',asset=rss.AssetSpec(path=str(A/'bunched_cloth.obj')),at=(-.06,-.07,.020),material=fabric,color=(.27,.69,.79),settle_frames=50,settle_substeps=0))
# Paper cards and the combs that rest on them. No rigid replacement for a card.
comb_xy=[(-.10,.075),(.005,.075),(.11,.075)]
for i,(x,y) in enumerate(comb_xy,1):
 scene.add(rss.sheet(name=f'comb_card_{i}',size=(.095,.09),cells=(9,8),at=(x-.0475,y-.045,.0195),material=card,finish=print_finish,color=(.98,.97,.92),settle_frames=50,settle_substeps=0))
 scene.add(rss.body(name=f'comb_{i}',asset=rss.AssetSpec(path=str(A/'comb.obj'),collision_paths=tuple(str(A/f'comb_c{k:02d}.obj') for k in range(23))),at=(x,y,.024),mass=.012,friction=.45,color=(.65,.30,.76) if i==1 else (.018,.016,.022),ke=1e5,kd=100))
for i,(x,y) in enumerate([(.11,-.075),(-.18,-.075)],1):
 scene.add(rss.sheet(name=f'hair_tie_card_{i}',size=(.095,.065),cells=(9,6),at=(x-.0475,y-.0325,.0195),material=card,finish=print_finish,settle_frames=50,settle_substeps=0))
scene.add(rss.SoftSpec(name='pink_flower_hair_tie',asset=rss.AssetSpec(path=str(A/'flower_tie.npz')),pose=(.250,-.075,.001),material=rubber,color=pink,finish=Finish(texture=str(A/'flower_paint.png')),settle_frames=50,settle_substeps=0))
scene.add(rss.SoftSpec(name='second_hair_tie',asset=rss.AssetSpec(path=str(A/'second_tie.npz')),pose=(-.18,-.075,.023),material=rubber,color=(.87,.48,.65),settle_frames=50,settle_substeps=0))
scene.add(band(name='loose_black_elastic',diameter=.035,at=(.03,-.13,.019),segments=24,material=RUBBER,color=(.025,.018,.02)))
# Fixtures and white trays: separate real walls leave their cavities open.
def tray(name,x,y,l,w):
 scene.add(rss.slab(name=name,half=(l/2,w/2,.008),at=(x,y,.008),color=white))
 for s in [-1,1]:
  scene.add(rss.slab(name=f'{name}_end_{s}',half=(.004,w/2,.025),at=(x+s*(l/2-.004),y,.041),color=white))
  scene.add(rss.slab(name=f'{name}_side_{s}',half=(l/2-.008,.004,.025),at=(x,y+s*(w/2-.004),.041),color=white))
tray('work_bin',-.02,0,.43,.34)
tray('right_storage_bin',.015,-.365,.40,.34)
scene.add(rss.slab(name='wood_counter',half=(.30,.67,.012),at=(0,0,-.012),color=(.52,.29,.10),finish=Finish(texture=str(A/'wood.png'),uv_scale=(2,2),roughness=.4)))
scene.add(rss.slab(name='wood_display_wall',half=(.012,.75,.43),at=(.322,0,.43),color=(.50,.27,.105),finish=Finish(texture=str(A/'wood.png'),uv_scale=(2,2),roughness=.45)))
for z in [.22,.44,.66]:scene.add(rss.slab(name=f'wall_groove_{int(z*100)}',half=(.0005,.75,.001),at=(.309,0,z),color=(.28,.14,.045)))
for i,y in enumerate([.10,-.01,-.12]):
 scene.add(rss.post(name=f'display_hook_{i+1}',radius=.0025,half_height=.075,at=(.23,y,.44,0,.70710678,0,.70710678),color=(.06,.055,.05)))
 scene.add(rss.post(name=f'hook_tip_{i+1}',radius=.0025,half_height=.009,at=(.155,y,.449),color=(.06,.055,.05)))
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=56,eye=(.26,.10,1.38),look_at=(.81,-.025,1.015)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=55,eye=(.45,-1.05,1.20),look_at=(.60,0,.84)))
FREE_NAMES=['clear_bag_1','clear_bag_2','blue_cloth','comb_1','comb_2','comb_3','comb_card_1','comb_card_2','comb_card_3','hair_tie_card_1','hair_tie_card_2','pink_flower_hair_tie','second_hair_tie','loose_black_elastic']

# Existing stock in the right-hand tray: individual paper cards inside flexible sleeves.
stockfilm=replace(film,particle_radius=.0015)
angle=np.deg2rad(65)
qstock=(0,-np.sin(angle/2),0,np.cos(angle/2))
for col in range(4):
 for row in range(8):
  k=col*8+row
  x=-.135+row*.037; y=-.487+col*.078
  scene.add(rss.bag(name=f'stock_bag_{k:02d}',size=(.10,.066),cells=(8,6),at=(x,y,.065),quat=qstock,lip=.01,lip_angle=0,material=stockfilm,color=(.99,.97,.95),opacity=.22,finish=Finish(opacity=.22,roughness=.18),settle_frames=50,settle_substeps=0))
  # The printed card occupies the middle of the pocket, leaving its two skins apart.
  corner=(x-.047*np.cos(angle),y-.030,.065-.047*np.sin(angle))
  scene.add(rss.sheet(name=f'stock_card_{k:02d}',size=(.094,.060),cells=(8,5),at=corner,quat=qstock,material=card,finish=print_finish,settle_frames=50,settle_substeps=0))
  FREE_NAMES += [f'stock_bag_{k:02d}',f'stock_card_{k:02d}']
# A fanned pile of printed pink retail pouches to the left.
for i in range(8):
 theta=(i-3.5)*.045
 scene.add(rss.bag(name=f'pink_pouch_{i:02d}',size=(.23,.19),cells=(14,12),at=(-.06+i*.004,.515,.004+i*.0034),quat=(0,0,np.sin(theta/2),np.cos(theta/2)),lip=.012,lip_angle=0,material=film,color=(.96,.62,.82),finish=Finish(texture=str(A/'pink_pack_print.png'),roughness=.25),settle_frames=50,settle_substeps=0))
 FREE_NAMES.append(f'pink_pouch_{i:02d}')
# The remaining clear sleeve supply, above and beside the two task bags.
for i in range(10):
 scene.add(rss.bag(name=f'spare_bag_{i:02d}',size=(.145,.105),cells=(10,8),at=(.14,.52,.004+i*.0034),lip=.014,lip_angle=0,material=film,color=(.98,.96,.96),opacity=.28,finish=Finish(opacity=.28,roughness=.2),settle_frames=50,settle_substeps=0))
 FREE_NAMES.append(f'spare_bag_{i:02d}')
# Display rails and a timer visible on the wooden backing.
for j,y in enumerate([.64,.32,-.24,-.55]):
 scene.add(rss.post(name=f'stock_hook_{j}',radius=.002,half_height=.065,at=(.24,y,.73,0,.70710678,0,.70710678),color=(.03,.025,.02)))
scene.add(rss.slab(name='wall_timer',half=(.012,.037,.025),at=(.29,.62,.30),color=(.89,.89,.86)))
scene.add(rss.slab(name='timer_screen',half=(.001,.023,.011),at=(.277,.62,.309),color=(.12,.16,.17)))
for i in range(3):scene.add(rss.post(name=f'timer_key_{i}',radius=.005,half_height=.001,at=(.276,.602+i*.018,.286,0,.70710678,0,.70710678),color=(.18,.55,.74)))
# The untouched plastic headbands hang beside the task hooks.
for i in range(10):
 y=-.22-i*.019
 scene.add(rss.slab(name=f'headband_{i}_left',half=(.004,.002,.13),at=(.286,y,.49),color=(.08,.065,.045) if i%3 else (.7,.54,.35)))
 scene.add(rss.slab(name=f'headband_{i}_right',half=(.004,.002,.13),at=(.286,y-.012,.49),color=(.08,.065,.045) if i%3 else (.7,.54,.35)))
 scene.add(rss.slab(name=f'headband_{i}_top',half=(.004,.008,.003),at=(.286,y-.006,.623),color=(.08,.065,.045) if i%3 else (.7,.54,.35)))
