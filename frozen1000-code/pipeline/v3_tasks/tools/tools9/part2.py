from part1 import *
def f23(o,d):
    return dict(core=S(o,'distance','screw_4')+S(o,'mechanism_state')+RX(S(o,'upright'),0.9),notes='remaining screw inserted+seated; device flat top-up (upright tolerance relaxed to 25 deg); other rear screws tightened = PROCESS/unnamed')
sc(P+'5a1-05e7-448f-bd47-4dc597359f7c_seg_1__t0089',f23)
def f24(o,d):
    return dict(core=S(o,'distance','selected_bit')+S(o,'mechanism_state','screwdriver_bit')+S(o,'distance','display_panel')+S(o,'mechanism_state','phone_display'),missing='bit case set down (no check); lift/inspect = PROCESS',notes='bit inserted in screwdriver; display separated from chassis; bit_case_retention separate DETAIL')
sc(P+'5a4-80c0-484d-8e5f-338e67f6ba2d_seg_1__t0000',f24)
def f25(o,d):
    rg=S(o,'distance','o_ring'); rs=S(o,'mechanism_state','o_ring')
    return dict(core=S(o,'distance','cap')+S(o,'mechanism_state','connector_cap')+[CNT(A(rg),'connector',2,basis='mechanism_state==snapped AND distance<=0.024',interim=rg+rs)],notes='cap seated (snap+distance); two interchangeable O-rings counted fitted')
sc(P+'5a6-2903-4308-a2b3-eae2e289cdf8_seg_4__t0275',f25)
def f26(o,d):
    return dict(core=S(o,'distance','rubber_ring')+S(o,'distance','replacement_cap','connector_body')+S(o,'mechanism_state')+S(o,'distance','original_cap'),notes='original cap unscrewed (loose) and set aside at tray; O-ring in body; replacement cap seated; cap-ring distance DETAIL')
sc(P+'5a6-2903-4308-a2b3-eae2e289cdf8_seg_6__t0000',f26)
def f27(o,d):
    tags=['active_tag_%d'%i for i in range(1,6)]
    ds=[setv(c,value=0.03) for c in o if c['args']['b']=='active_bundle']
    return dict(core=[NM('count',dict(items=tags,within='stack on packing table',basis='stacked (supported, centroid within 3 cm xy)'),'>=',5,interim=ds)],notes='5 hangtags stacked; tight 5 mm alignment/pair distances = neatness -> DETAIL; interim relaxed 3 cm',missing='stack set on packing table (no table region name)')
sc(P+'5b7-8420-4dd4-81e6-c162f4455224_seg_2',f27)
sc(P+'5d0-068f-40cb-bc07-091d1ef5735c_seg_2__t0000',lambda o,d:dict(core=S(o,'distance','key_fob')+S(o,'distance','sticker_label','key_fob'),nmc=S(o,'mechanism_state'),nm=['bag seal/open','label adhesion/peel'],notes='fob out of bag; label placed on fob (placement CORE, adhesion not modelled); label-roll distance DETAIL'))
def f29(o,d):
    t6=d.get('level2_checks_tri6',[])
    return dict(core=S(o,'containment','packing_bag')+S(o,'containment','adhesive_label')+t6,nmc=S(o,'mechanism_state'),nm=['bag seal','label adhesion'],notes='bag in white tray; device and cord inside sleeve (promoted from tri6); label on device; seal not modelled; red_device-in-tray duplicates -> DETAIL')
sc(P+'5d7-e834-4e56-8401-5878b5e226b9_seg_2',f29)
sc(P+'5e2-831c-44ef-a2a6-ad20c283f816_seg_2',lambda o,d:dict(core=S(o,'containment','red_device','pe_bag')+S(o,'containment','pe_bag','output_tray')+S(o,'distance','adhesive_label'),nmc=S(o,'mechanism_state'),nm=['bag seal','label adhesion'],notes='device in bag, bag in tray, label on device; lanyard/device-in-tray DETAIL; seal not modelled'))
def f31(o,d):
    return dict(core=[NM('side_of',dict(a='smartphone',ref='phone_chassis',side='left',min_dist=0.09),'>=',1,interim=S(o,'distance','smartphone')),NM('apart',dict(a='cleaning_cloth',b='smartphone'),'>=',1,note='cloth moved aside')]+S(o,'distance','case_cover')+S(o,'distance','selected_bit'),notes='phone slid left (side), cloth aside, case opened (cover apart), bit removed')
sc(P+'5e9-ff56-4360-96a5-670c544f2f42_seg_1__t0000',f31)
sc(P+'5ec-0542-4327-9bd2-c12835055d28_seg_3__t0000',lambda o,d:dict(core=list(o),notes='pin inserted: snap + mated-pose distance'))
sc(P+'5ed-79c0-4be5-8a95-b6e80abbd0d4_seg_4__t0168',lambda o,d:dict(core=S(o,'mechanism_state','frame_snap')+[NM('mated_pose',dict(a='front_frame',b='phone_body'),'<=',0.003)],nmc=S(o,'mechanism_state','film'),nm=['protective film peel/adhesion'],notes='frame aligned and pressed (snap + mated pose); film peel not modelled'))
sc(P+'613-9d53-4dc8-b245-030af80a9554_seg_3__t0000',lambda o,d:dict(core=list(o)+[NM('mated_pose',dict(a='tag_00',b='cap_00'),'<=',0.005,note='selected pair; any tag/cap pair of the heap is valid')],missing='white box set down (no check)',notes='cap pin snapped into tag + mated pose'))
def f35(o,d):
    return dict(core=S(o,'containment')+S(o,'distance')+S(o,'mechanism_state','target_cap'),missing='gather remaining loose pieces into central pile (no pile region/names)',notes='completed tag+cap in box with snap; boxed_cap_snap H0 -> DETAIL; central pile unchecked')
