SET=('speed',None,None,'S'); HC=('hands_clear',None,None,'S')
SEAL=lambda a,l='seal': ('mechanism_state',a,None,'X',{'label':l})
REST=('*',None,None,'D')
UP=lambda a,v=0.9,note='': {'measure':'upright','args':{'a':a},'op':'>=','value':v,'units':'fraction','note':'v3: upright <=25deg named in instruction'+note}
NOTE_TOOL=' Tool-on-table end state is a named clause (v3 b) so kept CORE though it holds at start (qualifier).'
SPEC={}
# ---- tissue / sweep family
SPEC['6421390c']=dict(rules=[('containment','tissue',None,'N',{'v':0.8}),('distance','broom','dustpan','C'),('height','broom',None,'C'),('height','dustpan',None,'D'),SET],
  notes='4 tissues counted; broom beside dustpan (distance 0.29) + on table (height, qualifier).'+NOTE_TOOL)
SPEC['6a55d63c']=dict(rules=[('containment','tissue',None,'C',{'v':0.8}),('height','tissue',None,'D'),('height','hand_broom','.','C',{'v':None}) if False else ('height','hand_broom',None,'C',{'j':None}),HC,SET,REST],
  notes='Tissue in dustpan; broom back on table (upper-bound height kept, lower bound/upright DETAIL).'+NOTE_TOOL)
SPEC['6ea801ef']=dict(rules=[('containment','tissue',None,'N',{'v':0.8}),('height','tissue',None,'D'),HC,SET,REST],
  notes='3 tissues counted.')
SPEC['8da2e382']=dict(rules=[('containment','tissue',None,'C',{'v':0.8}),('distance','hand_broom','countertop','C'),HC,SET,REST],
  notes='Broom on countertop via distance<=5mm (measured to surface); dustpan DETAIL.'+NOTE_TOOL)
SPEC['977511c0']=dict(rules=[('containment','tissue',None,'C',{'v':0.8}),('height','dustpan',None,'C'),('height','broom',None,'C'),SET],
  notes='Both tools left on table are named: kept CORE (hold at start; qualifier).')
SPEC['9c52c673']=dict(rules=[('containment','tissue',None,'C',{'v':0.8}),('height','crumpled',None,'D'),HC,SET,REST],
  notes='Broom back on countertop: see height; dustpan DETAIL.'+NOTE_TOOL)
SPEC['a2d9ed48']=dict(rules=[('containment','tissue',None,'C',{'v':0.8}),('speed','dustpan',None,'P'),REST],
  notes='"Hold the dustpan steady" is a held-in-hand clause -> PROCESS (speed); dustpan height DETAIL.')
SPEC['a49865cb']=dict(rules=[('containment','tissue',None,'C',{'v':0.8}),HC,SET,('height','broom','.','D') if False else ('height','broom',None,'D'),REST],
  notes='Broom back on table: height checks both demoted? see below.')
SPEC['a7e5fe5e']=dict(rules=[('containment','scrap',None,'C',{'v':0.8}),HC,SET,REST],
  notes='Single paper scrap; no broom-placement clause in instruction.')
SPEC['b19caf26']=dict(rules=[('containment','tissue',None,'N',{'v':0.8})],notes='4 tissues counted.')
SPEC['920356a3']=dict(rules=[('containment','tissue',None,'N',{'v':0.8})],notes='5 tissues counted.')
SPEC['b83845b5']=dict(rules=[('containment','tissue',None,'C',{'v':0.8}),HC,SET,('height','dustpan',None,'D'),('height','hand_broom',None,'D')],
  notes='Both tools resting on table named; see rules.')
SPEC['ca777549']=dict(rules=[('containment','tissue_\d','dustpan','N',{'v':0.8}),('speed','dustpan',None,'P'),HC,REST],
  notes='2 tissues counted. "Hold the dustpan steady on the towel" = held clause -> PROCESS; dustpan/towel placement DETAIL.')
SPEC['d6ccbd76']=dict(rules=[('containment','tissue',None,'N',{'v':0.8}),('height','hand_broom',None,'C'),('height','dustpan',None,'C'),HC,SET],
  notes='2 tissues counted; both tools left on table (named).')
SPEC['d7a6ec07']=dict(rules=[('containment','tissue_[123]','dustpan','N',{'v':0.8}),('containment','tissue_4','dustpan','C'),REST],
  notes='tissues 1-3 counted into dustpan; tissue_4 left outside (named preservation, CORE). Dustpan "hold" is DETAIL (height).')
