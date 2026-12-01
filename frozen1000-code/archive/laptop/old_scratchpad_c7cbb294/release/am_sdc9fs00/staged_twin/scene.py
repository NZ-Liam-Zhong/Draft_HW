# SPDX-License-Identifier: Apache-2.0
"""MARIUS stool assembly: opening lab view and a separate bench inspection camera.

The workpiece starts disassembled. All handled pieces are independent free rigid
bodies. No routine, attachment, pose animation, or fastening motor is installed.
Dimensions and hidden initial positions are inferred; see REPORT.md.
"""
from dataclasses import replace
from pathlib import Path
import json
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.specs import AssetSpec
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets'
manifest = json.loads((ASSETS/'manifest.json').read_text())
WHITE=(.83,.825,.80)
BLACK=(.009,.011,.014)
METAL=(.42,.45,.48)
BLUE=(.015,.24,.48)
SATIN=Finish(roughness=.34)
METALLIC=Finish(roughness=.25,metallic=.85)
MATTE=Finish(roughness=.78)
PHYSICS = replace(
    rss.MUJOCO_500HZ.with_backend('*', rss.backend('mujoco', use_mujoco_cpu=True,
        nconmax=2048, njmax=8192, enable_multiccd=True)),
    use_cuda_graph=False,
    collision=replace(rss.MUJOCO_500HZ.collision, rigid_gap=.0001),
)
BUILD = {'use_cuda_graph': False}
scene = rss.Scene(cell='void', name='MARIUS stool assembly', physics=PHYSICS,
    render=replace(LAB, scenery='', key_intensity=2.6, ambient=(2.2,2.2,2.2), quality='preview'))

# Custom work bench: the cell origin is the floor, so every pose is world metric.
def carton_point(at):
    c,s=math.cos(.90),math.sin(.90)
    x,y,z=at; x+=1.54; y+=.075
    return (-1.36+c*x-s*y,-.075+s*x+c*y,z-.018)
def slab(name, half, at, color, finish=MATTE, quat=None):
    if name.startswith('carton_'):
        from scipy.spatial.transform import Rotation
        at=carton_point(at)
        quat=tuple((Rotation.from_euler('z',.90)*Rotation.from_quat(quat or (0,0,0,1))).as_quat())
    pose=(*at,*quat) if quat is not None else at
    return scene.add(rss.slab(name=name,half=half,at=pose,color=color,finish=finish))
def post(name,r,h,at,color,quat=None):
    pose=(*at,*quat) if quat is not None else at
    return scene.add(rss.post(name=name,radius=r,half_height=h,at=pose,color=color))
def quat_xyz(x=0,y=0,z=0):
    from scipy.spatial.transform import Rotation
    return tuple(Rotation.from_euler('xyz',[x,y,z]).as_quat())
def asset(name,file,at,mass,color=None,proxies=(),quat=(0,0,0,1),approx=None,finish=SATIN,materials=False,collider=None):
    spec=AssetSpec(path=str(ASSETS/file),collision_paths=tuple(str(ROOT/p) for p in proxies),
                   approximate=approx,material_colors=materials,
                   texture=str(ASSETS/'seat_label.png') if file=='seat.obj' else '')
    kw={'collider':collider} if collider else {}
    return scene.add(rss.body(name=name,asset=spec,at=at,quat=quat,mass=mass,color=color,
                             friction=.72,ke=1.e5,kd=1.e3,finish=finish,**kw))

# First, the pieces touched by the operator. Eight holes remain open in both
# visible geometry and the seat's compound collision mesh.
SEAT_FLIP=math.pi-.01  # 0.57 deg short of pi: see REPORT.md, Hand fix
# The seat's own frame is the stool's: +z is the sitting face, the four screw
# bosses are on its underside (-z). It starts flipped (pi about x), mounting
# side up, as in the clip; the screws go through the frame bar and spacers into
# the bosses, i.e. below the plate in the seat's frame.
seat=asset('seat','seat.obj',(.24,-.12,.744),.65,WHITE,manifest['seat_proxies'],quat_xyz(SEAT_FLIP))
# Half-lap crossing (fixer2 2026-11-13; bolt bore 9 mm, screw bores 6.4 mm): A keeps the lower half of its crossbar centre, B the upper half, so the
# crossed frames sit at one height and all four ends reach their spacers (one shared mesh stacked B 14 mm high).
leg_frame_a=asset('leg_frame_a','leg_frame_a.obj',(-.20,.12,.7502),.62,WHITE,
                  manifest['leg_proxies_a'],quat_xyz(math.pi/2))
