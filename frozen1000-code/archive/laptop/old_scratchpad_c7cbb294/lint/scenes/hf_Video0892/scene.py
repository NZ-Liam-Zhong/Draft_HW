"""Printer tending: physical device keys, paper drawer, toner cover and cartridge seats."""
from dataclasses import replace
import math
import robosimstudio as rss
from robosimstudio.core.render.room import LAB
from robosimstudio_materials.paper import PAPER
from printer_parts import Part, box, cyl
from robosimstudio.core.render.finish import Finish
WHITE = (0.72, 0.73, 0.70)
SILVER = (0.47, 0.49, 0.48)
DARK = (0.035, 0.043, 0.042)
GREEN = (0.12, 0.64, 0.38)
QY = (math.sqrt(.5), 0., 0., math.sqrt(.5))
physics = replace(rss.MUJOCO_500HZ.with_backend("paper", rss.backend("vbd", iterations=20)),
                  coupling=rss.coupler("one_way"))
scene = rss.Scene(cell="void", physics=physics,
    name="egoinfinity__Video_08923159b4a5__codex",
    render=replace(LAB, scenery="", key_intensity=1.4, ambient=(2.0,2.0,2.0)))
def slab(name, at, half, color=WHITE):
    return scene.add(rss.slab(name=name, at=at, half=half, color=color))
# Open printer shell; tray and toner bay have usable interiors.
slab("printer", (0., .293, .62), (.30, .025, .57))
slab("printer_left", (-.287, -.005, .496), (.013, .273, .446))
slab("printer_right", (.287, -.005, .496), (.013, .273, .446))
slab("printer_base", (0., -.005, .095), (.274,.273,.045), DARK)
slab("tray_bay_floor", (0., -.005, .487), (.273,.272,.008), DARK)
slab("toner_bay_floor", (0., -.005, .688), (.273,.272,.009), DARK)
slab("printer_top", (0., -.005, .964), (.30,.315,.020))
slab("output_recess", (0., .175, 1.033), (.28,.105,.045), DARK)
slab("scanner_lower", (0., .025, 1.095), (.301,.29,.025), DARK)
slab("scanner_lid", (0., .025, 1.134), (.30,.29,.012), SILVER)
slab("scanner_lid_top", (-.115, .025, 1.156), (.18,.28,.010), WHITE)
slab("document_feeder", (.13, .09, 1.177), (.145,.18,.018), DARK)
slab("feeder_top", (.13, .10, 1.201), (.136,.165,.006), SILVER)
for x in (-.004,.264):
    slab(f"feeder_rail_{x}", (x,.10,1.215), (.004,.158,.008), DARK)
for n,z in enumerate((.235,.355),2):
    slab(f"lower_drawer_{n}", (0.,-.294,z), (.27,.018,.056))
    slab(f"lower_handle_{n}", (0.,-.324,z+.02), (.087,.018,.009), SILVER)
tray_shapes = (
    box((0.,0.,0.),(.254,.25,.006),SILVER),
    box((-.249,0.,.026),(.005,.25,.02),DARK),
    box((.249,0.,.026),(.005,.25,.02),DARK),
    box((0.,.245,.025),(.243,.005,.019),DARK),
    box((0.,-.259,.039),(.272,.014,.047),WHITE),
    box((0.,-.286,.059),(.084,.015,.009),WHITE),
    box((-.165,0.,.022),(.005,.163,.016),GREEN),
    box((.165,0.,.022),(.005,.163,.016),GREEN),
    box((0.,.17,.021),(.163,.005,.015),GREEN),
)
scene.add(Part(name="tray_1", at=(0.,-.002,.513), shapes=tray_shapes,
               motion="slide", upper=.43, mass=1.5, friction=2.0))
cover_shapes=(box((0.,0.,0.),(.272,.010,.135),WHITE),
              box((0.,-.019,.116),(.085,.010,.008),WHITE),
              box((0.,-.011,-.01),(.025,.001,.003),(0.65,.025,.045)),
              box((-.174,-.0108,.060),(.060,.0005,.036),(1.,1.,1.)))