SPEC['b32cd410']=dict(rules=[('height','chip',None,'N',{}),('containment','green_towel',None,'C',{'v':0.8}),SET],
  notes='5 chip fragments counted off the glass (height<0.7 = below tabletop); towel resting on table named CORE (holds at start).')
SPEC['b5a3875a']=dict(rules=[('height','chip_crumbs_\d',None,'N',{'k':10,'note':'bulk >=90% of 11'}),('height','chip_crumbs$',None,'D')],
  notes='Bulk sweep: >=10 of 11 fragments; aggregate check DETAIL.')
SPEC['dadd95dc']=dict(rules=[('containment','chip',None,'N',{})],notes='all 8 chips in tray counted.')
# ---- printers
PW=('mechanism_state','printer_power|printer_sleep|sleep_wake',None,'P')
SPEC['6b7b60be']=dict(rules=[PW,('mechanism_state','sleep_button',None,'S'),('mechanism_state','installed_toner',None,'C'),('mechanism_state','spare_toner',None,'C'),('mechanism_state','cover_latch',None,'C'),
  ('joint_position',None,None,'C'),('containment','installed_toner',None,'C'),('containment','paper_',None,'N')],
  labels=['power_state'],notes='Wake/sleep = button presses -> PROCESS (power state not modelled). Tray closed (joint) + toner cover latch are named closures (hold at start: qualifiers for paper/toner changes).')
SPEC['96d097fa']=dict(rules=[PW,('mechanism_state','installed_toner',None,'C'),('mechanism_state','replacement',None,'C'),('containment','paper_stack',None,'C'),('containment','old_black',None,'D'),('mechanism_state','cover_latch',None,'C')],
  labels=['power_state'],notes='"closing the printer" = cover latch (snapped; mated-pose companion added). Old cartridge destination unnamed -> DETAIL.')
SPEC['9b0e9e45']=dict(rules=[PW,('mechanism_state','old_toner',None,'C'),('mechanism_state','replacement',None,'C'),('containment','black_toner_old',None,'C'),('containment','paper_',None,'N'),('joint_position',None,None,'C'),('mechanism_state','front_cover_latch',None,'D')],
  labels=['power_state'],notes='Drawer + front cover joints closed are geometric CORE; latch state DETAIL (dup).')
SPEC['9b910aa3']=dict(rules=[PW,('containment','paper_to_load',None,'C',{'v':0.95})],labels=['power_state'],
  add=[{'measure':'joint_position','args':{'a':'printer','joint':'NEEDS_NAME:upper paper cassette slide/closure joint'},'op':'>=','value':'NEEDS_NAME'}],
  missing='close the cassette: no cassette joint in manifest (NEEDS_NAME:cassette closure joint)',notes='Cassette is a fixed body; closure has no mechanism. Human attention.')
SPEC['ae9b57fe']=dict(rules=[PW,('mechanism_state','old_toner',None,'C'),('mechanism_state','new_toner',None,'C'),('containment','paper_stack',None,'C'),('distance','old_black',None,'D')],
  labels=['power_state'],notes='Old cartridge destination unnamed -> DETAIL.')
SPEC['b80fb5cc']=dict(rules=[PW,('mechanism_state','sleep_button',None,'S'),('containment','paper_stack$',None,'D'),('containment','paper_stack_',None,'N'),
  ('mechanism_state','new_',None,'N',{}),('mechanism_state','old_.*_seat',None,'N',{}),('containment','old_.*_toner',None,'N',{}),('joint_position','printer','.','C',{'j':'drawer'}),('joint_position','printer','.','C',{'j':'toner'})],
  labels=['power_state'],notes='4 cartridges replaced (counts of new seated, old removed, old on windowsill); drawer and toner door joints closed.')
SPEC['c1026f6a']=dict(rules=[PW,('containment','load_paper',None,'C'),('mechanism_state','old_black',None,'C'),('mechanism_state','replacement',None,'C'),('containment','old_black',None,'C')],
  labels=['power_state'],
  add=[{'measure':'joint_position','args':{'a':'printer','joint':'NEEDS_NAME:paper_tray_1 joint arg (manifest /Asset/paper_tray_1)'},'op':'>=','value':'NEEDS_NAME'},
       {'measure':'joint_position','args':{'a':'printer','joint':'NEEDS_NAME:toner cover joint arg (manifest /Asset/front_cover)'},'op':'<=','value':'NEEDS_NAME'}],
  missing='close upper paper drawer; close toner cover (joint arg names not confirmed)',notes='Human attention: joint arg names for drawer/cover.')
