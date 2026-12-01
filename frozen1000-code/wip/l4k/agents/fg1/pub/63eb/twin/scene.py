"""Bobby-pin card packaging. All dimensions are metres in the bench frame."""
from dataclasses import replace
from pathlib import Path
import math
import json
from robosimstudio.robots.registry import get_embodiment
import robosimstudio as rss
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish

ROOT=Path(__file__).parent
PHYSICS=rss.SEAL_500HZ.with_backend('*',rss.backend('mujoco',nconmax=2048,njmax=8192,iterations=60,enable_multiccd=True))
PHYSICS=replace(PHYSICS,collision=replace(PHYSICS.collision,rigid_gap=.0002))
scene=rss.Scene(cell='bench_075', name='bobby_pin_packaging', physics=PHYSICS,
    render=replace(LAB,scenery='',key_intensity=2.0,ambient=(1.6,1.6,1.6)))
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=57,
              eye=(0.12,-0.10,1.36),look_at=(0.76,0.10,0.86)))
yam=get_embodiment('yam_bimanual')
left,right=yam.arms
yam=replace(yam,arms=(replace(left,home_q=(.804495,1.503535,1.302610,-1.369872,0.,-.051160)),replace(right,home_q=(-.763822,1.501721,1.300927,-1.370002,0.,-.143802))))
scene.add(rss.robot(yam))
# The laminated counter covers the starter bench. Bins remain stationary in the clip.
scene.add(rss.slab(name='countertop',half=(.32525,.65,.006),at=(.02775,0,.006),color=(.86,.82,.73)))
WHITE=(.88,.88,.83)
COLLIDERS=json.loads((ROOT/'assets/bin_colliders.json').read_text())
for name,x,y,color in [('pin_bin',.045,.025,WHITE),('bag_bin',.045,-.155,WHITE),('display_box',.065,.28,(.38,.65,.81))]:
    scene.add(rss.body(name=name,asset=rss.AssetSpec(path=str(ROOT/f'assets/{name}.obj'),collision_paths=tuple(str(ROOT/'assets'/Path(p).name) for p in COLLIDERS[name])),
        at=(x,y,.012),static=True,color=color,finish=Finish(roughness=.4)))
scene.add(rss.RegionSpec(name='display_region',frame='',xy_ranges=(-.06,.177,.190,.383),z_range=(.016,.18)))
scene.add(rss.slab(name='display_print',half=(.0002,.09,.019),at=(-.0668,.28,.039),color=(.97,.96,.92),
    finish=Finish(roughness=.8,texture=str(ROOT/'assets/display_print.png'),uv_scale=(5.55,26.3),uv_offset=(.5,.5))))