scene.add(Part(name="toner_cover", at=(0.,-.305,.807), shapes=cover_shapes,
              motion="hinge", axis=(1.,0.,0.), pivot=(0.,0.,-.145), upper=1.57,
              mass=.85, friction=.25,
              labels=((3,"assets/printer_label.png",(1/.12,1/.072)),)))
scene.add(rss.snap("cover_latch", "printer", "toner_cover", break_force=45., break_torque=.12))
def toner_shapes(color):
    parts=[cyl((0.,.015,0.),.034,.155,color,QY),
           cyl((0.,-.158,0.),.030,.018,DARK,QY),
           box((0.,-.183,0.),(.021,.009,.018),DARK),
           box((0.,.015,-.032),(.020,.132,.004),DARK)]
    for i in range(10):
        parts.append(cyl((0.,-.125+i*.029,0.),.036,.0035,SILVER,QY))
    return tuple(parts)
toner_at=(-.207,-.060,.895)
scene.add(Part(name="old_black_toner", at=toner_at, shapes=toner_shapes((.12,.14,.14)), mass=.55))
scene.add(rss.snap("old_toner_seat", "printer", "old_black_toner", break_force=30.))
scene.add(Part(name="spare_black_toner", at=(.79,-.12,.869), shapes=toner_shapes((.15,.17,.18)), mass=.55))
scene.add(rss.snap("spare_toner_seat", "printer", "spare_black_toner", break_force=30., state="separate",
                   mated=(-.207,-.353,.275,0.,0.,0.,1.)))
for n,x,col in (("cyan",-.102,(.28,.42,.44)),("magenta",.003,(.40,.18,.24)),("yellow",.108,(.60,.54,.23))):
    scene.add(rss.cylinder(name=f"{n}_toner", at=(x,-.06,.895), radius=.034, half_height=.157,
                           quat=QY, color=col, static=True))
slab("control_console", (.157,-.251,1.003), (.165,.091,.014), DARK)
slab("display", (.103,-.248,1.018), (.078,.059,.001), (.075,.095,.115))
slab("card_reader", (.186,-.073,1.009), (.103,.069,.021), SILVER)
for r in range(4):
    for c in range(3):
        slab(f"key_{r}_{c}", (.217+c*.022,-.20-r*.020,1.020), (.008,.006,.002),(.14,.15,.15))
scene.add(rss.cylinder(name="power_cap", at=(.300,-.185,1.021), radius=.009, half_height=.003,
                       mass=.006, color=(.15,.22,.64)))
scene.add(rss.button("printer_power", "power_cap", on="control_console", travel=.003,
                     press_force=4., latch=True, state="on"))
scene.add(rss.box(name="wake_cap", at=(.242,-.296,1.021), half=(.009,.007,.003), mass=.005, color=(.24,.25,.25)))
scene.add(rss.button("printer_wake", "wake_cap", on="control_console", travel=.001,
                     press_force=3., latch=True, states=("asleep","awake")))
slab("start_key", (.286,-.303,1.020), (.015,.008,.002),(.04,.44,.55))
slab("status_lamp", (.007,-.330,1.021), (.009,.003,.002),(.74,.035,.04))
slab("side_ledge", (.805,.08,.815), (.395,.38,.018),(.73,.73,.66))
slab("ledge_support", (.835,.14,.403),(.31,.30,.395),(.67,.67,.59))
scene.add(rss.paper(name="paper_supply", size=(.297,.210), cells=(28,20),
                    at=(.86,-.20,.8336), material=PAPER))
scene.add(rss.paper(name="paper_in_tray", size=(.297,.210), cells=(28,20),
                    at=(-.1485,-.105,.5196), material=PAPER))
for n,y in enumerate((.15,.26)):
    slab(f"toner_box_{n}", (.70,y,.866), (.23,.048,.032),(.52,.34,.14))