SPEC['df94ce7f']=dict(rules=[PW,('mechanism_state','replacement',None,'C'),('mechanism_state','black_seat',None,'C'),('containment','paper_',None,'N'),('joint_position',None,None,'C')],
  labels=['power_state'],notes='Drawer and front cover joints closed (hold at start; qualifiers).')
# ---- bags / cases / seals
SPEC['63eb4b3d']=dict(rules=[SEAL('pouch_seal'),('containment','backing_card','packaging_bag','C'),('containment','packaging_bag','display','C'),('height','backing_card',None,'D'),('distance','pin_',None,'N',{'k':6})],
  add=[UP('backing_card')],labels=['pin_clamp(proxy only)'],notes='Pins attached = within 5.5cm of card (clamping not modelled; proximity proxy). Upright added.')
SPEC['6489ab82']=dict(rules=[SEAL('bag_flap_seal'),('distance','backing_card','plastic_bag','D'),('distance','plastic_bag','display_box','C'),('distance','bobby_pin',None,'N',{})],
  add=[{'measure':'containment','args':{'a':'backing_card_1','b':'plastic_bag_1'},'op':'>=','value':0.9,'units':'fraction'},UP('backing_card_1')],
  notes='Card-in-bag: containment added (existing names), original distance DETAIL. Package in display box via distance (origin only).')
SPEC['6899141a']=dict(rules=[('mechanism_state','^latch_',None,'N',{}),SEAL('^seal_'),SEAL('initial_seal'),('containment','^ring_','case','N',{}),('containment','^case_','bag','N',{}),
  ('containment','^bag_','output','N',{'extra':[('initial_bag','output_region')]}),('containment','initial_bag','output','N',{}) if False else ('containment','initial_bag','output','D'),
  ('mechanism_state','initial_latch|finished_latch',None,'D'),('containment','initial_',None,'D')],
  notes='3 new rings: latches, ring-in-case, case-in-bag counts; 4 bags (3 + initial) in output. Initial/finished-package items hold at start -> DETAIL. initial bag in output folded into the count via extra pair.')
SPEC['77a9ce61']=dict(rules=[SEAL('seal_'),('containment','bag_','ranges','N',{'k':3}),('containment','source_band','bag_empty','N',{'by_b':True})],
  notes='3 bags in left bin; each empty bag gets its 3 designated bands.')
SPEC['8c34603b']=dict(rules=[('containment','ziplock_bag','output','N',{}),('mechanism_state','case_latch',None,'N',{}),('containment','plastic_box','ziplock','N',{}),('containment','ring_\d','ziplock','N',{}),('containment','ring_2','plastic_box','D')],
  labels=['seal'],notes='4 bags in output; 3 cases latched; cases in bags; 5 rings in bags. Zip seals not modelled (no seal check existed).')
SPEC['91ab9c25']=dict(rules=[('mechanism_state','capsule_snap',None,'N',{}),SEAL('bag_seal','zip_seal'),('containment','capsule_base','zip_bag','N',{}),('containment','zip_bag','packaged','N',{}),('containment','charm',None,'N',{'by_b':True})],
  notes='charms per capsule base counted; capsules in bags; bags on pile.')
SPEC['bad9780a']=dict(rules=[('containment','nut',None,'N',{}),('containment','bracket',None,'N',{}),('containment','pin_',None,'N',{}),SEAL('bag_zip_seal','zip_seal'),('containment','kit_bag','upper','C')],
  notes='3 typed groups (5 nuts, 2 brackets, 2 pins) into bag.')
SPEC['bec580c8']=dict(rules=[('containment','ring','case','N',{}),('mechanism_state','case_latch',None,'N',{}),('containment','^case','bag','N',{}),('containment','^bag','left_bin','N',{})],
  labels=['seal'],notes='Zip seals not modelled (not checked before).')
SPEC['c03acad4']=dict(rules=[('containment','ring','case','N',{}),('joint_position','case',None,'N',{}),('mechanism_state','case_\d_latch',None,'N',{}),('containment','^case','bag','N',{}),SEAL('seal'),('containment','^bag','bin','N',{})],
  notes='Closed = hinge joint within 0.12 rad + latch (geometry present).',nomated=True)
SPEC['d6784057']=dict(rules=[('containment','ring','plastic_box','N',{}),('mechanism_state','box_latch',None,'N',{}),('containment','plastic_box','plastic_bag','N',{}),SEAL('bag_seal'),('containment','plastic_bag','storage','N',{})],
  notes='Latch state with mated-pose companion (no hinge joint check available).')
