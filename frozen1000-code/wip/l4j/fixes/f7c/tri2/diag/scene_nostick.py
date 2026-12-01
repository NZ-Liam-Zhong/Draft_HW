"""Six clips, peelable release liner and closable flexible packaging bag."""
from dataclasses import replace
from pathlib import Path
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio.core.render.finish import Finish
from robosimstudio_materials.bag import CANVAS
from robosimstudio_materials.paper import PAPER

ROOT = Path(__file__).parent
scene = rss.Scene(cell="bench_075", name="egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d", physics=rss.SEAL_500HZ,
    render=replace(LAB, scenery="", key_intensity=1.7, ambient=(1.5,1.5,1.5)))
scene.add(rss.robot("yam_bimanual"))
# A real tabletop, slightly over the default bench; bins are stationary fixtures.
scene.add(rss.slab(name="worktop", half=(.297,.85,.008), at=(0,0,.008), color=(.90,.87,.77)))
WHITE=(.88,.88,.82)
def tray(name,x,y,l,w,h,color):
    scene.add(rss.slab(name=name, half=(l/2,w/2,.002), at=(x,y,.018), color=color))
    for side in (-1,1):
        if name == "display_box":
            eh=.11 if side==1 else h
            scene.add(rss.slab(name=f"{name}_end_{side}",half=(.002,w/2,eh/2),at=(x+side*(l/2-.002),y,.020+eh/2),color=color))
        else:
            # Actual handle openings, with a bottom rail, upper rail and two posts.
            xx=x+side*(l/2-.002)
            scene.add(rss.slab(name=f"{name}_end_{side}",half=(.002,w/2,.011),at=(xx,y,.031),color=color))
            scene.add(rss.slab(name=f"{name}_rim_{side}",half=(.002,w/2,.004),at=(xx,y,.058),color=color))
            for sign in (-1,1):
                scene.add(rss.slab(name=f"{name}_handle_post_{side}_{sign}",half=(.002,(w-.065)/4,.006),at=(xx,y+sign*(w+.065)/4,.048),color=color))
        scene.add(rss.slab(name=f"{name}_side_{side}",half=(l/2-.004,.002,h/2),at=(x,y+side*(w/2-.002),.020+h/2),color=color))
tray("pin_bin",.055,.015,.22,.14,.042,WHITE)
# Bin moved +40 mm in x so its floor and end wall sit clear of the bag flap,
# adhesive strip and liner, which rest on the worktop beside it (2026-11-15 tri2).
tray("bag_bin",.095,-.145,.22,.15,.042,WHITE)
tray("display_box",.12,.215,.23,.20,.055,(.40,.67,.79))
# A 4 mm card ledge leaves the lower pin jaw a path below the card.
scene.add(rss.slab(name="card_rest",half=(.044,.002,.002),at=(-.13,.0365,.018),color=WHITE))
scene.add(rss.slab(name="card_rest_far",half=(.044,.002,.002),at=(-.13,.0935,.018),color=WHITE))
# The target card is supported rather than held in a human hand.
scene.add(rss.box(name="backing_card",half=(.045,.0325,.0007),at=(-.13,.065,.0207),mass=.004,friction=.5,color=(.95,.92,.84)))
PAPER_SKIN=replace(PAPER,shell_young=8e5,particle_radius=.00035)
scene.add(rss.sheet(name="card_paper",size=(.089,.064),cells=(12,8),at=(-.1745,.033,.02175),material=PAPER_SKIN,settle_frames=0,color=(.95,.92,.85),finish=Finish(texture=str(ROOT/"assets/card_print.png"),uv_scale=(1/.089,1/.064))))
scene.add(rss.stick("card_lamination","card_paper",on="backing_card",break_force=None,reach=.001,hold=.1))
PIN=rss.AssetSpec(path=str(ROOT/'assets/bobby_pin.obj'),collision_paths=tuple(str(ROOT/f'assets/pin_collider_{i}.obj') for i in range(3)))
for i in range(6):
    name=f"bobby_pin_{i+1}"
    scene.add(rss.body(name=name,asset=PIN,at=(.04,.015+(i-2.5)*.015,.0235),mass=.0015,friction=.5,color=(.025,.023,.024),finish=Finish(roughness=.24,metallic=.65)))
    scene.add(rss.snap(f"clip_{i+1}","backing_card",name,break_force=5.0,state="separate",mated=(.023,(i-2.5)*.009,0,0,0,0,1)))
