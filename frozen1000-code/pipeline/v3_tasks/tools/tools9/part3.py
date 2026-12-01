from part2 import *
def f45(o,d):
    pen=S(o,'containment','pencil|next_pencil'); stk=[setv(c,value=0.03) for c in o if c['measure']=='distance' and 'finished_carton_region' in str(c['args'].get('b'))]
    fl=[c for c in o if c['measure']=='distance' and 'closure_seat' in str(c['args'].get('b_set',''))]
    return dict(core=[CNT(A(pen),'right_carton_00',12,basis='containment',interim=pen)]+RX(S(o,'distance','active_carton','finished_carton_region')+S(o,'distance','right_carton_00','finished_carton_region'),0.03),nmc=fl,nm=['carton flap fold/tuck'],notes='12 pencils counted in carton; closed carton stacked and new carton placed on the stack (5 mm relaxed to 3 cm); flap tuck not modelled')
sc(P+'dd5-92ec-46aa-9205-9e3f86f5b2d4_seg_4',f45)
def f46(o,d):
    scr=S(o,'distance','scrap')
    return dict(core=S(o,'distance','flower_center')+[CNT(A(scr),'cleared (>0.25 m from flower)',5,basis='distance>0.25',interim=scr)],missing='set finished flower down; petals spread evenly (no check; evenness DETAIL)',notes='center pressed in; 5 scraps cleared (all, >=90% rounds up to 5)')
sc('openaoe__raw_139350_seg_19__t0094',f46)
def f47(o,d):
    cs=S(o,'containment')
    return dict(core=[CNT(A(cs),'processed_cartons',3,basis='containment',interim=cs)],nmc=S(o,'mechanism_state'),nm=['adhesion/stick effect'],notes='3 cartons arranged in processed region; dot-sticking not modelled')
sc('openaoe__raw_150570_seg_3__t0055',f47)
def f48(o,d):
    n=S(o,'containment','nut'); b=S(o,'containment','bracket'); c=S(o,'containment','clip')
    return dict(core=[CNT(A(n),'zip_bag',5,interim=n),CNT(A(b),'zip_bag',2,interim=b),CNT(A(c),'zip_bag',2,interim=c)],nmc=S(o,'mechanism_state'),nm=['zipper seal'],notes='5 nuts, 2 brackets, 2 clips counted in bag (origin-only containment); zip closure not modelled')
sc('openaoe__raw_162251_seg_81',f48)
def f49(o,d):
    pr=S(o,'containment'); 
    return dict(core=[CNT(A(pr),'shelf_target',5,interim=pr)]+S(o,'joint_position'),proc=S(o,'height'),notes='carton opened; 5 boxes on shelf; second bundle lifted out (held height) = PROCESS')
sc('openaoe__raw_162253_seg_23',f49)
sc('openaoe__raw_165054_seg_11',lambda o,d:dict(core=[N('joint_position','>=',1.43,a='safety_glasses',joint='left_temple_hinge'),N('joint_position','>=',1.43,a='safety_glasses',joint='right_temple_hinge')],proc=list(o),notes='final folded glasses (both temple hinges) from sibling scene 165056 thresholds; held above table in hand = PROCESS',attn='folded thresholds copied from scene 165056 (names verified in this scene)'))
sc('openaoe__raw_165056_seg_3',lambda o,d:dict(core=S(o,'joint_position')+[NM('supported_on',dict(a='safety_glasses',b='table'),'>=',0.5,interim=S(o,'distance'))],notes='both temples folded; glasses set on table (support, 50% footprint); far_fixture distance interim'))
def f52(o,d):
    pt=S(o,'containment')
    return dict(core=S(o,'distance','yellow_bin_1')+[CNT(A(pt),'leftmost_compartment',2,basis='containment AND upright<=25deg',interim=pt+S(o,'upright'))],nm=['box flap fold'],notes='organizer moved onto lap support; 2 hubs standing (upright<=25deg) in leftmost compartment; flap opening not modelled (tri6 kept); side-by-side distance DETAIL')
sc('raw_7543ceeac700',f52)
def f53(o,d):
    ct=S(o,'containment'); sn=S(o,'mechanism_state','carrier_snap_component')
    return dict(core=[CNT(A(ct),'carrier cavities',3,basis='containment AND mechanism_state==snapped',interim=ct+sn)],notes='3 loose components counted pressed into empty cavities (interim per-cavity, not permutation tolerant); preloaded snaps H0 -> DETAIL')