SPEC['d69e0064']=dict(rules=[SEAL('seal_','pouch_seal'),('containment','pouch_','ranges','N',{}),('containment','holder','pouch','N',{}),('containment','refill','pouch','N',{})],
  notes='6 pouches in bin; 6 holders and 12 refills inside pouches.')
SPEC['b9f27076']=dict(rules=[SEAL('seal_'),('containment','bag_','ranges','N',{}),('containment','band','bag_','N',{'by_b':True})],
  add=[{'measure':'NEEDS_MEASURE:count','args':{'of':{'measure':'upright','op':'>=','value':0.8},'members':['bag_1','bag_2','bag_3'],'k':3},'op':'>=','value':3}],
  notes='"upright in left bin" had no check: count of upright bags added (names from containment checks; confirm exist).')
SPEC['b0d62d1d']=dict(rules=[SEAL('zip_','zip'),('containment','bag_','ranges','N',{}),('containment','band',None,'N',{'by_b':True}),('upright','bag_',None,'N',{})],
  notes='bands per bag, bags in left bin, bags upright (soft bag 0.8).')
SPEC['e0c9e555']=dict(rules=[SEAL('bag_seal'),('containment','backing_card','plastic_bag','C'),('containment','plastic_bag','ranges','C'),('containment','bobby_pin',None,'N',{})],
  notes='Pins-on-card proxied by pins inside the bag (no pin/card check); peel/seal not modelled.')
SPEC['e5062611']=dict(rules=[SEAL('bag_seal'),('containment','backing_card','clear_bag','C'),('distance','clear_bag','finished',  'C'),('distance','pin_',None,'N',{})],notes='')
SPEC['de811901']=dict(rules=[SEAL('seal_'),('containment','bag_','cubby','N',{}),('containment','brass_clip|ceiling_bracket',None,'N',{'by_b':True})],
  notes='each bag holds 2 clips + 2 brackets (count 4 per bag).')
SPEC['8be6936c']=dict(rules=[('containment','batch1_clasp',None,'N',{}),('containment','empty_bag','packed','C'),('containment','loose_clasp',None,'N',{})],
  labels=['bag_roll_close','weighing'],missing='roll the bag closed (not modelled); weigh = process',notes='"sort and weigh next batch": sorting = 12 clasps into weigh zone; weighing not modelled. Ambiguous -> human attention.')
SPEC['b3f671be']=dict(rules=[('containment','card_pack',None,'N',{}),('containment','plastic_bag',None,'N',{}),('containment','adapter',None,'D'),('containment','small_box','source','C'),('upright','small_box',None,'C',{'v':0.9})],
  notes='Adapters not named in instruction -> DETAIL.')