# Forty separate, flat U-shaped steel pins; no unstable overlapping pile.
pin_asset=rss.AssetSpec(path=str(ROOT/'assets/bobby_pin.obj'),collision_paths=tuple(str(ROOT/f'assets/pin_hull_{i}.obj') for i in range(3)))
PIN_NAMES=[]
for i in range(40):
    name=f'pin_{i+1:02d}'; PIN_NAMES.append(name)
    scene.add(rss.body(name=name,asset=pin_asset,at=(-.045+(i//10)*.060,-.029+(i%10)*.012,.01675),
        mass=.0007,contact_gap=.00015,friction=.45,color=(.012,.013,.015),finish=Finish(roughness=.3,metallic=.55)))
# Paper stock is a SuperDex sheet, stiff in bending but still deformable.
CARD=ClothMaterialSpec(shell='membrane',thickness=.001,areal_density=.32,
    shell_young=1.65e8,shell_poisson=.3,particle_radius=.0011,friction=.4)
scene.add(rss.sheet(name='backing_card',size=(.115,.078),cells=(12,8),at=(-.215,-.072,.0132),
    material=CARD,color=(.96,.91,.87),finish=Finish(roughness=.8,texture=str(ROOT/'assets/egoinfinity_63eb_butterfly_card.png'),uv_scale=(1/.115,1/.078)),settle_frames=0))
scene.add(rss.sheet(name='spare_card',size=(.115,.078),cells=(12,8),at=(-.04,-.35,.0132),
    material=CARD,color=(.96,.91,.87),finish=Finish(roughness=.8,texture=str(ROOT/'assets/egoinfinity_63eb_butterfly_card.png'),uv_scale=(1/.115,1/.078)),settle_frames=0))
# Clear polypropylene pouch; collision thickness is deliberately larger than film thickness.
FILM=ClothMaterialSpec(shell='membrane',thickness=.0001,areal_density=.095,
    shell_young=2e8,shell_poisson=.35,particle_radius=.0015,friction=.3)
scene.add(rss.bag(name='packaging_bag',size=(.145,.105),cells=(18,14),at=(.045,-.155,.019),
    material=FILM,lip=.016,lip_angle=.25,opacity=.3,color=(.9,.94,.97),
    finish=Finish(roughness=.18,opacity=.12,ior=1.47,roughness_texture=str(ROOT/'assets/film_roughness.png'),uv_scale=(12,12)),settle_frames=120))
scene.add(rss.seal('pouch_seal','packaging_bag',state='open',points=3,break_force=14.4))
# Room surfaces; the camera must work without a projected reference image.
scene.add(rss.slab(name='back_wall',half=(.012,.95,.7),at=(.365,0,.7),color=(.68,.75,.77)))
scene.add(rss.slab(name='left_panel',half=(.42,.01,.7),at=(-.055,.67,.7),color=(.38,.24,.12)))
for i,y in enumerate((-.48,-.10,.28)):
    scene.add(rss.slab(name=f'wall_seam_{i}',half=(.0005,.0012,.69),at=(.352,y,.7),color=(.42,.50,.54)))
FREE_NAMES=PIN_NAMES+['backing_card','spare_card','packaging_bag']

STOCK_NAMES=[]
theta=math.radians(0)
turn=(0.,-math.sin(theta/2),0.,math.cos(theta/2))
stockfilm=replace(FILM,particle_radius=.0022)
for i in range(4):
    bx=-.010; by=.28; bz=.023+i*.020
    scene.add(rss.slab(name=f'display_shelf_{i+1}',half=(.09,.075,.001),at=(.060,.28,bz-.0055),color=(.38,.65,.81)))
    bagname=f'display_bag_{i+1}'; cardname=f'display_card_{i+1}'
    scene.add(rss.bag(name=bagname,size=(.135,.100),cells=(12,10),
        at=(bx+.0675*math.cos(theta),by,bz+.0675*math.sin(theta)),quat=turn,
        material=stockfilm,friction_falloff=.0001,lip=.008,lip_angle=0.,opacity=.22,color=(.94,.96,.97),
        finish=Finish(roughness=.13,opacity=.22),settle_frames=0))
    scene.add(rss.sheet(name=cardname,size=(.115,.078),cells=(8,6),
        at=(bx+.008*math.cos(theta),by-.039,bz+.008*math.sin(theta)),quat=turn,
        material=CARD,color=(.97,.89,.88),finish=Finish(roughness=.8,texture=str(ROOT/'assets/egoinfinity_63eb_stock_pins.png'),uv_scale=(1/.115,1/.078)),settle_frames=0))
    STOCK_NAMES += [bagname,cardname]
FREE_NAMES += STOCK_NAMES

# A timer visible at the right edge in the later reference frames; never operated.
scene.add(rss.slab(name='timer_body',half=(.043,.029,.008),at=(.08,-.46,.020),color=(.85,.30,.43),finish=Finish(roughness=.4)))
scene.add(rss.slab(name='timer_screen',half=(.026,.018,.0002),at=(.088,-.46,.0283),color=(.25,.31,.28),finish=Finish(roughness=.35,texture=str(ROOT/'assets/timer_screen.png'),uv_scale=(1/.052,1/.036),uv_offset=(.5,.5))))
for i in range(3):
    scene.add(rss.post(name=f'timer_button_{i+1}',radius=.006,half_height=.001,at=(.047,-.478+i*.018,.029),color=(.10,.46,.63)))
