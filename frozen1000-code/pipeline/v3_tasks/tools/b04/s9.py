from hh import *
P='eval_1__'
UP=dict(upright=True,tilt_deg_max=25)
L=[
S(P+'c35b01e8d80b444fa1a8d42e91d0de18',core=[cnt("tag_1..tag_6","tag_stack_1",6,mode="within 0.025 m of stack"),11],detail=[6,7,8,9],process=[10],dropped=[0,1,2,3,4,5],not_modelled=["band_tension"]),
S(P+'c5a56d60b76b446bb2d54b5832b5f32d',core=[cnt("spool_1,spool_2,prepacked_spool_11..13","third compartment",5,**UP),cnt("spool_3..spool_7","fourth compartment",5,**UP),cnt("spool_8..spool_10","fifth compartment",3,**UP)],
 detail=list(range(20,46))+list(range(46,59))+list(range(59,73)),dropped=list(range(0,20)),
 notes="HUMAN: instruction says 12 spools but orig checks cover 10 new spools (box has 12 extra_box_spool); per-compartment targets from orig; prepacked first/second compartments + not-on-floor = preservation DETAIL; aligned rows DETAIL"),
S(P+'c65d2c082b594aaeb6931447547ec51b',core=[cnt("part_1..part_8","yellow_storage_tray third compartment",3,**UP),cnt("part_1..part_8","yellow_storage_tray fourth compartment",5,**UP)],dropped=list(range(16)),notes="'aligned rows' DETAIL (no measure)"),
S(P+'c70c044e4d7d48be8b4b8ddd6f9359bb',core=[0,2],detail=[1,3]),
S(P+'c780c43dde614942adbf2a3473188fe6',core=[cnt("hub_1..hub_5","yellow_organizer_tray second compartment from left",2,**UP),cnt("hub_1..hub_5","yellow_organizer_tray middle compartment",3,**UP)],dropped=list(range(10)),notes="orig upright 0.6428 (~50 deg) -> 25 deg"),
S(P+'d01470107841404ab87e48bd3b2cd847',core=[0],detail=[1,2]),
S(P+'d04481a67f2f4cf795ae8cfc29d9c445',core=[0,2],detail=[1,3],notes="upper receptacle slot named"),
S(P+'d0e009cf4eaa43a0b5920861b1a01757',core=[0,1],detail=[2],notes="any available socket"),
]
save('s9.json',L)