sc('reka__0b49f28c-00a8-49e3-96a8-28704adacf1a__t0060',f53)
sc('reka__10fd8fae-53f8-4ada-ab7f-bb1d9519d328__t0003',lambda o,d:dict(core=S(o,'distance','enclosure','stand_top_0'),proc=S(o,'distance','angle_grinder'),nm=['grinding/smoothing effect'],missing='enclosure turned: end orientation not named (upright 0.65 DETAIL)',notes='enclosure on stand; grinder contact PROCESS'))
def f55(o,d):
    cv=S(o,'distance','cover'); nu=S(o,'distance','nut'); ns=S(o,'mechanism_state')
    return dict(core=[CNT(A(cv),'target pumps',3,basis='distance<=0.018',interim=cv),CNT(A(nu),'pump studs',6,basis='mechanism_state==seated AND distance<=0.008',interim=nu+ns),N('containment','>=',0.9,a='impact_wrench',b='wrench_bin',note='origin-only containment')],notes='3 covers on pumps, 6 nuts seated on studs, wrench back in bin')
sc('reka__1b4829c7-7652-42fd-b929-6e70ccf6f41a__t0635',f55)
sc('reka__1b858b3d-01d8-446b-a60e-2ba1b49c895c__t0037',lambda o,d:dict(core=[NM('apart',dict(a='working_wire',b='electronic_component'),'>=',1,interim=list(o))],nm=['wire untwist'],notes='wire and component in separate piles (apart); untwist not modelled; pliers PROCESS'))
def f57(o,d):
    return dict(core=S(o,'distance','core_mounted')+S(o,'distance','core_blank_2'),nm=['marking','start power'],missing='press start / mark / recap / repeat = PROCESS or unmodelled',notes='finished core on cart, blank core on spindle; blank_1-cart distance DETAIL (odd)')
sc('reka__1ce31a2a-85d6-4ca0-8eb4-2e692678cb13__t0180',f57)
def f58(o,d):
    out=S(o,'containment'); pn=S(o,'distance','pin_'); cv=S(o,'distance','cover_'); st=S(o,'mechanism_state')
    return dict(core=[CNT(A(out),'output_slot_*',4,interim=out),CNT(A(pn),'carrier_*',4,basis='mechanism_state==snapped AND distance<=0.012',interim=pn+[c for c in st if 'pin' in c['args']['a']]),CNT(A(cv),'carrier_*',8,basis='mechanism_state==snapped AND distance<=0.018',interim=cv+[c for c in st if 'cover' in c['args']['a']])],notes='4 carriers in open row slots (any slot), 4 pins and 8 covers fitted (counted)')
sc('reka__1daa36d2-da5a-4cb7-b9e3-8ed25f3a21e7__t0140',f58)
def f59(o,d):
    sh=S(o,'containment','shell'); 
    return dict(core=S(o,'containment','base_part')+[CNT(A(sh),'finished_unit_zone',2,interim=sh)]+S(o,'distance','shell_lower')[:1]+S(o,'distance','shell_upper','base_part')+S(o,'mechanism_state'),notes='base + 2 shells snapped (state+distance) and in finished zone; shell-shell distance DETAIL')
sc('reka__2b058cea-d63d-45c2-9c55-8e8495a462a3__t0017',f59)
def f60(o,d):
    return dict(core=S(o,'distance','motherboard')+S(o,'distance','assembly_frame')+S(o,'distance','upper_shield')+S(o,'mechanism_state')+[NM('apart',dict(a='back_cover',b='phone_core'),'>=',1,note='rear cover left aside'),N('containment','>=',0.9,a='phone_core',b='NEEDS_NAME:tray region',note='phone set in tray')],missing='tray region name',attn='NEEDS_NAME: tray region',notes='board transferred, shield and housing snapped; donor board separate; phone in tray; cover aside')
