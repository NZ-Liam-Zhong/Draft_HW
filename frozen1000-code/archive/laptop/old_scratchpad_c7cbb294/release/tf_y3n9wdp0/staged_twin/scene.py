"""First-frame packing bench: rigid trainer/carton, film bag, flexible USB cord."""
from pathlib import Path
from dataclasses import replace
import numpy as np
import robosimstudio as rss
import cable_geometry
import bag_geometry
from scipy.interpolate import CubicSpline
from robosimstudio.specs.asset import ArticulatedSpec, JointSpec
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.cloth import ClothMaterialSpec

ROOT = Path(__file__).resolve().parent
A = ROOT / 'assets'
TOP = .75
scene = rss.Scene(cell='void', name='egoinfinity__GX011422_31cbe13196e7',
                  physics=rss.SEAL_500HZ.with_backend('rod',rss.GENERIC.backend_for('rod')),
                  render=replace(LAB, scenery='', key_intensity=.8, ambient=(.65,.65,.65),
                                 light_direction=(.25,-.2,-1), background=(.13,.14,.13)))
scene.add(rss.robot('yam_bimanual', at=(0,.59,TOP,0,0,-2**-.5,2**-.5)))
scene.add(rss.slab(name='robot_mount', half=(.43,.05,.375), at=(0,.59,.375), color=(.15,.16,.16)))
scene.add(rss.slab(name='wooden_table', half=(.76,.53,.018), at=(.26,-.01,TOP-.018),
                   color=(.52,.39,.25), finish=Finish(roughness=.9,texture=str(A/'plywood_surface.png'),uv_scale=(1/1.52,1/1.06),uv_offset=(.5,.5))))
for x in [-.43,.91]:
    for y in [-.41,.29]:
        scene.add(rss.slab(name=f'table_leg_{x}_{y}', half=(.03,.03,.36),at=(x,y,.36),color=(.22,.19,.15)))
scene.add(rss.slab(name='concrete_floor',half=(2,2,.02),at=(0,0,-.021),color=(.12,.13,.12)))
scene.add(rss.body(name='black_device',asset=rss.AssetSpec(path=str(A/'black_device.usda'),material_colors=True),at=(.183,-.096,TOP+.0008),friction=.6,finish=Finish(roughness=.87)))
scene.add(ArticulatedSpec(name='product_box',asset=rss.AssetSpec(path=str(A/'product_box.usda'),material_colors=True),
                          pose=(-.17,-.035,TOP+.0008),fixed_base=False,self_collide=True,
                          joints=tuple(JointSpec(name=n,q={'left_fold':.35,'right_fold':-.8}.get(n,0),damping=.002,friction=.001,target_ke=0,target_kd=0)
                                       for n in ['closure','tuck_fold','left_fold','right_fold'])))
# A polyethylene protective pocket, not a rigid transparent stand-in.
film=ClothMaterialSpec(shell='membrane',thickness=50e-6,areal_density=.046,
                      shell_young=2e8,shell_poisson=.45,particle_radius=.0016,friction=.3)
# fixer1ag (coordinator ruling, GX011422): bag 230x220 -> 330x300 mm, the source ratio (t006: bag ~1.35x the device it
# encloses; the 181x241 mm device did not fit a 230 mm pocket). Capacity geometry fix (6dd5c6df precedent); cells kept.
scene.add(rss.bag(name='plastic_bag',entity='protective_bag',size=(.33,.30),cells=(30,28),at=(.19,.188,TOP+.0035),
                  material=film,lip=.015,lip_angle=.3,color=(.98,.99,1.),opacity=.045,
                  finish=Finish(roughness=.10,opacity=.045,ior=1.46),settle_frames=100))
# A planar two-loop bundle, with a natural curved rest shape and a PVC jacket.
controls=np.array([[-.032,-.071,0],[-.033,-.100,0],[-.035,-.133,0],[-.028,-.145,0],[-.015,-.144,0],[-.006,-.131,0],[-.009,-.104,0],[-.019,-.092,.004],[-.026,-.108,0],[-.027,-.131,0],[-.022,-.138,0],[-.016,-.130,0],[-.012,-.108,0],[.000,-.090,0],[.002,-.071,0]])
t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(controls,axis=0),axis=1))]
curve=CubicSpline(t,controls,bc_type='natural')
dense=curve(np.linspace(0,t[-1],600)); ar=np.r_[0,np.cumsum(np.linalg.norm(np.diff(dense,axis=0),axis=1))]
cord=np.column_stack([np.interp(np.linspace(0,ar[-1],53),ar,dense[:,i]) for i in range(3)])
cord[:,2]+=TOP+.0014
scene.add(rss.rod(name='usb_cable',entity='usb_bundle',nodes=tuple(map(tuple,cord)),radius=.0012,density=1400,
                  stretch_ke=8000,stretch_kd=.1,bend_ke=.001,bend_kd=.0002,
                  color=(.9,.9,.87),contact_gap=.0004,mu_base=.5,mu_cable=.5,mu_surface=.5,
                  allow_grasp_latch=False,filter_fingertip_scenery=False))
scene.add(rss.CameraSpec(name='reference',width=1280,height=720,fov_y=48,
                         xform=(-.08184429,-.59974942,1.77419059,.96121191,.03051818,.04221747,-.27084679)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=48,
                         eye=(1,-.75,1.15),look_at=(0,0,TOP)))

# Untouched packaging and the workshop around the task.
scene.add(ArticulatedSpec(name='black_retail_package',asset=rss.AssetSpec(path=str(A/'black_package.usda'),material_colors=True),
                   pose=(.835,.22,TOP+.0003),fixed_base=True))
scene.add(ArticulatedSpec(name='packaging_stack',asset=rss.AssetSpec(path=str(A/'packaging_stack.usda'),material_colors=True),
                   pose=(-.78,-.05,.5203),quat=(0,2**-.5,0,2**-.5),fixed_base=True))
scene.add(rss.slab(name='stack_pallet',half=(.15,.43,.145),at=(-.67,-.05,.145),color=(.22,.20,.16)))
for row in range(3):
    for col in range(2):
        x=1.16+col*.33; y=.70; z=.16+row*.321
        scene.add(rss.box(name=f'shipping_carton_{row}_{col}',half=(.162,.18,.16),at=(x,y,z),
                          color=(.30,.19,.10),static=True,finish=Finish(roughness=.95)))
        scene.add(rss.slab(name=f'carton_tape_{row}_{col}',half=(.163,.018,.0003),at=(x,y,z+.1605),color=(.37,.12,.12)))
scene.add(rss.slab(name='yellow_floor_line',half=(2,.028,.0003),at=(0,.36,.0005),color=(.30,.22,.04)))
scene.add(rss.slab(name='orange_stool_seat',half=(.18,.17,.025),at=(1.07,-.19,.56),color=(.42,.09,.015)))
for x in [.95,1.19]:
    for y in [-.30,-.08]:
        scene.add(rss.slab(name=f'stool_leg_{x}_{y}',half=(.018,.018,.267),at=(x,y,.267),color=(.35,.07,.015)))
