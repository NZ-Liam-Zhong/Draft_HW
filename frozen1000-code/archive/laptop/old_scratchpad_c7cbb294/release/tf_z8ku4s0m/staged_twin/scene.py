"""Packaging kit assembly bench; first-frame reconstruction, no scripted action."""
from dataclasses import replace
from pathlib import Path
import json
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.bag import CANVAS

ROOT = Path(__file__).resolve().parent
rss.register_cell(rss.CellSpec(name='packaging_bench', surface_z=.75,
    center=(0.,0.,0.), half=(.76,.40,.025),
    statics=(rss.slab(name='worktable', half=(.76,.40,.025), at=(0,0,.725),
                      color=(.78,.75,.67)),)))
scene = rss.Scene(cell='packaging_bench', physics=rss.BAG_60HZ,
    name='blue_pouch_packaging',
    render=replace(LAB, scenery='', key_intensity=1.5, ambient=(1.35,1.35,1.35)))
# Keep the starter embodiment, rotated so both arms approach from the operator's side.
robot = scene.add(rss.robot('yam_bimanual', at=(0,-.48,0.,0,0,math.sqrt(.5),math.sqrt(.5))))
scene.add(rss.slab(name='robot_mount', half=(.43,.095,.025), at=(0,-.51,-.025), color=(.25,.27,.28)))

# Polymer film modeled by the shipped self-colliding bag shell, unpinned and free.
FILM = replace(CANVAS, thickness=.0004, areal_density=.14, shell_young=2.e6,
               particle_radius=.0015, friction=.75)
SMALL_FILM=replace(FILM, thickness=.00035, particle_radius=.0008, areal_density=.16)
free_names=[]

def pouch(name,x,y,z=.004,angle=0,size=(.16,.085),color=(.72,.76,.96),printed=True,cells=(12,8)):
    q=(0,0,math.sin(angle/2),math.cos(angle/2))
    tex=Finish(roughness=.28,texture=str(ROOT/'assets/blue_pouch.png'),uv_scale=(1/size[0],1/size[1])) if printed else Finish(roughness=.28)
    ref=scene.add(rss.bag(name=name,size=size,cells=cells,at=(x,y,z),quat=q,
        lip=.008,lip_angle=.1,material=FILM,color=color,finish=tex,
        settle_frames=100,mass_damping=12))
    free_names.append(name)
    return ref

# Main empty pouch is next to the loose supply pile, mouth facing the operator.
# fixer1ah (coordinator-approved 2026-11-14, resolution increase only): the task pouch's film is meshed at (24,16) cells
# (6.7 x 5.3 mm) instead of (12,8) (13.3 x 10.6 mm). At 12x8 the film particles are farther apart than the 12 mm wide nail
# files are wide, so the film settles between particles around a file (L1: both files end above all pouch film). Same size,
# material, lip, seal and settle; the other pouches are unchanged.
blue_pouch = pouch('blue_pouch',.052,.055,angle=-math.pi/2,cells=(24,16))
scene.add(rss.seal('blue_pouch_seal', 'blue_pouch', break_force=2.0, points=3, state='open'))
# Blue pouches already sorted along the tray's left side, with separated layers.
for i in range(4):
    pouch(f'tray_pouch_{i+1:02}',.175,.042+i*.042,.020+i*.007,angle=-math.pi/2)
pouch('tray_pouch_05',.305,.21,.018,angle=-math.pi/2)
for i in range(3):
    pouch(f'spare_pouch_{i+1:02}',.038,.20+i*.022,.004+i*.006,angle=-math.pi/2)

# Thin bag envelopes for individually sealed white cotton pads.
sachets=[]
rng=np.random.default_rng(13)
layout=json.load(open(ROOT/'assets/layout.json'))
for i,(x,y,a) in enumerate(layout['sachets'],1):
    name='cotton_sachet' if i==1 else f'cotton_sachet_{i:02}'
    ref=scene.add(rss.bag(name=name,size=(.054,.052),cells=(5,5),at=(x,y,.003),
        quat=(0,0,math.sin(a/2),math.cos(a/2)),lip=0,lip_angle=0,
        material=SMALL_FILM,color=(1,1,1),
        finish=Finish(roughness=.47,texture=str(ROOT/'assets/sachet.png'),uv_scale=(1/.054,1/.052)),
        settle_frames=100,mass_damping=12))
    free_names.append(name); sachets.append(ref)

# The small oblong nail files/spatulas are semi-rigid plastic; all are free bodies.
for i,(x,y,a) in enumerate(layout['files'],1):
    name='blue_file' if i==1 else f'file_{i:02}'
    color=(.015,.16,.60) if i%3==1 else (.96,.015,.37)
    scene.add(rss.body(name=name,asset=str(ROOT/'assets/nail_file.obj'),collider='aabb',at=(x,y,.003),
        quat=(0,0,math.sin(a/2),math.cos(a/2)),mass=.004,friction=.8,
        color=color,finish=Finish(roughness=.38),contact_gap=.0005))
    free_names.append(name)

