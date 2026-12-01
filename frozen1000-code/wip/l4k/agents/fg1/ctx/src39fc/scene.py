"""Five-pouch hair-tie packing station, reconstructed from the egocentric clip."""
from dataclasses import replace
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio.robots.registry import get_embodiment
from robosimstudio_materials.bag import CANVAS
import pouch_geometry
from robosimstudio.scene.registry import register_cell
from robosimstudio_materials.rod.band import band, BandMaterial

host = rss.backend("superdex", substeps=2, feedback_dv_max=20.0, linear_solver="cg", preconditioner="jacobi", linear_iterations=80, newton_iterations=4)
physics = rss.SEAL_500HZ.with_backend("bag", host).with_backend("soft", host).with_backend("rod", host)
base_cell=rss.get_cell("bench_075")
packing_cell=replace(base_cell,name="pink_packing_bench", statics=(replace(base_cell.statics[0],color=(1,1,1),finish=Finish(roughness=.64,texture="assets/pink_grid.png",uv_scale=(20,20))),))
register_cell(packing_cell)
scene = rss.Scene(cell="pink_packing_bench", physics=physics,
                  render=replace(LAB, scenery="", key_intensity=1.2, ambient=(1.2,1.2,1.2)),
                  name="five_pink_pouches")
yam = get_embodiment("yam_bimanual")
left_home=(-.8618531,1.1863706,.8212641,-1.2056905,0,-.8618525)
right_home=(.8618526,1.1863697,.8212641,-1.2056913,0,.8618522)
yam = replace(yam, arms=(replace(yam.arms[0],home_q=left_home),replace(yam.arms[1],home_q=right_home)))
robot = scene.add(rss.robot(yam))
scene.add(rss.CameraSpec(name="ego", width=1280, height=720, fov_y=47,
                         eye=(0.18,-0.10,1.35), look_at=(0.66,0.04,0.79)))
# The two-layer shells remain free, self-colliding bags. No pins or attachments.
FILM = replace(CANVAS, thickness=0.001, areal_density=0.18,
               shell_young=1.0e6, particle_radius=0.0025, friction=0.6)
free_names=[]
for i in range(5):
    name=f"pouch_{i+1}"
    scene.add(rss.bag(name=name, size=(0.19,0.13), cells=(14,10),
                      at=(-0.025+i*.002,0.0,0.0030+i*.0066),
                      quat=(0,0,math.sin(.175),math.cos(.175)),
                      lip=0.0095, lip_angle=0, material=FILM,
                      mass_damping=2, stiffness_damping=.002, friction_falloff=0.0001,
                      settle_frames=0,
                      color=(0.94,0.42+i*.025,0.65+i*.015),
                      finish=Finish(roughness=.36, texture="assets/pouch_print.png", uv_scale=(1/.1995,1/.13))))
    free_names.append(name)
    scene.add(rss.seal(f"{name}_seal", name, break_force=17.8, points=3, state="open"))
# Bin floors and walls are fixed fixtures, as in the stationary reference.
def bin_tray(name,x,y,hx,hy,height):
    white=(.84,.88,.82)
    scene.add(rss.slab(name=name, half=(hx,hy,.005), at=(x,y,.005),color=white))
    for tag,dx,dy,sx,sy in (("front",-hx,0,.005,hy),("back",hx,0,.005,hy),
                            ("left",0,hy,hx-.005,.005),("right",0,-hy,hx-.005,.005)):
        scene.add(rss.slab(name=f"{name}_{tag}",half=(sx,sy,height/2),
                           at=(x+dx,y+dy,.01+height/2),color=white))
bin_tray("left_bin",.055,.36,.17,.17,.075)
bin_tray("right_bin",.04,-.35,.17,.19,.045)
TIE=BandMaterial(cord_radius=.0017,young_modulus=1.5e6,density=1050,friction=.8,
                 stiffness_damping=.01,friction_falloff=.0001)
