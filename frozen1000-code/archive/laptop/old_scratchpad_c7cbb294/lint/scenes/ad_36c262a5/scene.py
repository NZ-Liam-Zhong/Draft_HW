# SPDX-License-Identifier: Apache-2.0
"""Bobby-pin packaging bench; all manipulated pieces are free bodies.

Task backing cards are approximated as rigid laminated boards; blank stock is paper. Sleeves are
actual two-layer SuperDex bags. No robot routine or scripted object motion.
"""
from dataclasses import replace
from pathlib import Path
import os
# Avoid the shared OVRTX data-store lock failure seen during this batch.
os.environ["ROBOSIMSTUDIO_RENDERER"] = "tiled"
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.cloth import HeldClothSpec, ClothMaterialSpec

ASSETS = Path(__file__).parent / 'assets'
# MuJoCo rigid contact and snaps; VBD paper/cloth and SuperDex bags.
physics = rss.MUJOCO_500HZ.with_backend('*', rss.backend('mujoco', nconmax=1024, njmax=4096, enable_multiccd=True))
physics = physics.with_backend('bag', rss.backend('superdex', substeps=2))
physics = physics.with_backend('paper', rss.backend('vbd', iterations=10, rigid_body_contact_buffer_size=1024, rigid_body_particle_contact_buffer_size=2048, particle_self_contact_radius=.0003, particle_self_contact_margin=.0003))
physics = physics.with_backend('cloth', rss.backend('vbd', iterations=10, rigid_body_contact_buffer_size=1024, rigid_body_particle_contact_buffer_size=2048, particle_self_contact_radius=.0003, particle_self_contact_margin=.0003))
physics = replace(physics, collision=replace(physics.collision, rigid_gap=0.0001))
scene = rss.Scene(cell='bench_075', physics=physics,
    name='egoinfinity__36c262a51c5c4457a00484b3f96603c2',
    render=replace(LAB, scenery='', key_intensity=1.25, ambient=(1.0,1.0,1.0)))
scene.add(rss.robot('yam_bimanual'))
scene.add(rss.CameraSpec(name='ego', width=1920, height=1080, fov_y=40.03,
    eye=(.152614,.057742,1.427279), look_at=(.658821,.053890,.943813)))
scene.add(rss.CameraSpec(name='side', width=1280, height=720, fov_y=48,
    eye=(.45,-0.9,1.1), look_at=(0.68,-0.07,0.775)))

free_objects=[]
def free(spec):
    free_objects.append(spec.name)
    return scene.add(spec)

# Two rigid laminated backing cards start on the blank-card stack, away from finished stack.
# The rigid approximation permits the clip's attachment to be represented by a real snap.
card_centres={}
paper_mat=replace(rss.papers.CARDBOARD, thickness=0.0003,
                  particle_radius=0.00018, shell_young=8.0e7, shell_poisson=0.3)
for i in range(2):
    name=f'card_{i+1}'
    z=.00085+.0015*i
    card_centres[name]=(.17,.099,z)
    free(rss.box(name=name, half=(.05,.0335,.00065), at=(.17,.099,z),
        mass=.004, friction=.45, contact_gap=.0001, color=(1,1,1),
        finish=Finish(roughness=.83,texture=str(ASSETS/'card_print_xy.png'),
                      uv_scale=(1/.1,1/.067))))

# Dense but disjoint single layer: each pin has its own free body and stable flat collider.
pin_asset=rss.AssetSpec(path=str(ASSETS/'bobby_pin.glb'),
                       collision_path=str(ASSETS/'pin_collision.obj'))
for row in range(12):
    for col in range(3):
        k=row*3+col+1
        name=f'pin_{k:02d}'
        # Pins run across the tray (local x rotated into world y).
        free(rss.body(name=name,asset=pin_asset,at=(.047+row*.013,-.137+col*.073,.00585),
            quat=(0,0,math.sqrt(.5),math.sqrt(.5)),mass=.0006,
            friction=.45,contact_gap=.0001,color=(.045,.038,.032),
            finish=Finish(roughness=.3,metallic=.6)))
        if k<=20:
            card=f'card_{1+(k-1)//10}'
            slot=(k-1)%10
            # b's desired pose in a's frame. Rotate the long pin across card width.
            scene.add(rss.snap(f'clip_{k:02d}',card,name,break_force=.5,state='separate',
                mated=(-.039+slot*.0082,0,.0021,0,0,math.sqrt(.5),math.sqrt(.5))))

