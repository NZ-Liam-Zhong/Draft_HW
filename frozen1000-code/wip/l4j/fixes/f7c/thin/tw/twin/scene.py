"""Mailer packing bench at clip start. +x away from operator, +y to their left.
All cartons and mailers are dynamic. No task motion or attachments.
"""
from dataclasses import replace
import math
from pathlib import Path
HERE = Path(__file__).resolve().parent
import robosimstudio as rss
from robosimstudio.scene import register_cell
from robosimstudio.specs.cell import CellSpec
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.bag import CANVAS
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio.specs.asset import AssetSpec, RegionSpec
import mailer_geometry
import cover_geometry


def yaw(degrees):
    a = math.radians(degrees) / 2
    return (0.0, 0.0, math.sin(a), math.cos(a))


from robosimstudio.specs.arrangement import backend
native_rigid = backend("mujoco", use_mujoco_cpu=True,
                       use_mujoco_contacts=True, enable_multiccd=True,
                       nconmax=2048, njmax=2048, jacobian="sparse",
                       iterations=30, ls_iterations=20, cone="elliptic", impratio=10.)
shell_backend = backend("superdex", substeps=2, feedback_dv_max=.25, feedback_alpha=.2)
physics = rss.BAG_60HZ.with_(substeps=10, use_cuda_graph=False).with_backend(
    "articulated", native_rigid).with_backend("rigid", native_rigid).with_backend(
    "cloth", shell_backend).with_backend("bag", shell_backend).with_backend("soft", shell_backend)

register_cell(CellSpec(name="packing_bench", center=(0.0, 0.0, 0.0),
                       surface_z=0.75, half=(0.42, 0.72, 0.0)))
scene = rss.Scene(
    cell="packing_bench", name="egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382",
    physics=physics,
    render=replace(LAB, scenery="", key_intensity=1.35, ambient=(1.0, 1.0, 1.0)),
)
scene.add(rss.CameraSpec(name="ego", width=1280, height=720, fov_y=73,
                         eye=(-0.48, -0.025, 1.43), look_at=(-0.16, 0.0, 0.75)))
scene.add(rss.robot("yam_bimanual", at=(-0.69, 0.0, 0.022)))
scene.add(rss.slab(name="tabletop", half=(0.42, 0.72, 0.022),
                   at=(0, 0, -0.022), color=(0.035, 0.63, 0.045), friction=0.65))
scene.add(rss.slab(name="robot_mount", half=(0.12, 0.43, 0.04),
                   at=(-0.705, 0, -0.04), color=(0.14, 0.15, 0.16)))

# Two-sided, three-seam bag shell. Contact skin is thicker than actual film.
film = replace(CANVAS, thickness=0.0005, areal_density=0.12,
               shell_young=2.0e7, particle_radius=0.004, friction=0.55)
bag_names = []
for i in range(7):
    name = f"mailer_{i+1:02d}"
    bag_names.append(name)
    scene.add(rss.bag(name=name, size=(0.29, 0.245), cells=(14, 12),
                      at=(-0.18, 0.41, 0.010 + i*0.016), quat=yaw(-30),
                      lip=0.035, lip_angle=0.0, material=film,
                      mass_damping=15.0, settle_frames=0,
                      color=(0.012, 0.016, 0.020), finish=Finish(roughness=0.30, roughness_texture="assets/film_roughness.png")))

# Twenty-eight rigid retail cartons, four per mailer. Supported tiers substitute
# for the reference pile's precarious crossed edges.
box_names = []
for i in range(28):
    pile, layer = divmod(i, 4)
    col, row = pile % 3, pile // 3
    name = f"carton_{i+1:02d}"
    box_names.append(name)
    scene.add(rss.box(name=name, half=(0.018, 0.119, 0.009),
                     at=(0.29 + row*0.047, (col-1)*0.285,
                         0.009 + layer*0.0185),
                     quat=yaw((col-1)*5), mass=0.055, friction=0.65, ke=6.e4, kd=500.,
                     color=(0.61+0.025*(i%3), 0.44+0.02*(i%3), 0.25),
                     finish=Finish(roughness=0.9, texture="assets/carton_print.png", uv_scale=(4.2, 28.0))))