colors=[(.95,.24,.49),(.26,.74,.60),(.28,.65,.90),(.90,.80,.33),(.60,.38,.76),(.96,.64,.67)]
rng = np.random.default_rng(48)
for i in range(156):
    name=f"tie_{i+1:03d}"
    scene.add(band(name=name,diameter=.019,segments=8,
                   at=(-.102+(i//13)*.026+float(rng.uniform(-.001,.001)),
                       -.506+(i%13)*.026+float(rng.uniform(-.001,.001)),.010),
                   material=TIE,color=colors[i%6],self_contact=True,
                   contact_gap=.0005,skin_segments=6))
    free_names.append(name)
# Two loose loops visible along the near edge in the first frame.
for i,(x,y) in enumerate([(-.21,-.08),(-.20,-.19)]):
    name=f"loose_tie_{i+1}"
    scene.add(band(name=name,diameter=.021,segments=10,at=(x,y,0),material=TIE,
                   color=colors[2],self_contact=True,contact_gap=.0005,skin_segments=6))
    free_names.append(name)

# Prefilled pouches already present at the start, each a free expanded bag.
STOCK_FILM = replace(FILM, shell_young=1.0e7, thickness=.001, areal_density=.3, particle_radius=.0035)
for i in range(8):
    name=f"stock_pouch_{i+1:02d}"
    scene.add(rss.bag(name=name,entity="stock_pouch",size=(.19,.13),cells=(12,8),
                      at=([.01,-.09,.085,.16][i//2],.28+(i%2)*.15,.108),
                      quat=(0,-math.sqrt(.5),0,math.sqrt(.5)),
                      material=STOCK_FILM,lip=.0135,lip_angle=0,
                      color=(1,1,1),mass_damping=12,friction_falloff=.0001,
                      settle_frames=90 if i==7 else 0,
                      finish=Finish(roughness=.3,opacity=.72,texture="assets/pouch_print.png",uv_scale=(1/.2035,1/.13))))
    free_names.append(name)
    for j in range(4):
        tie_name=f"packed_tie_{i+1:02d}_{j+1}"
        scene.add(band(name=tie_name,diameter=.017,segments=8,
                       at=([.01,-.09,.085,.16][i//2],.28+(i%2)*.15+(j-1.5)*.025,.017),material=TIE,
                       color=colors[(i+j)%6],self_contact=True,contact_gap=.0005,skin_segments=6))
        free_names.append(tie_name)

# The room and fixtures in the clip. All texture maps are authored, not frame projections.
scene.add(rss.slab(name="grid_back_wall",half=(.012,.82,.38),at=(.326,0,.38),
                   color=(1,1,1),finish=Finish(roughness=.8,texture="assets/pink_grid.png",uv_scale=(20,20))))
scene.add(rss.slab(name="left_plaster",half=(.42,.055,.48),at=(.0,.705,.35),
                   color=(.65,.68,.60),finish=Finish(roughness=.94)))
# Independent supports reach the robot base colliders without entering them.
for side,y in (("left",.31),("right",-.31)):
    scene.add(rss.post(name=f"robot_mount_{side}",radius=.045,half_height=.3775,
                       at=(-.3475,y,-.3725),color=(.24,.25,.25)))
# Metal storage tins and the small pink bench scale at the far right.
scene.add(rss.post(name="storage_tin",radius=.039,half_height=.080,at=(.20,-.605,.080),
                   color=(.67,.68,.64),finish=Finish(metallic=.7,roughness=.34)))
for i,z in enumerate((.035,.075,.12,.157)):
    scene.add(rss.post(name=f"tin_rib_{i}",radius=.040,half_height=.0013,
                       at=(.20,-.605,z),color=(.48,.49,.47),finish=Finish(metallic=.8,roughness=.3)))
scene.add(rss.slab(name="pink_scale",half=(.057,.036,.015),at=(.06,-.607,.015),
                   color=(.94,.49,.57),finish=Finish(roughness=.35)))
scene.add(rss.slab(name="scale_display",half=(.021,.015,.001),at=(.052,-.607,.031),color=(.15,.27,.25)))
for j in range(3):
    scene.add(rss.post(name=f"scale_button_{j}",radius=.005,half_height=.001,
                       at=(.085,-.624+j*.016,.031),color=(.16,.48,.71)))

# Rounded rolled rims on the two open plastic bins.
for name,x,y,hx,hy,h in (("left_bin",.055,.36,.17,.17,.075),("right_bin",.04,-.35,.17,.19,.045)):
    for k,dx,dy,length,q in (("near",-hx,0,2*hy,(.70710678,0,0,.70710678)),
                              ("far",hx,0,2*hy,(.70710678,0,0,.70710678)),
                              ("left",0,hy,2*hx,(0,.70710678,0,.70710678)),
                              ("right",0,-hy,2*hx,(0,.70710678,0,.70710678))):
        scene.add(rss.post(name=f"{name}_rim_{k}",radius=.004,half_height=length/2,
                           at=(x+dx,y+dy,.01+h,*q),color=(.87,.90,.85)))
