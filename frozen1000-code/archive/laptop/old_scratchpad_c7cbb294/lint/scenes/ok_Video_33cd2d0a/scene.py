"""A white steel tray table on an office desk, at the clip's first frame.

All table components and screws are free rigid bodies. The four fasteners are
threaded into frame_a with rss.screw mechanisms.
"""
import math
from dataclasses import replace
import robosimstudio as rss
from robosimstudio.specs import CellSpec
from robosimstudio.scene.registry import register_cell
from robosimstudio.robots.registry import get_embodiment
from pathlib import Path
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from geometry import build_assets

BUILD = {'use_cuda_graph': False}
assets=build_assets()
register_cell(CellSpec(name='office_desk',surface_z=.74,center=(0,0,0),
                       half=(.43,.90,.015),provenance='clip; assumed 740 mm desk height'))
scene=rss.Scene(cell='office_desk',physics=replace(rss.MUJOCO_500HZ, backends=(('*', rss.backend('mujoco', nconmax=4096, njmax=4096, enable_multiccd=True)),)),
                name='egoinfinity__Video_33cd2d0ab3df',
                render=replace(LAB,scenery='',key_intensity=2.3,ambient=(3.2,3.2,3.2),quality='preview'))
paint=Finish(roughness=.32,metallic=.05)
metal=Finish(roughness=.3,metallic=.85)

# The handled parts, all independent free bodies, initially assembled by contact and screw mechanisms.
q=tuple((0,0,math.sin(math.pi/8),math.cos(math.pi/8)))
qa=tuple((0,0,math.sin(3*math.pi/8),math.cos(3*math.pi/8)))
free_objects=[]
def addpart(name,asset,at,mass,quat=(0,0,0,1),finish=paint,color=None):
    free_objects.append(name)
    return scene.add(rss.body(name=name,asset=assets[asset],at=at,quat=quat,
                              mass=mass,friction=.7,finish=finish,color=color))
frame_a=addpart('frame_a','frame_a',(0,0,.2682),.8,quat=q)
frame_b=addpart('frame_b','frame_b',(0,0,.2682),.8,quat=qa)
support_ring=addpart('support_ring','support_ring',(0,0,.4968),.16,quat=q)
for i in (0,2):
    a=math.pi/4+i*math.pi/2
    sname='ring_screw_'+str(i+1)
    addpart(sname,'ring_screw',(.208*math.cos(a),.208*math.sin(a),.4990),.004,finish=metal)
    scene.add(rss.screw(sname+'_thread',sname,'frame_a',pitch=.0008,thread_len=.012,crack_torque=.4))
addpart('top_cross_screw','cross_screw',(0,0,.4948),.005,finish=metal)
scene.add(rss.screw('top_cross_screw_thread','top_cross_screw','frame_a',pitch=.0008,thread_len=.008,crack_torque=.5))
addpart('bottom_cross_screw','cross_screw',(0,0,.0398),.005,finish=metal)
scene.add(rss.screw('bottom_cross_screw_thread','bottom_cross_screw','frame_a',pitch=.0008,thread_len=.006,crack_torque=.5))
tray=addpart('tray','tray',(0,0,.5024),.55)
allen_key=addpart('allen_key','allen_key',(-.275,-.34,.0019),.015,finish=metal)

# White office worktop. The moving table stands entirely inside its perimeter.
scene.add(rss.slab(name='desk',half=(.465,.90,.015),at=(.035,0,-.015),
                   color=(.73,.74,.72),finish=Finish(roughness=.55),friction=.7))
for y in (-.82,.82):
    scene.add(rss.slab(name='desk_leg_'+str(y),half=(.035,.035,.355),at=(.23,y,-.385),color=(.65,.66,.65)))