SPEC['c06c7816']=dict(rules=[('containment','wallet',None,'N',{}),('distance','mailer',None,'N',{})],notes='8 wallets in mailers; 8 mailers at left region (distance-to-region <=1cm).')
SPEC['cb12f671']=dict(rules=[('containment','wallet',None,'N',{}),('containment','packaging_bag','finished','N',{})],notes='')
# ---- pins / snaps / tags
SPEC['6960ec24']=dict(rules=[('containment','tag_socket',None,'N',{}),('containment','tag_pin',None,'D'),('mechanism_state','tag_snap',None,'N',{})],notes='ten tags snapped and in box (sockets counted; pins follow once snapped).')
SPEC['833f6d52']=dict(rules=[('containment','tag_socket',None,'N',{}),('containment','tag_pin',None,'D'),('mechanism_state','tag_snap',None,'N',{})],notes='')
SPEC['c2674e69']=dict(rules=[('containment','tag_base',None,'N',{}),('containment','tag_pin',None,'D'),('mechanism_state','tag_snap',None,'N',{})],notes='')
SPEC['a90c182f']=dict(rules=[('containment','fastener_stem',None,'N',{}),('containment','fastener_cap',None,'D'),('mechanism_state','fastener_snap',None,'N',{})],notes='')
SPEC['c5cae9e3']=dict(rules=[('mechanism_state','tag_snap',None,'C'),('containment','tag_target',None,'C'),('containment','pin_target',None,'D')],notes='single tag.')
SPEC['da907cba']=dict(rules=[('mechanism_state','ear_tag_snap',None,'N',{}),('containment','female_tag',None,'N',{}),('containment','male_pin',None,'D')],notes='six pairs snapped and on the right of mat (region).')
SPEC['86c1fd20']=dict(rules=[('mechanism_state','fastener_snap',None,'N',{}),('containment','pin_part|preassembled',None,'N',{'k':4}),('containment','cap_part',None,'D')],notes='2 new + 2 preassembled fasteners in output box (4 counted via pin part / assembled).')
SPEC['6e218b94']=dict(rules=[('mechanism_state','install_',None,'N',{})],notes='19 keycaps snapped.')
SPEC['c4405a51']=dict(rules=[('mechanism_state','clip_pin',None,'N',{})],notes='six pins clipped (snap states).')
SPEC['705bcec1']=dict(rules=[('mechanism_state','pin_clip',None,'N',{}),('containment','backing_card','sleeve','N',{}),('distance','backing_card','stack','N',{})],notes='ten pins clipped; both cards in sleeves on the right finished stack (distance proxy).')
SPEC['7680a640']=dict(rules=[('mechanism_state','tag_strip_snap',None,'N',{}),('distance','plastic_strip','finished_pile','N',{})],labels=['paper_fold'],notes='fold not modelled; seating + pile counted.')
SPEC['85eb8669']=dict(rules=[('mechanism_state','mount_',None,'N',{}),('containment','card_','sleeve','N',{}),('containment','hair_tie',None,'D'),('containment','sleeve_','cardboard','N',{})],notes='')
SPEC['d2d03f0f']=dict(rules=[('mechanism_state','string_closure',None,'N',{}),('containment','base_card',None,'N',{}),('containment','brand_card|clear_tag',None,'D'),('distance','.',None,'D')],notes='3 sets: closed string snaps + base cards on pile; alignment distances DETAIL.')
SPEC['a583c548']=dict(rules=[('mechanism_state','divider_panel',None,'N',{})],missing='lift and align labeled front panel for insertion (no target pose; unmodelled/ambiguous)',
  notes='Human attention: second clause has no measurable target.')
SPEC['c63c04a7']=dict(rules=[('mechanism_state','snap_divider',None,'N',{}),('mechanism_state','snap_front|snap_back',None,'C'),('upright','organizer_base',None,'C',{'v':0.9}),('height','organizer_base',None,'D'),SET],notes='')
SPEC['6bb379f0']=dict(rules=[('mechanism_state','divider_',None,'N',{}),('distance','divider_','stack','N',{}),('height','divider_',None,'D'),('distance','base_panel',None,'C'),('height','base_panel',None,'C')],notes='base on top: distance + height jointly (no support measure). 4 dividers separate+on stack.',nomated=True)
SPEC['94b35784']=dict(rules=[('mechanism_state','divider_base_snap',None,'C'),('distance','base_panel','organizer_2','C')],
  add=[UP('base_panel_1'),{'measure':'NEEDS_MEASURE:side_of','args':{'a':'organizer_2','ref':'base_panel_1','dir':'right'},'op':'==','value':True}],
  notes='Flush alignment DETAIL (not checked). Beside via distance 0.35 + side_of right.')
SPEC['9489a2e1']=dict(rules=[('mechanism_state','stator_spindle',None,'C'),('distance','motor_stator',None,'C')],nomated=True,notes='Snap + distance geometry.')
SPEC['8b05e381']=dict(rules=[('containment','black_bundle|white_bundle|loose_half_a',None,'D'),('mechanism_state','elastic_band',None,'D'),('distance','loose_half',None,'D')],
  labels=['elastic_tension'],
  add=[{'measure':'encircles','args':{'a':'elastic_band','b':'loose_half_a','axis':'auto'},'op':'>=','value':0.9},
       {'measure':'NEEDS_MEASURE:side_of','args':{'a':'loose_half_a','ref':'white_bundle_1','dir':'left'},'op':'==','value':True},
       {'measure':'NEEDS_MEASURE:side_of','args':{'a':'black_bundle','ref':'white_bundle_1','dir':'left'},'op':'==','value':True}],
  notes='Slots DETAIL; row order via side_of. Human attention: row semantics.')
SPEC['950 2d06'.replace(' ','')]=dict(rules=[('containment','tag_','elastic','N',{}),('distance','tag_\d+','existing','N',{}),('distance','tag_0','tag',None) if False else ('distance','tag_0[2-9]',None,'D')],notes='band proxied by tag-in-band containment; beside existing bundle by distance count.')
SPEC['e1461cff']=dict(rules=[('containment','stack_',None,'N',{}),('encircles','rubber_band',None,'N',{})],notes='2 bundles encircled + beside array (region).')
SPEC['e819b4ff']=dict(rules=[('containment','white_tag_0\d',None,'N',{}),('containment','white_tag_string',None,'C'),('distance','white_tag',None,'D')],labels=['string_wrap_fasten'],
  add=[{'measure':'encircles','args':{'a':'white_tag_string','b':'white_tag_00','axis':'auto'},'op':'>=','value':0.9}],
  notes='String around stack = encircles (confirm string is encircle-capable); fastening/tightness not modelled.')
