"""Rigid tray-table disassembly. No robot routine; all four screws have threads."""
from pathlib import Path
from dataclasses import replace
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish

ROOT=Path(__file__).parent
WHITE=(0.67,0.67,0.62)
PHYSICS=replace(rss.MUJOCO_500HZ.with_backend('*',rss.backend('mujoco',njmax=4096,nconmax=2048,iterations=50,enable_multiccd=True)),collision=replace(rss.MUJOCO_500HZ.collision,rigid_gap=.0001))
rss.register_cell(replace(rss.get_cell('bench_075'),name='tray_table_room',statics=()))
scene=rss.Scene(cell='tray_table_room',name='egoinfinity__Video_1ddaa6de304d',physics=PHYSICS,
 render=replace(LAB,scenery='',key_intensity=1.6,ambient=(1.0,1.0,1.0)))
scene.add(rss.CameraSpec(name='ego',width=896,height=504,fov_y=31,eye=(.05,.32,1.78),look_at=(.619,-.039,1.02)))
scene.add(rss.CameraSpec(name='side',width=896,height=504,fov_y=48,eye=(1.0,-1.4,1.45),look_at=(.6,0,1.03)))
scene.add(rss.robot('yam_bimanual',at=(-.51,0,0)))
# Work bench, extension at the operator side, and neutral room. Surface frame z=0.
scene.add(rss.slab(name='worktop',half=(.46,.68,.018),at=(0,-.38,-.013),color=(.71,.72,.68)))
scene.add(rss.slab(name='wall',half=(.025,2,1.3),at=(.68,0,.1),color=(.67,.70,.69)))
scene.add(rss.slab(name='baseboard',half=(.026,2,.04),at=(.675,0,-.65),color=(.16,.17,.16)))
scene.add(rss.slab(name='floor',half=(3,3,.008),at=(0,0,-.743),color=(.065,.07,.064)))
# Each file is one rigid body with separate convex collision pieces; holes stay open.
def part(name,asset,at,mass,color=WHITE):
 folder=ROOT/'assets'/'parts'/asset
 return scene.add(rss.body(name=name,asset=rss.AssetSpec(path=str(folder/'visual.obj'),collision_paths=tuple(str(p) for p in sorted(folder.glob('c*.obj')))),at=(at[0],at[1],at[2]+.005),mass=mass,friction=.65,contact_gap=.0001,ke=60000,kd=500,color=color,finish=Finish(roughness=.38,metallic=0.0)))
part('leg_frame_a','leg_frame_a',(0,0,.256),.55)
part('leg_frame_b','leg_frame_b',(0,0,.256),.55)
part('support_ring','support_ring',(0,0,.522),.22)
part('tray_top','tray_top',(0,0,.5252),.65)
SCREWS={
 'ring_screw_left':((0,-.192,.5205),'leg_frame_b'),
 'ring_screw_right':((0,.192,.5205),'leg_frame_b'),
 'frame_screw_top':((0,0,.515),'leg_frame_a'),
 'frame_screw_bottom':((0,0,.050),'leg_frame_a'),
}
for name,(at,host) in SCREWS.items():
 part(name,'socket_screw',at,.009,(.53,.55,.55))
 scene.add(rss.screw(name+'_thread',name,host,pitch=.001,thread_len=.010,crack_torque=.25,thread_friction=.025,axis=(0,0,1)))
part('allen_key','allen_key',(-.17,-.33,.00264),.012,(.34,.36,.36))
# Open shipping carton on the floor, seen beyond the far-right bench edge.
scene.add(rss.slab(name='carton_bottom',half=(.14,.20,.006),at=(.31,-.99,-.46),color=(.38,.28,.17)))
for name,half,at in [('carton_back',(.006,.20,.16),(.456,-.99,-.3)),('carton_front',(.006,.20,.16),(.164,-.99,-.3)),('carton_side',(.14,.006,.16),(.31,-1.196,-.3))]:
 scene.add(rss.slab(name=name,half=half,at=at,color=(.59,.53,.42)))

# Real supports for the bench and the robot bases, separated from all free parts.
for x in [-.38,.38]:
 for y in [.22,-.98]:
  scene.add(rss.slab(name=f'bench_leg_{x}_{y}',half=(.023,.023,.36),at=(x,y,-.391),color=(.31,.32,.30)))
for i,y in enumerate([-.31,.31]):
 scene.add(rss.slab(name=f'robot_pedestal_{i}',half=(.055,.08,.375),at=(-.51,y,-.375),color=(.25,.27,.27)))
