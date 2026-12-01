"""A free glass jar and lift-off wooden lid, registered to a calibrated phone clip.

No routines or object-pose writes. The jar's cavity and handle are real contacts.
Metric scale comes from table-feature tracks and Record3D camera translations.
"""
from dataclasses import replace
from pathlib import Path
import json
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render import Finish
from robosimstudio.core.render.room import LAB
import appearance

ROOT = Path(__file__).resolve().parent
A = ROOT / 'assets'
cal = json.loads((A / 'calibration.json').read_text())
metric = json.loads((A / 'metric_registration.json').read_text())
cam = json.loads((ROOT / 'ref/camera.json').read_text())
surfaces = json.loads((A / 'surface_sources.json').read_text())
S = metric['layout_scale']
TOP = .75 * S
FLOOR = .0005  # Clear the void cell's own ground plane to avoid coincident render faces.

def P(point):
    """Photogrammetric metric registration of the fitted layout, metres."""
    return tuple(float(v) * S for v in point[:3]) + tuple(point[3:])

def H(half):
    return tuple(float(v) * S for v in half)

scene = rss.Scene(cell='void', name='caryx__EM1-0770', physics=rss.MUJOCO_500HZ,
    render=replace(LAB, scenery='caryx_EM1_0770_glass', key_intensity=1.17245,
                   ambient=(3.2,3.2,3.2), quality='final'))

# Two free rigid bodies. Separate convex wall sectors leave the jar truly open.
proxies = tuple(str(A / p) for p in json.loads((A / 'jar_colliders.json').read_text()))
jar = scene.add(rss.body(name='glass_jar',
    asset=rss.AssetSpec(path=str(A/'jar_finished.obj'), collision_paths=proxies, scale=S),
    at=P((0,0,.7502)), mass=.27, friction=.65, ke=1e5, kd=120,
    color=(.99,1.,1.), finish=Finish(roughness=.025, opacity=.12, ior=1.48)))
flip_axis = np.array(cal['rotation'])[:2,0]
flip_axis = flip_axis / np.linalg.norm(flip_axis)
lid = scene.add(rss.body(name='wooden_lid',
    asset=rss.AssetSpec(path=str(A/'lid.obj'), collision_paths=(str(A/'lid_plug_collision.obj'),str(A/'lid_cap_collision.obj')), scale=S),
    at=P(tuple(cal['lid'][:2])+(.7672,)), quat=tuple(flip_axis)+(0.,0.),
    mass=.035, friction=.7, ke=1e5, kd=120, color=(.81,.69,.54),
    finish=Finish(roughness=.53,texture=str(A/surfaces['lid']),uv_scale=(8/S,8/S))))

# The clip presses the lid on, then pulls it off. Keep the first-frame props
# apart; mate the cap's underside (local z=.005*S) to the jar rim (.1452*S).
scene.add(rss.snap('jar_lid_snap', 'glass_jar', 'wooden_lid',
    break_force=10., state='separate',
    mated=(0., 0., (.1452-.005)*S, 0., 0., 0., 1.)))

# Work surface and its support, all dimensions in the same metric registration.
cx,cy,_ = cal['table_corner']
tx,ty = cx+.30,cy+.615
scene.add(rss.slab(name='tabletop',half=H((.30,.615,.014)),at=P((tx,ty,.736)),
    friction=.65,color=(1,1,1), finish=Finish(roughness=.72,
    texture=str(A/surfaces['table']), uv_scale=(3.125/S,1.724137931/S))))
for i,(dx,dy) in enumerate([(-.25,-.53),(.25,-.53),(-.25,.53),(.25,.53)]):
    scene.add(rss.slab(name=f'table_leg_{i}',half=(.026*S,.026*S,(.722*S-FLOOR)/2),
        at=((tx+dx)*S,(ty+dy)*S,(.722*S+FLOOR)/2),color=(.38,.31,.24),finish=Finish(roughness=.68)))

# Visible room: white plaster, skirting and wood parquet. No frame projection.
scene.add(rss.slab(name='white_wall',half=H((.035,2.8,1.5)),at=P((cx-.055,.3,1.5)),
    color=(.98,.98,.96),finish=Finish(roughness=.94)))
