from spec9 import *
P='openaoe__raw_019ff'
def f(o,d): 
    return dict(core=S(o,'upright','terminal')+S(o,'containment','tissue')+[
      NM('mated_pose',dict(a='rear_cover',b='terminal'),'<=',0.005,note='rear cover refit: mated-pose geometry'),
      NM('count',dict(items='NEEDS_NAME:corner screws',within='NEEDS_NAME:screw holes',basis='mechanism_state==seated'),'>=',4,note='corner screw names/mechanism absent in released scene')],
      nm=['wipe effect'],missing='corner screws secured (no screw names in scene)',attn='NEEDS_NAME: corner screws; tissue-on-right relies on used_tissue_region being right of terminal',notes='face-up + tissue region kept; wipe not modelled')
sc(P+'440-22b1-4e56-91d1-a9afb8d8f89a_seg_4',f)
sc(P+'462-5b18-44a7-ba58-b642d3aa231a_seg_1__t0022',lambda o,d:dict(core=S(o,'mechanism_state')+S(o,'distance','task_cap')+S(o,'distance','task_base'),notes='screw cap seated (state + mated distance) and assembly placed with finished pieces (right)'))
sc(P+'476-acf6-402f-be0a-3d4adcba7b43_seg_1__t0061',lambda o,d:dict(core=S(o,'containment')+S(o,'mechanism_state'),missing='turn unit over/inspect: ambiguous end state, PROCESS only',notes='screw_02 seated in hole (region + state); turn-over/inspect not checked'))
sc(P+'48a-933f-4e40-aacc-3449083f6931_seg_1__t0000',lambda o,d:dict(core=list(o),notes='open toolkit (hinge+latch), back cover & battery removed (distance+state), ribbon unplugged (state only, no pair geometry available)'))
def f5(o,d):
    scr=S(o,'mechanism_state'); 
    return dict(core=[CNT(A(scr),'loose',6,basis='mechanism_state==loose',interim=scr)],proc=S(o,'joint_position'),extra=[],notes='6 panel fasteners removed counted (state); per-screw distance thresholds from video -> DETAIL; drill trigger PROCESS; turning enclosure over has no check (ambiguous)',missing='turn enclosure to expose rear panel (no orientation named)')
sc(P+'4ae-9a09-464a-9b39-569f64a49f52_seg_1__t0030',f5)
sc(P+'4cb-41b9-4546-ae9a-e380d2602444_seg_2',lambda o,d:dict(core=list(o),nm=['wipe effect'],missing='terminal placed back on workbench (no check)',notes='sensor module reseated: containment + snap; wipe not modelled'))
sc(P+'4e1-f694-41ed-9798-e37370e9c935_seg_3__t0000',lambda o,d:dict(core=S(o,'joint_position')+S(o,'containment'),notes='carton opened (hinge) and inner tray in right-of-carton region; distance/height from video -> DETAIL',nm=['box flap fold']))
def f8(o,d):
    return dict(core=S(o,'mechanism_state','cover_snap')+[NM('mated_pose',dict(a='dome_cover',b='camera_housing'),'<=',0.005,note='dome cover mated pose')]+S(o,'distance','white_component')+S(o,'mechanism_state','component_connector'),missing='component set on bench (no region)',notes='component removed (state+distance); dome cover snapped needs mated-pose geometry')
sc(P+'4e1-f694-41ed-9798-e37370e9c935_seg_3__t0120',f8)
def f9(o,d):
    return dict(core=S(o,'distance','selected_bit')+S(o,'distance','screwdriver_handle')+[N('joint_position','>=',-0.17,a='toolbox',joint='lid_hinge',note='case closed: lid hinge within ~10 deg of 0 (sign of opening assumed negative); starts closed -> qualifier of handle-removal')],notes='bit inserted in handle socket (mated distance; containment>=0.25 DETAIL), handle out of case, case closed (named clause, true at start, qualifies change-check)')
sc(P+'4f3-3ca1-419e-a433-dbdf025d2e18_seg_1__t0000',f9)
def f10(o,d):
    return dict(core=S(o,'mechanism_state')+[NM('mated_pose',dict(a='keypad_membrane',b='keypad_frame'),'<=',0.003),NM('side_of',dict(a='keypad_frame',ref='calculator_base',side='right',min_dist=0.1),'>=',1,interim=S(o,'distance','keypad_frame')),NM('mated_pose',dict(a='circuit_board',b='calculator_base'),'<=',0.005,note='board turned back into base')],proc=S(o,'distance','white_wiper'),nm=['wipe effect'],notes='membrane fitted (snap + mated pose), assembled keypad right of base, board back in base; wiper contact PROCESS')
sc(P+'50b-fa65-48d9-8583-3f6d2d705baf_seg_4__t0196',f10)
sc(P+'50b-fa65-48d9-8583-3f6d2d705baf_seg_4__t0276',lambda o,d:dict(core=list(o)+[NM('mated_pose',dict(a='keypad_insert',b='front_casing'),'<=',0.003),NM('mated_pose',dict(a='circuit_board',b='keypad_insert'),'<=',0.003)],notes='both seatings snapped + mated-pose geometry (rule e)'))
def f12(o,d):
    st=S(o,'mechanism_state'); ds=S(o,'distance')
    return dict(core=[CNT(A(ds),'seat_*',3,basis='mechanism_state==seated AND distance<=0.002',interim=st+ds)],notes='3 interchangeable screws counted seated at seats; upright DETAIL')
