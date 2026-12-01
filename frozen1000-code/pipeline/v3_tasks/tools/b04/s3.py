from hh import *
E_='egoinfinity__Video_'
JP=lambda a,j,v,u,n="":{"measure":"joint_position","args":{"a":a,"joint":j},"op":"<=","value":v,"units":u,"hold_s":1.0,"note":n or "closed"}
CT=lambda a,b:{"measure":"containment","args":{"a":a,"b":b},"op":">=","value":0.95,"hold_s":1.0,"note":"mated pose; rigid origin-inside"}
PWR="printer_sleep_power_state"
L=[
S(E_+'ea8a915eea9f',core=list(range(10)),notes="screws laid on surface not checked (no check in original, no region)",core_missing="screws on work surface: no region (NEEDS_NAME)"),
S(E_+'ec17967d6780',core=[0,1,2,3,4,5,6,cnt("ring_front_screw,ring_back_screw,cross_upper_screw,cross_lower_screw","tray_interior",4)],
 detail=[11,12],dropped=[7,8,9,10],notes="4 screw containments -> one count"),
S(E_+'ed2a305838d7',core=[0,CT("replacement_black_toner","black_toner_socket"),cnt("paper_load_0..2",{"ranges":[-0.265,-0.25,0.265,0.25],"z_range":[0.66,0.72]},3),JP("printer","tray_slide",0.005,"m","tray closed"),JP("printer","cover_hinge",0.1,"rad","front cover closed")],
 detail=[1,6],process=[2],dropped=[3,4,5],not_modelled=[PWR],notes="closure holds at start: explicitly named 'close drawer and front cover'"),
S(E_+'f0cf6e1afc2a',core=[CT("spare_toner","black_toner_socket"),1,2,JP("printer","drawer_1_slide",0.005,"m","drawer 1 closed"),JP("printer","cover_hinge",0.1,"rad","printer closed")],
 detail=[0],process=[3],not_modelled=[PWR],notes="spare in socket; closure holds at start but named"),
S(E_+'f5ba7223ceb2',core=[1,{"measure":"containment","args":{"a":"new_black_toner","b":"NEEDS_NAME:leftmost toner socket region"},"op":">=","value":0.95,"hold_s":1.0},cnt("load_paper_0..4",{"ranges":[-0.254,-0.292,0.254,0.227],"z_range":[0.447,0.51]},5)],
 detail=[2],process=[0,8,9],dropped=[3,4,5,6,7],not_modelled=[PWR],core_missing="new toner socket region NEEDS_NAME",notes="no closing clause in instruction"),
S(E_+'f6fe3701c544',core=[0,2,4,6,8,ck("NEEDS_MEASURE:count",">=",4,group="seat_screw_1..4",apart_from="seat",min_dist=0.18)],dropped=[1,3,5,7],core_missing="set aside on table: no region (NEEDS_NAME)",notes="center thread threaded=loosened"),
S(E_+'f72a09b484d8',core=[6,7,8,9,10,11,ck("NEEDS_MEASURE:count",">=",6,group="central_nut,central_bolt,leg_fastener_*",apart_from="seat",min_dist=0.17),
  ck("distance","> ",0.2) if False else {"measure":"distance","args":{"a":"leg_frame_x","b":"seat"},"op":">","value":0.2,"units":"m","hold_s":1.0},{"measure":"distance","args":{"a":"leg_frame_y","b":"seat"},"op":">","value":0.2,"units":"m","hold_s":1.0}],
 dropped=[0,1,2,3,4,5],notes="'freeing both frames' check added (no frame check in original)"),
S(E_+'f8a56768d6de',core=[0,1,2,3,4,5,6,7,8],detail=[9,10],core_missing="all parts on desk: no region (NEEDS_NAME)"),
S(E_+'fe08e4541625',core=[cnt("leg_frame_a,leg_frame_b","frames_zone",2),cnt("screw_1..4,spacer_1..4,central_bolt,washer,nut","hardware_zone",11)],
 detail=[26,27,28,29,30],dropped=list(range(0,26)),notes="thread states DETAIL (twin notes threads not simulated)"),
S(E_+'pitchshift_7ffde585c14e',core=[CT("relay_replacement","relay_socket"),2,3,4],detail=[0,1],
 notes="doors closed hold at start but named 'close both cabinets'; old relay stored in top compartment region"),
]
save('s3.json',L)