scene.add(rss.slab(name='oak_skirting',half=H((.012,2.8,.047)),at=P((cx-.008,.3,.047)),
    color=(.50,.32,.14),finish=Finish(roughness=.58)))
scene.add(rss.slab(name='parquet_floor',half=H((3,3,.012)),at=(S,0,-.012*S+FLOOR),
    color=(1,1,1),finish=Finish(roughness=.53,texture=str(A/surfaces['floor']),uv_scale=(1/S,1/S))))

# Unseen plaster surroundings and the inferred broad room light supply reflections.
scene.add(rss.slab(name='ceiling',half=H((1.5,2,.025)),at=P((1.1,.1,2.65)),
    color=(.94,.94,.91),finish=Finish(roughness=.9)))
scene.add(rss.slab(name='operator_side_wall',half=H((.025,2,1.325)),at=P((2.55,.1,1.325)),
    color=(.92,.92,.89),finish=Finish(roughness=.9)))
for i,y in enumerate([-1.9,2.1]):
    scene.add(rss.slab(name=f'room_end_wall_{i}',half=H((1.4,.025,1.325)),
        at=P((1.1,y,1.325)),color=(.92,.92,.89),finish=Finish(roughness=.9)))
source=np.array([.6,-1.65,1.6]); target=np.array([0,0,.85])
zz=source-target; zz/=np.linalg.norm(zz)
xx=np.cross([0,0,1],zz); xx/=np.linalg.norm(xx); yy=np.cross(zz,xx)
from scipy.spatial.transform import Rotation
lamp_quat=tuple(Rotation.from_matrix(np.column_stack([xx,yy,zz])).as_quat())
scene.add(rss.slab(name='assumed_room_lamp',half=H((.42,.47,.018)),
    at=P(tuple(source)+lamp_quat),color=(.95,.95,.93),finish=Finish(roughness=.4)))

# Full-size starter embodiment on the operator side, supported clear of the table.
ROBOT_X, ROBOT_Y = .55, .075
stand_top = TOP-.0172
scene.add(rss.slab(name='robot_stand',half=(.14,.42,(stand_top-FLOOR)/2),
    at=(ROBOT_X,ROBOT_Y,(stand_top+FLOOR)/2),color=(.21,.22,.23),finish=Finish(roughness=.65)))
# Feet's visual undersides extend 10 mm below their mount; the stock capsule is 17 mm below.
# Edge rails support the visual feet while leaving the stock capsule clear.
for i,y in enumerate([ROBOT_Y-.31,ROBOT_Y+.31]):
    for j,x in enumerate([ROBOT_X-.08,ROBOT_X+.08]):
        scene.add(rss.slab(name=f'robot_mount_{i}_{j}',half=(.012,.035,.0034),
            at=(x,y,stand_top+.0034),color=(.21,.22,.23),finish=Finish(roughness=.65)))
scene.add(rss.robot('yam_bimanual',at=(ROBOT_X,ROBOT_Y,TOP,0,0,1,0)))

# Regions express the close-then-reopen task without adding any physical constraints.
scene.add(rss.RegionSpec(name='lid_seat_region',frame='glass_jar',
    xy_ranges=tuple(v*S for v in (-.061,-.061,.061,.061)),
    z_range=(.137*S,.164*S)))
return_xy=np.array(cal['lid'][:2])*S
scene.add(rss.RegionSpec(name='lid_return_region',frame='',
    xy_ranges=(return_xy[0]-.09*S,return_xy[1]-.09*S,return_xy[0]+.09*S,return_xy[1]+.09*S),
    z_range=(TOP-.002*S,TOP+.030*S)))

k=cam['K_rgb'];s=.5
scene.add(rss.CameraSpec(name='phone',width=720,height=960,fov_y=66.2321,
    fx=k[0][0]*s,fy=k[1][1]*s,cx=k[0][2]*s,cy=k[1][2]*s,
    xform=P(tuple(cal['eye']))+tuple(cal['quat']),near=.01,far=8))
scene.add(rss.CameraSpec(name='side',width=960,height=720,eye=P((.65,.95,1.15)),
    look_at=P((0,.08,.81)),fov_y=43))

from evaluation import evaluate_task
scene.add(rss.CameraSpec(name='overview',width=1080,height=810,
    eye=(1.20,.90,1.35),look_at=(.20,.05,.63),fov_y=60))
