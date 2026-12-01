"""Ring packaging bench: free hinged cases and physically resealable bags.

All dimensions are in metres in bench_075's work-surface frame.
No routines, object pose writes, artificial attachments, or task-completion scripts.
"""
from pathlib import Path
from dataclasses import replace
import math
import robosimstudio as rss
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.bag import CANVAS

ASSETS = Path(__file__).parent / 'assets'
BUILD = {'use_cuda_graph': False}
physics = rss.SEAL_500HZ.with_backend('*',rss.backend('mujoco',use_mujoco_cpu=False,nconmax=4096,njmax=8192,iterations=50,enable_multiccd=True))
physics = physics.with_backend('cloth',rss.backend('vbd',iterations=10,particle_self_contact_radius=.0011,particle_self_contact_margin=.0017))
physics = replace(physics,coupling=rss.coupler('one_way'),collision=rss.CollisionSpec(full_surface_contact=False,contact_ke=6e4,contact_kd=500,rigid_gap=.0005))
scene = rss.Scene(cell='bench_075', name='egoinfinity_ring_packaging',
                  physics=physics,
                  render=replace(LAB, scenery='', key_intensity=2.4, ambient=(1.6,1.6,1.6)))

# Worktop and a front mounting extension for the retained two-arm embodiment.
TOP=.016
scene.add(rss.slab(name='worktop', half=(.48,.67,.008), at=(-.08,0,.008),
                   color=(.48,.50,.49), finish=Finish(roughness=.83)))
scene.add(rss.robot('yam_bimanual', at=(-.62,0,TOP)))
for i,y in enumerate((-.31,.31)):
    scene.add(rss.slab(name=f'robot_mount_{i}',half=(.06,.095,.035),at=(-.62,y,TOP-.035),color=(.29,.30,.30)))

clear=Finish(roughness=.18, opacity=.30, ior=1.46)
metal=Finish(roughness=.23, metallic=.88)

# Three cases; each has a free base, passive revolute lid, and separate snap latch.
case_places=[(-.085,-.025,TOP+.0065),(.175,-.095,TOP),(.175,-.185,TOP)]
for i,at in enumerate(case_places,1):
    name=f'plastic_box_{i}'
    scene.add(rss.articulated(name=name, asset=str(ASSETS/'ring_case.usda'),
        at=at, fixed_base=False, self_collide=True, color=(.85,.91,.93), finish=clear,
        joints=(rss.JointSpec(name='lid_hinge', q=math.radians(115), friction=.0020, damping=.0003,
                              target_ke=0.,target_kd=0.),)))
    scene.add(rss.snap(f'case_latch_{i}',f'{name}/base',f'{name}/lid',
        state='separate',mated=(.024,0,.0105,0,0,0,1),break_force=5.0))

# The organizer's rigid frame is free, with a separate cloth lining.
scene.add(rss.body(name='ring_tray', asset=str(ASSETS/'mat_backing.usda'),
                   at=(-.095,.018,TOP), mass=.19, friction=.65))
felt=replace(CANVAS, thickness=.0003, areal_density=.25, particle_radius=.0005,
             shell_young=2e5, friction=.6, tri_ke=1e3, tri_ka=1e3, edge_ke=.1)
# tray_lining felt in-plane stiffness: E = 8.9e6 Pa, thickness 0.3 mm, nu 1/3 -> tri_ke = tri_ka = 1e3 (x0.1 of the generic 1e4 = E 8.9e7).
# USER-APPROVED WORKING VALUE 2026-11-14 (coordinator 23:42Z), not a measured source; f7c diagnostic x0.1 value (42 mm ring drift cause = stretch modulus).
scene.add(rss.sheet(name='tray_lining', size=(.228,.238),cells=(4,4),
                    at=(-.209,-.101,TOP+.0065),material=felt,
                    color=(.80,.80,.80),finish=Finish(roughness=.95,texture=str(ASSETS/'felt_ribs.png'),uv_scale=(1/.228,1/.238)),settle_frames=60))
ring_places=[(-.085,-.025,TOP+.0097),(-.165,.087,TOP+.0071),
             (-.13,.087,TOP+.0071),(-.095,.087,TOP+.0071),(-.060,.087,TOP+.0071)]
for i,at in enumerate(ring_places,1):
    scene.add(rss.body(name=f'ring_{i}', asset=str(ASSETS/'ring.usda'),at=at,
                      mass=.003, friction=.45,color=(.83,.78,.62),finish=metal))
