"""First-frame reconstruction of the 30 second circular-device disassembly clip.

All poses are in metres in the work-surface frame, with the table top at z=0.
The calibrated phone camera is world-fixed at the estimated first-frame pose.
No manipulation routine or object pose scripting is present.
"""
from pathlib import Path
from dataclasses import replace
import math
import numpy as np
from scipy.spatial.transform import Rotation
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio.core.render.scenery import register_scenery
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio_materials.bag import CANVAS
from robosimstudio.specs.asset import ShapeSpec

HERE=Path(__file__).resolve().parent
A=HERE/'assets'
def asset(name): return str(A/name)
def fixture(name, file, at, quat=(0,0,0,1), **kwargs):
    return rss.StaticSpec(name=name, asset=rss.AssetSpec(path=asset(file+'_fixed.usda')),
        xform=(*at,*quat), **kwargs)

def orient_z(direction):
    direction=np.array(direction,dtype=float);direction/=np.linalg.norm(direction)
    return tuple(Rotation.align_vectors([direction],[[0,0,1]])[0].as_quat())

@register_scenery('openaoe_window_daylight')
def window_daylight(kit):
    # The broad daylight source sits above the visible window, outside the phone image.
    from pxr import UsdGeom, UsdLux, Gf
    panel=UsdGeom.Xform.Define(kit.stage,'/root/_LabPanel')
    panel.ClearXformOpOrder()
    panel.AddTranslateOp().Set(Gf.Vec3d(.46,.18,1.40))
    panel.AddRotateYOp().Set(35.)
    light=UsdLux.RectLight.Get(kit.stage,'/root/_LabPanel/light')
    light.GetWidthAttr().Set(.8)
    light.GetHeightAttr().Set(.8)
    light.GetColorAttr().Set(Gf.Vec3f(1.,.97,.92))
    light.GetIntensityAttr().Set(5000.)

# The work surface is 1.50 m across by 0.73 m deep, inferred from 50 mm grid squares.
rss.register_cell(rss.CellSpec(name='window_worktable',surface_z=.75,ground_z=0,
    center=(-.015,0,0),half=(.365,.75,.375),provenance='clip grid; 50 mm pitch assumed'))
physics=replace(rss.MUJOCO_500HZ, coupling=rss.coupler('one_way'),
    collision=replace(rss.MUJOCO_500HZ.collision,full_surface_contact=False,rigid_gap=.0002))
physics=physics.with_backend('cloth',rss.backend('vbd',rigid_body_contact_buffer_size=4096))
physics=physics.with_backend('bag',rss.backend('superdex',substeps=2,feedback_dv_max=20.0))
scene=rss.Scene(cell='window_worktable',name='circular_device_disassembly',physics=physics,
    render=replace(LAB,scenery='openaoe_window_daylight',key_intensity=1.0,ambient=(.8,.8,.8),quality='final',light_direction=(-.6,0,-.8)))

# Handled object first. Four passive revolute screws are part of its free assembly.
device=scene.add(rss.articulated(name='circular_device',asset=asset('device.usda'),
    at=(-0.082,.166,.0093),fixed_base=False,
    joints=tuple(rss.JointSpec(name=n+'_joint',q=0,target_ke=0,target_kd=0,damping=.00002,friction=.00001)
        for n in ['top_left_screw','top_right_screw','bottom_left_screw','bottom_right_screw']),
    finish=Finish(roughness=.42)))
screwdriver=scene.add(rss.body(name='yellow_screwdriver',asset=asset('screwdriver.usda'),
    at=(-.0501739687,-.0868314505,.0092055202),quat=(.3336512446,-.6212667823,-.0684783235,.7057019472),friction=.6,mass=.052,
    finish=Finish(roughness=.32)))
# The loose wipe is a real crumpled cloth membrane.
wipe_material=ClothMaterialSpec(areal_density=.085,thickness=.0006,particle_radius=.0007,
    edge_ke=.00015,edge_kd=.0001,tri_ke=1500,tri_ka=1500,tri_kd=.02,
    friction=.6,contact_ke=12000,contact_kd=.5,zero_rest_angle=False)
wipe=scene.add(rss.sheet(name='wipe_cloth',mesh='mesh',asset=rss.AssetSpec(path=asset('wipe.obj')),
    at=(-0.193,-.164,.003),material=wipe_material,settle_frames=25,
    color=(.87,.88,.83),finish=Finish(roughness=.96)))

# Rigid tabletop and its real textile covering.
table=scene.add(rss.slab(name='work_table',half=(.365,.75,.022),at=(0,0,-.023),
    color=(.82,.83,.80),friction=.6))
for x in [-.31,.31]:
    for y in [-.67,.67]:
        scene.add(rss.slab(name=f'table_leg_{x}_{y}',half=(.025,.025,.352),at=(x+.015,y,-.398),color=(.22,.20,.16)))
