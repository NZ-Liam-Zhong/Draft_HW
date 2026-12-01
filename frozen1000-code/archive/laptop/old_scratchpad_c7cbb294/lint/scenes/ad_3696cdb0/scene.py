"""Protective-film peeling and hangtag sorting, initial state of the egocentric clip.
All coordinates in metres relative to bench top; no routine or driven props.
"""
from dataclasses import replace
import os

# The first RTX initialization exceeded 30 minutes in this unattended session.
# Keep subsequent live comparisons responsive; physics remains native VBD.
os.environ["ROBOSIMSTUDIO_RENDERER"] = "tiled"
import math
import robosimstudio as rss
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB

physics = replace(rss.TAPE_60HZ.with_backend("*", rss.backend("vbd", rigid_compliant_alm=True, rigid_body_contact_buffer_size=256, rigid_body_particle_contact_buffer_size=8192, particle_self_contact_radius=0.0006, particle_self_contact_margin=0.0008)),
    collision=rss.CollisionSpec(full_surface_contact=True, soft_contact_margin=0.001),
    coupling=rss.TAPE_60HZ.coupling)
scene = rss.Scene(cell="bench_075", name="egoinfinity__raw_3696cdb0f993", physics=physics,
                  render=replace(LAB, scenery="", key_intensity=1.35, ambient=(0.7,0.7,0.7)))
scene.add(rss.robot("yam_bimanual", at=(-0.48,0,0)))
# Continuous black rubber-covered worktop. Top is 10 mm above the cell surface.
scene.add(rss.slab(name="worktop", half=(0.40,0.52,0.012), at=(0,0,-0.002),
                   color=(0.035,0.043,0.047), friction=0.55, finish=Finish(roughness=0.48, texture="assets/worktop_diamonds.png", uv_scale=(7,7))))
TOP=0.010
scene.add(rss.slab(name="robot_mount", half=(0.11,0.40,0.065), at=(-0.52,0,-0.065), color=(0.16,0.17,0.18)))
FREE=[]
PAPERS=[]
FILMS=[]
def yaw(a): return (0,0,math.sin(a/2),math.cos(a/2))
# Tags are sufficiently stiff PET cards; protective layers are actual adhesive membranes.
film_mat=replace(rss.tapes.PAPER_LABEL, edge_ke=0.005, particle_radius=0.0005,
                 areal_density=0.055, friction=0.22, thickness=0.00006)
for i,(x,y,a) in enumerate([(0.0,0.02,0.10),(-0.15,0.02,-0.18),(-0.05,-0.09,0.14)],1):
    name=f"clear_tag_{i}"
    scene.add(rss.box(name=name, half=(0.058,0.026,0.0007), at=(x,y,TOP+0.0007),
                       quat=yaw(a), mass=0.004, friction=0.4, color=(0.76,0.86,0.9),
                       finish=Finish(roughness=0.13,opacity=0.22,ior=1.49)))
    FREE.append(name)
    # Film lies on the box's upper face; no oversized rigid grasp tab.
    dx,dy=-0.054,-0.023
    c,s=math.cos(a),math.sin(a)
    name=f"protective_film_{i}"
    scene.add(rss.tape(name=name,on=f"clear_tag_{i}",size=(0.108,0.046),cells=(12,5),
                       at=(x+c*dx-s*dy,y+s*dx+c*dy,TOP+0.0014+0.0005),quat=yaw(a),
                       material=film_mat,tab=0,dry=0.008,settle_frames=0,
                       color=(0.86,0.94,0.98),finish=Finish(roughness=0.12,opacity=0.16)))
    FREE.append(name); FILMS.append(name)
card_mat=replace(rss.papers.CARDBOARD, particle_radius=0.0006, areal_density=0.3, edge_ke=15.0)
# Representative layers: each is freely deformable cardstock, never fixed.
for j,y in enumerate([0.25,0.15,0.055,-0.05,-0.17]):
    name=f"hangtag_stack_{j+1}"
    scene.add(rss.paper(name=name,size=(0.14,0.075),cells=(14,7),
                        at=(0.075,y-0.0375,TOP+0.0006), material=card_mat,
                        settle_frames=0,color=(0.94,0.95,0.92),
                        finish=Finish(roughness=0.83,texture="assets/hangtag_print_landscape.png",uv_scale=(1/0.14,1/0.075))))
    FREE.append(name); PAPERS.append(name)
scene.add(rss.CameraSpec(name="ego",width=1920,height=1080,fov_y=62,
                         eye=(0.48,-0.037,1.40),look_at=(0.67,-0.012,0.76)))

from environment import add_surround
add_surround(scene)

from paper_inventory import add_paper_inventory
add_paper_inventory(scene, card_mat, TOP, FREE, PAPERS)

from cords import add_cords
CORDS=add_cords(scene, TOP, FREE)

# A second viewpoint makes support heights and the free paper layers inspectable.
scene.add(rss.CameraSpec(name="side",width=1280,height=720,fov_y=65,
                         eye=(0.35,-0.48,1.12),look_at=(0.67,0.03,0.765)))