leg_frame_b=asset('leg_frame_b','leg_frame_b.obj',(-.195,.12,.7706),.62,WHITE,
                  manifest['leg_proxies_b'],quat_xyz(math.pi/2))
# Screw heads face along the bench. The threads are represented by smooth shanks.
# Retrofit: a screw's contacts with its host (the seat) are off while it is
# loose, so the screws lie on the worktable just in front of the seat, not on it.
for i,(x,y,ang) in enumerate([(.13,-.325,.2),(.18,-.33,-.5),(.23,-.325,.6),(.28,-.33,-.2)],1):
    asset(f'seat_screw_{i}','seat_screw.obj',(x,y,.7444),.006,METAL,
          quat=quat_xyz(0,math.pi/2,ang),collider='components',finish=METALLIC)  # head + shank, not one 8.8 mm box
for i,(x,y) in enumerate([(.26,-.047),(.281,-.05),(.26,-.069),(.281,-.072)],1):
    asset(f'seat_spacer_{i}','spacer.obj',(x,y,.752),.003,WHITE,
          proxies=tuple(f'assets/spacer_ring_{k}.obj' for k in range(4)))  # ring with its 5.6 mm bore open (a hull sealed it)
central_bolt=asset('central_bolt','central_bolt.obj',(.205,-.10,.7539),.009,METAL,
                  quat=quat_xyz(0,math.pi/2,1.1),collider='components',finish=METALLIC)
central_nut=asset('central_nut','central_nut.obj',(.205,-.17,.7505),.004,METAL,
                 collider='components',finish=METALLIC)
spanner=asset('spanner','spanner.obj',(.30,-.15,.748),.02,METAL,
              quat=quat_xyz(0,0,-.5),approx='bounding_box',finish=METALLIC)
hex_key=asset('hex_key','hex_key.obj',(.44,-.12,.7417),.012,METAL,
             quat=quat_xyz(0,0,1.3),approx='bounding_box',finish=METALLIC)
screwdriver=asset('screwdriver','screwdriver.obj',(-.53,-.04,.756),.12,
                  quat=quat_xyz(0,0,.6),approx='bounding_box',materials=True)

# Seat-local mounting regions for later geometric evaluation, not attachments.
# They lie under the plate (seat -z, the boss side). The seat is built flipped,
# so local +y is world -y: south/north keep their world places as built.
for name,x,y in [('seat_mount_west',-.116,0),('seat_mount_east',.116,0),
                 ('seat_mount_south',0,.116),('seat_mount_north',0,-.116)]:
    scene.add(rss.RegionSpec(name=name,frame='seat',
        xy_ranges=(x-.013,y-.013,x+.013,y+.013),z_range=(-.055,.0)))
scene.add(rss.RegionSpec(name='seat_crossing',frame='seat',
    xy_ranges=(-.013,-.013,.013,.013),z_range=(-.060,.0)))

# Supports and fixtures around the assembly area.
slab('worktable',(.70,.40,.0175),(0,0,.7225),(.72,.71,.69))
for i,(x,y) in enumerate([(-.64,-.34),(.64,-.34),(-.64,.34),(.64,.34)]):
    slab(f'table_leg_{i}',(.022,.022,.352),(x,y,.353),(.16,.17,.18))
slab('table_front_rail',(.64,.014,.035),(0,-.35,.66),(.19,.20,.21))
# The bimanual robot replaces the person's working position, on a distinct rear
# pedestal whose top meets (and does not cut through) the mounting bases.
robot=scene.add(rss.robot('yam_bimanual',at=(.10,-.58,.74,*quat_xyz(0,0,math.pi/2))))
slab('robot_pedestal',(.40,.13,.035),(.10,-.58,.705),(.20,.22,.24))
for i,x in enumerate([-.22,.42]):
    slab(f'pedestal_leg_{i}',(.035,.07,.3345),(x,-.58,.3355),(.16,.18,.20))

