"""Four ring-packaging cycles. All four zip seals start OPEN; no robot routine."""
from dataclasses import replace
from pathlib import Path
import math
import robosimstudio as rss
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.bag import CANVAS

ROOT=Path(__file__).parent
Z=.75
SOFT=rss.backend('superdex',substeps=2,feedback_alpha=.5,feedback_dv_max=.10)
PHYSICS=replace(rss.SEAL_500HZ,control_hz=200,substeps=2).with_backend('*',rss.backend('mujoco',nconmax=2048,njmax=8192,enable_multiccd=True))
for kind in ('bag','cloth','soft'):
    PHYSICS=PHYSICS.with_backend(kind,SOFT)
scene=rss.Scene(cell='void',name='egoinfinity__0953fb97671041ea9812240ea6561265',physics=PHYSICS,
    render=replace(LAB,scenery='',key_intensity=1.25,ambient=(1.05,1.05,1.05)))
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=55,eye=(.11,-.38,1.23),look_at=(.07,.12,.79)))
scene.add(rss.robot('yam_bimanual',at=(0,-.48,Z,0,0,math.sqrt(.5),math.sqrt(.5))))
# A 0.20 mm polymer shell; enlarged collision radius keeps the two layers apart.
FILM=replace(CANVAS,thickness=.0002,areal_density=.18,shell_young=8e6,particle_radius=.0025,friction=.4)
plastic=Finish(roughness=.22,opacity=.25,ior=1.46)
metal=Finish(roughness=.23,metallic=.9)
free_names=[]
for i,(x,y) in enumerate(((.085,.16),(.215,.16),(.085,.28),(.215,.28)),1):
    name=f'bag_{i}'
    scene.add(rss.bag(name=name,size=(.10,.085),cells=(12,10),at=(x,y,Z+.0051),material=FILM,
        lip=.0083,lip_angle=.18,quat=(0,0,-math.sqrt(.5),math.sqrt(.5)),
        color=(.89,.94,.96),opacity=.25,finish=plastic,settle_frames=140,mass_damping=3))
    scene.add(rss.seal(f'zip_seal_{i}',name,break_force=11.7,points=3,state='open',inset=0,pos_tol=.007,release_pos_tol=.014))
    free_names.append(name)
# The box is packaged intact in the clip; its lid is not operated.
scene.add(rss.box(name='ring_box',half=(.018,.018,.006),at=(.21,-.02,Z+.0252),mass=.012,
                  color=(.80,.91,.94),finish=Finish(roughness=.16,opacity=.38),friction=.5))
free_names.append('ring_box')
ring_asset=rss.AssetSpec(path=str(ROOT/'assets/ring.obj'),collision_paths=tuple(str(ROOT/f'assets/ring_collision_{i:02d}.obj') for i in range(12)))
for i in range(27):
    row,col=divmod(i,7)
    name=f'ring_{i+1:02d}'
    scene.add(rss.body(name=name,asset=ring_asset,at=(.018+col*.026,-.081+row*.027,Z+.0204),
        mass=.003,friction=.6,color=((.72,.52,.20) if i%4==0 else (.69,.72,.74)),finish=metal))
    free_names.append(name)
# Supports: rigid velvet-covered tray and open white storage bin.
scene.add(rss.slab(name='table',half=(.67,.46,.025),at=(0,-.04,Z-.025),color=(.82,.80,.71),finish=Finish(roughness=.85)))
scene.add(rss.slab(name='robot_mount',half=(.36,.13,.025),at=(0,-.51,Z-.025),color=(.25,.27,.28)))
scene.add(rss.slab(name='velvet_tray',half=(.115,.078,.004),at=(.11,-.025,Z+.004),color=(.25,.25,.265)))
for j in range(9):
    scene.add(rss.slab(name=f'velvet_roll_{j}',half=(.110,.0075,.0055),at=(.11,-.093+j*.017,Z+.0135),
        color=(.37,.36,.37),finish=Finish(roughness=1)))
for name,half,at in [('tray_left',(.003,.082,.009),(-.008,-.025,Z+.009)),('tray_right',(.003,.082,.009),(.228,-.025,Z+.009)),('tray_front',(.118,.003,.009),(.11,-.11,Z+.009)),('tray_back',(.118,.003,.009),(.11,.060,Z+.009))]:
    scene.add(rss.slab(name=name,half=half,at=at,color=(.29,.28,.30)))
bx,by=-.245,.045
scene.add(rss.body(name='white_bin',asset=str(ROOT/'assets/white_bin.obj'),at=(bx,by,Z+.05),
    static=True,collider='shell',cavity=(-.19,-.22,-.042,.19,.22,.05),
    color=(.93,.93,.88),finish=Finish(roughness=.35)))
# A separated layer of pre-existing empty packaging represents the stock pile.
for i in range(6):
    row,col=divmod(i,2)
    name=f'stock_bag_{i+1}'
    scene.add(rss.bag(name=name,size=(.12,.14),cells=(10,12),at=(bx-.09+col*.18,by-.145+row*.145,Z+.0131),
        material=FILM,lip=0,lip_angle=0,color=(.94,.95,.91),opacity=.25,finish=plastic,settle_frames=80,mass_damping=3))
    free_names.append(name)
# Light blue-grey corrugated partition behind the bench.
scene.add(rss.slab(name='back_wall',half=(1,.014,.6),at=(0,.438,1.20),color=(.56,.65,.68),finish=Finish(roughness=.72)))
for j in range(17):
    scene.add(rss.slab(name=f'wall_rib_{j}',half=(.003,.006,.6),at=(-.96+j*.12,.417,1.20),color=(.60,.68,.70)))
scene.add(rss.slab(name='left_carton',half=(.1,.12,.18),at=(-.62,.29,Z+.18),color=(.53,.34,.16)))
# Peripheral counter and paper seen at the right edge; neither is operated.
scene.add(rss.box(name='pink_counter',half=(.035,.046,.009),at=(.49,-.07,Z+.0092),mass=.06,color=(.88,.32,.43),friction=.6))
free_names.append('pink_counter')
