"""Hang-tag sorting and rubber-band bundling; dimensions in metres.
The thick paper slabs are homogenized stacks, not foam; all tags and bands are free.
"""
from dataclasses import replace
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.paper import CARDBOARD
from robosimstudio_materials.rod.band import band, RUBBER

host = rss.backend('superdex', substeps=2, feedback='off')
physics = rss.GENERIC.with_backend('rod', host).with_backend('*', rss.backend('vbd', iterations=20))
scene = rss.Scene(cell='void', name='tag_bundling', physics=physics,
                  render=replace(LAB, scenery='', key_intensity=1.4, ambient=(1.1,1.1,1.1)))
scene.add(rss.robot('yam_bimanual', at=(-0.52,0,0.75)))
scene.add(rss.slab(name='work_table', half=(.36,.43,.020), at=(0,0,.730),
                   color=(.40,.025,.037), friction=.55, finish=Finish(roughness=.38)))
scene.add(rss.slab(name='robot_mount', half=(.14,.43,.025), at=(-.51,0,.725),color=(.16,.16,.17)))
# Legs touch the underside and floor, without entering either.
for i,(x,y) in enumerate([(-.29,-.36),(-.29,.36),(.29,-.36),(.29,.36)]):
    scene.add(rss.slab(name=f'table_leg_{i+1}',half=(.022,.022,.355),at=(x,y,.355),color=(.34,.32,.29)))
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=61,
                        eye=(-.30,0,1.40),look_at=(.035,0,.75),up=(1,0,0)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=47,
                        eye=(-.72,-.85,1.25),look_at=(0,0,.78)))

PAPER_STACK = replace(CARDBOARD, shell='slab', thickness=.014, areal_density=7.0,
                      core_shear_modulus=2.e5, core_lame_lambda=3.e5,
                      particle_radius=.0005, friction=.45, zero_rest_angle=False)
TAG = replace(CARDBOARD, particle_radius=.0005, thickness=.0005)
BAND = replace(RUBBER, cord_radius=.0008, young_modulus=1.5e6)
FREE_OBJECTS=[]

def stack(name,x,y):
    scene.add(rss.paper(name=name,size=(.105,.060),cells=(10,6),
              at=(x-.0525,y-.030,.758),material=PAPER_STACK,
              color=(.94,.94,.91),settle_frames=180,settle_substeps=16))
    FREE_OBJECTS.append(name)

# The eight previously completed bundles, with 12 mm between neighboring stacks.
for row,x in enumerate([.10,.225]):
    for col,y in enumerate([-.087,-.159,-.231,-.303]):
        stack(f'array_{row+1}_{col+1}',x,y)

stack('stack_first',-.095,-.005)
stack('stack_second',-.075,.165)
for i,y in enumerate([-.20,-.28],1):
    # band rule (2026-11-13): a closed loop at the stack's cross-section perimeter (60 x 14 mm) + 1.5 mm clearance each
    # side, no stretch in the inextensible Isaac capsule chain: circumference 2*(.063+.017) m
    scene.add(band(name=f'rubber_band_{i}',diameter=2*(.060+.003+.014+.003)/math.pi,at=(-.17,y,.750),
                   material=BAND,segments=32,color=(.64,.40,.12),
                   allow_grasp_latch=False,filter_fingertip_scenery=False))
    FREE_OBJECTS.append(f'rubber_band_{i}')
# Destination footprints are virtual regions, not extra physical fixtures.
scene.add(rss.RegionSpec(name='destination_first',frame='',xy_ranges=(-.065,-.12,.045,-.054),z_range=(.748,.79)))
scene.add(rss.RegionSpec(name='destination_second',frame='',xy_ranges=(-.065,-.20,.045,-.134),z_range=(.748,.79)))

for i in range(4):
    for j in range(3):
        n=f'loose_tag_{i}_{j}'
        scene.add(rss.paper(name=n,size=(.065,.045),cells=(6,4),
            at=(.03+i*.072,.065+j*.064,.751),material=TAG,
            color=(.94,.94,.91),settle_frames=180,settle_substeps=16))
        FREE_OBJECTS.append(n)
# Distant packing panels are fixtures; the visible wrinkled bags are omitted.
scene.add(rss.slab(name='back_packing_panel',half=(.012,.43,.13),at=(.375,0,.88),color=(.38,.035,.025)))
scene.add(rss.slab(name='left_packing_panel',half=(.36,.012,.14),at=(0,.445,.89),color=(.73,.70,.64)))
scene.add(rss.slab(name='right_packing_panel',half=(.36,.012,.14),at=(0,-.445,.89),color=(.75,.74,.68)))
