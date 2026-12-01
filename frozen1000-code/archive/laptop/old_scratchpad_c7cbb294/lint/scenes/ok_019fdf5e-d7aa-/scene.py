"""Optical drive front-bezel assembly, first state of the 139–160 s excerpt."""
from pathlib import Path
from dataclasses import replace
import json
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio.robots.embodiments.yam_bimanual import YAM_BIMANUAL

ROOT = Path(__file__).parent
ASSETS = ROOT / 'assets'
fit = json.loads((ASSETS / 'camera_fit.json').read_text())
eye = tuple(v + o for v, o in zip(fit['eye'], (.6, 0, .75)))
look = tuple(v + d for v, d in zip(eye, fit['forward']))
camera = rss.CameraSpec(name='phone', width=1920, height=1080,
                       fx=718.716552734375, fy=700.0000438319317, cx=960, cy=540,
                       fov_y=75.29523781003185, eye=eye, look_at=look, up=tuple(fit['up']))
rss.register_cell(rss.CellSpec(name='optical_workbench', surface_z=.75, center=(.6,0,0), half=(.8,.405,.018)))
physics = rss.MUJOCO_500HZ.with_backend('paper', rss.backend('vbd', iterations=10))
scene = rss.Scene(cell='optical_workbench', name='optical_drive_bracket', physics=physics,
                  render=replace(LAB, scenery='', key_intensity=1.1,
                  ambient=(1.0,1.0,1.0), light_direction=(.05,.15,-1.0), fill_lights=(((0,1,-.08),.35),((1,0,-.02),.1)), quality='preview'))
scene.add(camera)
robot = replace(YAM_BIMANUAL, base_offset=(0,-.43,.022,0,0,math.sqrt(.5),math.sqrt(.5)))
scene.add(rss.robot(robot))
# Stone worktop. All task poses use its top, z=0; the starter robot is retained.
scene.add(rss.body(name='worktop', asset=rss.AssetSpec(path=str(ASSETS/'worktop.obj'), texture=str(ASSETS/'marble.png')), at=(0,-.075,-.018), static=True, collider='aabb', finish=Finish(roughness=.29)))
# The two robot mounts are supported, without intersecting the arm bases.
for i,x in enumerate([-.31,.31]):
    scene.add(rss.slab(name=f'robot_mount_{i}', half=(.075,.065,.011), at=(x,-.43,.011), color=(.20,.21,.22)))

def prop(name, mesh, at, mass, quat=(0,0,0,1), rough=.5, metal=0):
    coll=tuple(str(p) for p in sorted(ASSETS.glob(mesh+'_c*.obj')))
    return scene.add(rss.body(name=name, asset=rss.AssetSpec(path=str(ASSETS/(mesh+'.obj')),
              texture=str(ASSETS/'palette.png'), collision_paths=coll), at=at, quat=quat,
              mass=mass, friction=.65, ke=1e5, kd=1000, contact_gap=.0002,
              finish=Finish(roughness=rough,metallic=metal)))

drive = prop('optical_drive','drive',(0,0,.00015),.72,rough=.43,metal=.35)
# Rotate the bezel onto its front face, then turn its long dimension along y.
# Local x -> +y, local y -> +z, local z -> +x. Lowest face rests at 0.15 mm.
bracket = prop('mounting_bracket','bracket',(-.151,.038,.00165),.035,quat=(.5,.5,.5,.5),rough=.6)
scene.add(rss.snap('bracket_snap','optical_drive','mounting_bracket',break_force=12,
                  state='separate',mated=(0,-.087,0,0,0,0,1)))
phone = prop('smartphone','phone',(-.457,.135,.00015),.19,quat=(0,0,.199,.980),rough=.22)
kit = prop('bit_kit','bit_kit',(.270,-.057,.00015),.28,quat=(0,0,.17,.98544))
panel = prop('loose_panel','panel',(-.420,-.045,.00015),.09,quat=(0,0,.13,.991514))
pry = prop('pry_tool','pry_tool',(.115,-.082,.00015),.028,quat=(0,0,-.92388,.382683),rough=.3,metal=.75)
strip = prop('black_strip','black_strip',(.169,.008,.00015),.012,quat=(0,0,.17,.98544))
# Static wood backsplash and untouched room fixtures.
scene.add(rss.body(name='wood_backsplash', asset=rss.AssetSpec(path=str(ASSETS/'backsplash.obj'), texture=str(ASSETS/'wood.png')), at=(0,.338,.24), static=True, collider='aabb', finish=Finish(roughness=.6)))

# Under-bench cabinet/legs are actual geometry; nothing floats in the side view.
for i,x in enumerate([-.69,.69]):
    scene.add(rss.slab(name=f'bench_leg_{i}', half=(.033,.32,.357), at=(x,-.075,-.393), color=(.7,.7,.67)))
scene.add(rss.slab(name='bench_back', half=(.67,.015,.30), at=(0,.29,-.35), color=(.69,.65,.59)))
# Wall faceplates are unchanged fixtures, not task-operated switches.
for i,x in enumerate([.034,.130,.227]):
    scene.add(rss.slab(name=f'wall_plate_{i}',half=(.045,.003,.047),at=(x,.321,.108),color=(.91,.91,.86)))
    if i != 1:
        scene.add(rss.slab(name=f'wall_rocker_{i}',half=(.034,.0015,.032),at=(x,.3165,.112),color=(.85,.85,.81)))
        scene.add(rss.slab(name=f'wall_indicator_{i}',half=(.004,.0004,.004),at=(x,.3146,.12),color=(.71,.73,.70)))
    else:
        for j,(dx,dz,angle) in enumerate([(-.012,.020,0),(.012,.020,0),(0,-.006,0),(-.012,-.026,-.45),(.012,-.026,.45)]):
            scene.add(rss.slab(name=f'outlet_slot_{j}',half=(.0017,.0005,.005),at=(x+dx,.3174,.108+dz,0,math.sin(angle/2),0,math.cos(angle/2)),color=(.055,.06,.05)))
scene.add(rss.body(name='wall_chart', asset=rss.AssetSpec(path=str(ASSETS/'chart.obj'),texture=str(ASSETS/'wall_chart.png'),collision_path=str(ASSETS/'chart_collision.obj')),
                   at=(-.439,.324,.157), quat=(0,.149438,0,.988771), static=True))
scene.add(rss.body(name='blue_organizer',asset=str(ASSETS/'organizer.obj'),at=(.52,.133,0),static=True,
                   color=(.11,.29,.48),finish=Finish(roughness=.55)))
# Tissue is a free paper sheet. Its flatter shape is a documented visual approximation.
from robosimstudio_materials.paper import PAPER
scene.add(rss.paper(name='tissue', size=(.091,.04),cells=(18,8),
                    at=(-.419,.202,.001),material=replace(PAPER,edge_ke=.1,edge_kd=.002,tri_kd=.02,areal_density=.06,particle_radius=.001),
                    color=(.96,.96,.93),settle_frames=90))

loose_screw_a = prop('loose_screw_a','loose_screw',(-.337,-.08,.0001),.0008,quat=(0,0,-.38,.925))
loose_screw_b = prop('loose_screw_b','loose_screw',(-.244,-.014,.0001),.0008)
