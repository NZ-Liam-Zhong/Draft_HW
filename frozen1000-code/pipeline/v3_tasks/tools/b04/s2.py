from hh import *
E_='egoinfinity__Video_'
TS=lambda a:{"measure":"joint_position","args":{"a":a,"b":"tray_slide"},"op":"<=","value":0.005,"units":"m","hold_s":1.0,"note":"tray closed: prismatic position ~0"}
CH=lambda a:{"measure":"joint_position","args":{"a":a,"b":"cover_hinge"},"op":"<=","value":0.1,"units":"rad","hold_s":1.0,"note":"cover closed within ~6 deg"}
L=[
S(E_+'d2a9bf69354a',core=list(range(7)),notes="flip = PROCESS (no measure); desk region not defined"),
S(E_+'d410871d7d6b',core=list(range(6)),notes="stool starts upside down already"),
S(E_+'d4a010880b48',core=[0,1,2,3,4,5,{"from":5,"args":{"a":"frame_b","b":"frame_a"}},cnt("ring_front_bolt,ring_rear_bolt,upper_cross_bolt,lower_cross_bolt","tray_top",4)],
 notes="bolts-in-tray added (named); frame_b separation added from check 5"),
S(E_+'d64d8e6b8aa6',core=[0,1,2,3,4,5,6,7],core_missing="fasteners placed on desk: no desk region (NEEDS_NAME)",notes="fasteners separately on desk not checkable"),
S(E_+'d72a5ea6d4d9',core=list(range(11)),notes="snaps 5-8 are removal (separate) states; frames laid separately: no frame-frame check in original"),
S(E_+'d76ec4df9960',core=[6,cnt("ring_screw_1..4,upper_center_screw,lower_center_screw","white_tray",6),13,14,15,17],
 detail=[0,1,2,3,4,5,16],dropped=list(range(7,13)),notes="screw loose states imply in-tray; frames stacked(17 holds at start; qualifies flat 14-15); containment rigid origin-only"),
S(E_+'de5fb0a992b7',core=list(range(11)),notes="join broken states 5-7 = removal states; tray/frames laid on round_table by height"),
S(E_+'df8655086bac',core=[0,1,2,TS("tray_1")],process=[3,4],not_modelled=["printer_power_wake_sleep_state"],
 core_missing="printer wake/sleep power state not modelled (PROCESS); picked-up replacement = held (PROCESS)",notes="tray closed via joint_position tray_slide (name from manifest); paper region origin-only"),
S(E_+'e32e6641f94e',core=[1,{"measure":"containment","args":{"a":"new_black_toner","b":"toner_socket"},"op":">=","value":0.95,"hold_s":1.0,"note":"mated pose; origin-inside"},3,CH("printer")],
 detail=[2,4,5],process=[0],not_modelled=["printer_sleep_power_state"],
 core_missing="drawer closed: NEEDS_NAME drawer joint; printer closed via cover_hinge (name from manifest)",notes="old toner removed core; cover closed holds at start, qualifies toner replace"),
S(E_+'e9676a18c09e',core=[cnt("load_paper_1..3",{"ranges":[-0.25,-0.26,0.16,0.15],"z_range":[0.52,0.62]},3),TS("printer"),
  {"measure":"containment","args":{"a":"new_black_toner","b":"NEEDS_NAME:new toner bay region"},"op":">=","value":0.95,"hold_s":1.0},CH("printer"),6],
 detail=[1,2],process=[0],not_modelled=["copier_sleep_power_state"],core_missing="new toner bay region NEEDS_NAME",notes="old toner on cabinet = core 6"),
]
save('s2.json',L)
