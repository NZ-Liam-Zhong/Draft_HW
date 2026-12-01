"""Hangtag sorting and elastic binding. All lengths are metres."""
from dataclasses import replace
import math
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.paper import CARDBOARD
from robosimstudio_materials.rod.band import band, RUBBER, encircles
from geometry import cards_mesh, rectangle_loop
from elastic import ElasticLoopSpec
from pathlib import Path
from robosimstudio.core.render.finish import Finish

engine=rss.backend('superdex',substeps=2,feedback='off',linear_solver='ldlt',newton_iterations=4)
physics=rss.MUJOCO_500HZ.with_backend('paper',engine).with_backend('rod',engine).with_backend('cloth',engine).with_backend('bag',engine)
scene=rss.Scene(cell='void',name='hangtag_bundling',physics=physics,render=replace(LAB,scenery='',key_intensity=1.3,ambient=(1.1,1.1,1.1)))
# Work-surface coordinates use the void's floor; actual tabletop is z=0.75.
scene.add(rss.slab(name='work_surface',half=(.43,.24,.018),at=(0,-.025,.732),color=(1,1,1),friction=.6,finish=Finish(roughness=.43,texture=str(Path('assets/red_packaging_print.png').resolve()),uv_scale=(1/.86,1/.48),uv_offset=(.5,.5))))
#scene.add(rss.robot('yam_bimanual',at=(0,-.48,.75,0,0,.70710678,.70710678)))
scene.add(rss.slab(name='robot_mount',half=(.37,.12,.025),at=(0,-.48,.725),color=(.23,.24,.25)))
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=55,eye=(0,-.38,1.32),look_at=(0,.035,.76)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=48,eye=(.75,-.55,1.02),look_at=(0,0,.77)))
card=replace(CARDBOARD,thickness=.001,particle_radius=.0006,areal_density=.65,shell_young=1e8,friction=.45,yield_angle=0)
mat=replace(RUBBER,cord_radius=.001,young_modulus=1.5e6)
free_names=[]
bundle_centres={}
bundle_layout={}

def bundle(name,x,y,count=16,angle=68,pitch=.0017,bound=True,ni=3,nj=6,mat=None):
    path,v=cards_mesh(name,count,angle,pitch,ni,nj)
    w=float(v[:,0].max()); h=float(v[:,2].max())
    z=.7524 if bound else .7507
    scene.add(rss.sheet(name=name,mesh='mesh',asset=rss.AssetSpec(path=path),at=(x-w/2,y-.05,z),material=mat or card,color=(1,1,1),finish=Finish(roughness=.85,texture=str(Path('assets/tag_print_rotated.png').resolve()),uv_scale=(10,20)),settle_frames=0,settle_substeps=10,sim=rss.SimRequirements(domain='cloth',self_contact=True)))
    free_names.append(name); bundle_centres[name]=(x,y,z+h/2)
    bundle_layout[name]={'x':x,'y':y,'z':z,'width':w,'height':h,'count':count,'pitch':pitch,'angle':angle}
    if bound:
        n=name+'_band'
        loop=rectangle_loop(x-w/2-.0018,x+w/2+.0018,y,.75105,z+h+.0018)
        scene.add(ElasticLoopSpec(name=n,nodes=loop,closed=True,rest_scale=.82,radius=.001,young_modulus=3e6,density=1100,mu_cable=.81,friction_falloff=.001,color=(.51,.38,.16),skin_samples='P1Q6',contact_gap=.0005))
        free_names.append(n)

scene.add(rss.box(name='probe_block',half=(.01,.01,.01),at=(.25,-.15,.761)))
loose_card=replace(card,particle_radius=.0006)
for k in range(12):
    path,v=cards_mesh('leaf_a_%02d'%k,1,0,.0017,3,6)
    w=float(v[:,0].max())
    scene.add(rss.sheet(name='leaf_a_%02d'%k,mesh='mesh',asset=rss.AssetSpec(path=path),at=(-.005-w/2,-.13-.05,.7507+k*.0017),material=loose_card,color=(1,1,1),settle_frames=0,settle_substeps=10,sim=rss.SimRequirements(domain='cloth',self_contact=True)))
