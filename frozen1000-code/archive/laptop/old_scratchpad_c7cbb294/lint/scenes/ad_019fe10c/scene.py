"""Free FEM phone cases and removable foam liners on a packing bench."""
from dataclasses import replace
from pathlib import Path
import math
import robosimstudio as rss
from robosimstudio.specs import CellSpec, AssetSpec
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.soft import SoftSpec, SoftMaterialSpec
from robosimstudio_materials.cloth import ClothMaterialSpec

ROOT=Path(__file__).resolve().parent
A=ROOT/'assets'
rss.register_cell(CellSpec(name='packing_bench',surface_z=.73,center=(0,0,0),half=(.60,.34,.02)))
fem_backend=rss.backend('superdex',substeps=2,linear_solver='cg',preconditioner='block_jacobi',linear_iterations=80)
physics=replace(rss.GENERIC,substeps=4).with_backend('soft',fem_backend).with_backend('cloth',fem_backend).with_backend('bag',fem_backend)
scene=rss.Scene(cell='packing_bench',physics=physics,name='foam_phone_liner_preparation',render=replace(LAB,scenery='',key_intensity=1.8,ambient=(1.5,1.5,1.5)))
# The operator sits on the near side. The robot occupies that reachable side;
# its mounting beam is beyond the tabletop and supports both bases.
scene.add(rss.robot('yam_bimanual',at=(0,-.47,.022,0,0,math.sin(math.pi/4),math.cos(math.pi/4))))
scene.add(rss.slab(name='robot_mount',half=(.40,.075,.022),at=(0,-.47,-.001),color=(.12,.13,.14)))
scene.add(rss.slab(name='robot_pedestal_left',half=(.065,.065,.3535),at=(-.30,-.47,-.3765),color=(.12,.13,.14)))
scene.add(rss.slab(name='robot_pedestal_right',half=(.065,.065,.3535),at=(.30,-.47,-.3765),color=(.12,.13,.14)))
scene.add(rss.slab(name='tabletop',half=(.60,.34,.022),at=(0,0,-.022),color=(.15,.075,.04),friction=.8,finish=Finish(roughness=.25,texture=str(A/'wood_v2.png'),uv_scale=(1.5,1.5))))
for i,(x,y) in enumerate([(-.55,-.25),(.55,-.25),(-.55,.30),(.55,.30)]):
 scene.add(rss.slab(name=f'table_leg_{i}',half=(.025,.025,.343),at=(x,y,-.387),color=(.12,.063,.035)))
scene.add(rss.slab(name='work_mat',half=(.345,.28,.0015),at=(-.045,-.035,.0015),color=(.045,.05,.05),friction=1,finish=Finish(roughness=.9,texture=str(A/'mat_v2.png'),uv_scale=(5,5))))
scene.add(rss.slab(name='cover_backing',visible=False,half=(.56,.19,.0005),at=(.015,.15,.0035),color=(.72,.37,.07),friction=.8,finish=Finish(roughness=.65,texture=str(A/'orange_weave_v2.png'),uv_scale=(.9,2.6))))
scene.add(rss.slab(name='back_wall',half=(1.2,.025,1.0),at=(0,.39,.27),color=(.78,.76,.72),finish=Finish(roughness=.96)))
scene.add(rss.slab(name='floor',half=(2,2,.01),at=(0,0,-.741),color=(.37,.35,.31)))
foam=SoftMaterialSpec(young=2e5,poisson=.22,density=100,stiffness_damping=.015,mass_damping=1,friction=.8,friction_falloff=.001,contact_padding=.0003,contact_threshold=.0001,particle_radius=.0004,sdf_resolution=.001)
FREE=[]
def liner(name,x,y,z,yaw=0,filled=False,coarse=False):
 q=(0,0,math.sin(yaw/2),math.cos(yaw/2))
 scene.add(SoftSpec(name=name,asset=AssetSpec(path=str(A/((('filled' if filled else 'liner')+'_coarse.npz') if coarse else 'foam_insert.npz'))),pose=(x,y,z),quat=q,material=foam,color=(.88,.885,.86),settle_frames=30,finish=Finish(roughness=.86)))
 FREE.append(name)

def plug(name,x,y,z,yaw=0):
 scene.add(rss.sponge(name=name,size=(.027,.029,.004),cells=(3,3,1),at=(x,y,z),quat=(0,0,math.sin(yaw/2),math.cos(yaw/2)),material=foam,color=(.91,.91,.89),settle_frames=30))
 FREE.append(name)
# Each active assembly is a white foam liner inside a clear flexible case.
tpu=replace(foam,young=3e5,density=1050,stiffness_damping=.02,sdf_resolution=.0006)
def case(name,x,y,z,yaw=0):
 scene.add(SoftSpec(name=name,asset=AssetSpec(path=str(A/'clear_case.npz')),pose=(x,y,z),quat=(0,0,math.sin(yaw/2),math.cos(yaw/2)),material=tpu,color=(.93,.94,.92),opacity=.28,settle_frames=30,finish=Finish(roughness=.28,opacity=.28,ior=1.46)))
 FREE.append(name)