# Computers: independent screen, bezel, neck, base and individually raised keys.
def monitor(prefix,cx,cy,z=.978,w=.52,h=.315,yaw=0):
    c,s=math.cos(yaw),math.sin(yaw)
    def p(dx,dy,dz):return (cx+c*dx-s*dy,cy+s*dx+c*dy,z+dz)
    q=quat_xyz(0,0,yaw)
    slab(prefix+'_housing',(w/2,.018,h/2),p(0,0,0),(.012,.013,.014),SATIN,q)
    slab(prefix+'_screen',(w/2-.013,.001,h/2-.014),p(0,-.019,0),(.0035,.0045,.005),Finish(roughness=.25),q)
    neck_h=max(.018,(z-h/2-.756)/2)
    slab(prefix+'_neck',(.027,.022,neck_h),p(0,.008,-h/2-neck_h),BLACK,SATIN,q)
    # base is centered on desk, bottom at .740
    post(prefix+'_base',.102,.008,p(0,-.006,.748-z),BLACK)
    slab(prefix+'_logo',(.024,.0006,.003),p(0,-.020,-h/2+.007),(.30,.31,.32),MATTE,q)

def keyboard(prefix,cx,cy,yaw=0):
    q=quat_xyz(0,0,yaw);c,s=math.cos(yaw),math.sin(yaw)
    def p(x,y,z):return (cx+c*x-s*y,cy+s*x+c*y,z)
    slab(prefix,(.215,.071,.009),p(0,0,.749),(.008,.009,.011),SATIN,q)
    for r in range(5):
        for k in range(19):
            # continuous bottom row leaves room for one wide space bar.
            if r==0 and 4<=k<=10:continue
            slab(f'{prefix}_key_{r}_{k}',(.0083,.0085,.003),p((k-9)*.021,(r-2)*.024,.761),(.023,.026,.03),SATIN,q)
    slab(prefix+'_space',(.071,.0085,.003),p(-.021,-.048,.761),(.025,.027,.03),SATIN,q)
monitor('monitor_left',-.31,.367)
monitor('monitor_right',.245,.373,yaw=-.035)
keyboard('keyboard_left',-.31,.220)
keyboard('keyboard_right',.245,.224,yaw=-.035)
# Desk tower just beyond the right edge, visible when the head turns down.
slab('computer_tower',(.10,.22,.25),(.83,.10,.25),(.012,.014,.016),SATIN)
for i in range(12):
    slab(f'tower_vent_{i}',(.055,.001,.002),(.83,-.121,.34+i*.006),(.002,.003,.004))

# Lab furniture behind and to the left of the workbench.
slab('left_bench',(.58,.47,.018),(-1.30,.12,.722),(.76,.75,.72))
for i,(x,y) in enumerate([(-1.83,-.28),(-.77,-.28),(-1.83,.50),(-.77,.50)]):
    slab(f'left_bench_leg_{i}',(.025,.025,.3515),(x,y,.3525),(.16,.17,.18))
monitor('background_monitor_a',-1.28,.39,z=1.08,w=.46,h=.30,yaw=-.12)
monitor('background_monitor_b',-.91,.47,z=1.08,w=.43,h=.29,yaw=.20)
keyboard('background_keyboard',-1.14,.16,yaw=.12)
# Black desktop case on the left desk.
slab('desktop_case',(.12,.20,.12),(-.74,-.02,.878),(.018,.02,.023),SATIN)
slab('desktop_case_top',(.10,.18,.001),(-.74,-.02,.999),(.027,.028,.03),SATIN)

# Printer carton, opened along the top; its own drawn print is a surface texture.
slab('carton_back',(.20,.004,.21),(-1.54,.035,.968),(.42,.24,.12))
slab('carton_front',(.20,.004,.21),(-1.54,-.185,.968),(.78,.77,.73))
slab('carton_left',(.004,.11,.21),(-1.744,-.075,.968),(.48,.30,.17))
slab('carton_right',(.004,.11,.21),(-1.336,-.075,.968),(.48,.30,.17))
slab('carton_bottom',(.20,.11,.004),(-1.54,-.075,.762),(.40,.25,.14))
scene.add(rss.body(name='carton_print',asset=AssetSpec(path=str(ASSETS/'carton_face.obj'),texture=str(ASSETS/'carton_art.png')),
                   at=carton_point((-1.54,-.190,.968)),quat=quat_xyz(0,0,.90),static=True,color=(1,1,1),finish=MATTE))
slab('carton_flap_back',(.20,.09,.003),(-1.54,.082,1.198),(.50,.31,.17),quat=quat_xyz(-.75,0,0))
slab('carton_flap_left',(.075,.11,.003),(-1.79,-.075,1.198),(.48,.29,.15),quat=quat_xyz(0,-.8,0))
slab('carton_flap_right',(.075,.11,.003),(-1.29,-.075,1.198),(.48,.29,.15),quat=quat_xyz(0,.8,0))
# Loose black accessories on the carton bench (the clear packing film is omitted).
for i,(x,y) in enumerate([(-1.61,-.34),(-1.47,-.31),(-1.33,-.29)]):
    post(f'black_accessory_{i}',.026,.018,(x,y,.776),(.012,.014,.016))

