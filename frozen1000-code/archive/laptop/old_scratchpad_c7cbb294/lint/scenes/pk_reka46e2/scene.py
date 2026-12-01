"""Motor screw assembly station, reconstructed from ref/clip.mp4.

All motor units, the screwdriver and individual screws remain free rigid bodies.
No routine is supplied: this batch delivers the initial scene only.
"""
from pathlib import Path
from dataclasses import replace
import math
from scipy.spatial.transform import Rotation
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish

ROOT = Path(__file__).resolve().parent
scene = rss.Scene(cell='void', name='reka_motor_assembly',
                  physics=rss.MUJOCO_500HZ.with_backend('*',rss.backend('mujoco',nconmax=4096,njmax=8192,enable_multiccd=True)).with_backend('rod',rss.backend('superdex',substeps=2,feedback='off')),
                  render=replace(LAB, scenery='', key_intensity=2.8, ambient=(2.1,2.1,2.1)))
METAL=Finish(roughness=.32,metallic=.85)
PAINT=Finish(roughness=.32)
BLUE=(.025,.065,.52)
GREEN=(.045,.20,.18)
BLACK=(.016,.019,.022)
TOP=.78
FREE=[]

def slab(name,half,at,color,finish=None,collide=True):
    return scene.add(rss.slab(name=name,half=half,at=at,color=color,finish=finish,collide=collide))

def obj(name,asset,at,mass=1,quat=(0,0,0,1),collider='',proxies=(),scale=1):
    spec=rss.AssetSpec(path=str(ROOT/'assets'/asset),scale=scale,texture=str(ROOT/'assets'/'station_atlas_v2.png'),
                       collision_paths=tuple(str(ROOT/'assets'/p) for p in proxies))
    FREE.append(name)
    return scene.add(rss.body(name=name,asset=spec,at=at,quat=quat,mass=mass,ke=1e5,kd=500,contact_gap=.0003,
                              friction=.9,color=(1,1,1),finish=PAINT,collider=collider))

# Work surface, first built to seat the handled bodies.
slab('workbench',(.43,1.9,.021),(0,.10,TOP-.021),(.61,.64,.67),Finish(roughness=.42,metallic=.62))
# The handled pump and the adjacent production queue.
MOTOR_PROXY=tuple(f'motor_contact_{i:02d}.obj' for i in range(14))
motor_unit=obj('motor_unit','motor.obj',(.15,-1.06,TOP+.0003),3.4,proxies=MOTOR_PROXY)
for i,y in enumerate([-1.43,-.72,.04,.35,.66,.97,1.28]):
    obj(f'motor_queue_{i+1}','motor.obj',(.16,y,TOP+.0003),3.4,proxies=MOTOR_PROXY)
screwdriver=obj('screwdriver','screwdriver.obj',(.23,-.35,TOP+.0003),.55,collider='aabb')
# A low screw supply tray. The screws rest on a real floor, without intersections.
green_rotation=Rotation.from_euler('zy',[-.20480381,.70186599])
green_origin=(-.25482921,-.02906774,.94984116)
scene.add(rss.body(name='screw_bin',asset=rss.AssetSpec(path=str(ROOT/'assets/green_screw_bin.obj'),texture=str(ROOT/'assets/station_atlas_v2.png'),collision_paths=tuple(str(ROOT/f'assets/green_proxy_{i}.obj') for i in range(5))),at=green_origin,quat=tuple(green_rotation.as_quat()),static=True,color=(1,1,1),finish=PAINT))
for i in range(35):
    row,col=divmod(i,5)
    name=f'screw_{i+1:02d}'
    pos=green_rotation.apply((row*.024,-.13+col*.065,.0003))+green_origin
    obj(name,'screw.obj',tuple(pos),.003,quat=tuple(green_rotation.as_quat()),collider='aabb',scale=1.1)
# A dual-arm YAM replaces the worker, facing the bench from its open edge.
robot=scene.add(rss.robot('yam_bimanual',at=(.78,-1.04,TOP+.022,0,0,1,0)))
slab('robot_mount',(.18,.40,.035),(.78,-1.04,TOP-.035),(.11,.12,.13),METAL)
slab('robot_pedestal',(.13,.28,.355),(.78,-1.04,.355),(.21,.22,.23),METAL)

scene.add(rss.CameraSpec(name='reference',width=1920,height=1080,fov_y=33.76,
                         eye=(.584,-2.244,2.167),look_at=(.437,-1.408,1.639),up=(.022,.537,.844)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=52,
                         eye=(1.6,-2.5,1.5),look_at=(0,-.65,.9)))