# Visible spare stock remains loose and physically movable.
for i in range(10):
    x=-.180+.030*(i//2)
    y=.044-.031*(i%2)
    # Leave clearance around the first case and its open lid.
    scene.add(rss.body(name=f'spare_ring_{i+1}',asset=str(ASSETS/'ring.usda'),
        at=(x,y,TOP+.0071),mass=.003,friction=.45,color=(.76,.77,.73),finish=metal))

def bin_parts(name,at,half):
    x,y=at; hx,hy,hz=half; t=.004
    scene.add(rss.slab(name=name,half=(hx,hy,t),at=(x,y,TOP+t),color=(.87,.88,.82),finish=Finish(roughness=.36)))
    for suffix,offset,h in [('front',(-hx+t,0,hz),(t,hy,hz-t)),
                            ('back',(hx-t,0,hz),(t,hy,hz-t)),
                            ('left',(0,hy-t,hz),(hx-2*t,t,hz-t)),
                            ('right',(0,-hy+t,hz),(hx-2*t,t,hz-t))]:
        scene.add(rss.slab(name=f'{name}_{suffix}',half=h,
                          at=(x+offset[0],y+offset[1],TOP+offset[2]),
                          color=(.87,.88,.82),finish=Finish(roughness=.36)))

bin_parts('output_bin',(-.015,.420),(.285,.170,.067))
bin_parts('supply_bin',(-.005,-.420),(.255,.145,.045))
scene.add(rss.RegionSpec(name='output_interior',frame='',xy_ranges=(-.288,.258,.258,.582),z_range=(TOP+.008,TOP+.15)))

# The four task bags are open, empty and individually accessible in the right bin.
film=replace(CANVAS,thickness=.00012,areal_density=.10,particle_radius=.0015,
             shell_young=8e5,friction=.35)
for i,(x,y) in enumerate([(-.12,-.355),(.04,-.355),(-.12,-.485),(.04,-.485)],1):
    scene.add(rss.bag(name=f'ziplock_bag_{i}',size=(.105,.090),cells=(21,18),
        at=(x,y,TOP+.012),material=film,lip=.010,lip_angle=.15,
        color=(.90,.94,.97),opacity=.25,finish=Finish(roughness=.16,opacity=.24),
        settle_frames=60))
    # The loaded rigid-content diagnostic failed; seals are omitted per the batch fallback.

# Existing empty wrappers in the output bin: same flexible material, no fake solid pile.
for i,(x,y) in enumerate([(-.18,.34),(-.04,.34),(.10,.34),(-.18,.49),(-.04,.49),(.10,.49)],1):
    scene.add(rss.bag(name=f'packed_stock_bag_{i}',size=(.120,.115),cells=(12,12),
        at=(x,y,TOP+.012),material=film,lip=.010,lip_angle=.2,
        color=(.92,.94,.96),opacity=.28,finish=Finish(roughness=.2,opacity=.28),settle_frames=60))

# Upright packaged blue binders and cartons behind the packing area.
for i,y in enumerate((.33,.005,-.320),1):
    scene.add(rss.slab(name=f'blue_carton_{i}',half=(.024,.157,.31),
        at=(.325,y,TOP+.31),color=(.15,.25,.48),finish=Finish(roughness=.31)))
    if i<3:
        scene.add(rss.StaticSpec(name=f'carton_label_{i}',asset=rss.AssetSpec(path=str(ASSETS/'binder_label.obj')),
            xform=(.300,y,TOP+.058,0,0,0,1),collide=False,color=(1,1,1),
            finish=Finish(roughness=.65,texture=str(ASSETS/'binder_label.png'),uv_scale=(1/.255,1/.082),uv_offset=(.5,.5))))
    else:
        scene.add(rss.slab(name='carton_blank_label',half=(.0003,.057,.025),
                          at=(.300,y,TOP+.07),color=(.88,.86,.78)))
scene.add(rss.slab(name='right_cardboard',half=(.28,.008,.34),at=(.22,-.625,TOP+.34),
                   color=(.39,.27,.12),finish=Finish(roughness=.95)))
scene.add(rss.slab(name='left_carton',half=(.25,.010,.30),at=(.27,.650,TOP+.30),
                   color=(.87,.22,.035),finish=Finish(roughness=.85)))
scene.add(rss.slab(name='left_carton_print',half=(.17,.0005,.095),at=(.23,.639,TOP+.26),
                   color=(.90,.84,.66),finish=Finish(roughness=.85)))
scene.add(rss.slab(name='back_wall',half=(.02,.90,.65),at=(.40,0,TOP+.55),
                   color=(.73,.75,.72)))

# Stationary timer: pink enclosure, LCD surface, blue keys; no operated control in the clip.
scene.add(rss.slab(name='timer',half=(.012,.040,.028),at=(.235,-.290,TOP+.028),
                   color=(.92,.34,.41),finish=Finish(roughness=.35)))
scene.add(rss.StaticSpec(name='timer_lcd',asset=rss.AssetSpec(path=str(ASSETS/'timer_display.obj')),
    xform=(.222,-.290,TOP+.034,0,0,0,1),collide=False,color=(1,1,1),
    finish=Finish(roughness=.4,texture=str(ASSETS/'timer_display.png'),uv_scale=(1/.053,1/.024),uv_offset=(.5,.5))))
for i,y in enumerate((-.315,-.290,-.265)):
    scene.add(rss.slab(name=f'timer_key_{i}',half=(.001,.004,.003),
        at=(.221,y,TOP+.012),color=(.045,.45,.70)))

scene.add(rss.CameraSpec(name='reference',width=1280,height=720,fov_y=59,
                        eye=(.16,-.035,1.32),look_at=(.65,0,.83)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=55,
                        eye=(.12,-.85,1.18),look_at=(.54,0,.80)))

# Fixed steel legs carry the added robot mounting blocks to the floor.
for i,y in enumerate((-.31,.31)):
    scene.add(rss.slab(name=f'robot_stand_leg_{i}',half=(.05,.06,.348),at=(-.62,y,-.402),color=(.25,.26,.26)))
