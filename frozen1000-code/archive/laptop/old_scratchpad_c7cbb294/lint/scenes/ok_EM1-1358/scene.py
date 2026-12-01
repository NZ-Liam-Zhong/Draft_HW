"""White dustpan and three crumpled tissue papers on a veined marble dining table.
All geometry and textures are local. No routine or scripted object motion.
"""
from pathlib import Path
from dataclasses import replace
import json
import math
import numpy as np
import robosimstudio as rss
import contact_geometry
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.paper import PAPER
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).parent
ASSETS = ROOT / 'assets'
from camera_geometry import calibration,K,eye,forward,right,up,on_table,capture_to_bench,bench_R,raw_first

rss.register_cell(rss.CellSpec(name='marble_dining',surface_z=.75,center=(0,0,0),half=(.34,.55,.02)))
physics=rss.GENERIC.with_backend('*',rss.backend('vbd',iterations=10,
    rigid_body_contact_buffer_size=1024,rigid_body_particle_contact_buffer_size=2048,
    particle_self_contact_radius=.0006,particle_self_contact_margin=.0008,
    particle_rest_shape_contact_exclusion_radius=.003,friction_epsilon=.0005))
scene = rss.Scene(cell='marble_dining',physics=physics,name='caryx__EM1-1358',
    render=replace(LAB,scenery='',key_intensity=1.6,ambient=(1.1,1.1,1.1),quality='final'))
# Touched objects first. Scoop mesh and a compound collider leave the inside open.
pan_at=on_table(532,1240); pan_at[2]=.001
collision_files=tuple(str(p.resolve()) for p in sorted(ASSETS.glob('pan_collision_*.obj')))
dustpan=scene.add(rss.body(name='dustpan',asset=rss.AssetSpec(path=str(ASSETS/'dustpan.obj'),
    collision_path=collision_files[0],collision_paths=collision_files[1:],scale=1.),
    entity='box_pan_rigid',quat=(0,0,-.0218,.99976),at=tuple(pan_at),mass=.115,friction=.55,color=(.94,.94,.90),
    finish=Finish(roughness=.27),ke=1e5,kd=100.))
scene.add(rss.RegionSpec(name='dustpan_inside',frame='dustpan',xy_ranges=(-.084,-.064,.084,.064),z_range=(.001,.075)))
# Tissue is paper, with lower bending stiffness than copy paper and permanent creases.
tissue_material=replace(PAPER,areal_density=.035,edge_ke=.03,edge_kd=.003,tri_ke=3000.,tri_ka=3000.,tri_kd=.05,
    yield_angle=.18,zero_rest_angle=False,particle_radius=.0008,friction=.55)
for i,(u,v) in enumerate([(580.5,612.5),(467.5,835.5),(521.,970.5)],1):
    p=on_table(u,v);p[2]=.001
    scene.add(rss.paper(name=f'tissue_{i}',mesh='mesh',asset=rss.AssetSpec(path=str(ASSETS/f'tissue_{i}.obj')),
        at=tuple(p),material=tissue_material,settle_frames=0,settle_substeps=16,
        color=(.97,.965,.94),finish=Finish(roughness=.95)))
# In the initial frame the brush is offscreen; park it on the far table extension.
# The own grip is free, with rod-jointed nylon bristles, not a static brush mesh.
scene.add(rss.brush(name='hand_brush',at=(.05,.50,.001),sole=(.16,.038,.008),
    rows=4,columns=20,bristle_length=.022,bristle_radius=.0012,bristle_segments=3,
    handle_length=.14,handle_radius=.011,handle_color=(.94,.94,.91),
    color=(.36,.43,.46),material='nylon',flare=.18,handle_density=400.))
# Table and nearby furniture.
marble=Finish(roughness=.21,texture=str(ASSETS/'marble_grain.png'),uv_scale=(1.25,.625))
scene.add(rss.body(name='marble_table',asset=rss.AssetSpec(path=str(ASSETS/'tabletop.obj'),texture=str(ASSETS/'marble_grain.png')),
    at=(.075,.01,0),quat=(0,0,.03926,.99923),static=True,entity='single_contact_rigid',collider='aabb',color=(1.,1.,1.),friction=.55,finish=Finish(roughness=.19),ke=1.e5,kd=100.))