sc(P+'613-9d53-4dc8-b245-030af80a9554_seg_3__t0116',f35)
sc(P+'614-6208-4d98-a3a9-e067718fd1a3_seg_7',lambda o,d:dict(core=S(o,'distance','screw_collar')+S(o,'mechanism_state')+S(o,'distance','connector_body','completed_union'),notes='collar screwed on (seated+distance); connector set beside coupling (distance); finished_area containment duplicate -> DETAIL'))
sc(P+'620-1941-46ad-a533-2cf2c41b0bf4_seg_1__t0261',lambda o,d:dict(core=list(o),attn='nut "carried over" tray: kept as nut in tray region (held-over would be PROCESS)',notes='bolt in box; nut unscrewed (loose+distance) and over/in tray region'))
def f38(o,d):
    pl=S(o,'distance','tag_plastic')+S(o,'distance','tag_barcode')
    return dict(core=[CNT(A(pl),'stack_3',2,basis='distance<=0.025',interim=pl)]+S(o,'distance','tag_printed')+S(o,'distance','plastic_piece')+S(o,'distance','barcode_piece'),notes='plain tags counted on 3rd stack, printed tag on rightmost; pieces removed; stack alignment DETAIL (no check)')
sc(P+'647-5b6e-4bdc-9ca0-6ffe6d883d31_seg_2__t0157',f38)
def f39(o,d):
    return dict(core=[NM('beside',dict(a='handset',b='phone_base',max_gap='one object width'),'<=',1,interim=[]),]+RX(S(o,'upright'),-0.9)+S(o,'distance','battery_cover')+S(o,'mechanism_state'),extra=[],notes='handset beside base; base upside-down (tolerance 25 deg); cord unplugged; battery cover removed and apart; original handset distance>0.2 is video -> DETAIL',attn='beside check has no interim (original measures separation)')
sc(P+'64a-fec0-434a-84de-6115d0a978f9_seg_1__t0000',f39)
def f40(o,d):
    sc_=S(o,'mechanism_state','base_screw'); 
    return dict(core=[CNT(A(sc_),'seated',2,basis='mechanism_state==seated',interim=sc_)]+S(o,'containment','battery_pack')+S(o,'mechanism_state','battery_pack')+S(o,'distance','battery_cover')+S(o,'mechanism_state','battery_cover')+S(o,'distance','handset_plug')+S(o,'mechanism_state','handset_cord')+S(o,'distance','handset','phone_base')+S(o,'containment','precision_driver')+[N('joint_position','>=',-0.17,a='tool_case',joint='lid_hinge',note='case closed (sign assumed)')],notes='base screws, battery pack + cover, handset plug + dock, driver in closed case; upright/duplicate distances DETAIL')
sc(P+'656-5aed-41a2-b4d4-014d600d8f57_seg_2',f40)
def f41(o,d):
    sc_=S(o,'mechanism_state','screw_[123]_fastener')
    return dict(core=[CNT(A(sc_),'seated',3,basis='mechanism_state==seated',interim=sc_)]+S(o,'distance','battery','phone_base')+S(o,'mechanism_state','battery')+S(o,'distance','battery_cover')+S(o,'mechanism_state','battery_cover')+S(o,'mechanism_state','handset_cord')+RX(S(o,'upright'),0.9)+S(o,'distance','handset','phone_base'),notes='base screws, battery plugged/snapped, cover closed, handset cord plugged, phone upright (25 deg), handset docked; handset_plug distance DETAIL; button H0 DETAIL')
sc(P+'662-516f-4a6e-be6d-ddc354a4af3f_seg_2',f41)
def f42(o,d):
    return dict(core=S(o,'containment','precision_handle')+S(o,'containment','driver_bit')+[N('joint_position','>=',-0.17,a='toolkit',joint='lid_hinge',note='case closed (sign assumed)')]+S(o,'distance','back_cover')+S(o,'mechanism_state','back_cover'),notes='bit+handle in toolkit, case closed (start-true qualifier of store change), back cover fitted; device_base-in-back_cover containment (inverted) DETAIL')
sc(P+'66d-0d4a-4e39-90c9-c35f7f8bf5f4_seg_1__t0214',f42)
def f43(o,d):
    return dict(core=S(o,'distance','lid')+S(o,'mechanism_state')+S(o,'containment')+S(o,'distance','carton')+[NM('count',dict(items='NEEDS_NAME:carton flap joints',within='closed',basis='flap joint within 10deg of closed'),'>=',1,note='NEEDS_NAME: carton flap joints')],missing='close flaps (no flap joint/measure name found in a verified form)',attn='NEEDS_NAME: carton flap joints',notes='lid on jar (xy + screw seated), jar in carton, carton beside packed boxes')
sc(P+'92a-1f97-468a-9847-5339f366f884_seg_1__t0133',f43)
sc(P+'b05-efde-4423-83b2-4f0d5cf39cb2_seg_1__t0000',lambda o,d:dict(core=[NM('beside',dict(a='pin_bag',b='ring_05',max_gap='one object width'),'<=',1)],nm=['bag open/seal'],missing='spread rings for access: unmeasured',notes='pin bag beside rings; original >0.22 m separation = video distance -> DETAIL'))

def f22b(o,d):
    return dict(core=S(o,'distance','screw_2')+S(o,'mechanism_state','front_right_screw')+S(o,'distance','screw_3'),proc=S(o,'distance','screwdriver'),missing='tighten existing screw (start-true seated -> DETAIL/PROCESS)',notes='second screw installed + seated in front-right bracket; next screw collected at front-left bracket; screwdriver position PROCESS')
sc(P+'59e-953c-4dcc-83ee-732f60b95f2d_seg_1__t0160',f22b)