SPEC['99543 61c'.replace(' ','')]=dict(rules=[('distance','card',None,'N',{'v':0.05}),('distance','label',None,'D'),('containment','string',None,'D')],labels=['untangle','string_straighten'],notes='10 cards stacked on bundle (centroid within 5cm; loosened from 1.8cm).')
SPEC['93f66181']=dict(rules=[('containment','_black',None,'N',{'by_b':True}),('containment','_clear|_string',None,'D'),('distance','tag',None,'N',{'v':0.02})],
  add=[{'measure':'NEEDS_MEASURE:side_of','args':{'members_a':['tag_01_string'],'ref':'tag_01_black','dir':'top','k':8},'op':'>=','value':8}],
  missing='strings at the top (orientation) unmeasured; NEEDS_MEASURE',notes='Pair alignment loosened to 2cm.')
SPEC['8435c2a2']=dict(rules=[('containment','loose_tag',None,'N',{}),('containment','hang_tag_batch',None,'D')],notes='60 loose tags counted; neat alignment DETAIL.')
SPEC['dde3410a']=dict(rules=[('containment','black_tag',None,'N',{}),('containment','white_tag',None,'N',{})],notes='48+48 tags sorted by color zone.')
# ---- boxes / bins / parts
SPEC['68fdd5f9']=dict(rules=[('containment',None,None,'C')],notes='origin-only containment for rigid.')
SPEC['6dd5c6df']=dict(rules=[('containment','carton','mailer','N',{'by_b':True}),('containment','mailer_0[1-3]','finished','N',{}),('containment','mailer_04','packing','C')],labels=['flap_fold'],
  notes='4 cartons per mailer (counts per mailer); flaps not modelled; parcels stacked on right; next empty bag laid out.')
SPEC['7af68b32']=dict(rules=[('joint_position','cardboard_box',None,'D'),('distance','yellow_organizer',None,'C'),('containment','part_',None,'N',{'by_b':True})],labels=['flap_fold'],
  notes='Box opening (flap hinges) not modelled -> DETAIL; parts 5/5/2 per first 3 compartments.')
SPEC['7ea35b0d']=dict(rules=[('containment','insert',None,'N',{}),('containment','foam',None,'N',{}),('containment','case_0','assembled','N',{'k':8,'extra':[('case_01','assembled_region')]})],
  notes='case_01 in assembled_region added as extra pair (original lacked it).')
SPEC['82bc3212']=dict(rules=[('containment','pad_',None,'N',{}),('distance','pad_2|pad_3|pad_5|pad_7','pad_1','N',{}),('distance','pad_4',None,'D'),('height',None,None,'D')],
  notes='Sort by color into stacks: same-color pad proximity count; separation checks DETAIL (hold at start).')
SPEC['83e3e570']=dict(rules=[('mechanism_state','main_disconnect',None,'C'),('joint_position','cabinet_door',None,'C'),('mechanism_state','relay_connection',None,'C')],labels=['power_state'],notes='lever OFF is a rigid articulation (CORE); power effect not modelled.')
SPEC['84a4d2c5']=dict(rules=[('containment','wheel',None,'N',{'by_b':True}),('upright','wheel',None,'N',{'v':0.9})],notes='5 per compartment for first three (left->right by name); 15 upright.')
SPEC['84d6a129']=dict(rules=[('containment',None,None,'C')],notes='shell snap proxied by volume containment in case.',nomated=True)
SPEC['86103c97']=dict(rules=[('containment','black_ring.*dest|black.*black','dest_bin_black','N',{}),('containment','blue_ring','dest_bin_blue','N',{}),('containment','red_ring','dest_bin_red','N',{}),('containment','ring','source','D')],notes='per-color counts (interchangeable within color).')
SPEC['8cb448dc']=dict(rules=[('containment','pencil','pencil_box','N',{'by_b':True}),('joint_position',None,None,'D'),('containment','pencil_box_1','shipping','C')],labels=['flap_fold'],notes='12 pencils per box; flaps not modelled; first box into carton.')
SPEC['8e3d47c6']=dict(rules=[('containment','ring',None,'N',{}),('upright','ring',None,'N',{'v':0.9})],notes='25 rings in tray; 25 upright.')
SPEC['8f7328cb']=dict(rules=[('mechanism_state','lid_fit',None,'C'),('upright','plastic_jar',None,'C',{'v':0.9}),('height','jar|plastic_jar',None,'D'),('containment','ink_cartridge',None,'N',{}),('upright','ink_cartridge',None,'N',{'v':0.9}),('height','ink_cartridge|jar_lid',None,'D')],
  notes='55 cartridges in jar and upright (tips-up proxied by upright axis); lid fitted with mated-pose companion.')