table_fabric=ClothMaterialSpec(areal_density=.22,thickness=.001,particle_radius=.0006,
    edge_ke=.006,edge_kd=.001,friction=.65,contact_ke=15000,contact_kd=1.0)
cover=scene.add(rss.sheet(name='grid_tablecloth',size=(.72,1.49),cells=(38,75),
    at=(-0.36,-.745,.001),material=table_fabric,settle_frames=200,color=(1,1,1),
    finish=Finish(roughness=.95,texture=asset('openaoe_019fd53f_grid_v3.png'),uv_scale=(20,20),uv_offset=(.60,.90))))

# Untouched accessories, fixed at their reference locations.
bowl=scene.add(fixture(name='green_bowl',file='bowl',at=(0.057,.067,.0055),quat=(0,-.069756,0,.997564),
    finish=Finish(roughness=.20)))
knife=scene.add(fixture(name='yellow_utility_knife',file='utility_knife',
    at=(-0.073,-.143,.007),quat=orient_z((-.73,-.68,0)),finish=Finish(roughness=.4)))
spare=scene.add(fixture(name='spare_screwdriver',file='spare_driver',
    at=(0.063,-.246,.010),quat=orient_z((-.99,.10,0)),finish=Finish(roughness=.3)))
# Long tweezers beside the spare yellow handle, represented by two sprung steel tines at rest.
for i,dy in enumerate([-.0025,.0025]):
    scene.add(rss.box(name=f'tweezers_tine_{i}',half=(.052,.0012,.0008),at=(0.051,-.277+dy,.005),
        quat=(0,0,-.11,.994),static=True,color=(.42,.44,.43),finish=Finish(roughness=.25,metallic=.8)))
# Two loose cotton swabs are visible between the bowl and the yellow tools.
for i,(x,y) in enumerate([(-.005,-.115),(-.015,-.140)]):
    scene.add(rss.StaticSpec(name=f'loose_swab_{i}',asset=rss.AssetSpec(path=asset('loose_swab_fixed.usda')),
        xform=(x,y,.0025,0,0,.70710678,.70710678),finish=Finish(roughness=.85)))
# A stationary inner proxy supports the bag around the unobserved compressed wipes.
scene.add(rss.box(name='wipes_stack',half=(.039,.080,.010),at=(0.14,-.156,.012),
    static=True,color=(.73,.83,.72)))
wrapper_material=replace(CANVAS,areal_density=.055,thickness=.00025,particle_radius=.012,
    friction=.4,shell_young=2e7)
wipes_packet=scene.add(rss.bag(name='mint_wipes_packet',size=(.103,.195),cells=(10,18),
    at=(0.14,-.156,.016),lip=0,lip_angle=0,material=wrapper_material,
    settle_frames=35,color=(1,1,1),
    finish=Finish(roughness=.4,texture=asset('mint_print.png'),uv_scale=(5.13,9.71))))
scene.add(rss.box(name='wipes_snap_lid',half=(.027,.018,.002),at=(0.143,-.102,.033),
    static=True,color=(.75,.88,.77),finish=Finish(roughness=.25)))
# Cotton swabs lie in a translucent sewn plastic pouch on the mint packet.
scene.add(fixture(name='cotton_swabs',file='cotton_swabs',at=(0.154,-.187,.042),
    quat=(0,0,.15,.9887),finish=Finish(roughness=.8)))
plastic_material=replace(CANVAS,areal_density=.035,thickness=.0002,particle_radius=.003,
    friction=.4,shell_young=2e7)
swab_packet=scene.add(rss.bag(name='swab_packet',size=(.088,.096),cells=(10,12),
    at=(0.154,-.187,.042),quat=(0,0,.15,.9887),lip=.006,lip_angle=.2,
    material=plastic_material,settle_frames=20,color=(.93,.96,.90),
    finish=Finish(roughness=.22,opacity=.24,ior=1.45)))

# Required bimanual robot, on a support bar just outside the front table edge.
scene.add(rss.slab(name='robot_support',half=(.12,.48,.025),at=(-0.535,.16,-.025),color=(.20,.21,.21)))
for y in [-.21,.53]:
    scene.add(rss.slab(name=f'robot_support_leg_{y}',half=(.045,.045,.35),at=(-0.535,y,-.40),color=(.16,.17,.17)))
scene.add(rss.robot('yam_bimanual',at=(-0.515,.16,0)))

