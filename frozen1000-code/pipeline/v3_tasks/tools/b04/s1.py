from hh import *
E_='egoinfinity__Video_'
P=lambda n:ck("NEEDS_MEASURE:count",">=",n,group="stool_parts",inside="parts area")
L=[
S(E_+'bb15a8926986',core=[0,1,2,3,4,5,6],not_modelled=[],process=[],
 core_missing="hardware-on-table: NEEDS_NAME:table region for spacers/nut",notes="flip stool = PROCESS (no measure); frames separation core; spacers beside tools not checkable without region (NEEDS_NAME)"),
S(E_+'bb38f9559636',core=[0,1,2,3,4,5,6,cnt("seat,leg_frame_a,leg_frame_b,seat_screw_1..4,spacer_1..4,central_bolt,central_nut","parts_on_desk",13)],
 detail=[7]+list(range(8,18)),dropped=list(range(18,31)),notes="13 per-part containments -> one count; spacer/screw/bolt distances DETAIL; flip = PROCESS"),
S(E_+'bf036a05b465',core=[0,1,2,3,4,5,{"from":5,"args":{"a":"leg_frame_b"}}],detail=[6],
 core_missing="on-workbench region not defined (NEEDS_NAME)",notes="second frame separation added from check 5 (instruction names both frames); frame-frame distance DETAIL"),
S(E_+'c1b3487b4439',core=[0,1],notes="partial loosening only; state threaded = no longer seated"),
S(E_+'c5e968096780',core=[0,1,2,3,4,6,7,cnt("seat,leg_frame_a,leg_frame_b,retainer_east/west/north/south,center_bolt,center_nut","disassembled_parts_area",9)],
 detail=[5,8],dropped=list(range(9,18))),
S(E_+'c795c9fdb7f2',core=[0,1,2,3,4,5,6,7,8,
  ck("NEEDS_MEASURE:count",">=",4,group="spacer_1..4",apart_from="seat",min_dist=0.2),
  ck("NEEDS_MEASURE:count",">=",4,group="leg_screw_1..4",apart_from="seat",min_dist=0.2)],
 dropped=list(range(9,17)),notes="per-item spacer/screw distances -> counts; 'beside the seat' = apart from seat; no region named"),
S(E_+'c83dd270fb28',core=[0,1,2,3,4,5,6,ck("NEEDS_MEASURE:count",">=",4,group="spacer_1..4",apart_from="screw_1..4",min_dist=0.045),11],
 detail=[12],dropped=[7,8,9,10],notes="flip = PROCESS"),
S(E_+'c90edfac4866',core=[0,1,2,3,4,5,6,cnt("seat,leg_frame_1,leg_frame_2,central_bolt,central_nut,seat_screw_1..4,spacer_1..4","disassembly_area",13)],
 detail=list(range(7,22)),dropped=list(range(22,35))),
S(E_+'cc3164fc8ec2',core=list(range(9)),notes="tray lift + frames apart; desk placement implicit in height"),
S(E_+'d2919ee29613',core=[0,1,2,3,4,5,6,7,8,9,10,11,ck("NEEDS_MEASURE:side_of",">=",1,a="tray_top",ref="start_position",dir="right")],
 core_missing="",notes="join states 6-8 are removal (broken) states; tray 'to the right' needs side_of; check5 centre_bolt_top threaded = loosened; fold flat = height<0.06"),
]
save('s1.json',L)