# Flexible film. Seal omitted after the loaded rigid-content retention test failed.
# See REPORT.md and run/cold_retention.json; no hidden attachment substitutes for it.
FILM=replace(CANVAS,thickness=.00015,areal_density=.10,shell_young=1e6,particle_radius=.002,friction=.4)
scene.add(rss.bag(name="plastic_bag",size=(.125,.090),cells=(20,14),at=(-.115,-.15,.020),material=FILM,lip=.018,lip_angle=0,settle_frames=0,color=(.90,.93,.95),opacity=.22,finish=Finish(roughness=.12,opacity=.22)))
# A narrow dynamic carrier represents the adhesive coating on the extended lip.
scene.add(rss.box(name="adhesive_strip",half=(.0075,.039,.0006),at=(-.032,-.15,.0166),mass=.002,friction=.5,color=(.91,.91,.82)))
#scene.add(rss.stick("flap_carrier_bond","plastic_bag",on="adhesive_strip",break_force=None,reach=.006,hold=1.0))
scene.add(rss.sheet(name="release_liner",size=(.007,.078),cells=(2,14),at=(-.032,-.189,.01755),material=PAPER_SKIN,settle_frames=0,color=(.99,.96,.91)))
#scene.add(rss.stick("liner_adhesion","release_liner",on="adhesive_strip",break_force=.06,reach=.001,hold=50))
# Backdrop is actual geometry, never a projected frame.
scene.add(rss.slab(name="wall",half=(.008,1.6,.85),at=(.32,0,.85),color=(.66,.70,.71)))
for j in (-.48,-.08,.34,.73):
    scene.add(rss.slab(name=f"wall_seam_{j}",half=(.001,.0008,.65),at=(.310,j,.65),color=(.43,.49,.50)))
scene.add(rss.CameraSpec(name="ego",width=1280,height=720,fov_y=57,eye=(.16,-.02,1.31),look_at=(.71,0,.90)))
scene.add(rss.CameraSpec(name="side",width=1280,height=720,fov_y=48,eye=(.47,-.85,1.12),look_at=(.59,0,.80)))
FREE_OBJECTS=["backing_card","card_paper",*[f"bobby_pin_{i}" for i in range(1,7)],"plastic_bag","adhesive_strip","release_liner"]

# Sparse stock avoids an explosive rigid pile while preserving the supply bins.
for row,xx in enumerate((-.021,.108)):
    for j in range(8):
        nn=f"stock_pin_{row}_{j}"
        scene.add(rss.body(name=nn,asset=PIN,at=(xx,-.035+j*.014,.0235),mass=.0015,friction=.5,color=(.025,.023,.024),finish=Finish(roughness=.24,metallic=.65)))
        FREE_OBJECTS.append(nn)
for j in range(3):
    nn=f"spare_card_{j}"
    scene.add(rss.sheet(name=nn,size=(.09,.065),cells=(12,8),at=(.014+j*.004,-.29-j*.003,.0165+j*.001),material=PAPER_SKIN,settle_frames=0,color=(.97,.95,.89),finish=Finish(texture=str(ROOT/"assets/card_print.png"),uv_scale=(1/.09,1/.065))))
    FREE_OBJECTS.append(nn)
scene.add(rss.bag(name="spare_bag",size=(.125,.09),cells=(20,14),at=(.09,-.145,.024),material=FILM,lip=.018,lip_angle=0,settle_frames=0,color=(.93,.96,.98),opacity=.18,finish=Finish(roughness=.10,opacity=.18)))
FREE_OBJECTS.append("spare_bag")
# The display contains three laid-down flexible completed sleeves; upright dense
# stacks from the clip are reduced to keep each physical package accessible.
for j,at in enumerate(((.13,.168,.024),(.13,.262,.024),(.13,.215,.030))):
    nn=f"display_sleeve_{j}"
    scene.add(rss.bag(name=nn,size=(.125,.09),cells=(14,10),at=at,material=FILM,lip=.012,lip_angle=0,settle_frames=0,color=(.93,.96,.98),opacity=.20,finish=Finish(roughness=.10,opacity=.20)))
    FREE_OBJECTS.append(nn)
scene.add(rss.slab(name="display_label",half=(.0003,.087,.020),at=(.0027,.215,.046),color=(.97,.97,.94),finish=Finish(texture=str(ROOT/"assets/display_label.png"),uv_scale=(1/.174,1/.04))))
# A pink timer and a blank packing sheet are visible on the far right.
scene.add(rss.box(name="timer",half=(.036,.025,.009),at=(.205,-.425,.025),mass=.07,color=(.83,.35,.43),finish=Finish(texture=str(ROOT/"assets/timer_face.png"),uv_scale=(1/.072,1/.050))))
FREE_OBJECTS.append("timer")
scene.add(rss.sheet(name="packing_sheet",size=(.16,.15),cells=(14,12),at=(-.005,-.50,.0165),material=PAPER_SKIN,settle_frames=0,color=(.93,.93,.91)))
FREE_OBJECTS.append("packing_sheet")
