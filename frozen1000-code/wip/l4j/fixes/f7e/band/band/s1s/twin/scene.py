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
scene.add(rss.robot('yam_bimanual',at=(0,-.48,.75,0,0,.70710678,.70710678)))
scene.add(rss.slab(name='robot_mount',half=(.37,.12,.025),at=(0,-.48,.725),color=(.23,.24,.25)))
scene.add(rss.CameraSpec(name='ego',width=1280,height=720,fov_y=55,eye=(0,-.38,1.32),look_at=(0,.035,.76)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=48,eye=(.75,-.55,1.02),look_at=(0,0,.77)))
card=replace(CARDBOARD,thickness=.001,particle_radius=.0006,areal_density=.65,shell_young=1e8,friction=.45,yield_angle=0)
mat=replace(RUBBER,cord_radius=.001,young_modulus=1.5e6)
free_names=[]
bundle_centres={}
bundle_layout={}

def bundle(name,x,y,count=16,angle=68,pitch=.0017,bound=True):
    # rigid cards (2026-11-13, user band rule; precedent 8752272's rigid bundled stacks): a cloth card stack collapses
    # flat in the Isaac export. Each card is a thin rigid box (50 x 100 mm, 0.65 kg/m2) on the same mid-surface the sheet
    # mesh had (cards_mesh): leaning at `angle` with `pitch` spacing, or stacked flat (angle 0); named <name>_00..NN
    a=math.radians(angle); W,Lc=.05,.10
    w=(count-1)*pitch+W*math.cos(a) if angle else W
    h=W*math.sin(a) if angle else (count-1)*pitch
    z=.7524 if bound else .7507
    t=.98*pitch*(math.sin(a) if angle else 1.0)
    q=(0,math.sin(-a/2),0,math.cos(-a/2))
    for k in range(count):
        if angle: c=(x-w/2+k*pitch+W/2*math.cos(a),y,z+W/2*math.sin(a))
        else: c=(x,y,.75+t/2+k*pitch)
        scene.add(rss.box(name=f'{name}_{k:02d}',half=(W/2,Lc/2,t/2),at=c,quat=q,mass=W*Lc*.65,friction=.45,color=(1,1,1)))
        free_names.append(f'{name}_{k:02d}')
    if not angle: z=.75+t/2; h=(count-1)*pitch+t
    bundle_centres[name]=(x,y,z+h/2)
    bundle_layout[name]={'x':x,'y':y,'z':z,'width':w,'height':h,'count':count,'pitch':pitch,'angle':angle,'cards':True}
    if bound:
        n=name+'_band'
        loop=rectangle_loop(x-w/2-.0018,x+w/2+.0018,y,.75105,z+h+.0018)
        scene.add(ElasticLoopSpec(name=n,nodes=loop,closed=True,rest_scale=.82,radius=.001,young_modulus=3e6,density=1100,mu_cable=.81,friction_falloff=.001,color=(.51,.38,.16),skin_samples='P1Q6',contact_gap=.0005))
        free_names.append(n)

bundle('white_bundle_1',-.14,.12)
bundle('white_bundle_2',-.055,.10)
bundle('white_bundle_3',.13,.13)
bundle('white_bundle_4',.24,.11)
bundle('black_bundle',-.24,.135,angle=35)
bundle('loose_half_a',-.005,-.13,count=12,angle=0,pitch=.0017,bound=False)
bundle('loose_half_b',.052,-.13,count=12,angle=0,pitch=.0017,bound=False)
# band rule (2026-11-13): a closed loop the length of loose_half_a's cross-section perimeter + 1.5 mm clearance each side
# (inextensible in the Isaac capsule chain: no stretch needed to go round it); lies loose on the table until bound
_la = bundle_layout['loose_half_a']; _c = .0015
_band_d = (2 * (_la['width'] + 2 * _c) + 2 * (_la['height'] + 2 * _c)) / math.pi
scene.add(band(name='elastic_band',diameter=_band_d,at=(-.16,-.16,.7501),material=mat,segments=40,skin_samples='P1Q6',contact_gap=.0005,color=(.55,.34,.12)))
free_names.append('elastic_band')
# fix 2026-11-13 (round 5, band rule as 8752272): the gathered stack the band must go round, riding loose_half_a's bottom card
# and covering the full stack height, so a band lying flat on top or beside the stack fails encircles(elastic_band, gathered_stack)
_t=.98*_la['pitch']
scene.add(rss.RegionSpec(name='gathered_stack',frame='loose_half_a_00',xy_ranges=(-.025,-.05,.025,.05),z_range=(-_t/2-.0001,(_la['count']-1)*_la['pitch']+_t/2+.0001)))