sc(P+'51b-af4e-4b04-941a-c09ca3cc4752_seg_6__t0128',f12)
def f13(o,d):
    return dict(core=S(o,'distance','screwdriver')+S(o,'distance','loose_bit')+S(o,'distance','bit_case_lid')+S(o,'mechanism_state','bit_case_lid'),nm=['wipe effect','cloth fold'],missing='back cover refit (only start-true check -> DETAIL); containment of tools in case only distance-proxied',notes='tools in case (distance proxy), case lid closed (distance+snap); cloth fold/wipe not modelled; cloth-beside-phone DETAIL')
sc(P+'52d-46b5-44a8-ae51-e6084f8070f4_seg_4',f13)
def f14(o,d):
    sc_=S(o,'distance','screw_[12]'); lo=S(o,'mechanism_state')
    return dict(core=S(o,'distance','component_bracket')+[CNT(A(sc_),'screw_tray',2,basis='distance<=0.06',interim=sc_),CNT(A(lo),'loose',4,basis='mechanism_state==loose',interim=lo)],notes='bracket removed, 4 screws loosened (count), 2 removed screws counted in tray (tray count 2 from video: instruction says removed screws)')
sc(P+'576-d46e-433b-b21e-4129a14f999f_seg_3__t0127',f14)
def f15(o,d):
    return dict(core=[NM('side_of',dict(a='phone_cover',ref='phone_body',side='right',min_dist=0.08),'>=',1,interim=S(o,'distance','phone_cover'))]+S(o,'distance','case_sleeve')+S(o,'mechanism_state','case_sleeve')+S(o,'distance','selected_bit,screwdriver')+S(o,'distance','selected_bit','screwdriver_handle')+S(o,'mechanism_state','bit_handle'),notes='cover removed to right; case opened; bit inserted (snap+mated distance); tray snaps/bit-tray distance DETAIL')
sc(P+'582-3b33-41cf-a554-8af1e6d74009_seg_1__t0000',f15)
def f16(o,d):
    return dict(core=S(o,'mechanism_state','flex_connector')+S(o,'containment'),nm=['wipe effect'],missing='ribbon seated mated-pose geometry (no ribbon distance check)',notes='ribbon plugged; battery in right-of-phone region; wipe not modelled; bond H0 DETAIL')
sc(P+'582-3b33-41cf-a554-8af1e6d74009_seg_3__t0118',f16)
sc(P+'582-3b33-41cf-a554-8af1e6d74009_seg_3__t0215',lambda o,d:dict(core=list(o)+[NM('mated_pose',dict(a='battery',b='phone_chassis'),'<=',0.003),NM('mated_pose',dict(a='bottom_module',b='phone_chassis'),'<=',0.003)],notes='battery & bottom module snapped + mated-pose geometry needed (rule e)',attn='names battery/bottom_module/phone_chassis unverified: see lint'))
def f18(o,d):
    scr=S(o,'mechanism_state','screw_[1-4]_joint'); dist=S(o,'distance','screw_')
    return dict(core=S(o,'distance','back_cover')+S(o,'mechanism_state','back_cover_snap')+[CNT(A(dist),'screw_hole_*',4,basis='mechanism_state==seated AND distance<=0.006',interim=scr+dist)],notes='cover pressed on (distance+snap); 4 screws counted seated')
sc(P+'583-d327-4fc5-aaa4-5627319424d1_seg_1__t0249',f18)
sc(P+'587-6976-441c-84f0-a190ddad8ae4_seg_1__t0000',lambda o,d:dict(core=S(o,'upright'),proc=S(o,'distance')+S(o,'height'),extra=[],nm=['wipe effect'],notes='device tilted (upright<=0.75 means tilted); wipe not modelled; cloth contact PROCESS; height DETAIL'))
def f19(o,d): return dict(core=[],proc=list(o),nm=['wipe effect','cloth pick-up/wipe'],attn='NO_CORE: instruction = wipe + pick up tool only',notes='only wipe/pick-up named; checks are held-tool/cloth contact = PROCESS')
sc(P+'587-6976-441c-84f0-a190ddad8ae4_seg_2__t0175',f19)
sc(P+'587-6976-441c-84f0-a190ddad8ae4_seg_3__t0000',lambda o,d:dict(core=[],proc=list(o),nm=['wipe effect','cloth fold'],attn='NO_CORE: inspect/fold/wipe only',notes='all named actions unmodelled; cloth checks PROCESS'))
sc(P+'587-6976-441c-84f0-a190ddad8ae4_seg_3__t0265',lambda o,d:dict(core=list(o)+[NM('mated_pose',dict(a='top_cover',b='chassis'),'<=',0.005)],notes='cover_fit snapped + mated-pose geometry (rule e)'))
def f22(o,d):
    return dict(core=S(o,'distance','rear_cover')+S(o,'mechanism_state','rear_cover'),nm=['wipe effect'],missing='battery reinstalled & cover pressed closed then reopened: reinstall only start-true state -> DETAIL/PROCESS',notes='final = rear cover open (distance + snap separate)')
sc(P+'59c-0782-4627-b86f-5cbe50fdab4e_seg_1__t0000',f22)