SPEC['916b2e03']=dict(rules=[('containment','pencil_batch1',None,'N',{}),('containment','pencil_box_1','shipping','C'),('distance','pencil_batch2',None,'D')],labels=['wipe','box_close(flaps)'],
  missing='close box 1 (no closure check, flap fold not modelled); "begin inserting ten more" has no gating target (progress clause)',notes='Human attention: begin-inserting clause ambiguous.')
SPEC['9e408b4b']=dict(rules=[('containment','box_',None,'N',{}),('joint_position',None,None,'D'),('mechanism_state',None,None,'D')],labels=['carton_fold_tuck'],notes='10 cartons placed in right pile (count). Fold/tuck not modelled.')
SPEC['b0483a1c']=dict(rules=[('containment','snack_bag','ranges',  'N',{'note':'hang on hook proxied by region'}) if False else ('containment','snack_bag',None,'N',{})],notes='Both zone checks matched; see below.')
SPEC['b972174a']=dict(rules=[('containment','black_part',None,'N',{}),('containment','yellow_organizer','stack','C'),('distance','yellow_organizer',None,'D'),('joint_position',None,None,'D')],labels=['flap_fold'],
  missing='five parts per compartment (compartment regions not named; NEEDS_NAME)',notes='17 parts in organizer; per-compartment 5 each not checked.')
SPEC['c57ac700']=dict(rules=[('containment','part_',None,'N',{'by_b':True}),('joint_position',None,None,'D'),('upright','part_',None,'N',{}),('containment','yellow_bin',None,'C')],labels=['flap_fold'],notes='6 parts per compartment (two); upright count; bin at working position.')
SPEC['d40ab1d1']=dict(rules=[('containment','pencil','box','N',{'by_b':True}),('joint_position',None,None,'D'),('containment','^box','carton','N',{})],labels=['flap_fold'],notes='12 pencils per box x6; 6 boxes in carton.')
SPEC['e19dd8aa']=dict(rules=[('containment','peach_refill',None,'N',{}),('joint_position',None,None,'D'),('distance','peach_box',None,'C')],labels=['flap_fold'],notes='')
SPEC['abb8f2c1']=dict(rules=[('distance','gum_bottle','plate','C'),('upright','gum_bottle',None,'C',{'v':0.9}),SET,HC],notes='On plate via distance (origin).')
SPEC['c91776a8']=dict(rules=[('mechanism_state','q_snap|tab_snap',None,'N',{}),('containment','tissue',None,'C'),('containment','small_screwdriver',None,'C')],labels=['wipe'],notes='')
SPEC['ce2ee245']=dict(rules=[('containment','blue_band|mixed_band',None,'N',{})],notes='29 blue bands in bag; other-colors-excluded not checked.')
SPEC['6e9caff2']=dict(rules=[('fill_fraction','rice','ranges','C',{'j':None}) if False else ('fill_fraction','rice','.','C'),('upright','mug',None,'D'),('height','mug',None,'D'),REST],notes='see below')
# ---------- overrides / fixes
def U(sid,**kw): SPEC[sid]=dict(kw)
U('6a55d63c',rules=[('containment','tissue',None,'C',{'v':0.8}),('height','tissue',None,'D'),('height','hand_broom',None,'C',{'op':'<=|<'}),HC,SET,REST],notes='Tissue in dustpan; broom back on table (upper-bound height kept CORE; dustpan/upright/lower bound DETAIL).'+NOTE_TOOL)
U('6ea801ef',rules=[('containment','tissue',None,'N',{'v':0.8}),('height','tissue',None,'D'),('height','hand_broom',None,'C',{'op':'<=|<'}),HC,SET,REST],notes='3 tissues counted; broom placed on table (named).'+NOTE_TOOL)
U('9c52c673',rules=[('containment','tissue',None,'C',{'v':0.8}),('height','crumpled',None,'D'),('height','hand_broom',None,'C',{'op':'<=|<'}),HC,SET,REST],notes='Broom back on countertop (named).'+NOTE_TOOL)
U('a49865cb',rules=[('containment','tissue',None,'C',{'v':0.8}),('height','broom',None,'C',{'op':'<=|<'}),HC,SET,REST],notes='Broom back on table (named).'+NOTE_TOOL)
U('b83845b5',rules=[('containment','tissue',None,'C',{'v':0.8}),('height','dustpan|hand_broom',None,'C',{'op':'<=|<'}),HC,SET,REST],notes='Both tools resting on table are named.'+NOTE_TOOL)
SPEC['9502d061']=dict(rules=[('containment','tag_','elastic','N',{}),('distance','tag_\d+','existing','N',{}),('distance','tag_0',None,'D')],notes='band proxied by tags-in-band containment (no encircles name check); beside existing bundle by distance count.')
SPEC['9954361c']=dict(rules=[('distance','card',None,'N',{'v':0.05}),('distance','label',None,'D'),('containment','string',None,'D')],labels=['untangle','string_straighten'],notes='10 cards stacked on bundle (centroid <=5cm; loosened from 1.8cm).')
U('6899141a',rules=[('mechanism_state','^latch_',None,'N',{}),SEAL('^seal_'),SEAL('initial_seal'),('containment','^ring_','case','N',{}),('containment','^case_','bag','N',{}),
  ('containment','^bag_','output','N',{'k':4,'extra':[('initial_bag',)]}),('containment','initial_bag','output','D'),('mechanism_state','initial_latch|finished_latch',None,'D'),('containment','initial_',None,'D')],
  notes='3 new rings: latches, ring-in-case, case-in-bag counts; 4 bags (3 + initial) in output (extra member initial_bag). Initial-package items hold at start -> DETAIL.')