sc('reka__3e9e20dd-a053-4cd4-bef6-4650f7122d44',f60)
def f61(o,d):
    cks=[]
    for b in range(1,6):
        ds=[c for c in o if c['measure']=='distance' and c['args']['b']=='breaker_%d'%b]
        sn=[c for c in o if c['measure']=='mechanism_state' and c['args']['a'] in ['din_clip_snap_%02d'%i for i in range(3*b-2,3*b+1)]]
        cks.append(CNT(A(ds),'breaker_%d'%b,3,basis='mechanism_state==snapped AND distance<=0.036',interim=ds+sn))
    return dict(core=[NM('apart',dict(items=['breaker_%d'%i for i in range(1,6)]),'>=',1,note='five breaker groups separated')]+cks,notes='5 breakers separated; 3 clips per breaker counted (per-breaker group)')
sc('reka__40e69391-6795-4a70-a3e3-3055bec9d400__t0785',f61)
def f62(o,d):
    st=S(o,'mechanism_state')
    return dict(core=[CNT(A(st),'seated',5,basis='mechanism_state==seated',interim=st)],notes='5 housing screws counted seated; 0.205 m distances DETAIL')
sc('reka__46e2faf5-c805-41a2-8c62-e6e5fb993684__t0009',f62)
sc('reka__4cd5d709-8ad8-411a-a138-48bb895e083b__t0267',lambda o,d:dict(core=list(o),notes='casing separated, shields + 4 parts in seats (containment+snap), both halves in finished zone'))
def f64(o,d):
    gs=S(o,'containment')
    return dict(core=[CNT(A(gs),'alignment_zone',4,interim=gs)],nm=['scrape effect'],notes='4 groups in alignment zone; spacing DETAIL; scraping not modelled')
sc('reka__518f8e5f-67ac-406b-ae48-221379233d6f__t0555',f64)
sc('reka__629b69c2-e80f-4a54-b5f3-bf68a4bf8be3__t0037',lambda o,d:dict(core=[],proc=S(o,'distance'),nm=['filing/scraping effect'],attn='NO_CORE: support/turn/scrape only; upright 0.3 DETAIL',notes='tool contact PROCESS'))
def f66(o,d):
    wp=S(o,'distance','workpiece')
    return dict(core=S(o,'distance','feed_strip')+[CNT(A(wp),'feed_strip',2,basis='distance<=0.12',interim=wp),N('containment','>=',0.9,a='NEEDS_NAME:stamped parts',b='blue_bin')],nm=['press stamping effect'],missing='stamped parts dropped into blue bin: part names absent',attn='NEEDS_NAME: stamped parts',notes='strip advanced, pair loaded; press controls PROCESS; heights DETAIL')
sc('reka__71471c9a-f8aa-42ec-a247-4f3a2dae7c5b__t0037',f66)
def f67(o,d):
    sp=S(o,'containment')
    return dict(core=S(o,'distance','speaker_1')+[CNT(A(sp),'tested_left_region',2,interim=sp),NM('mated_pose',dict(a='loose_label',b='speaker_black'),'<=',0.01,note='white label on black speaker (placement)')],proc=S(o,'joint_position'),nmc=S(o,'mechanism_state'),nm=['label adhesion','LED inspection'],notes='first speaker on rear shelf, next two counted in left region, label placed on black speaker; presses PROCESS; speaker_black height DETAIL')
sc('reka__76c672b0-412d-4b36-ab5e-28b985c542ea__t0370',f67)
sc('reka__7bf0b61c-6f51-4a91-83d2-0fb1009492f9__t0019',lambda o,d:dict(core=list(o),notes='both spoon parts fitted (distance+snap), base on conveyor'))
sc('reka__87721617-f096-41f3-8f18-6fb3bb3f5327__t0106',lambda o,d:dict(core=S(o,'distance'),proc=S(o,'joint_position'),notes='bar at target (3 mm); feed-wheel turn PROCESS; stop-feed = history'))
def f70(o,d):
    c=S(o,'containment')
    return dict(core=[CNT(A(c),'output_bin',2,interim=c)],nm=['press stamping effect'],notes='2 inserts counted in bin; stamping not modelled')
sc('reka__9dd3de94-2d15-4dc2-ba45-a9d9c7f65d9b__t1086',f70)
def f71(o,d):
    cv=S(o,'distance','loose_cover'); cs=S(o,'mechanism_state','cover_[12]_snap')
    l=S(o,'containment','breaker_0[1-5]','tested_left'); r=S(o,'containment','breaker_(0[6-9]|10)','tested_right')
    return dict(core=[CNT(A(cv),'covered breakers',2,basis='mechanism_state==snapped AND distance<=0.018',interim=cv+cs),CNT(A(l),'tested_left',5,interim=l),CNT(A(r),'tested_right',5,interim=r)],proc=S(o,'joint_position'),notes='2 covers fitted; first two tested batches (5+5) at rear; switch flips PROCESS; third batch heights/within-batch spacing DETAIL')
