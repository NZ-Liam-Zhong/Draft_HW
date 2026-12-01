"""Rubber-band bagging bench. All dimensions in metres, in the bench frame.

No robot routine: three target bags have physical reopenable press seals.
The colored contents are closed deformable rubber rods, never rigid grains.
"""
from dataclasses import replace
from pathlib import Path
HERE = Path(__file__).resolve().parent
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.bag import CANVAS
from robosimstudio_materials.rod.band import band, RUBBER

host = rss.backend('superdex', substeps=2, feedback_dv_max=20.0,
                   linear_solver='cg', preconditioner='block_jacobi',
                   linear_iterations=100, newton_iterations=6)
physics = rss.SEAL_500HZ
for domain in ('soft','cloth','bag','rod'):
    physics = physics.with_backend(domain, host)
scene = rss.Scene(cell='bench_075', physics=physics,
                  name='egoinfinity_bagging',
                  render=replace(LAB, scenery='', key_intensity=1.25,
                                 ambient=(1.1, 1.1, 1.1)))
scene.add(rss.robot('yam_bimanual'))

# Clear polyethylene: a membrane with self contact, not a solid stand-in.
film = replace(CANVAS, thickness=0.0006, areal_density=0.12,
               shell_young=1.0e6, particle_radius=0.0025, friction=0.45)
clear = Finish(roughness=0.22, opacity=0.23, ior=1.48)
free_names = []
bag_names = []
for i, x in enumerate((-0.085, 0.04, 0.165), 1):
    name=f'bag_{i}'
    scene.add(rss.bag(name=name, size=(0.10, 0.075), cells=(16, 12),
                      at=(x, -0.365, 0.0155), quat=(0,0,1,0),
                      lip=0.0125, lip_angle=0.25, material=film,
                      color=(0.94,0.97,1.0), opacity=0.23, finish=clear,
                      settle_frames=100, mass_damping=6.0))
    scene.add(rss.seal(f'seal_{i}', name, state='open', points=3,
                       break_force=10.3, pos_tol=0.003))  # fg1 SEAL TEST: zip inner opening 6.178 N/15mm (BB/T 0014-2011, scratch/f7c/seals/seals.json source) x size[1] .075 m / 3 points; was 1.5
    free_names.append(name); bag_names.append(name)

colors = [(0.62,0.045,0.19),(0.91,0.28,0.49),(0.045,0.09,0.38),
          (0.30,0.09,0.48),(0.88,0.66,0.06),(0.13,0.045,0.10)]
rubber = replace(RUBBER, cord_radius=0.0010, friction=0.8)

def loop(name, x, y, z, color, diameter=0.023):
    scene.add(band(name=name, diameter=diameter, segments=12,
                    at=(x,y,z), material=rubber, color=color,
                    skin=True, self_contact=True, skin_segments=4,
                    contact_gap=0.0002, contact_threshold=0.0002, contact_smoothing=0.0002,
                    allow_grasp_latch=False, filter_fingertip_scenery=False))
    free_names.append(name)

# Individually transferable loops, separated initially; three representative batches.
for row in range(10):
    for col in range(8):
        k=row*8+col
        loop(f'band_{k+1:03}', -0.095+row*0.034, -0.232+col*0.034,
             0.0085, colors[(k*7+row)%len(colors)])

# Existing packaged stock visible on the left, distinct from the three targets.
for i,(x,y) in enumerate([(x,y) for x in (-0.08,0.055,0.19) for y in (0.165,0.29)],1):
    name=f'stock_bag_{i}'
    scene.add(rss.bag(name=name,size=(0.105,0.095),cells=(14,12),
                      at=(x,y,0.0155),quat=(0,0,1,0),lip=0.0075,lip_angle=0.1,
                      material=film,color=(0.94,0.97,1.0),opacity=0.23,finish=clear,
                      settle_frames=100,mass_damping=6.0))
    scene.add(rss.seal(f'stock_seal_{i}',name,state='closed',points=3,break_force=13.0))  # fg1 SEAL TEST: 411.9 N/m (seals.json) x size[1] .095 m / 3 points; was 1.5
    free_names.append(name)
    for j,(dx,dy) in enumerate([(-0.023,-0.023),(0.021,-0.018),(0.0,0.021)],1):
        loop(f'stock_band_{i}_{j}',x+dx,y+dy,0.0145,colors[(i+j)%6],0.023)

# Stationary trays seen throughout the clip: thick bases and rounded-looking rims.
white = (0.90,0.90,0.85)
plastic = Finish(roughness=0.38)
def tray(name,x,y,hx,hy,height):
    scene.add(rss.StaticSpec(name=f'{name}_molded', asset=rss.AssetSpec(path=str(HERE / 'assets' / f'{name}.obj')),
                             xform=(x,y,0,0,0,0,1), collide=False, color=white, finish=plastic))
    scene.add(rss.slab(name=name,half=(hx,hy,0.004),at=(x,y,0.004),color=white,finish=plastic,visible=False))
    for side,sgn in [('front',-1),('back',1)]:
        scene.add(rss.slab(name=f'{name}_{side}',half=(0.005,hy,height/2),
                           at=(x+sgn*(hx-0.005),y,0.008+height/2),color=white,finish=plastic,visible=False))
    for side,sgn in [('left',1),('right',-1)]:
        scene.add(rss.slab(name=f'{name}_{side}',half=(hx-0.010,0.005,height/2),
                           at=(x,y+sgn*(hy-0.005),0.008+height/2),color=white,finish=plastic,visible=False))
tray('left_bin',0.055,0.23,0.215,0.168,0.064)
tray('center_bin',0.055,-0.11,0.215,0.161,0.064)
tray('right_tray',0.045,-0.365,0.215,0.080,0.015)

# Pale laminate worktop and the blue-grey panel wall behind the trays.
scene.add(rss.slab(name='worktop',half=(0.2975,0.65,0.015),at=(0,0,-0.015),
                   color=(0.82,0.78,0.67),finish=Finish(roughness=0.72,texture=str(HERE / "assets/laminate.png"),uv_scale=(1.5,1.5))))
scene.add(rss.slab(name='back_wall',half=(0.012,0.76,0.5),at=(0.325,0,0.5),
                   color=(0.68,0.74,0.74),finish=Finish(roughness=0.7)))
for j,y in enumerate((-0.59,-0.30,0.0,0.30,0.60)):
    scene.add(rss.slab(name=f'wall_seam_{j}',half=(0.002,0.0015,0.5),
                       at=(0.310,y,0.5),color=(0.37,0.44,0.45)))
scene.add(rss.slab(name='side_cardboard',half=(0.30,0.008,0.42),at=(0.025,0.61,0.42),
                   color=(0.86,0.63,0.38),finish=Finish(roughness=0.95)))
# The robot's original base clears the worktop. Two support pads sit below its mounts.
for side,y in [('left',0.31),('right',-0.31)]:
    scene.add(rss.slab(name=f'robot_mount_{side}',half=(0.065,0.065,0.011),
                       at=(-0.3475,y,0.011),color=(0.22,0.23,0.24)))
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=58,
                         eye=(0.31,0.14,1.15),look_at=(0.69,0.12,0.84)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=48,
                         eye=(0.1,-1.1,1.12),look_at=(0.63,0,0.79)))