# Pre-existing parcels on the right: each is a deformable bag around a free
# rigid cardboard payload. They do not count towards the seven new parcels.
# film agent 2026-11-15 (pkg6 film-material deploy): the packed parcels are the same black poly mailers as mailer_01..07,
# so they use the same mailer film. Was thickness 1 mm at 200 MPa (a stiff board, f7c 2026-11-14T20:00Z; real mailer film ~0.06-0.1 mm).
packed_film = film
existing_bag_names = []
payload_names = []
for i in range(7):
    bag_name = f"existing_parcel_{i+1:02d}"
    payload_name = f"existing_payload_{i+1:02d}"
    existing_bag_names.append(bag_name)
    payload_names.append(payload_name)
    cx, cy, z = -.065, -.565, .018 + i*.033
    scene.add(rss.box(name=payload_name, half=(.116, .078, .0075),
                      at=(cx, cy, z), mass=.22, friction=.6, ke=6.e4, kd=500.,
                      color=(.49, .35, .21)))
    scene.add(rss.bag(name=bag_name, entity="filled_mailer", size=(.29, .245),
                      cells=(20, 16), at=(cx, cy, z),
                      lip=.025, lip_angle=0., material=packed_film, mass_damping=15.,
                      settle_frames=0, color=(.012, .016, .020),
                      finish=Finish(roughness=.3, roughness_texture="assets/film_roughness.png")))

# The fitted green cover is cloth. It is entirely free and rests on the bench.
cover_material = ClothMaterialSpec(shell="membrane", thickness=.0007,
    shell_young=1.e6, shell_poisson=.3, areal_density=.24,
    particle_radius=.0015, friction=.65)
scene.add(rss.sheet(name="green_cover", entity="packing_cover", mesh="mesh",
    asset=AssetSpec(path=str(HERE / "assets/fitted_cover.obj")), at=(0,0,0),
    material=cover_material, settle_frames=140, settle_substeps=10,
    color=(.04,.68,.055), finish=Finish(roughness=.9, texture="assets/green_weave.png")))

# Fixtures, table frame, and the small storeroom around the work surface.
for x in (-.34,.34):
    for y in (-.65,.65):
        scene.add(rss.slab(name=f"table_leg_{x}_{y}", half=(.018,.018,.353),
            at=(x,y,-.397), color=(.075,.078,.071), finish=Finish(roughness=.6)))
for y in (-.34,.34):
    scene.add(rss.slab(name=f"mount_leg_{y}", half=(.025,.025,.335),
        at=(-.705,y,-.415), color=(.13,.14,.14)))

# Large open shipping carton in the rear-left; its four walls are separate
# static rigid cardboard panels because this carton is never moved in the clip.
crate_x, crate_y = .24, .57
crate_color=(.49,.345,.18)
scene.add(rss.slab(name="shipping_carton_floor", half=(.145,.145,.004),
    at=(crate_x,crate_y,.009), color=crate_color))
for side, dx, dy, half in [
    ("front",-.149,0,(.004,.153,.125)),
    ("rear",.149,0,(.004,.153,.125)),
    ("left",0,.149,(.145,.004,.125)),
    ("right",0,-.149,(.145,.004,.125)),
]:
    scene.add(rss.slab(name="shipping_carton_"+side, half=half,
        at=(crate_x+dx,crate_y+dy,.138), color=crate_color,
        finish=Finish(roughness=.95, texture="assets/shipping_print.png", uv_scale=(3.3,3.3))))
scene.add(rss.slab(name="shipping_label", half=(.0004,.058,.034),
    at=(crate_x-.1535,crate_y,.095), color=(.85,.88,.8), collide=False,
    finish=Finish(roughness=.9, texture="assets/shipping_label.png", uv_scale=(8.5,14.7))))

# White packing hook visible between the large carton and the retail boxes.
# This fixture is not touched in this clip.
for j, (x,y) in enumerate([(.155,.37),(.17,.37),(.182,.355),(.17,.34),(.155,.34)]):
    scene.add(rss.slab(name=f"packing_hook_{j}", half=(.009,.006,.003),
        at=(x,y,.008), color=(.88,.89,.79), finish=Finish(roughness=.45)))

scene.add(rss.slab(name="floor", half=(2.5,2.5,.012), at=(0,0,-.762),
    color=(.47,.39,.28), finish=Finish(roughness=.95)))
scene.add(rss.slab(name="rear_wall", half=(.025,2.,1.3), at=(.8,0,.55),
    color=(.65,.70,.69), finish=Finish(roughness=1.)))
scene.add(rss.slab(name="left_wall", half=(1.0,.025,1.3), at=(0,1.2,.55),
    color=(.56,.59,.57), finish=Finish(roughness=1.)))
scene.add(rss.slab(name="wall_baseboard", half=(.028,2.,.035), at=(.765,0,-.70),
    color=(.4,.41,.38)))
scene.add(rss.RegionSpec(name="finished_stack_region", frame="", xy_ranges=(-.25,-.71,.15,-.40), z_range=(.0,.65)))
scene.add(rss.RegionSpec(name="packing_region", frame="", xy_ranges=(-.28,-.25,.10,.24), z_range=(0.,.25)))
free_names = bag_names + box_names + existing_bag_names + payload_names + ["green_cover"]

