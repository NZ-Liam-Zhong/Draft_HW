"""Packing supplies and workshop surroundings, independent geometry on every side."""
from pathlib import Path
from dataclasses import replace
import numpy as np
import robosimstudio as rss
from robosimstudio.specs import AssetSpec
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.cloth import ClothMaterialSpec
from geometry import CompoundSpec,boxpart
A=Path(__file__).parent/'assets'

def add_background(scene):
    Z=.75
    kraft=(.43,.29,.16)
    scene.add(rss.box(name='concrete_floor',half=(2.5,2.5,.02),at=(0,0,-.0198),static=True,color=(.55,.54,.49),finish=Finish(roughness=.95,texture=str(A/'concrete.png'),uv_scale=(2,2))))
    for i,(x,y) in enumerate([(-.70,-.13),(.70,-.13),(-.70,.62),(.70,.62)]):
        scene.add(rss.box(name=f'bench_leg_{i}',half=(.035,.035,.355),at=(x,y,.355),static=True,color=(.18,.12,.065)))
    # Eight separate flattened corrugated card sheets, with ~1.5 mm contact clearance.
    card=ClothMaterialSpec(thickness=.003,areal_density=.64,shell_young=2e8,shell_poisson=.3,particle_radius=.0015,tri_ke=2.3e5,tri_ka=3.5e5,edge_ke=.49,zero_rest_angle=False,friction=.55)
    for i in range(8):
        scene.add(rss.sheet(name=f'flat_carton_{i:02d}',size=(.32,.35),cells=(12,14),at=(-.68+i*.003,.06+i*.002,Z+.002+i*.004),material=card,color=kraft,finish=Finish(roughness=.9,texture=str(A/'kraft_creases.png')),settle_frames=240,settle_substeps=16))
    # Three real film pouches resting on the card stack, not blue rigid blocks.
    film=ClothMaterialSpec(thickness=.00012,areal_density=.11,shell_young=3e8,shell_poisson=.4,tri_ke=12857.,tri_ka=51428.,edge_ke=.00005,particle_radius=.0011,zero_rest_angle=False,friction=.4)
    for i in range(3):
        scene.add(rss.bag(name=f'blue_pouch_{i:02d}',entity='vbd_wrapper',mesh='mesh',asset=AssetSpec(path=str(A/'bag_open.obj')),size=(.20,.12),cells=(16,10),at=(-.585+i*.004,.102+i*.002,Z+.039+i*.006),quat=(0,0,.70710678,.70710678),lip=.006,lip_angle=.10,material=film,color=(.20,.65,.76),finish=Finish(roughness=.35,texture=str(A/'blue_pouch_print.png')),settle_frames=240,settle_substeps=16))
    # Untouched packing fixtures: hard cartons remain rigid, with open cavities.
    scene.add(rss.body(name='narrow_carton',asset=str(A/'narrow_carton.obj'),at=(.45,-.015,Z+.0005),static=True,collider='shell',cavity=(-.064,-.138,.004,.064,.138,.067),color=kraft,finish=Finish(roughness=.9)))
    for i in range(5):
        scene.add(rss.sheet(name=f'narrow_carton_contents_{i}',size=(.08,.046),cells=(8,5),at=(.41,-.14+i*.049,Z+.006),material=ClothMaterialSpec(thickness=.0002,areal_density=.16,tri_ke=8e4,tri_ka=9e4,edge_ke=.0007,particle_radius=.0011,friction=.5),color=(.78,.80,.72),settle_frames=240,settle_substeps=16))
    scene.add(rss.body(name='shipping_carton',asset=str(A/'shipping_carton.obj'),at=(.81,.28,Z+.0005),static=True,collider='shell',cavity=(-.173,-.251,.006,.173,.251,.244),color=kraft,finish=Finish(roughness=.9)))
    for i in range(6):
        x=.81+(i%2-.5)*.145;y=.28+(i//2-1)*.155
        scene.add(rss.box(name=f'product_box_{i}',half=(.069,.071,.055),at=(x,y,Z+.061),static=True,color=(.71,.77,.61),finish=Finish(roughness=.85,texture=str(A/'product_print.png'),uv_scale=(5,5))))
    scene.add(rss.body(name='scissors_handles',asset=str(A/'scissors_handles.obj'),at=(-.665,-.102,Z+.004),static=True,color=(.68,.18,.05)))
    scene.add(rss.body(name='scissors_blades',asset=str(A/'scissors_blades.obj'),at=(-.665,-.102,Z+.004),static=True,color=(.54,.56,.57),finish=Finish(metallic=.8,roughness=.24)))
    for i,(x,y,c) in enumerate([(-.56,.48,(.60,.49,.13)),(.57,-.18,(.08,.075,.065))]):
        scene.add(rss.body(name=f'tape_roll_{i}',asset=str(A/'tape_roll.obj'),at=(x,y,Z+.022),static=True,color=c,finish=Finish(roughness=.32)))
        scene.add(rss.body(name=f'tape_core_{i}',asset=str(A/'tape_core.obj'),at=(x,y,Z+.0225),static=True,color=(.61,.24,.07)))
    # White flexible packing sheets near the left far corner.
    foamfilm=ClothMaterialSpec(thickness=.001,areal_density=.08,shell_young=2e6,shell_poisson=.3,particle_radius=.0015,tri_ke=800,tri_ka=1000,edge_ke=.0002,tri_kd=.03,edge_kd=.005,zero_rest_angle=False,friction=.4)
    for i in range(2):
        scene.add(rss.sheet(name=f'white_packing_sheet_{i}',size=(.19,.22),cells=(10,12),at=(-.78,.29,Z+.048+i*.004),material=foamfilm,color=(.87,.88,.84),settle_frames=240,settle_substeps=16))
    # Stool and wire cart seen below the bench. All are stationary workshop fixtures.
    scene.add(rss.cylinder(name='stool_seat',radius=.135,half_height=.014,at=(-.92,-.65,.45),static=True,color=(.32,.29,.20),finish=Finish(roughness=.7,texture=str(A/'stool_grain.png'),uv_scale=(4,4))))
    for i,(x,y) in enumerate([(-1.00,-.72),(-.84,-.72),(-1.,-.58),(-.84,-.58)]):
        scene.add(rss.box(name=f'stool_leg_{i}',half=(.012,.012,.217),at=(x,y,.217),static=True,color=(.025,.025,.024)))
    parts=[]
    for x in np.linspace(-.25,.25,13):
        parts.append(boxpart((.002,.23,.002),(x,0,.17)))
        parts.append(boxpart((.002,.002,.24),(x,-.23,.41)))
        parts.append(boxpart((.002,.002,.24),(x,.23,.41)))
    for y in np.linspace(-.23,.23,13):
        parts.append(boxpart((.25,.002,.002),(0,y,.17)))
        for x in (-.25,.25):parts.append(boxpart((.002,.002,.24),(x,y,.41)))
    for z in np.linspace(.17,.65,9):
        for y in (-.23,.23):parts.append(boxpart((.25,.002,.002),(0,y,z)))
        for x in (-.25,.25):parts.append(boxpart((.002,.23,.002),(x,0,z)))
    scene.add(CompoundSpec(name='wire_cart',parts=tuple(parts),pose=(.90,-.65,0),static=True,color=(.5,.54,.56),finish=Finish(metallic=.75,roughness=.4)))
    for i in range(8):
        scene.add(rss.box(name=f'cart_box_{i}',half=(.075,.048,.042),at=(.90+(i%2-.5)*.17,-.65+(i//2%2-.5)*.14,.214+i//4*.085),static=True,color=kraft,finish=Finish(roughness=.9,texture=str(A/'carton_label.png'),uv_scale=(3,3))))
    # Closed shipping cartons on the floor to the left.
    for i in range(3):
        scene.add(rss.box(name=f'floor_carton_{i}',half=(.17,.14,.12),at=(-.92+i*.06,-1.04-i*.03,.12+i*.24),static=True,color=kraft,finish=Finish(roughness=.9,texture=str(A/'carton_label.png'),uv_scale=(3,3))))

    # Two free cut yellow packing cords resting on the floor.
    for i in range(2):
        nodes=[]
        for j in range(17):
            t=j/16
            nodes.append((-.51+i*.11+.03*max(0,t-.6),-.40-.28*t,.0016))
        scene.add(rss.rod(name=f'yellow_cord_{i}',nodes=tuple(nodes),radius=.0012,density=950.,bend_ke=.0003,bend_kd=.002,stretch_ke=3e4,stretch_kd=.1,color=(.72,.78,.10),allow_grasp_latch=False,filter_fingertip_scenery=False))
    # Short curled strips on the concrete, each an independent flexible sheet.
    film=ClothMaterialSpec(thickness=.0002,areal_density=.18,tri_ke=5e4,tri_ka=8e4,edge_ke=.00012,particle_radius=.0011,friction=.4,zero_rest_angle=False)
    rng=np.random.default_rng(17)
    for i in range(28):
        yaw=float(rng.uniform(0,6.28))
        x=.44+(i%7)*.057;y=-.37-(i//7)*.073
        scene.add(rss.sheet(name=f'floor_strip_{i:02d}',mesh='mesh',asset=AssetSpec(path=str(A/'floor_scrap.obj')),at=(x,y,.001),quat=(0,0,np.sin(yaw/2),np.cos(yaw/2)),material=film,color=(.79,.82,.77),opacity=.6,settle_frames=240,settle_substeps=16))
    for i,x in enumerate((-.3,.3)):
        scene.add(rss.box(name=f'robot_pedestal_{i}',half=(.065,.08,.35),at=(x,-.52,.35),static=True,color=(.14,.14,.14)))