# Robot behind the ego camera's work edge, on two independent solid pedestals.
yam=get_embodiment('yam_bimanual')
left,right=yam.arms
yam=replace(yam,arms=(replace(left,home_q=(1.2,*left.home_q[1:])),replace(right,home_q=(-1.2,*right.home_q[1:]))))
scene.add(rss.robot(yam,at=(-.50,0,.20)))
for side,y in [('left',.31),('right',-.31)]:
    scene.add(rss.slab(name='robot_pedestal_'+side,half=(.07,.075,.4614),
                       at=(-.50,y,-.2786),color=(.21,.23,.24)))

# Paired dark monitors, stands and a keyboard behind the white frame.
for side,y in [('left',.265),('right',-.265)]:
    cz,hh=(.3125,.1475) if side=='left' else (.355,.175)
    scene.add(rss.slab(name='monitor_'+side,half=(.013,.258,hh),at=(.335,y,cz),
                       color=(.019,.020,.021),finish=Finish(roughness=.42)))
    scene.add(rss.slab(name='screen_'+side,half=(.001,.248,hh-.010),at=(.3205,y,cz+.002),
                       color=(.006,.007,.008),finish=Finish(roughness=.23)))
    scene.add(rss.slab(name='monitor_label_'+side,half=(.0002,.012,.003),at=(.319,y-.18,cz-hh+.006),color=(1,1,1),finish=Finish(roughness=.7,texture=str(Path(__file__).resolve().parent/'assets/monitor_label.png'),uv_scale=(1/.024,1/.006),uv_offset=(.5,.5))))
    scene.add(rss.slab(name='monitor_stem_'+side,half=(.019,.034,.105),at=(.353,y,.110),color=(.33,.34,.33),finish=metal))
    scene.add(rss.slab(name='monitor_foot_'+side,half=(.105,.115,.004),at=(.303,y,.004),color=(.29,.30,.29),finish=metal))
scene.add(rss.slab(name='keyboard',half=(.009,.185,.090),at=(.475,0,.090),color=(.025,.026,.027)))
for row in range(5):
    for col in range(15):
        scene.add(rss.slab(name=f'key_{row}_{col}',half=(.0017,.0094,.011),
                           at=(.464, col*.023-.161, .021+row*.034),color=(.065,.068,.07)))
scene.add(rss.slab(name='wall',half=(.025,1.8,1.2),at=(.57,0,.46),color=(.80,.785,.75),finish=Finish(roughness=.95)))
scene.add(rss.slab(name='left_cabinet',half=(.014,.14,.80),at=(.524,.63,.06),color=(.045,.038,.031)))
scene.add(rss.slab(name='right_cabinet',half=(.31,.25,.37),at=(.16,-1.16,-.37),color=(.61,.63,.63)))
scene.add(rss.slab(name='power_strip',half=(.038,.13,.017),at=(.365,-.68,.017),color=(.83,.82,.77)))
for i in range(5):
    scene.add(rss.post(name='power_socket_'+str(i),radius=.015,half_height=.001,at=(.365,-.78+i*.048,.035),color=(.46,.46,.43)))

# Evaluation regions sit over the desktop, rather than accepting parts dropped off it.
scene.add(rss.RegionSpec(name='tray_parts_area',frame='',xy_ranges=(-.39,-.86,.46,-.26),z_range=(0,.080)))
scene.add(rss.RegionSpec(name='frame_parts_area',frame='',xy_ranges=(-.40,-.25,.47,.86),z_range=(0,.075)))

# Camera coordinates are world coordinates, unlike all object placements above.
scene.add(rss.CameraSpec(name='ego',width=896,height=504,fov_y=35,
                         eye=(-.63,-.045,1.285),look_at=(0,.012,1.194),up=(0,-.025,1)))
scene.add(rss.CameraSpec(name='overview',width=896,height=504,fov_y=48,
                         eye=(-1.15,-1.1,1.95),look_at=(0,0,.96)))
scene.add(rss.CameraSpec(name='side',width=896,height=504,fov_y=48,
                         eye=(-.05,-1.50,1.12),look_at=(0,0,1.00)))
