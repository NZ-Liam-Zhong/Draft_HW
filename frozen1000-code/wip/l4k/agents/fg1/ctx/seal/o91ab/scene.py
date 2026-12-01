# fix 2026-11-13 (round 3): concave task parts collide as collider='components' (per-part convex hulls, CoACD fallback) instead of one aabb box
"""Two charm capsules, snap lids and reusable press seals. No robot routine."""
from pathlib import Path
from dataclasses import replace
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.cloth import ClothMaterialSpec

ROOT=Path(__file__).parent
Z=.753
CLEAR=Finish(roughness=.12,opacity=.10,ior=1.47)
FILM=ClothMaterialSpec(shell='membrane',thickness=.00012,areal_density=.11,
    shell_young=5e5,shell_poisson=.35,particle_radius=.0012,friction=.45)
SOFT_ENGINE = rss.backend('superdex',substeps=4,feedback='off',feedback_dv_max=.25,
                          feedback_alpha=.2,pose_source='fresh')
PHYSICS = rss.SEAL_500HZ.with_backend('*',rss.backend('mujoco',nconmax=2048,
    njmax=8192,enable_multiccd=True,ls_iterations=40))
for kind in ('bag','cloth','soft','rod'):
 PHYSICS = PHYSICS.with_backend(kind,SOFT_ENGINE)
scene=rss.Scene(cell='void',name='charm_capsule_bagging',physics=PHYSICS,
 render=replace(LAB,scenery='',key_intensity=1.4,ambient=(1.1,1.1,1.1)))
scene.add(rss.CameraSpec(name='ego',width=1920,height=1080,fov_y=57,
    eye=(0,-.30,1.46),look_at=(-.005,-.033,.75),up=(0,0,1)))
scene.add(rss.slab(name='worktable',half=(.68,.43,.025),at=(0,0,.725),
 color=(.028,.032,.031),finish=Finish(roughness=.38)))
scene.add(rss.slab(name='robot_stand',half=(.4,.095,.025),at=(0,-.545,.725),color=(.14,.14,.14)))
scene.add(rss.robot('yam_bimanual',at=(0,-.43,.752,0,0,math.sqrt(.5),math.sqrt(.5))))
half_asset=rss.AssetSpec(path=str(ROOT/'assets/capsule_half.obj'),scale=1.15,
 collision_paths=tuple(str(p) for p in sorted((ROOT/'assets').glob('half_hull_*.obj'))))
FREE=[]
for name,xy in [('capsule_base_1',(0,.12)),('capsule_lid_1',(.06,.12)),
                ('capsule_base_2',(.14,.12)),('capsule_lid_2',(.06,.055))]:
 scene.add(rss.body(name=name,asset=half_asset,at=(*xy,.75+.0175*1.15+.0001),mass=.0025,
                    friction=.5,color=(.9,.94,.97),finish=CLEAR))
 FREE.append(name)
for i in (1,2):
 scene.add(rss.snap(f'capsule_snap_{i}',f'capsule_base_{i}',f'capsule_lid_{i}',
                    break_force=8.,state='separate',mated=(0,0,.0003,1,0,0,0)))
for i,xy in [(1,(.18,-.025)),(2,(.2,-.14))]:
 name=f'zip_bag_{i}'
 scene.add(rss.bag(name=name,size=(.09,.075),cells=(12,10),at=(*xy,Z+.0025),
  material=FILM,lip=.0075,lip_angle=.2,settle_frames=50,mass_damping=8.0,
  color=(.86,.9,.92),opacity=.3,finish=Finish(roughness=.22,opacity=.3,ior=1.47)))
 scene.add(rss.seal(f'bag_seal_{i}',name,break_force=10.3,points=3,state='open',hold=250.0))  # fg1 SEAL TEST: zip inner opening 6.178 N/15mm (BB/T 0014-2011, scratch/f7c/seals/seals.json source) x mouth .075 m / 3 points; was 3.0
 FREE.append(name)
# Separate charms, rather than a granular heap: each is a moulded solid part.
palette=[(.98,.16,.22),(1,.62,.06),(.95,.86,.12),(.12,.7,.29),(.14,.6,.91),(.67,.19,.75),(.96,.44,.67),(.95,.95,.86)]
rng=np.random.default_rng(8)
scatter=[]
while len(scatter)<64:
 u,v=rng.uniform(-1,1,2)
 if u*u+v*v>1: continue
 xy=np.array([-.185+u*.044-.35*v*.083,-.025+v*.083])
 if all(np.linalg.norm(xy-other)>.0105 for other in scatter): scatter.append(xy)
