"""A desk disassembly and cleaning twin. Metres; world tabletop z=0.75.
All manipulated rigid objects are free. No routine or pose-writing hooks.
"""
from dataclasses import replace
from pathlib import Path
import json
import numpy as np
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from scipy.spatial.transform import Rotation

ROOT=Path(__file__).parent
fit=json.loads((ROOT/'assets/camera_fit.json').read_text())
K=json.loads((ROOT/'ref/camera.json').read_text())['K_rgb']
q=Rotation.from_matrix(np.array(fit['R']).T).as_quat()
phone=rss.CameraSpec(name='phone',width=1920,height=1080,fx=K[0][0],fy=K[1][1],cx=960,cy=540,fov_y=74.9368373815607,xform=tuple(fit['eye'])+tuple(q))
physics=replace(rss.BAG_60HZ,substeps=8,collision=rss.CollisionSpec(contact_ke=1e5,contact_kd=500,rigid_gap=.0001))
scene=rss.Scene(physics=physics,cell='void',name='optical_drive_cleaning',render=replace(LAB,scenery='',key_intensity=1.3,ambient=(1.0,1.0,1.0)))
scene.add(phone)
# Desk support and a separate robot mounting shelf behind the near edge.
scene.add(rss.slab(name='desk',half=(.83,.42,.025),at=(-.04,.277,.725,0,0,-.09406,.995566),color=(.58,.57,.54),finish=Finish(roughness=.44,texture=str(ROOT/'assets/desk_grain.png'),uv_scale=(3,3))))
scene.add(rss.slab(name='robot_mount',half=(.42,.19,.025),at=(0,-.46,.725),color=(.22,.23,.24)))
scene.add(rss.robot('yam_bimanual',at=(0,-.49,.772,0,0,.70710678,.70710678)))
scene.add(rss.slab(name='desk_seam',half=(.001,.400,.00008),at=(-.273,.300,.75008,0,0,-.12755,.99183),color=(.035,.035,.033)))
# Main movable objects, supported rather than held in the absent person's hands.
scene.add(rss.body(name='optical_drive',asset=str(ROOT/'assets/optical_drive.usda'),at=(.033,-.047,.7631),quat=(0,0,-.065,.997885),friction=.8,ke=1e6,kd=1000,finish=Finish(roughness=.6,metallic=.15)))
scene.add(rss.body(name='toolkit',asset=str(ROOT/'assets/toolkit.usda'),at=(-.205,.045,.7546),quat=(0,0,-.065,.997885),friction=.8,ke=1e6,kd=1000))
# The cover is removable, not hinged. It is seated separately for a stable start.
scene.add(rss.body(name='black_faceplate',asset=str(ROOT/'assets/black_faceplate.usda'),at=(-.305,.045,.7516),quat=(0,0,-.065,.997885),friction=.8,ke=1e6,kd=1000))
scene.add(rss.body(name='screwdriver',asset=str(ROOT/'assets/screwdriver.usda'),at=(.145,-.044,.7553),friction=.8,ke=1e6,kd=1000))
scene.add(rss.sheet(name='purple_cloth',size=(.19,.158),cells=(14,12),at=(-.53,.235,.7505),material=replace(rss.materials.TERRY_TOWELLING,shell='membrane',thickness=.001,particle_radius=.0005,zero_rest_angle=True),color=(.18,.02,.48),settle_frames=100,settle_substeps=8))

# Surrounding fixtures and desk objects. Background fixtures did not move in the clip.
scene.add(rss.articulated(name='keyboard',asset=str(ROOT/'assets/keyboard.usda'),at=(0,.20,.7581),fixed_base=True,finish=Finish(roughness=.53)))
scene.add(rss.sheet(name='mouse_mat',size=(.198,.260),cells=(12,16),at=(.225,-.166,.7503),material=replace(rss.materials.TERRY_TOWELLING,shell='membrane',thickness=.0005,particle_radius=.0003),color=(.62,.69,.84),finish=Finish(roughness=.9,texture=str(ROOT/'assets/mousemat_print.png'),uv_scale=(1/.198,1/.26)),settle_frames=100,settle_substeps=8))
scene.add(rss.articulated(name='mouse',asset=str(ROOT/'assets/mouse.usda'),at=(.332,-.073,.7656),fixed_base=True,finish=Finish(roughness=.38)))
scene.add(rss.articulated(name='drink_bottle',asset=str(ROOT/'assets/drink_bottle.usda'),at=(-.05,.294,.7502),fixed_base=True,finish=Finish(roughness=.45)))
scene.add(rss.articulated(name='metal_jar',asset=str(ROOT/'assets/metal_jar.usda'),at=(-.357,.231,.7502),fixed_base=True,finish=Finish(roughness=.36,metallic=.75)))
scene.add(rss.articulated(name='paperclip_box',asset=str(ROOT/'assets/paperclip_box.usda'),at=(.262,.196,.7561),fixed_base=True))
scene.add(rss.articulated(name='monitor',asset=str(ROOT/'assets/monitor.usda'),at=(.04,.36,.75),fixed_base=True,finish=Finish(roughness=.38)))
scene.add(rss.articulated(name='printer',asset=str(ROOT/'assets/printer.usda'),at=(.547,-.018,.8376),fixed_base=True,finish=Finish(roughness=.4)))
scene.add(rss.articulated(name='organizer',asset=str(ROOT/'assets/organizer.usda'),at=(.43,.34,.753),fixed_base=True))
scene.add(rss.box(name='red_pack',half=(.044,.027,.012),at=(-.604,.252,.7621),static=True,color=(.70,.45,.43),finish=Finish(roughness=.35,texture=str(ROOT/'assets/red_pack_print.png'),uv_scale=(1/.088,1/.054))))
scene.add(rss.box(name='usb_adapter',half=(.025,.017,.013),at=(-.20,.327,.7631),static=True,color=(.69,.70,.66)))
scene.add(rss.box(name='power_supply',half=(.05,.034,.015),at=(.21,.363,.7651),static=True,color=(.025,.029,.035)))
scene.add(rss.box(name='orange_lighter',half=(.035,.012,.009),at=(.287,.269,.7591),static=True,color=(.80,.16,.015)))
scene.add(rss.box(name='usb_key',half=(.007,.025,.003),at=(.05,.31,.7531),static=True,color=(.3,.045,.037)))
# Notebook covers and a stack of paper: the covers are rigid fixtures; the loose sheet is paper.
for i,(col,z) in enumerate([((.18,.23,.40),.756),((.74,.75,.72),.768),((.80,.40,.015),.780)]):
 scene.add(rss.box(name=f'notebook_{i}',half=(.16,.115,.006),at=(-.40,.525,z),static=True,color=col))