# Static foam sorting tray: true open cavity, floor and four walls.
foam=(.89,.88,.82)
scene.add(rss.body(name='sorting_tray',asset=str(ROOT/'assets/foam_tray_final.obj'),
    at=(.27,.13,.0025),static=True,collider='shell',
    cavity=(-.143,-.178,.012,.143,.203,.065),color=foam,friction=.8,
    finish=Finish(roughness=.95)))

# Floral fabric laid on the broad work surface, its whole footprint supported.
clothmat=replace(rss.ClothMaterialSpec(),shell='membrane',thickness=.0005,
    particle_radius=.0005,areal_density=.18,friction=.8,tri_ke=1e4,tri_ka=1e4,edge_ke=.02)
scene.add(rss.sheet(name='floral_tablecloth',mesh='mesh',asset=rss.AssetSpec(path=str(ROOT/'assets/tablecloth.obj')),size=(.98,.77),at=(-.43,-.385,.0012),
    material=clothmat,color=(1,1,1),settle_frames=30,
    finish=Finish(roughness=.65,texture=str(ROOT/'assets/botanical_final.jpg'),uv_scale=(1/.98,1/.77))))
free_names.append('floral_tablecloth')
scene.add(rss.slab(name='cardboard_mat',half=(.16,.39,.001),at=(-.60,0,.001),color=(.43,.26,.105),finish=Finish(roughness=.95,texture=str(ROOT/'assets/cardboard_print.png'),uv_scale=(1/.32,1/.78),uv_offset=(.5,.5))))


# A second white supply basket and the unused phone visible when the head turns left.
scene.add(rss.body(name='supply_basket',asset=str(ROOT/'assets/foam_tray_final.obj'),
    at=(-.62,.06,.002),scale=.67,static=True,collider='shell',
    cavity=(-.09581,-.11926,.00804,.09581,.13601,.04355),
    color=(.91,.90,.85),finish=Finish(roughness=.5)))
scene.add(rss.box(name='phone_on_cardboard',half=(.041,.078,.004),at=(-.66,-.21,.006),
    quat=(0,0,.10,.994987),static=True,color=(.025,.025,.022),finish=Finish(roughness=.15,texture=str(ROOT/'assets/phone_case.png'),uv_scale=(1/.082,1/.156),uv_offset=(.5,.5))))
for j in range(2):
    scene.add(rss.slab(name=f'robot_stand_leg_{j}',half=(.035,.075,.35),
        at=(-.34+j*.68,-.51,-.40),color=(.22,.24,.25)))
# White stems with a pink handle, individually free rigid tools.
for j in range(6):
    name='pink_white_stick' if j==0 else f'pink_white_stick_{j+1:02}'
    scene.add(rss.body(name=name,asset=rss.AssetSpec(path=str(ROOT/'assets/pink_stick.obj'),material_colors=True),collider='aabb',
        at=(-.463,-.195+j*.078,.0045),quat=(0,0,.70710678,.70710678),mass=.003,friction=.8,
        finish=Finish(roughness=.4),contact_gap=.0005))
    free_names.append(name)

# Pale vertical panel backdrop and the dark patterned wall at the right.
scene.add(rss.slab(name='pale_back_wall',half=(.98,.015,.647),at=(-.22,.3104,.653,0,0,.0889,.99604),color=(.87,.88,.86)))
for i,x in enumerate(np.arange(-1.12,.70,.37)):
    scene.add(rss.slab(name=f'wall_seam_{i:02}',half=(.002,.001,.647),at=(float(x),float(.35+.18*x-.016),.653),color=(.77,.79,.76),collide=False))
scene.add(rss.slab(name='dark_right_wall',half=(.45,.018,.667),at=(1.21,.568,.673,0,0,.0889,.99604),color=(.15,.14,.11),finish=Finish(roughness=.88,texture=str(ROOT/'assets/wall_pattern.png'),uv_scale=(3,3))))
# Floor and four table legs are geometry, useful from a side view.
scene.add(rss.slab(name='room_floor',half=(2,2,.01),at=(0,0,-.76),color=(.31,.29,.25)))
for i,(x,y) in enumerate([(-.68,-.32),(.68,-.32),(-.68,.32),(.68,.32)]):
    scene.add(rss.slab(name=f'table_leg_{i}',half=(.025,.025,.35),at=(x,y,-.40),color=(.49,.48,.44)))
cal=json.load(open(ROOT/'ref/camera.json'))
pose=json.load(open(ROOT/'assets/camera_estimate.json'))
scene.add(rss.CameraSpec(name='phone',width=1920,height=1080,fov_y=cal['fov_vertical_deg'],fx=cal['K_rgb'][0][0],fy=cal['K_rgb'][1][1],cx=960,cy=540,**pose))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=50,eye=(1.2,-1.0,1.25),look_at=(0,0,.79)))