case('case_1',.038,-.035,.0034)
liner('liner_1',.038,-.035,.0049)
# Small scraps from previous work remain loose, outside the assemblies.
plug('offcut_1',.105,-.100,.0034)
# Stable columns reproduce the tall, slightly staggered left stock pile.
for column,(x,y,count,yaw) in enumerate([(-.205,-.010,10,1.32),(-.250,.170,9,.14),(-.145,.200,12,-.08)]):
 for i in range(count):
  liner(f'stock_{column}_{i:02d}',x+(.001 if i%2 else -.001),y,.0044+i*.0083,yaw,filled=True,coarse=True)
scene.add(rss.RegionSpec(name='liner_collection_area',frame='',xy_ranges=(.08,-.23,.26,-.12),z_range=(0,.025)))
# The next two assemblies are accessible on top of their stock columns.
case('case_2',.145,.105,.0376,.12)
liner('liner_2',.145,.105,.0391,.12)
plug('offcut_2',.32,-.10,.0005)
case('case_3',.255,.100,.0376,-.10)
liner('liner_3',.255,.100,.0391,-.10)
plug('offcut_3',.355,-.10,.0005)
# Loose stock in the middle and right of the bench. These remain separate FEM bodies.
for i in range(10):
 liner(f'center_stock_{i:02d}',.015+(.0015 if i%2 else -.0015),.205,.0044+i*.0083,(.55 if i==9 else .10),filled=True,coarse=True)
for column,(x,y,count,yaw,start) in enumerate([(.145,.105,4,.12,0),(.255,.100,4,-.10,0),(.39,.155,5,.20,0),(.445,.005,3,1.20,0)]):
 for i in range(count):
  liner(f'right_stock_{column}_{i:02d}',x,y,.0044+(i+start)*.0083,yaw,coarse=True)
# The printed orange woven packing sack is represented by one unsewn sheet.
# Its thin backing represents the protective board under this work surface.
weave=ClothMaterialSpec(tri_ke=1e4,tri_ka=1e4,shell_young=5e6,shell_poisson=.3,areal_density=.12,particle_radius=.0003,thickness=.0003,friction=.6)
scene.add(rss.sheet(name='orange_cover',size=(1.12,.38),cells=(56,19),at=(-.545,-.04,.0045),material=weave,settle_frames=30,settle_substeps=0,color=(.72,.37,.07),finish=Finish(roughness=.65,texture=str(A/'orange_weave_v2.png'),uv_scale=(.9,2.6))))
FREE.append('orange_cover')
scene.add(rss.sheet(name='black_packaging',size=(.23,.65),cells=(12,33),at=(-.59,-.315,.0005),material=weave,settle_frames=30,settle_substeps=0,color=(.035,.035,.03),finish=Finish(roughness=.45,texture=str(A/'black_packaging.png'),uv_scale=(4.35,1.54))))
FREE.append('black_packaging')
# The unused smartphone and small loose steel strip on the left packaging.
scene.add(rss.body(name='phone_on_table',asset=AssetSpec(path=str(A/'phone.obj'),texture=str(A/'phone_surface.png')),at=(-.365,-.105,.0075),quat=(0,0,math.sin(-.48/2),math.cos(-.48/2)),mass=.18,friction=.8,collider='aabb',contact_gap=.0002,color=(.6,.65,.62),finish=Finish(roughness=.25)))
FREE.append('phone_on_table')
scene.add(rss.box(name='steel_strip',half=(.009,.055,.0006),at=(-.365,-.235,.0040),quat=(0,0,math.sin(-.65/2),math.cos(-.65/2)),mass=.009,friction=.8,contact_gap=.0002,color=(.53,.55,.54),finish=Finish(roughness=.3,metallic=.8)))
FREE.append('steel_strip')
# Dark stool and folded translucent packing bag at the far right.
scene.add(rss.post(name='stool_seat',radius=.15,half_height=.016,at=(.76,.19,-.01),color=(.018,.02,.019),finish=Finish(roughness=.5)))
scene.add(rss.post(name='stool_stem',radius=.022,half_height=.337,at=(.76,.19,-.363),color=(.08,.08,.075),finish=Finish(roughness=.35,metallic=.5)))
for i,(x,y) in enumerate([(.65,.08),(.87,.08),(.65,.30),(.87,.30)]):
 scene.add(rss.slab(name=f'stool_foot_{i}',half=(.018,.018,.045),at=(x,y,-.685),color=(.03,.03,.03)))
plastic=ClothMaterialSpec(tri_ke=1e4,tri_ka=1e4,shell_young=1e6,shell_poisson=.3,areal_density=.06,particle_radius=.001,thickness=.0001,friction=.4)
scene.add(rss.bag(name='packing_bag',size=(.20,.16),cells=(14,12),at=(.76,.19,.008),material=plastic,lip=.03,lip_angle=.8,mass_damping=8.0,settle_frames=30,color=(.73,.76,.67),finish=Finish(roughness=.35,opacity=.42)))
FREE.append('packing_bag')

scene.add(rss.CameraSpec(name='phone',width=1920,height=1080,fx=764.1954956054688,fy=721.8749464725998,cx=960,cy=540,fov_y=73.59679832791605,eye=(.01,-.25,1.06),look_at=(0,-.015,.73),up=(.05,0,1)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=55,eye=(.95,-.75,1.15),look_at=(0,.05,.77)))
