# SPDX-License-Identifier: Apache-2.0
"""Xerox copier: load top paper into tray 3, with a modeled energy-saver circuit."""
from pathlib import Path
from dataclasses import replace
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from printer_device import EnergySaverPrinter
from task_logic import PAPER_NAMES, task_state
from paper_contact import PaperWithMeshSDFs

HERE = Path(__file__).resolve().parent
physics = replace(rss.GENERIC, coupling=rss.coupler('one_way', contact_forces=True, slide_feedback=True),
    collision=rss.CollisionSpec(full_surface_contact=True, force_sdf=True))
physics = physics.with_backend('*', rss.backend('vbd', iterations=8, rigid_body_contact_buffer_size=1024,
    rigid_body_particle_contact_buffer_size=2048, particle_self_contact_radius=.0005, particle_self_contact_margin=.0005))
scene = rss.Scene(cell='void', physics=physics, name='egoinfinity__Video_766a08c9787c',
    render=replace(LAB, scenery='', key_intensity=.04, ambient=(2.1,2.1,2.1)))
# Printer shell, four passive cassettes, hinged scanner feeder, two momentary buttons.
printer = scene.add(rss.articulated(name='printer', asset=str(HERE/'assets/copier_final.usda'),
    at=(0,0,0), entity='energy_saver_printer', self_collide=False,
    joints=tuple([rss.JointSpec(name='tray'+str(k), q=0, damping=8, friction=2,
                               target_ke=0, target_kd=0) for k in range(1,5)] + [
        rss.JointSpec(name='scanner_lid', q=0, damping=4, friction=2, target_ke=0,target_kd=0),
        rss.JointSpec(name='sleep_button_press',q=0,damping=.2,friction=0,target_ke=80,target_kd=.2),
        rss.JointSpec(name='confirm_sleep_press',q=0,damping=.2,friction=0,target_ke=80,target_kd=.2)])))
# Floor, cream wall, neighboring red-and-black finishing fixture.
scene.add(rss.slab(name='floor',half=(2,2,.012),at=(0,0,-.012),color=(.43,.44,.42),friction=.6,finish=Finish(roughness=.9,texture='room_concrete',uv_scale=(1.5,1.5))))
scene.add(rss.slab(name='back_wall',half=(2,.025,1.4),at=(0,.67,1.4),color=(.72,.66,.53),finish=Finish(roughness=.95)))
scene.add(rss.slab(name='right_cabinet',half=(.21,.30,.42),at=(.76,.22,.42),color=(.045,.045,.040)))
scene.add(rss.slab(name='cabinet_red_top',half=(.225,.313,.018),at=(.76,.22,.858),color=(.74,.105,.012)))
scene.add(rss.slab(name='cabinet_red_front',half=(.21,.012,.30),at=(.76,-.091,.40),color=(.70,.07,.008)))
scene.add(rss.slab(name='stapler_base',half=(.045,.075,.012),at=(.76,.27,.888),color=(.75,.10,.012)))
scene.add(rss.slab(name='stapler_arm',half=(.025,.07,.024),at=(.76,.28,.923),color=(.08,.055,.035)))

# Wall poster and machine identification are textured only on their own faces.
scene.add(rss.body(name='printing_poster',asset=rss.AssetSpec(path=str(HERE/'assets/poster_thick.obj'),
    texture=str(HERE/'assets/printing_poster.png')),at=(-.394,.643,1.553),
    quat=(.70710678,0,0,.70710678),static=True,mass=.01))
scene.add(rss.body(name='machine_id',asset=rss.AssetSpec(path=str(HERE/'assets/machine_id_thick.obj'),
    texture=str(HERE/'assets/machine_id.png')),at=(-.18,.032,1.105),
    quat=(.70710678,0,0,.70710678),static=True,mass=.01))

scene.add(rss.slab(name='poster_frame',half=(.124,.0004,.170),at=(-.394,.6442,1.553),color=(.81,.77,.65)))

# The neighboring copier is an untouched rigid fixture at the left edge.
scene.add(rss.slab(name='left_copier',half=(.22,.30,.44),at=(-.84,.22,.44),color=(.64,.64,.58)))
scene.add(rss.slab(name='left_copier_top',half=(.24,.32,.035),at=(-.84,.22,.915),color=(.81,.80,.74)))
for k in range(3):
    scene.add(rss.slab(name='left_copier_drawer_'+str(k),half=(.205,.010,.0015),at=(-.84,-.091,.20+k*.18),color=(.26,.27,.25),collide=False))

# Keep the starter's bimanual arm, on a separate support in front of the copier.
scene.add(rss.slab(name='robot_pedestal',half=(.47,.10,.025),at=(0,-.35,.655),color=(.18,.19,.19)))
for side,x in [('left',-.43),('right',.43)]:
    scene.add(rss.slab(name='robot_leg_'+side,half=(.04,.10,.315),at=(x,-.35,.315),color=(.18,.19,.19)))
scene.add(rss.robot('yam_bimanual',at=(0,-.35,.68,0,0,.70710678,.70710678)))
# The blank packet is four unpinned copy-paper membranes, never a static box.
# Four representative leaves stand for the thin stack visible in the video.
for k,name in enumerate(PAPER_NAMES):
    scene.add(rss.paper(name=name,entity='paper_with_mesh_sdfs',size=(.21,.297),cells=(10,14),
        at=(-.238,.065,1.172 + k*.0014),
        material=replace(rss.papers.PAPER,particle_radius=.0005),color=(.90,.85,.75),
        settle_frames=90,settle_substeps=16))
# The separate instruction sheet remains on top when the blank paper is picked up.
scene.add(rss.paper(name='instruction_sheet',entity='paper_with_mesh_sdfs',size=(.168,.210),cells=(8,10),
    at=(.005,.058,1.174),settle_frames=90,settle_substeps=16,
    color=(.89,.88,.82), finish=Finish(roughness=.95, texture=str(HERE/'assets/instruction_print_rotated.png'), uv_scale=(1/.210,1/.168))))
# Closed-cassette interior target, in floor/work-surface coordinates.
scene.add(rss.RegionSpec(name='tray3_interior',frame='',xy_ranges=(-.275,-.07,-.022,.45),z_range=(.121,.235)))
# The clip starts looking at the wall; task/side cameras expose the full geometry.
scene.add(rss.CameraSpec(name='first_frame',width=896,height=504,fov_y=51,
    eye=(.015,-.50,1.60),look_at=(.015,.67,1.43)))
scene.add(rss.CameraSpec(name='task',width=896,height=504,fov_y=58,
    eye=(.03,-1.30,1.68),look_at=(0,.18,.72)))
scene.add(rss.CameraSpec(name='side',width=896,height=504,fov_y=54,
    eye=(-1.75,-1.2,1.3),look_at=(0,.1,.66)))