sc('reka__b29e3f7c-1857-4dd2-9e95-737fb7096744__t0072',f71)
sc('reka__b6d67e92-e97e-48f2-8602-e8949b122cf5__t0150',lambda o,d:dict(core=list(o),notes='shields + 4 right-half parts seated (distance+snap), both halves in finished area'))
def f73(o,d):
    cks=[]
    for b in range(1,5):
        c=[x for x in o if x['measure']=='containment' and 'base_%d_hole'%b in x['args']['b']]
        s=[x for x in o if x['measure']=='mechanism_state' and x['args']['a'] in ['screw_%d_fasten'%i for i in (2*b-1,2*b)]]
        cks.append(CNT(A(c),'base_%d'%b,2,basis='containment AND mechanism_state==seated',interim=c+s))
    cv=S(o,'containment','base_[123]$','outgoing_conveyor')
    return dict(core=cks+[CNT(A(cv),'outgoing_conveyor',3,interim=cv)]+S(o,'containment','base_4','work_area'),notes='2 screws per base (4 groups), 3 bases to conveyor (any 3), 4th base left in work area; button H0 DETAIL')
sc('reka__bc821fc8-1261-49d9-96e1-80eed38d7433__t0015',f73)
def f74(o,d):
    cks=[]
    for b in (1,2):
        ds=[x for x in o if x['measure']=='distance' and x['args']['b']=='base_%d'%b]
        ss=[x for x in o if x['measure']=='mechanism_state' and x['args']['a'].startswith('base_%d_'%b)]
        cks.append(CNT(A(ds),'base_%d'%b,2,basis='mechanism_state==snapped AND distance<=0.012',interim=ds+ss))
    cb=[x for x in o if x['measure'] in('distance','height') and x['args']['a'] in('base_1','base_2')]
    return dict(core=cks+[CNT(['base_1','base_2'],'conveyor_belt',2,basis='distance<=0.23 AND height>=0.82',interim=cb)],notes='each base gets 2 inserts (snapped); both assemblies on conveyor (counted)')
sc('reka__cc1abf16-dd8d-4631-ad86-673756ada234__t0182',f74)
def f75(o,d):
    g=S(o,'distance','gasket'); fl=S(o,'distance','flange')
    return dict(core=[CNT(A(g),'gasket_seat_*',4,basis='distance<=0.008',interim=g),CNT(A(fl),'flange_seat_*',4,basis='distance<=0.008',interim=fl)],notes='4 gaskets and 4 flanges seated (counted)')
sc('reka__ced3eaa9-be76-42a7-b450-455d3a208a23__t0176',f75)
def f76(o,d):
    ds=S(o,'distance'); st=S(o,'mechanism_state')
    return dict(core=[CNT(A(ds)[:7],'casings',7,basis='mechanism_state==snapped AND distance<=0.035',interim=ds[:7]+st)],attn='count 7 taken from video (instruction gives none); pin_07 stays separate',notes='7 brass contacts inserted; casing row layout DETAIL; snap_07 separate H0 -> DETAIL')
sc('reka__efa05883-4d34-4381-bc44-31906a61f8bc__t0048',f76)
sc('reka__f47e1c26-eb96-4d92-a86e-b9c897a6b40f__t0605',lambda o,d:dict(core=list(o),nm=['cutting/sawing effect'],missing='six blocks crosscut (cutting not modelled)',notes='remaining strip in rest region; cutting not modelled'))
def f78(o,d):
    return dict(core=[CNT(A(o),'box_interior',2,interim=list(o))],notes='2 cubes counted in box')
sc('simreal__2_cube_ego',f78)
sc('simreal__banana_plate_ego',lambda o,d:dict(core=S(o,'containment'),notes='banana on plate; out-of-bowl distance implied -> DETAIL'))
sc('simreal__wipe_beam_ego',lambda o,d:dict(core=list(o),nm=['wipe effect'],notes='cloth set down in front-of-beam region (centroid/85%); wipe not modelled'))
json.dump(rows,open('rows9.json','w'))
print(len(rows))