# Clear sleeves: two real sewn-edge pockets, lying next to one another in right bin.
film=replace(rss.bags.CANVAS,thickness=.00012,areal_density=.12,
             particle_radius=.0012,shell_young=8.0e6,friction=.3)
for i in range(2):
    free(rss.bag(name=f'sleeve_{i+1}',size=(.115,.079),cells=(12,8),
        at=(.078+i*.082,-.325,.007),quat=(0,0,math.sqrt(.5),math.sqrt(.5)),
        material=film,lip=.008,lip_angle=.12,settle_frames=60,settle_substeps=10,
        color=(.91,.95,.98),opacity=.18,
        finish=Finish(roughness=.18,opacity=.18,ior=1.46)))

# Four spare paper sheets, moved left clear of the rigid task-card stack to avoid coupled support contact.
for i in range(4):
    free(rss.paper(name=f'blank_{i+1}',size=(.1,.067),cells=(10,7),
        at=(.12,.265,.0003+i*.00065),material=paper_mat,settle_frames=60,settle_substeps=10,
        color=(.97,.94,.84)))

# Beige stone worktop. Top z=0; no added thickness in robot's support plane.
scene.add(rss.slab(name='stone_worktop',half=(.295,.65,.015),at=(0,0,-.015),
    color=(1,1,1),friction=.5,finish=Finish(roughness=.72,texture=str(ASSETS/'stone.png'),uv_scale=(1.2,1.2))))
# White stationary bins: open tops and box walls, not solid cubes.
def tray(name,x,y,hx,hy):
    proxies = tuple(str(ASSETS/f'tray_{part}.obj') for part in (
        'near','far','left_sill','left_head','left_a','left_b',
        'right_sill','right_head','right_a','right_b'))
    asset=rss.AssetSpec(path=str(ASSETS/'tray.glb'),
                        collision_path=str(ASSETS/'tray_floor.obj'),collision_paths=proxies)
    scene.add(rss.body(name=name,asset=asset,at=(x,y,0),static=True,
                        color=(.91,.90,.85),friction=.45,contact_gap=.0001,
                        finish=Finish(roughness=.35)))
tray('pin_bin',.12,-.06,.09,.119)
tray('sleeve_bin',.12,-.306,.09,.119)
# Existing finished package at left: a free laminated card and attached pins.
free(rss.box(name='finished_card',half=(.052,.035,.001),at=(.17,.199,.0012),
    mass=.006,contact_gap=.0001,color=(1,1,1),
    finish=Finish(roughness=.82,texture=str(ASSETS/'finished_print.png'),uv_scale=(1/.104,1/.07))))
for j in range(10):
    name=f'finished_pin_{j+1:02d}'
    free(rss.body(name=name,asset=pin_asset,at=(.136+j*.0075,.199,.003),
        quat=(0,0,math.sqrt(.5),math.sqrt(.5)),mass=.0006,
        friction=.4,contact_gap=.0001,color=(.04,.035,.03)))
    scene.add(rss.snap(f'finished_clip_{j+1:02d}','finished_card',name,break_force=.5))
# Pale blue fabric backdrop, held around its border by a stationary mounting frame.
scene.add(rss.box(name='backdrop_frame',half=(.003,.9,.5),at=(.285,0,.504),
    static=True,color=(.39,.49,.52),contact_gap=.0001))
def backdrop_border(points):
    return (abs(points[:,1])>.895) | (points[:,2]<.008) | (points[:,2]>.999)
free(HeldClothSpec(name='blue_partition',mesh='mesh',
    asset=rss.AssetSpec(path=str(ASSETS/'backdrop.obj')),pose=(.267,0,0),
    held_by='backdrop_frame',particle_sets=(('held',backdrop_border),),
    material=ClothMaterialSpec(tri_ke=1e4,tri_ka=1e4,edge_ke=.05,edge_kd=.1,
        areal_density=.05,particle_radius=.0003,thickness=.0003,zero_rest_angle=False,tri_kd=.1,
        contact_ke=1e4,contact_kd=.01,friction=.3),
    settle_frames=60,settle_substeps=10,color=(.48,.60,.64),
    finish=Finish(roughness=.97)))
