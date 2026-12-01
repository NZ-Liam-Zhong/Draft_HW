"""Three-bag elastic hair-band packing station; no scripted task motion."""
from dataclasses import replace
from pathlib import Path
import math
import numpy as np
import stock_bags
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.bag import CANVAS
from robosimstudio_materials.soft import SoftSpec, SoftMaterialSpec

ROOT = Path(__file__).resolve().parent
scene = rss.Scene(cell="bench_075", name="hair_band_packaging", physics=rss.SEAL_500HZ,
                  render=replace(LAB, scenery="", key_intensity=1.7, ambient=(1.4,1.4,1.4)))
scene.add(rss.robot("yam_bimanual"))
WHITE=(.88,.88,.82)
# Thin polyethylene membrane, with millimetre collision thickness for robust contact.
FILM=replace(CANVAS, thickness=.00015, areal_density=.14, shell_young=2e6,
             particle_radius=.0015, friction=.45)
film_finish=Finish(roughness=.34,opacity=.06,ior=1.10)
free_names=[]
for i,x in enumerate((-.135,0,.135),1):
    name=f"bag_{i}"
    scene.add(rss.bag(name=name,size=(.115,.100),cells=(16,14),at=(x,-.407,.014),
                      material=FILM,lip=.007,lip_angle=.5,settle_frames=30,
                      color=(.92,.94,.95),opacity=.06,finish=film_finish))
    scene.add(rss.seal(f"zip_{i}",name,break_force=13.7,points=3,state="open",pos_tol=.002))  # fg1: zip inner opening 411.9 N/m (scratch/f7c/seals/seals.json, BB/T 0014-2011) x size[1] .100 m / 3 points; was 1.5
    free_names.append(name)

RUBBER=SoftMaterialSpec(young=2e5,poisson=.40,density=950,mass_damping=2,
                       stiffness_damping=.004,friction=.6,particle_radius=.0009,
                       contact_padding=.001,contact_threshold=.0004,sdf_resolution=.0006)
colors=[(.55,.08,.34),(.08,.09,.32),(.92,.45,.58),(.80,.59,.05),(.36,.14,.48),(.08,.06,.10)]
rng=np.random.default_rng(9)
# Nonintersecting loop pairs lie on one layer: no stacked soft rings can tunnel into one another.
for row in range(8):
    for col in range(6):
        theta=float(rng.uniform(-math.pi,math.pi))
        x=-.151+row*.043+float(rng.uniform(-.003,.003))
        y=-.202+col*.044+float(rng.uniform(-.003,.003))
        for inner in range(2):
            k=inner*48+row*6+col+1
            name=f"band_{k:02d}"
            scale=1.0 if inner==0 else .45
            scene.add(SoftSpec(name=name,asset=rss.AssetSpec(path=str(ROOT/'assets/elastic_ring.npz'),scale=scale),
                               pose=(x,y,.0101),quat=(0,0,math.sin(theta/2),math.cos(theta/2)),material=RUBBER,
                               settle_frames=3,color=colors[(k+row+inner)%len(colors)]))
            free_names.append(name)

# Existing filled stock: freestanding gusseted bag shells, never fixed to the bin.
STOCK_FILM=replace(FILM,thickness=.0004,shell_young=3e6)
for i,(x,y) in enumerate([(-.12,.17),(0,.17),(.12,.17),(-.12,.29),(0,.29),(.12,.29)],1):
    name=f'stock_bag_{i}'
    spec=rss.bag(name=name,size=(.115,.095),cells=(16,14),at=(x,y,.010),
                 material=STOCK_FILM,lip=.007,lip_angle=0,settle_frames=5,
                 color=(.88,.90,.93),opacity=.06,finish=Finish(roughness=.34,opacity=.06,ior=1.10))
    scene.add(replace(spec,entity='stock_bag'))
    free_names.append(name)
    # A small representative pack of soft loops at the bag's base.
    for layer in range(3):
        for col in range(2):
            bn=f'stock_band_{i}_{layer}_{col}'
            scene.add(SoftSpec(name=bn,asset=rss.AssetSpec(path=str(ROOT/'assets/elastic_ring.npz'),scale=.75),
                               pose=(x+(col-.5)*.027,y+(layer-1)*.028,.011),
                               material=RUBBER,settle_frames=3,color=colors[(i+layer+col)%6]))
            free_names.append(bn)

# White molded storage bins, not moved during the clip. Box shell colliders preserve the open cavities behind rounded visual walls.
def tray(name,x,y,hx,hy,height):
    scene.add(rss.body(name=name,asset=str(ROOT/f'assets/{name}.obj'),at=(x,y,0),
                       static=True,collider="shell",cavity=(-hx+.008,-hy+.008,.008,hx-.008,hy-.008,.008+height),
                       color=WHITE,friction=.55,finish=Finish(roughness=.4)))
tray('source_bin',0,-.091,.202,.145,.070)
tray('destination_bin',0,.231,.202,.165,.092)
tray('empty_bag_tray',0,-.407,.210,.108,.013)
# Small counter/timer visible at the right edge; its controls are not used in this clip.
scene.add(rss.sheet(name='packing_paper',size=(.13,.14),cells=(8,8),at=(.015,-.69,.0025),
                    material=replace(FILM,particle_radius=.001),settle_frames=3,color=(.94,.94,.90)))
scene.add(rss.body(name='pink_timer',asset=rss.AssetSpec(path=str(ROOT/'assets/timer.obj'),material_colors=True),
                   at=(.08,-.61,.008),mass=.065,collider='aabb',friction=.5))
free_names.extend(['packing_paper','pink_timer'])
# Pale laminate table extension and paneled wall.
scene.add(rss.slab(name='worktop',half=(.34,.70,.018),at=(0,0,-.017),color=(.82,.79,.70)))
scene.add(rss.slab(name='back_wall',half=(.013,1.1,.70),at=(.39,0,.55),color=(.84,.87,.88)))
for j,y in enumerate((-.85,-.50,-.15,.20,.55,.90)):
    scene.add(rss.slab(name=f'wall_seam_{j}',half=(.0006,.0007,.70),at=(.376,y,.55),color=(.44,.50,.51)))
scene.add(rss.CameraSpec(name='ego',width=1920,height=1080,fov_y=50,
                         eye=(.25,-.08,1.20),look_at=(.74,-.01,.80),up=(0,.035,1)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=50,
                         eye=(.45,-1.10,1.10),look_at=(.60,0,.80)))