# Window-side room, entirely geometry except the explicitly distant street vista.
scene.add(rss.slab(name='floor',half=(2,2,.01),at=(0.015,0,-.76),color=(.41,.36,.27)))
for side_name, span, low_y, z0, height in [('left',.70,.91,.64,.426),('right',.36,.18,.65,.42)]:
    scene.add(rss.StaticSpec(name='street_'+side_name+'_outside_window',
        asset=rss.AssetSpec(path=asset('window_'+side_name+'.obj')),
        xform=(.505,0,-.75,0,0,0,1),collide=False,color=(1,1,1),
        finish=Finish(roughness=1,texture=asset('street_'+side_name+'.jpg'),
            uv_scale=(-1/span,1/height),uv_offset=(low_y/span,-z0/height))))
scene.add(rss.slab(name='windowsill_ledge',half=(.060,.20,.004),at=(.445,.29,-.059),color=(.39,.40,.35)))
scene.add(rss.post(name='windowsill_pot',radius=.020,half_height=.020,at=(.420,.29,-.035),color=(.06,.07,.045)))
for i,(dx,dy,z) in enumerate([(-.01,-.015,.015),(.01,.015,.025),(.015,-.01,.018),(-.015,.015,.025)]):
    point=np.array([.420+dx,.29+dy,z])
    base=np.array([.420,.29,-.015])
    stem=point-base
    scene.add(rss.StaticSpec(name=f'windowsill_stem_{i}',shape=ShapeSpec(kind='capsule',radius=.0013,half_height=float(np.linalg.norm(stem))/2),
        xform=(*((point+base)/2),*orient_z(stem)),color=(.06,.10,.035)))
    scene.add(rss.StaticSpec(name=f'windowsill_leaf_{i}',shape=ShapeSpec(kind='sphere',radius=.013),
        xform=(*point,0,0,0,1),color=(.075,.13,.06),finish=Finish(roughness=.85)))
for i,dy in enumerate([-.012,.012]):
    scene.add(rss.StaticSpec(name=f'windowsill_flower_{i}',shape=ShapeSpec(kind='sphere',radius=.007),
        xform=(.420,.29+dy,.035,0,0,0,1),color=(.44,.25,.22),finish=Finish(roughness=.85)))
scene.add(rss.slab(name='outside_beige_wall',half=(.018,.245,.70),at=(0.485,-.415,.20),color=(.83,.81,.68)))
scene.add(rss.slab(name='window_center_mullion',half=(.022,.014,.8),at=(0.45,.195,.25),color=(.045,.041,.030)))
scene.add(rss.slab(name='window_right_frame',half=(.032,.026,.8),at=(0.445,-.69,.25),color=(.14,.13,.10)))
scene.add(rss.slab(name='window_right_track',half=(.015,.010,.8),at=(0.415,-.735,.25),color=(.43,.42,.36)))
scene.add(rss.slab(name='right_room_wall',half=(.6,.025,1.25),at=(0.115,-.80,.25),color=(.76,.71,.60)))
scene.add(rss.box(name='curtain_rail',half=(.05,.29,.015),at=(0.445,1.06,1.05),
    static=True,color=(.52,.48,.37)))
# Secured perimeter for the untouched curtain; the mounting is an explicit assumption.
scene.add(rss.slab(name='curtain_bottom_frame',half=(.05,.29,.008),at=(0.445,1.06,-.60),color=(.52,.48,.37)))
for y in [.79,1.33]:
    scene.add(rss.slab(name=f'curtain_side_frame_{y}',half=(.05,.006,.8115),at=(0.445,y,.2215),color=(.52,.48,.37)))
scene.add(rss.slab(name='far_upper_facade',half=(.02,.65,.65),at=(0.635,.38,.95),color=(.64,.66,.65)))
curtain_material=ClothMaterialSpec(areal_density=.3,thickness=.001,particle_radius=.001,
    edge_ke=.03,edge_kd=.04,tri_kd=.1,friction=.6,zero_rest_angle=False)
scene.add(rss.sheet(name='left_curtain',mesh='mesh',asset=rss.AssetSpec(path=asset('curtain.obj')),
    at=(0.015,0,-.75),held_by='curtain_rail',particle_sets=(('held',lambda p:(p[:,2]>1.03)|(p[:,2]<-.58)|(p[:,1]<.795)|(p[:,1]>1.325)),),
    material=curtain_material,settle_frames=200,color=(.57,.51,.37),finish=Finish(roughness=1)))


# K_rgb supplied by the dataset. The file explicitly has no camera poses.
scene.add(rss.CameraSpec(name='phone',width=1920,height=1080,
    fov_y=75.29523781003185,fx=737.4637451171875,fy=700.0000438319317,cx=960,cy=540,
    xform=(-.24921355,.19479193,1.24323607,-.63605479,.70232595,-.26342929,.1810458)))
scene.add(rss.CameraSpec(name='side',width=1280,height=720,fov_y=50,
    eye=(-.55,-1.0,1.25),look_at=(0,0,.77)))

# Task-owned USD texture references resolve beside their assets when this folder is moved.