# Blue chair reconstructed as a rigid background fixture; no person is modelled.
slab('chair_seat',(.22,.19,.035),(-1.95,-.48,.46),(.015,.075,.11),Finish(roughness=.93))
slab('chair_back',(.22,.035,.23),(-1.95,-.64,.75),(.018,.085,.13),Finish(roughness=.93),quat=quat_xyz(-.10,0,0))
post('chair_column',.026,.1975,(-1.95,-.48,.2275),(.10,.12,.13))
for i in range(4):
    a=i*math.pi/2
    slab(f'chair_foot_{i}',(.16,.018,.0145),(-1.95+.14*math.cos(a),-.48+.14*math.sin(a),.0155),(.08,.09,.10),quat=quat_xyz(0,0,a))

# Rear blue cabinet and machine bench: shapes are reconstructed, never a frame
# projected onto near-field geometry.
slab('blue_storage_base',(.39,.28,.34),(-.62,1.03,.34),(.016,.28,.51),SATIN)
slab('cabinet_counter',(.42,.30,.018),(-.62,1.03,.698),(.39,.42,.43),SATIN)
# The blue front is treated as a fixed bench plinth; no opening door is visible.
# Rear machinery sits above another counter.
slab('machine_bench',(.44,.31,.025),(-1.19,1.03,.77),(.32,.30,.25))
slab('machine_base',(.22,.18,.043),(-1.19,1.03,.838),(.12,.13,.14),SATIN)
post('machine_column',.045,.28,(-1.19,1.17,1.16),(.28,.29,.29))
slab('machine_head',(.15,.11,.075),(-1.19,1.08,1.47),(.45,.45,.42),SATIN)
post('machine_spindle',.017,.12,(-1.19,.965,1.28),METAL)
slab('machine_workplate',(.14,.12,.022),(-1.19,.99,.99),(.26,.27,.28),METALLIC)
# Large circular handwheel seen against the wall.
# Mesh torus is a real 3D shape, static on the machine.
# Generated in assets on the first build; asset generation remains self-contained.
wheel_path=ASSETS/'machine_wheel.obj'
scene.add(rss.body(name='machine_handwheel',asset=str(wheel_path),at=(-1.36,.935,1.29),
                   quat=quat_xyz(math.pi/2,0,0),static=True,color=(.19,.20,.20),finish=SATIN))

# Three water / cleaning bottles on the rear counter, represented as rigid shells.
for i,(x,y,r,h,col) in enumerate([(-.58,.80,.027,.19,(.42,.50,.53)),(-.45,.84,.026,.22,(.51,.57,.59)),(-.31,.86,.028,.18,(.45,.52,.55))]):
    post(f'bottle_{i}',r,h/2,(x,y,.718+h/2),col)
    post(f'bottle_neck_{i}',r*.47,.020,(x,y,.718+h+.010),col)
    post(f'bottle_cap_{i}',r*.52,.011,(x,y,.718+h+.037),(.012,.15,.43) if i!=1 else (.28,.29,.29))
    post(f'bottle_label_{i}',r*1.008,.025,(x,y,.718+h*.45),(.72,.74,.72))

# Room enclosure, whiteboard, partition panel, floor tiles and overhead fitting.
slab('back_wall',(2.8,.045,1.40),(-.5,1.50,1.40),(.64,.64,.61))
slab('left_wall',(.045,1.6,1.40),(-2.42,.0,1.40),(.65,.64,.61))
slab('floor', (3.2,2.6,.012),(-.3,.0,-.011),(.20,.215,.22))
for i in range(-4,6):
    slab(f'floor_joint_x_{i}',(.0008,2.5,.0003),(i*.6,0,.0013),(.085,.092,.095))
for i in range(-3,4):
    slab(f'floor_joint_y_{i}',(3.1,.0008,.0003),(-.3,i*.6,.0013),(.085,.092,.095))