# The red package covering folds up against the rear of the storage bay.
scene.add(rss.slab(name='rear_covering',half=(.43,.009,.18),at=(0,.224,.92),color=(1,1,1),finish=Finish(roughness=.48,texture=str(Path('assets/red_packaging_print.png').resolve()),uv_scale=(1/.86,1/.36),uv_offset=(.5,.5))))
# Support geometry seen from the side is kept clear of the arm bases and table.
for x in (-.34,.34):
    for y in (-.20,.18):
        scene.add(rss.slab(name=f'table_leg_{x}_{y}',half=(.025,.025,.357),at=(x,y,.357),color=(.26,.19,.13)))
scene.add(rss.slab(name='floor',half=(2,2,.02),at=(0,0,-.025),color=(.70,.68,.60)))
# The large storage sacks are folded empty on inclined storage supports.
# Their unknown contents are not simulated; the textile itself is a real sewn bag.
sack_material=replace(rss.bags.CANVAS,thickness=.001,particle_radius=.002,shell_young=2e6,friction=.65)
for side,x,theta in [('left',-.55,20),('right',.55,-20)]:
    a=math.radians(theta);q=(0,math.sin(a/2),0,math.cos(a/2))
    scene.add(rss.slab(name=side+'_storage_support',half=(.24,.24,.012),at=(x,-.025,.85,*q),color=(.78,.76,.69)))
    normal=np.array((math.sin(a),0,math.cos(a)))
    pos=np.array((x,-.025,.85))+normal*.015
    finish=Finish(roughness=.91)
    if side=='right':
        finish=Finish(roughness=.91,texture=str(Path('assets/sack_print.png').resolve()),uv_scale=(1/.46,1/.46))
    scene.add(rss.bag(name=side+'_sack',size=(.46,.46),cells=(10,12),at=tuple(pos),quat=q,lip=.025,lip_angle=.5,friction_falloff=.0001,material=sack_material,color=(.92,.91,.86),finish=finish,settle_frames=100,settle_substeps=10))
    free_names.append(side+'_sack')

# Representative hang cords: genuine flexible rods, fastened at a leaf corner.
# Four per bundle stand for the dense tassel; the fastening is already manufactured.
for b,layout in bundle_layout.items():
    x,y,z=layout['x'],layout['y'],layout['z']
    count=layout['count']; pitch=layout['pitch']
    for j,k in enumerate(np.linspace(0,count-1,4).astype(int)):
        sx=x-layout['width']/2+(k*pitch if layout['angle'] else 0)
        sz=z+(k*pitch if not layout['angle'] else 0)
        sy=y-.05
        nodes=[(sx,sy,sz)]
        # A slack loop laid on the covering, with no mid-air suspension.
        for t in np.linspace(0,2*math.pi,17)[1:]:
            nodes.append((sx+.009*math.sin(t)+.001*j,sy-.006-.023*(1-math.cos(t)),.75075))
        n=b+'_cord_'+str(j)
        scene.add(rss.RodSpec(name=n,nodes=tuple(nodes),radius=.00065,young_modulus=1e7,density=900,mu_cable=.36,friction_falloff=.001,color=(.04,.04,.035) if b=='black_bundle' else (.91,.91,.84),contact_gap=.0002,skin_samples='P1Q3',attach=(('start',f'{b}_{k:02d}'),)))
        free_names.append(n)

scene.add(rss.slab(name='robot_mount_column',half=(.07,.085,.35),at=(0,-.48,.35),color=(.24,.25,.26)))
for i,(x,y,angle) in enumerate([(-.30,-.04,-.1),(-.26,-.03,.1),(-.22,-.055,-.2),(-.30,.017,.05),(-.26,.025,.13),(-.30,-.11,.3)]):
    n='loose_label_'+str(i)
    scene.add(rss.sheet(name=n,size=(.028,.045),cells=(2,3),at=(x,y,.7508),quat=(0,0,math.sin(angle/2),math.cos(angle/2)),material=card,color=(.80,.82,.80),finish=Finish(roughness=.85,texture=str(Path('assets/tag_print.png').resolve()),uv_scale=(1/.028,1/.045)),settle_frames=100,settle_substeps=10))
    free_names.append(n)

from measurements import band_metrics, band_state, centroid

# Evaluation regions are invisible; they are not physical guides or fixtures.
row_targets={'black_bundle':-.285,'loose_half_a':-.205,'white_bundle_1':-.13,'white_bundle_2':-.05,'white_bundle_3':.03,'white_bundle_4':.11}
for n,x in row_targets.items():
    half_width=.037 if n=='black_bundle' else .030
    scene.add(rss.RegionSpec(name=n+'_row_slot',frame='',xy_ranges=(x-half_width,.105,x+half_width,.215),z_range=(.749,.815)))