slab("cabinet_bank", (-1.13,.105,.95), (.78,.36,.95),(.46,.46,.42))
for n,(x,hw) in enumerate(((-.65,.292),(-1.15,.192),(-1.55,.192),(-1.84,.092))):
    slab(f"cabinet_door_{n}", (x,-.267,.96),(hw,.010,.93),(.75,.75,.72))
    slab(f"cabinet_handle_{n}", (x+hw-.065,-.290,.89),(.031,.010,.008),(.43,.45,.44))
    for z in (.42,1.32):
        slab(f"cabinet_hinge_{n}_{z}",(x-hw+.022,-.281,z),(.005,.005,.029),(.56,.57,.55))
slab("back_notice_board", (0.,.358,1.45),(.31,.016,.31),(.44,.24,.055))
for n,x in enumerate((-.15,.09)):
    slab(f"notice_{n}", (x,.339,1.55),(.10,.001,.14),(.82,.81,.76))
slab("right_wall",(1.27,.02,1.4),(.025,.62,1.4),(.79,.79,.74))
slab("rear_wall",(0.,.52,1.4),(2.0,.024,1.4),(.69,.68,.62))
slab("window",(1.241,.035,1.55),(.004,.41,.43),(.91,.94,.94))
for y in (-.39,.46):
    slab(f"window_frame_{y}",(1.226,y,1.55),(.017,.015,.45),WHITE)
slab("window_sill",(1.17,.035,1.10),(.08,.44,.018),WHITE)
slab("floor",(0.,-.15,-.012),(2.8,2.5,.010),(.12,.135,.13))
slab("robot_pedestal",(0.,-1.03,.335),(.32,.20,.335),(.17,.18,.18))
scene.add(rss.robot("yam_bimanual", at=(0.,-1.03,.693,0.,0.,math.sqrt(.5),math.sqrt(.5))))
scene.add(rss.RegionSpec(name="tray_paper_region",frame="tray_1",xy_ranges=(-.16,-.17,.16,.17),z_range=(.006,.065)))
scene.add(rss.RegionSpec(name="ledge_region",frame="",xy_ranges=(.42,-.28,1.19,.44),z_range=(.833,1.03)))
scene.add(rss.CameraSpec(name="first_frame",width=896,height=504,fov_y=59,
                         eye=(-.62,-1.02,1.50),look_at=(-1.01,-.22,1.10)))
scene.add(rss.CameraSpec(name="printer_view",width=896,height=504,fov_y=48,
                         eye=(.02,-.79,1.51),look_at=(0.,-.04,1.055)))
scene.add(rss.CameraSpec(name="overview",width=896,height=504,fov_y=58,
                         eye=(1.95,-2.5,2.05),look_at=(0.,-.08,.83)))

# Surface artwork is generic label artwork, not a projected camera image.
scene.add(rss.slab(name="cabinet_notice",at=(-1.52,-.278,1.47),half=(.073,.001,.171),
    color=(1.,1.,1.),finish=Finish(texture="assets/cabinet_notice.png",uv_scale=(1/.146,1/.342),uv_offset=(.5,.5))))
scene.add(rss.slab(name="card_reader_print",at=(.186,-.073,1.0305),half=(.099,.065,.0005),
    color=(1.,1.,1.),finish=Finish(texture="assets/card_reader_label.png",uv_scale=(1/.198,1/.130),uv_offset=(.5,.5))))
for n in range(15):
    slab(f"radiator_fin_{n}",(.46+n*.042,-.205,.45),(.015,.026,.25),(.73,.73,.67))
slab("radiator_valve",(.419,-.221,.713),(.025,.026,.021),WHITE)
slab("left_door_frame",(-1.97,-.07,1.05),(.025,.15,1.05),DARK)
slab("left_door_glass",(-2.01,-.07,1.06),(.010,.14,.98),(.22,.24,.24))