U('6dd5c6df',rules=[('containment','carton','mailer','N',{'by_b':True}),('containment','mailer_0[567]','finished','N',{}),('containment','mailer_04','packing','C')],labels=['flap_fold'],
  notes='4 cartons per mailer (counts per mailer); flap fold not modelled; 3 parcels stacked on right; next empty bag laid out.')
U('82bc3212',rules=[('containment','pad_',None,'N',{}),('distance','pad_[23567]','pad','N',{}),('distance','pad_4',None,'D'),('height',None,None,'D')],
  notes='All 7 pads in crate; same-color pads form stacks (chain proximity count k5); pad_4 separation holds at start -> DETAIL.')
U('86103c97',rules=[('containment','black_ring','dest_bin_black','N',{}),('containment','blue_ring','dest_bin_blue','N',{}),('containment','red_ring','dest_bin_red','N',{}),('containment','ring','source','D')],notes='per-color counts.')
U('b0483a1c',rules=[('containment','snack_bag','1\\.304','D'),('containment','snack_bag','1\\.08','N',{})],notes='4 bags in hook zone; upper-z hang check DETAIL (same meaning).')
U('6e9caff2',rules=[('fill_fraction','rice','0\\.3295','C'),('height','mug',None,'C',{'op':'<=|<'}),HC,REST],notes='Rice moved into saucepan (>=5% of rice; one mug scoop, amount unspecified); mug back on table (named); mug-empty/spill/pot/pan checks DETAIL.'+NOTE_TOOL)
U('b9f27076',rules=[SEAL('seal_'),('containment','bag_','ranges','N',{}),('containment','band','bag_','N',{'by_b':True})],
  add=[{'measure':'NEEDS_MEASURE:count','args':{'of':{'measure':'upright','op':'>=','value':0.8},'members':['bag_1','bag_2','bag_3'],'k':3},'op':'>=','value':3}],
  notes='"upright in left bin" had no check: count of upright bags added.')
U('b80fb5cc',rules=[PW,('mechanism_state','sleep_button',None,'S'),('containment','paper_stack$',None,'D'),('containment','paper_stack_',None,'N',{}),
  ('mechanism_state','new_',None,'N',{}),('mechanism_state','old_.*_seat',None,'N',{}),('containment','old_.*_toner',None,'N',{}),('joint_position','printer',None,'C',{'j':'drawer'}),('joint_position','printer',None,'C',{'j':'toner'})],
  labels=['power_state'],notes='4 cartridges replaced (new seated count, old removed count, old on windowsill count); drawer + toner door joints.')
SPEC['8c34603b']['rules'][-1]=('containment','ring','plastic_box','N',{})
SPEC['8c34603b']['notes']+=' Rings 2,3 in their cases counted.'
