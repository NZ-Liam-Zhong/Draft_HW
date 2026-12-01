# SPDX-License-Identifier: Apache-2.0
"""Adhesive-dot carton labeling station, at the start of the 55–75 s segment.
All positions are metres. The void cell makes them world coordinates;
the carbon work surface is at z=0.750 m. No motion is scripted.
"""
from pathlib import Path
from dataclasses import replace
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
import camera_render

ASSETS = Path(__file__).parent / 'assets'
SURFACE = 0.750
scene = rss.Scene(cell='void', name='adhesive_dot_cartons', physics=replace(rss.TAPE_60HZ.with_backend('*', rss.backend('vbd',
        iterations=8,rigid_body_contact_buffer_size=512,rigid_compliant_alm=True,
        particle_self_contact_radius=.0004,particle_self_contact_margin=.0008)),
        collision=replace(rss.TAPE_60HZ.collision,soft_contact_margin=.001,
                          rigid_gap=.0001,contact_ke=5e4,contact_kd=200.)),
                  render=replace(LAB, scenery='', key_intensity=1.05,
                                 ambient=(0.45,0.45,0.45), quality='preview'))
# The human's working side, looking forward across the bench.
scene.add(rss.robot('yam_bimanual', at=(0,-0.49,SURFACE+0.002,0,0,math.sin(math.pi/4),math.cos(math.pi/4))))

# Surfaces and fixtures: no stacked colliders or table / robot intersections.
scene.add(rss.slab(name='workbench', half=(0.65,0.65,0.025), at=(0,0,SURFACE-0.025),
                   color=(0.08,0.095,0.10), friction=0.65,
                   finish=Finish(texture=str(ASSETS/'carbon_twill.png'),uv_scale=(12,12),roughness=0.60)))
for i,(x,y) in enumerate([(-.56,-.55),(.56,-.55),(-.56,.55),(.56,.55)]):
    scene.add(rss.slab(name=f'bench_leg_{i}',half=(.025,.025,.35),at=(x,y,.35),color=(.035,.04,.045)))

# iPhone calibration from ref/camera.json. No camera extrinsics were supplied.
phone = rss.CameraSpec(name='phone',width=1920,height=1080,
    fx=1298.4373779296875,fy=973.8280639648438,cx=960.,cy=540.,fov_y=58.017842852,
    eye=(0,-.081,1.250),look_at=(0,0,SURFACE),up=(0,1,0))
scene.add(phone)
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=43,
    eye=(.90,-.88,1.22),look_at=(0,0,.77)))

# Place the box top centres by intersecting calibrated first-frame rays with
# the assumed box top height, then keep each box a freely movable rigid body.
def on_plane(u,v,z):
    m=phone.world_matrix
    ray=m[:3,:3] @ np.array([(u-960)/phone.fx,(v-540)/phone.fy,1.])
    eye=np.array(phone.eye)
    p=eye+ray*((z-eye[2])/ray[2])
    return tuple(float(x) for x in p)

carton_specs = [
    ('carton_back_left',420,22,90,'blank'),
    ('carton_graphic',535,111,14,'graphic'),
    ('carton_back',740,59,-7,'blank'),
    ('carton_diagonal',397,193,-36,'blank'),
    ('carton_front_left',535,262,0,'blank'),
    ('carton_target',683,210,-7,'label'),
    ('carton_lower_left',518,407,4,'blank'),
    ('carton_spare',665,430,-5,'label'),
]
FREE_CARTONS=[]
for name,u,v,deg,variant in carton_specs:
    yaw=math.radians(deg)
    # The printed narrow side is uppermost on this carton. All its motion is
    # rigid-body contact; the 90-degree pitch is only its initial orientation.
    pitch=math.pi/2 if name=='carton_graphic' else 0.
    height=.046 if pitch else (.032 if variant=='label' else .024)
    bottom=SURFACE+.0018
    p=on_plane(u,v,bottom+height)
    quat=(-math.sin(yaw/2)*math.sin(pitch/2),
          math.cos(yaw/2)*math.sin(pitch/2),
          math.sin(yaw/2)*math.cos(pitch/2),
          math.cos(yaw/2)*math.cos(pitch/2))
    mesh='carton_label_long.obj' if variant=='label' else f'carton_{variant}.obj'
    texture='carton_graphic_side.png' if name=='carton_graphic' else f'carton_{variant}.png'
    scene.add(rss.body(name=name,
        asset=rss.AssetSpec(path=str(ASSETS/mesh),texture=str(ASSETS/texture)),
        at=(p[0],p[1],bottom+height/2),quat=quat,
        collider='aabb',mass=.035,friction=.65,contact_gap=.0001,
        finish=Finish(roughness=.79,texture=str(ASSETS/texture))))
    FREE_CARTONS.append(name)

# The printed paper and clear polymer backing are genuinely deformable and
# wholly supported by the bench. No particles are pinned or held by a body.
poster_material = replace(rss.papers.PAPER, particle_radius=.00025,
                          edge_ke=15.,friction=.6,contact_ke=5e4,contact_kd=.1)
poster = scene.add(rss.paper(name='portrait_sheet',size=(.565,.540),cells=(32,30),
    at=(-.275,-.235,SURFACE+.0003),material=poster_material,
    color=(1.,1.,1.),settle_frames=60,settle_substeps=16,
    finish=Finish(texture=str(ASSETS/'portrait_render.png'),uv_scale=(1/.565,1/.540),roughness=.72)))
film_material = replace(rss.materials.TAPE_MATERIAL,areal_density=.10,
    thickness=.0001,particle_radius=.00025,tri_ke=3e3,tri_ka=3e3,
    edge_ke=.5,zero_rest_angle=False,friction=.45,contact_ke=5e4,contact_kd=.1)
release_film = scene.add(rss.ClothSpec(name='release_film',mesh='mesh',
    asset=rss.AssetSpec(path=str(ASSETS/'release_film.obj')),
    pose=(-.315,-.270,SURFACE+.0009),material=film_material,
    settle_frames=60,settle_substeps=16,color=(.87,.94,.97),opacity=.12,
    finish=Finish(roughness=.12,opacity=.10,ior=1.47,
                  roughness_texture=str(ASSETS/'film_roughness.png'),uv_scale=(3.,2.))))
# White adhesive dot: the initial hand-occluded dot is laid on its backing
# rather than suspended where the omitted human fingers would have held it.
from round_dot import round_dot
label_material=replace(rss.tapes.LABEL,particle_radius=.00025,
    areal_density=.14,edge_ke=.02,friction=.45,contact_ke=5e4,contact_kd=.1)
dot_position=on_plane(1010,420,SURFACE+.0015)
scene.add(round_dot(name='adhesive_dot',at=dot_position,radius=.008,
    material=label_material,color=(.94,.96,.95),settle_frames=60,settle_substeps=16,
    finish=Finish(roughness=.60)))
scene.add(round_dot(name='spare_dot',at=on_plane(850,430,SURFACE+.0015),radius=.008,
    material=label_material,color=(.94,.96,.95),settle_frames=60,settle_substeps=16,
    finish=Finish(roughness=.60)))
FREE_OBJECTS=FREE_CARTONS+['portrait_sheet','release_film','adhesive_dot','spare_dot']

# A named, invisible evaluation region, attached to the actual workbench frame.
scene.add(rss.RegionSpec(name='processed_cartons',frame='workbench',
    xy_ranges=(.060,.080,.300,.290),z_range=(.025,.105)))

# Built by the live page's import of this file, never by an external script.
sim = scene.build(control_mode='joint_position')
camera_render.configure_camera_render(sim)