slab('whiteboard',(.75,.012,.65),(-2.365,.33,1.56),(.80,.80,.77),Finish(roughness=.40),quat_xyz(0,0,math.pi/2))
for n,half,at in [('top',(.765,.012,.008),(-2.344,.33,2.218)),('bottom',(.765,.012,.008),(-2.344,.33,.902)),('left',(.008,.012,.65),(-2.344,-.428,1.56)),('right',(.008,.012,.65),(-2.344,1.088,1.56))]:
    slab('whiteboard_rail_'+n,half,at,(.36,.38,.38),METALLIC,quat_xyz(0,0,math.pi/2))
slab('partition',(.58,.022,.49),(.18,.96,1.37),(.74,.75,.72),MATTE)
for n,half,at in [('top',(.59,.026,.008),(.18,.96,1.868)),('left',(.008,.026,.49),(-.408,.96,1.37)),('right',(.008,.026,.49),(.768,.96,1.37))]:
    slab('partition_frame_'+n,half,at,(.49,.51,.51),METALLIC)
# Vertical conduit and rear wall seams.
slab('wall_conduit',(.014,.026,1.05),(-1.03,1.42,1.23),(.43,.44,.43))
slab('rear_wall_seam',(.002,.002,1.25),(-.41,1.449,1.3),(.35,.36,.35))
slab('ceiling_panel',(.55,.24,.012),(-.2,.0,2.60),(.87,.87,.83))

# Fixed camera for the first frame, plus downward and side inspection views.
scene.add(rss.CameraSpec(name='opening',width=896,height=504,fov_y=54,
    eye=(-.03,-.69,1.48),look_at=(-1.18,.63,1.13)))
scene.add(rss.CameraSpec(name='work',width=896,height=504,fov_y=52,
    eye=(.09,-.32,1.25),look_at=(.06,-.06,.74),up=(0,0,1)))
scene.add(rss.CameraSpec(name='side',width=896,height=504,fov_y=50,
    eye=(1.55,-1.40,1.30),look_at=(0,-.02,.82)))

# ---- Retrofit (2026-11-12): the task's fasteners as rss.screw joins. ----
# Every fastener starts loose on the seat; each seat (mated=) comes from the
# hole geometry. seat.obj was authored with +z on the boss side (O frame), then
# rotated by R^T, R = Rx(SEAT_FLIP), so the seat body frame is R^T O. A seat
# screw goes up from below (in the stool's sense): through the frame bar and
# the white spacer into the boss, head away from the seat, shank toward it.
# In O: boss outer face z=.0081 (mesh), spacer 8 mm -> .0161, the frame tube's
# near wall ~1.5 mm -> head bears at z=.0176; screw +z (head side) = O +z, so the
# 18 mm shank ends at z=-.0004, through the boss into the plate.
from scipy.spatial.transform import Rotation as _R
_RT = _R.from_euler('x', -SEAT_FLIP)            # O -> seat body frame
_SEAT_AXIS = tuple(float(v) for v in _RT.apply((0, 0, 1)))   # out of each boss
_SCREW_Z = .0222   # shank tip at .0042, on the plate collider top (.004)
for i, (x, y) in enumerate([(-.116, 0), (.116, 0), (0, -.116), (0, .116)], 1):
    # mounts west, east, south, north (O frame y is world y; body y mirrored)
    p = _RT.apply((x, y, _SCREW_Z))
    scene.add(rss.screw(f'seat_screw_{i}_thread', f'seat_screw_{i}', 'seat',
        pitch=.0008, thread_len=.008, crack_torque=1.5, axis=_SEAT_AXIS,
        state='loose', mated=(*map(float, p), *map(float, _RT.as_quat()))))
# Central bolt through frame A's centre hole (leg frame z .033-.047, axis leg z):
# head on frame A's seat-side face (z=.033), shank (bolt -z) toward the feet
# through A and on through frame B crossed above it, so bolt +z = leg -z.
scene.add(rss.screw('central_bolt_thread', 'central_bolt', 'leg_frame_a',
    pitch=.001, thread_len=.010, crack_torque=3.0, axis=(0., 0., -1.),
    state='loose', mated=(0., 0., .0327, 1., 0., 0., 0.)))  # head 0.3 mm clear of A (fixer2)
# Central nut on the bolt's shank end (bolt frame z -.022..0): nut centred at
# z=-.0195 on the bolt axis, threaded on from the tip (out = bolt -z).
scene.add(rss.screw('central_nut_thread', 'central_nut', 'central_bolt',
    pitch=.001, thread_len=.006, crack_torque=3.0, axis=(0., 0., -1.),
    state='loose', mated=(0., 0., -.0168, 0., 0., 0., 1.)))  # on B's lap (0.3 mm clear): 14 mm of laps (fixer2)