# Large open tote of black motor fan covers, immediately behind the work area.
def open_bin(name,center,half,height,color,lip=.06):
    x,y,z=center;hx,hy=half;t=.006
    slab(name,(hx,hy,t),(x,y,z-t),color,PAINT)
    slab(name+'_back',(t,hy,height/2),(x-hx-t,y,z+height/2),color,PAINT)
    slab(name+'_front',(t,hy,lip/2),(x+hx+t,y,z+lip/2),color,PAINT)
    for suffix,yy in [('near',y-hy-t),('far',y+hy+t)]:
        slab(name+'_'+suffix,(hx,t,height/2),(x,yy,z+height/2),color,PAINT)
    # Strong rolled top rims and injection-moulding ribs.
    for suffix,yy in [('near',y-hy-t),('far',y+hy+t)]:
        slab(name+'_rim_'+suffix,(hx+.01,.009,.009),(x,yy,z+height),color,PAINT)
    for i,yy in enumerate([y-hy*.75,y-hy*.25,y+hy*.25,y+hy*.75]):
        slab(name+f'_rib_{i}',(.005,.005,lip*.44),(x+hx+.013,yy,z+lip/2),color,PAINT)

scene.add(rss.body(name='blue_parts_bin',asset=rss.AssetSpec(path=str(ROOT/'assets/blue_parts_bin.obj'),texture=str(ROOT/'assets/station_atlas_v2.png'),collision_paths=tuple(str(ROOT/f'assets/bin_proxy_{i}.obj') for i in range(5))),at=(-.33677917,-.53440341,.94620389),quat=(-.00266038,.26603016,-.00963941,.96391284),static=True,color=(1,1,1),finish=PAINT))
from scipy.spatial.transform import Rotation
bin_rotation=Rotation.from_euler('zy',[-.01999992,.53857246])
for i,xx in enumerate([-.164,-.055,.055,.164]):
    pos=bin_rotation.apply((xx,0,.0003))+(-.33677917,-.53440341,.94620389)
    rot=(bin_rotation*Rotation.from_euler('z',math.pi/2)).as_quat()
    obj(f'fan_cover_{i+1}','fan_cover.obj',tuple(pos),.16,quat=tuple(rot),collider='aabb',scale=.8)
# A second blue tote at the foreground holds small housings and red stock boxes.
open_bin('foreground_bin',(-.235,-1.33,TOP+.04),(.195,.245),.20,BLUE,lip=.09)
for i in range(3):
    obj(f'spare_cover_{i+1}','fan_cover.obj',(-.25,-1.46+i*.14,TOP+.0403),.16,collider='aabb')
# Metal brackets and runners that support the rack.
for x in [-.43,.40]:
    slab('bench_rail_'+str(x),(.020,1.91,.035),(x,.10,TOP-.074),(.38,.41,.44),METAL)
for i,y in enumerate([-1.65,-.35,.95,1.85]):
    for j,x in enumerate([-.35,.35]):
        slab(f'bench_leg_{i}_{j}',(.024,.024,.34),(x,y,.34),(.39,.42,.44),METAL)
    slab(f'bench_crossbar_{i}',(.36,.018,.018),(0,y,.20),(.36,.39,.42),METAL)
slab('bench_front_apron',(.013,1.90,.105),(.414,.10,TOP-.17),(.17,.18,.19),METAL)
# Orange notice board, aluminium framing, and laminated process placards.
slab('notice_board',(.016,2.0,.64),(-.60,.10,1.51),(.82,.57,.23),Finish(roughness=.88))
for i,z in enumerate([.84,1.18,2.15]):
    slab(f'rack_rail_{i}',(.022,2.0,.017),(-.554,.10,z),(.51,.55,.59),METAL)
for i,y in enumerate([-1.8,-.8,.35,1.55,2.08]):
    slab(f'rack_post_{i}',(.022,.019,.66),(-.564,y,1.50),(.50,.54,.58),METAL)
for i,(y,h) in enumerate([(-1.24,.26),(-.15,.30),(.97,.27)]):
    slab(f'process_placard_{i}',(.002,.31,h),(-.580,y,1.72),(.93,.94,.92),Finish(roughness=.85))
    for j in range(7):
        slab(f'placard_line_{i}_{j}',(.001,.20 if j else .23,.0025),(-.576,y,1.72+h*.65-j*.037),(.18,.27,.32),collide=False)
# Yellow dot edge markers are geometry, not a projected image.
for i in range(77):
    scene.add(rss.post(name=f'rack_dot_{i}',radius=.005,half_height=.001,
               at=(-.527,-1.77+i*.05,1.202,0,.7071068,0,.7071068),color=(.92,.68,.015),collide=False))
# The visible fluorescent task-light housings.
slab('task_light_housing',(.040,1.75,.025),(-.38,.10,2.10),(.66,.69,.70),METAL)
slab('task_light_diffuser',(.043,1.70,.006),(-.38,.10,2.069),(.98,.99,1.0),Finish(roughness=.5))
# Floor and factory fixtures beyond the immediate workstation.
slab('factory_floor',(3.0,4.0,.008),(.6,.0,-.009),(.26,.28,.28),Finish(roughness=.92))
slab('far_wall',(2.0,.04,1.4),(.7,3.1,1.4),(.37,.40,.39),Finish(roughness=.9))
# Stacked beige transit trays seen across the aisle; stationary fixtures here.
for i in range(7):
    z=.06+i*.105
    open_bin(f'transit_tray_{i}',(.94,.95,z),(.26,.31),.095,(.46,.40,.27),lip=.08)
