"""Rubber-band packaging: free flexible bags, closed elastic loops, and live press seals."""
from dataclasses import replace
from pathlib import Path
import math
import robosimstudio as rss
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.bag import CANVAS
from robosimstudio_materials.rod.band import band, RUBBER
import packing_bags  # registers the shaped rss.bag shell

host = rss.backend("superdex", substeps=2, feedback_dv_max=20.0,
)
physics = rss.SEAL_500HZ
for kind in ("soft", "cloth", "bag", "rod"):
    physics = physics.with_backend(kind, host)
scene = rss.Scene(cell="bench_075", name="rubber_band_packaging", physics=physics,
    render=replace(LAB, scenery="", key_intensity=2.8, ambient=(1.7,1.7,1.7)))
scene.add(rss.CameraSpec(name="ego", width=1280, height=720, fov_y=55,
        eye=(0.22,-0.05,1.30), look_at=(0.65,-0.01,0.86)))
scene.add(rss.robot("yam_bimanual"))
white = (0.87,0.86,0.81)
scene.add(rss.slab(name="worktop", half=(0.2975,0.65,0.003), at=(0,0,0.003), color=(0.71,0.69,0.60)))

def tray(name, x, y, hx, hy, height):
    scene.add(rss.slab(name=name, half=(hx,hy,0.006), at=(x,y,0.012), color=white))
    for side, yy in (("left",y+hy-0.004),("right",y-hy+0.004)):
        scene.add(rss.slab(name=name+"_"+side, half=(hx,0.004,height/2), at=(x,yy,0.018+height/2), color=white))
    for side, xx in (("back",x+hx-0.004),("front",x-hx+0.004)):
        scene.add(rss.slab(name=name+"_"+side, half=(0.004,hy-0.008,height/2), at=(xx,y,0.018+height/2), color=white))
tray("left_bin",0.015,0.285,0.225,0.185,0.075)
tray("middle_bin",0.015,-0.11,0.225,0.185,0.075)
tray("right_tray",0.015,-0.485,0.22,0.15,0.015)

film = replace(CANVAS, thickness=0.00025, areal_density=0.23, shell_young=2.0e7,
               particle_radius=0.0015, friction=0.55)
clear = Finish(roughness=0.07, opacity=0.035, ior=1.08)
free_names=[]
bag_names=[]
def pouch(name, x, y):
    scene.add(rss.bag(name=name, entity="packing_bag", size=(0.12,0.10), cells=(16,12),
        at=(x,y,0.0196), lip=0.0075, lip_angle=0.35,
        material=film, color=(0.98,0.98,0.98), opacity=0.035, finish=clear,
        mass_damping=2.0, settle_frames=50))
    free_names.append(name)
    bag_names.append(name)

pouch("bag_initial",-0.125,-0.11)
pouch("bag_empty_1",-0.105,-0.485)
pouch("bag_empty_2",0.085,-0.485)
scene.add(rss.seal("seal_initial","bag_initial",break_force=13.7,points=3,state="open"))  # fg1 2026-11-15 sourced seal: zip inner opening 6.178 N/15mm (BB/T 0014-2011, scratch/f7c/seals/seals.json source) x mouth .10 m / 3 points; was 1.5
scene.add(rss.seal("seal_1","bag_empty_1",break_force=13.7,points=3,state="open"))  # fg1 2026-11-15 sourced seal: zip inner opening 6.178 N/15mm (BB/T 0014-2011, scratch/f7c/seals/seals.json source) x mouth .10 m / 3 points; was 1.5
scene.add(rss.seal("seal_2","bag_empty_2",break_force=13.7,points=3,state="open"))  # fg1 2026-11-15 sourced seal: zip inner opening 6.178 N/15mm (BB/T 0014-2011, scratch/f7c/seals/seals.json source) x mouth .10 m / 3 points; was 1.5

colors=[(0.72,0.06,0.26),(0.04,0.08,0.55),(0.92,0.61,0.025),(0.04,0.025,0.04),(0.76,0.19,0.44),(0.5,0.025,0.08)]
rubber=replace(RUBBER,cord_radius=0.0012,young_modulus=1.5e6)
def loop(name,x,y,z,diameter=0.031,idx=0):
    scene.add(band(name=name,diameter=diameter,at=(x,y,z),segments=(12 if name.startswith("source_band_") else 20),material=rubber,
        color=colors[idx%len(colors)],contact_gap=0.0005,self_contact=True,allow_grasp_latch=False,filter_fingertip_scenery=False))
    free_names.append(name)

for i,(dx,dy) in enumerate(((-0.022,-0.022),(-0.022,0.022),(0.012,-0.022),(0.012,0.022))):
    loop(f"initial_band_{i}",-0.125+dx,-0.11+dy,0.0227,0.026,i)
for row in range(4):
    for col in range(7):
        loop(f"source_band_{row*7+col:02d}",-0.022+row*0.06,-0.263+col*0.051,0.018,0.037,row*7+col)
# Three supported layers, with a 2 mm clear vertical gap at spawn.
# Existing source names are preserved; the additional loops remain fully dynamic.
import numpy as np

for layer in range(1,4):
    for row in range(4):
        for col in range(7):
            idx=layer*28+row*7+col
            x=-0.022+row*0.06
            y=-0.263+col*0.051
            diameter=0.037
            loop(f"source_band_{idx:02d}",x,y,0.018+layer*0.0044,diameter,idx)
for j,(x,y) in enumerate(((-0.125,0.195),(0.02,0.195),(0.155,0.195),(-0.125,0.37),(0.02,0.37),(0.155,0.37))):
    pouch(f"packed_{j}",x,y)
    for i,(dx,dy) in enumerate(((-0.022,-0.022),(-0.022,0.022),(0.012,-0.022),(0.012,0.022))):
        loop(f"packed_{j}_band_{i}",x+dx,y+dy,0.0227,0.026,j+i)

# The pale blue panel wall and cardboard stacks visible around the workbench.
scene.add(rss.slab(name="back_wall",half=(0.012,1.2,0.7),at=(0.34,0,0.7),color=(0.62,0.70,0.73)))
for y in (-0.7,-0.25,0.2,0.65):
    scene.add(rss.slab(name=f"wall_seam_{y}",half=(0.0008,0.001,0.7),at=(0.327,y,0.7),color=(0.30,0.36,0.37)))
scene.add(rss.slab(name="left_carton",half=(0.26,0.12,0.43),at=(0.03,0.80,0.43),color=(0.36,0.23,0.105)))
scene.add(rss.slab(name="right_carton",half=(0.25,0.12,0.40),at=(0.05,-0.82,0.40),color=(0.36,0.23,0.105)))

# Narrow pedestals support the original robot mounts and clear the bench by 5 mm.
for side,y in (("left",0.31),("right",-0.31)):
    scene.add(rss.slab(name="robot_pedestal_"+side,half=(0.044,0.073,0.386),
        at=(-0.3475,y,-0.364),color=(0.14,0.15,0.16)))
scene.add(rss.body(name="timer",asset=rss.AssetSpec(path=str(Path(__file__).resolve().parent / "assets/timer.glb"),approximate="bounding_box"),
    at=(-0.258,-0.56,0.016),mass=0.07,friction=0.5))
free_names.append("timer")