scene.add(rss.paper(name='loose_paper',size=(.21,.15),cells=(14,10),at=(-.49,.440,.787),color=(.89,.89,.85),settle_frames=100,settle_substeps=8))
# Packaging is a sewn shell bag, not a rigid proxy; contents are outside this clip's task.
from robosimstudio_materials.bag import CANVAS
film=replace(CANVAS,thickness=.0002,particle_radius=.0015,areal_density=.12,shell_young=2.5e6,friction=.6)
scene.add(rss.bag(name='yellow_snack_bag',size=(.075,.068),cells=(10,8),at=(-.293,.226,.752),lip=.003,lip_angle=.3,material=film,color=(.91,.65,.04),finish=Finish(roughness=.55,texture=str(ROOT/'assets/snack_print.png'),uv_scale=(1/.075,1/.068)),settle_frames=100,settle_substeps=8))
scene.add(rss.bag(name='orange_wrapper',size=(.113,.055),cells=(12,6),at=(-.465,.128,.752),quat=(0,0,.70710678,.70710678),lip=.008,lip_angle=.4,material=film,color=(.80,.54,.26),opacity=.55,settle_frames=100,settle_substeps=8))
# Desk wiring uses the rod material. No cable grasp latch or extra finger colliders.
for name,at,along,length,col,bow in [
 ('mouse_cable',(.352,-.020,.7525),(0,1,0),.10,(.55,.56,.51),.035),
 ('white_cable',(.11,.455,.7519),(1,0,0),.22,(.73,.74,.70),.045),
 ('black_cable',(.12,.560,.7519),(1,0,0),.27,(.025,.028,.032),-.03)]:
 scene.add(rss.rod(name=name,at=at,along=along,length=length,radius=.0018,segments=24,color=col,bow_range=(bow,bow),mu_surface=.8,mu_cable=.8,mu_gripper=.8,contact_gap=.0005,bend_ke=3e-5,bend_kd=.005,allow_grasp_latch=False,filter_fingertip_scenery=False))
# Right-hand blue tools are rigid, resting in the organizer's compartments.
scene.add(rss.box(name='blue_tool',half=(.016,.072,.018),at=(.468,.34,.7741),static=True,color=(.015,.19,.44)))
scene.add(rss.cylinder(name='spray_can',radius=.025,half_height=.09,at=(.48,.46,.84),static=True,color=(.52,.64,.58)))
# Furniture visible below the desk. Upholstery is a soft body on a rigid support.
scene.add(rss.slab(name='sofa_base',half=(.37,.22,.18),at=(-.68,-.35,.18),color=(.025,.23,.27)))
scene.add(rss.slab(name='sofa_back',half=(.37,.055,.18),at=(-.68,-.52,.46),color=(.025,.25,.28)))
scene.add(rss.sponge(name='sofa_seat',size=(.69,.30,.075),cells=(12,6,2),at=(-.68,-.315,.361),color=(.03,.32,.36),material=rss.SoftMaterialSpec(young=2e5,poisson=.2,density=80,mass_damping=10,stiffness_damping=.03),settle_frames=100,settle_substeps=8))
scene.add(rss.sponge(name='grey_cushion',size=(.25,.20,.07),cells=(8,6,2),at=(-.73,-.32,.44),color=(.40,.41,.40),material=rss.SoftMaterialSpec(young=2e5,poisson=.2,density=80,mass_damping=10,stiffness_damping=.03),settle_frames=100,settle_substeps=8))
# Structural supports and the pale room/floor are geometry, never a projected frame.
for i,(x,y) in enumerate([(-.75,.52),(.48,.52),(-.60,-.02),(.47,-.10)]):
 scene.add(rss.slab(name=f'desk_leg_{i}',half=(.025,.025,.35),at=(x,y,.35),color=(.38,.39,.38)))
scene.add(rss.slab(name='mount_pedestal',half=(.20,.15,.35),at=(.06,-.48,.35),color=(.19,.20,.21)))
scene.add(rss.slab(name='room_floor',half=(2.5,2.5,.006),at=(0,0,-.006),color=(.43,.43,.42)))
scene.add(rss.slab(name='back_wall',half=(2.5,.025,1.3),at=(0,1.4,1.3),color=(.75,.75,.72)))