# Production storage shelf and its small blue parts drawers.
for j,x in enumerate([.48,1.75]):
    slab(f'storage_upright_{j}',(.025,.025,.9),(x,2.60,.90),(.17,.20,.21),METAL)
for k,z in enumerate([.12,.55,.98,1.41,1.84]):
    slab(f'storage_shelf_{k}',(.66,.24,.016),(1.115,2.61,z),(.21,.25,.25),METAL)
    if k<4:
        for j,x in enumerate([.63,.95,1.27,1.59]):
            # These are fixture drawers which never move in the clip.
            slab(f'storage_bin_{k}_{j}',(.12,.17,.13),(x,2.59,z+.146),(.035,.075,.20),PAINT)
            slab(f'storage_red_stock_{k}_{j}',(.065,.014,.065),(x,2.403,z+.17),(.43,.035,.018),PAINT)

slab('rack_lower_shelf',(.260,1.89,.014),(-.300,.10,TOP+.014),(.43,.45,.47),METAL)

# A real deformable pneumatic hose, laid on the clear perimeter of the bench.
# Its photographed airborne loop is lowered because the person's hand is absent.
from robosimstudio_materials.rod import rod
hose_nodes=[]
for i in range(9):
    u=i/8
    hose_nodes.append((.025+.335*u,-1.69,TOP+.0063))
for i in range(1,29):
    u=i/28
    hose_nodes.append((.36+.028*math.sin(u*math.pi/2),-1.69+1.30*u,TOP+.0063))
scene.add(rod(name='air_hose',nodes=tuple(hose_nodes),radius=.006,density=800,
              young_modulus=8e6,contact_gap=.0003,mu_cable=.49,
              color=(.015,.32,.67),contact_penalty=8e7,
              allow_grasp_latch=False,filter_fingertip_scenery=False,
              stress_free=tuple(hose_nodes)))
FREE.append('air_hose')

# The narrow separator shelf contains a power strip and small red parts boxes.
slab('separator_shelf',(.190,.116,.009),(-.235,-.955,TOP+.045),(.39,.27,.13),Finish(roughness=.85))
slab('separator_back',(.009,.116,.08),(-.434,-.955,TOP+.134),(.37,.25,.13),Finish(roughness=.9))
slab('power_strip',(.154,.025,.013),(-.235,-.955,TOP+.067),(.88,.85,.69),Finish(roughness=.6))
for i in range(8):
    scene.add(rss.post(name=f'power_socket_{i}',radius=.009,half_height=.0015,
                  at=(-.365+i*.037,-.955,TOP+.0815),color=(.68,.54,.05),collide=False))
    for j,dx in enumerate([-.003,.003]):
        slab(f'socket_slot_{i}_{j}',(.0008,.003,.0005),(-.365+i*.037+dx,-.955,TOP+.0835),BLACK,collide=False)
slab('red_parts_box',(.056,.037,.035),(-.27,-1.032,TOP+.089),(.55,.025,.02),Finish(roughness=.7))
slab('box_white_print',(.043,.001,.020),(-.27,-1.070,TOP+.092),(.86,.84,.73),collide=False)
# A foil-sheathed upright near the screw bin, visible in both camera phases.
scene.add(rss.post(name='wrapped_rack_upright',radius=.029,half_height=.40,
          at=(-.36,.43,TOP+.40),color=(.79,.80,.81),finish=Finish(roughness=.40,metallic=.65)))
for i in range(28):
    scene.add(rss.post(name=f'upright_wrap_ridge_{i}',radius=.0305,half_height=.002,
                 at=(-.36,.43,TOP+.035+i*.027),color=(.67,.68,.70),finish=METAL,collide=False))

slab('blue_bin_seat',(.218,.270,.008),(-.346012,-.534403,.930752,-.00266038,.26603016,-.00963941,.96391284),(.38,.40,.42),METAL)
green_seat=green_rotation.apply((0,0,-.020))+green_origin
slab('screw_bin_seat',(.175,.18,.008),(*tuple(green_seat),*tuple(green_rotation.as_quat())),(.38,.40,.42),METAL)

for i,(x,y,z,h) in enumerate([(-.49,-.53,1.013,.205),(-.18,-.53,.829,.021),(-.40,-.03,1.034,.226),(-.12,-.03,.807,.010)]):
    slab(f'rack_seat_bracket_{i}',(.018,.12,h/2),(x,y,z-h/2),(.36,.39,.42),METAL)