for i,(x,y) in enumerate(scatter):
 name=f'charm_{i:02}'
 half=(.0035,.0033,.002)
 if i%4==0:
  scene.add(rss.body(name=name,asset=str(ROOT/('assets/heart_charm.obj' if i%8==0 else 'assets/star_charm.obj')),collider='components',at=(x,y,.7521),mass=.00025,color=palette[(i*5+i//8)%8],friction=.55,quat=(0,0,math.sin(i*.37),math.cos(i*.37))))
 elif i%3==0:
  scene.add(rss.cylinder(name=name,radius=.004,half_height=.002,at=(x,y,.7521),mass=.00025,color=palette[(i*5+i//8)%8],friction=.55))
 else:
  scene.add(rss.box(name=name,half=half,at=(x,y,.7521),mass=.00025,color=palette[(i*5+i//8)%8],friction=.55,quat=(0,0,math.sin(i*.37),math.cos(i*.37))))
 FREE.append(name)

scene.add(rss.RegionSpec(name="packaged_pile",frame="",xy_ranges=(.28,-.1,.57,.34),z_range=(.748,.90)))

# Already completed packages: intact rigid capsule bodies under free flexible bags.
from formed_bags import FormedBagSpec
from decorated_capsules import DecoratedCapsuleSpec
FINISHED_FILM=replace(FILM,shell_young=2e6)
for k,(x,y) in enumerate([(.34,.25),(.44,.24),(.35,.14),(.46,.13),(.34,.025),(.46,.015)]):
 bagname=f'finished_bag_{k+1}'
 scene.add(FormedBagSpec(name=bagname,size=(.09,.075),cells=(12,10),pose=(x,y,Z+.0025),
  material=FINISHED_FILM,lip=.0075,lip_angle=0,settle_frames=50,mass_damping=15.0,
  color=(.87,.92,.94),opacity=.3,finish=Finish(roughness=.22,opacity=.3,ior=1.47)))
 scene.add(DecoratedCapsuleSpec(name=f'finished_capsule_{k+1}',asset=rss.AssetSpec(path=str(ROOT/'assets/finished_capsule.obj')),pose=(x-.007,y,.772),
  mass=.008,friction=.45,finish=CLEAR,
  visual_markers=tuple(((.009*math.cos(j*2.1),.009*math.sin(j*2.1),.002+(j%2)*.004),.004,palette[(j+k)%8]) for j in range(5))))
 # Background filled bags keep their mouths unsealed: sealed rigid contents failed the rest probe.
 FREE.extend([bagname,f'finished_capsule_{k+1}'])

# Flexible black polyethylene work-surface cover, with a broad diagonal fold.
cover_material=ClothMaterialSpec(shell='membrane',thickness=.0003,areal_density=.18,
 shell_young=2e7,shell_poisson=.35,particle_radius=.0012,friction=.5)
scene.add(rss.sheet(name='black_table_cover',mesh='mesh',asset=rss.AssetSpec(path=str(ROOT/'assets/black_cover.obj')),
 at=(0,0,.75),material=cover_material,settle_frames=50,settle_substeps=4,
 color=(.022,.028,.029),finish=Finish(roughness=.32)))
FREE.append('black_table_cover')

# Peripheral white cord, a deformable rod in its relaxed loop, clear of the packages.
from scipy.interpolate import CubicSpline
cord_controls=np.array([[.65,-.11],[.59,-.075],[.55,-.13],[.59,-.19],
                        [.65,-.255],[.62,-.345],[.555,-.355],[.53,-.285]])
t=np.linspace(0,1,len(cord_controls))
xy=CubicSpline(t,cord_controls,axis=0)(np.linspace(0,1,36))
scene.add(rss.rod(name='white_cord',radius=.0018,
 nodes=tuple(tuple(float(v) for v in row) for row in np.load(ROOT/'assets/cord_rest.npy')),
 color=(.92,.92,.88),density=1200,young_modulus=3e6,
 mu_cable=.5,stiffness_damping=.01,
 self_contact=True,scene_friction=False))
FREE.append('white_cord')
# Supports and the narrow floor strip visible at the near table edge.
scene.add(rss.slab(name='floor',half=(2,2,.025),at=(0,0,-.025),
 color=(.7,.7,.62),finish=Finish(roughness=.85)))
for i,(x,y) in enumerate([(-.60,-.35),(.60,-.35),(-.60,.35),(.60,.35)]):
 scene.add(rss.slab(name=f'table_leg_{i+1}',half=(.025,.025,.35),at=(x,y,.35),color=(.08,.08,.075)))
for i,x in enumerate([-.30,.30]):
 scene.add(rss.slab(name=f'stand_leg_{i+1}',half=(.035,.035,.35),at=(x,-.545,.35),color=(.14,.14,.14)))