scene.add(rss.slab(name='table_apron',half=(.29,.47,.035),at=(.075,.01,-.071),color=(.12,.095,.075)))
for i,(x,y) in enumerate([(-.18,-.37),(.32,-.37),(-.18,.40),(.32,.40)]):
    scene.add(rss.slab(name=f'table_leg_{i+1}',half=(.035,.035,.327),at=(x,y,-.421),color=(.10,.075,.055)))
wood=Finish(roughness=.38,texture=str(ASSETS/'oak_floor_warm.jpg'),uv_scale=(1.1,1.1))
scene.add(rss.slab(name='wood_floor',half=(3.,3.,.001),at=(0,0,-.749),color=(1.,1.,1.),finish=wood))
# Two dark brown dining chairs visible along the right of the table.
for i,y in enumerate([.0,.52],1):
    scene.add(rss.body(name=f'chair_{i}_seat',asset=str(ASSETS/'chair_cushion.obj'),static=True,entity='single_contact_rigid',collider='aabb',at=(1.20,y,-.295),color=(.20,.12,.08),finish=Finish(roughness=.55)))
    scene.add(rss.slab(name=f'chair_{i}_back',half=(.033,.22,.235),at=(1.40,y,-.13),color=(.15,.09,.066)))
    for j,(dx,dy) in enumerate([(-.16,-.17),(.16,-.17),(-.16,.17),(.16,.17)],1):
        scene.add(rss.slab(name=f'chair_{i}_leg_{j}',half=(.018,.018,.208),at=(1.20+dx,y+dy,-.537),color=(.11,.07,.045)))
# White charging cord on the near chair. Its length and hidden continuation are inferred.
cable_nodes=tuple((1.30-.105*math.sin(t),-.04-.105*(1-math.cos(t)), -.258) for t in np.linspace(0,1.7,23))
scene.add(rss.rod(name='chair_cable',nodes=cable_nodes,radius=.0013,
    density=950.,bend_ke=.0004,bend_kd=.002,stretch_ke=1.e4,stretch_kd=.1,
    color=(.94,.94,.90),mu_surface=.5,allow_grasp_latch=False,filter_fingertip_scenery=False))
# Ribbed light cabinetry visible beside the left edge of the stone.
scene.add(rss.slab(name='sideboard',half=(.13,.40,.35),at=(-.50,.64,-.398),color=(.57,.47,.33)))
for i in range(35):
    scene.add(rss.slab(name=f'sideboard_rib_{i:02d}',half=(.009,.40,.008),at=(-.63+i*.0074,.64,-.041),
        color=(.58+(i%2)*.08,.49+(i%2)*.07,.36+(i%2)*.05)))
# YAM replaces the absent human, on a separate stand at the near left of the work.
scene.add(rss.slab(name='robot_stand',half=(.15,.35,.374),at=(-.70,-.14,-.374),color=(.24,.24,.23)))
scene.add(rss.robot('yam_bimanual',at=(-.70,-.14,0.)))
scene.add(rss.CameraSpec(name='phone',width=1440,height=1920,
    fx=K[0][0],fy=K[1][1],cx=K[0][2],cy=K[1][2],
    fov_y=math.degrees(2*math.atan(1920/(2*K[1][1]))),
    eye=tuple(eye),look_at=tuple(eye+forward),up=tuple(up)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=48,
    eye=(1.1,-1.1,1.25),look_at=(-.04,.10,.77)))

# Keep the supplied per-frame camera poses in the same gravity-aligned bench frame.
last=np.asarray(calibration['poses'][-1],dtype=float)
end_R=capture_to_bench@Rotation.from_quat(last[:4]).as_matrix()
end_eye=eye+capture_to_bench@(last[4:]-raw_first[4:])
scene.add(rss.CameraSpec(name='phone_end',width=1440,height=1920,fx=K[0][0],fy=K[1][1],cx=K[0][2],cy=K[1][2],
    fov_y=math.degrees(2*math.atan(1920/(2*K[1][1]))),
    xform=(*end_eye,*Rotation.from_matrix(end_R).as_quat())))

# Physical construction settle using the same captured stepping path as the page.
# No object poses are prescribed, no particles pinned, and no robot task motion.
sim=scene.build(control_mode='joint_position')
sim.run(180).sync()
for _paper_name in ('tissue_1','tissue_2','tissue_3'):
    sim[_paper_name].entity.snapshot_rest(sim.pipeline)
sim.reset()
