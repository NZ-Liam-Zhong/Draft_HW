from lib5 import *
import json
rows=[]
def run(sid,fn):
    k,d=load(sid); orig=d.get('success',{}).get('checks',[])
    rows.append(fn(sid,k,d,orig))
A=lambda c:c['args']['a']
def r150(sid,k,d,o):
    core=F(o,'distance',a='computer_case',b='service_chair')+F(o,'distance',a='cable')
    return emit(sid,k,d,o,core,missing='side cover secured / expansion cards reseated: snap states hold at start (rule f) and no mated-pose geometry names',notes='tower on chair (distance proxy; NEEDS_MEASURE:on would be stricter) + 5 rear cables reconnected (distance to case/card); side_panel/card slot snaps H0 -> DETAIL; graphics_card height DETAIL',attn='card reseat + side cover have no change-check (state true at start)')
run('holoassist__R150-02Sep-Graphicscard',r150)
def r205(sid,k,d,o):
    core=F(o,'mechanism_state',a='second_replacement_relay_plug')+F(o,'distance',a='second_replacement_relay')+F(o,'mechanism_state',a='installed_relay_plug')+F(o,'distance',a='installed_relay')
    proc=F(o,'joint_position',a='interlock_switch')
    return emit(sid,k,d,o,core,proc,nm=['power on/off, re-energize'],missing='close panel: joint_position(panel_door) holds at start (rule f)',notes='new relay plugged + seated at socket (state+distance); old relay unplugged and removed (replace); plunger press PROCESS; panel closed H0 -> DETAIL; relay on shelf DETAIL',attn='panel-closed check holds at start')
run('holoassist__R205-11Nov-CircuitBreaker',r205)
def z028(sid,k,d,o):
    h=F(o,'height',a='tray')+F(o,'height',a='support_ring')+[N('height','<=',0.05,a='leg_frame_a',b='worktable'),N('height','<=',0.05,a='leg_frame_b',b='worktable')]
    bolts=F(o,'height',a='bolt_')
    core=h+[CNT([A(c) for c in bolts]+['bolt_6'],'worktable',6,basis='height<=0.05 above worktable',interim=bolts+F(o,'distance',a='bolt_6'))]
    return emit(sid,k,d,o,core,missing='Allen key tool on worktable: tool not named in checks (allen_key exists as a prim) - not a named end-state',notes='tray, ring, 2 leg frames on worktable (leg height checks added from names in task.json); 6 bolts counted on worktable; screw loose states DETAIL (removal implies unscrewed); upright<=0.15 lay-flat DETAIL; support_ring in tray DETAIL')
run('holoassist__z028-june-22-22-gladom_assemble',z028)
def z095(sid,k,d,o):
    core=F(o,'distance',a='leg_frame_',b='seat')+F(o,'distance',a='leg_frame_a',b='leg_frame_b')+F(o,'mechanism_state',a='central_bolt')+F(o,'containment',a='central_bolt')+F(o,'mechanism_state',a='central_nut')+F(o,'containment',a='central_nut')
    sc=F(o,'containment',a='seat_screw'); sp=F(o,'containment',a='seat_spacer'); ss=F(o,'mechanism_state',a='seat_screw')
    core+=[CNT([A(c) for c in sc],'any seat mount',4,interim=sc),CNT([A(c) for c in sp],'any seat mount',4,interim=sp),CNT([A(c) for c in ss],'seated',4,basis='mechanism_state==seated',interim=ss)]
    return emit(sid,k,d,o,core,notes='frames crossed+attached to seat, central bolt and nut (state+geometry), 4 screws and 4 spacers counted into any mount, 4 screws seated; leg upright>=0.9 and bolt-nut distance DETAIL')
run('holoassist__z095-july-11-22-marius_assemble',z095)
def z113(sid,k,d,o):
    legs=F(o,'distance',a='leg_frame_'); sc=F(o,'distance',a='seat_screw'); nut=F(o,'distance',a='center_nut')
    core=legs+nut+[CNT([A(c) for c in sc],'>=0.2 m from stool_seat',4,basis='distance>=0.2',interim=sc)]
    return emit(sid,k,d,o,core,missing='parts/tools laid on workbench: no workbench placement check (marius_workbench exists; hex_key tool) - NEEDS_MEASURE:on(parts,marius_workbench)',notes='both leg frames and nut removed from seat; 4 screws counted removed; loose states DETAIL; no on-workbench check in released task',attn='workbench placement not measured',cons=())
run('holoassist__z113-aug-03-22-marius_disassemble',z113)
def z140(sid,k,d,o):
    h=F(o,'height',a='tray')+F(o,'height',a='support_ring')+F(o,'height',a='leg_frame_')
    sc=F(o,'height',a='screw_')
    core=h+[CNT([A(c) for c in sc],'worktable',2,basis='height<=0.035 above worktable',interim=sc),N(nm_('apart'),'==',True,items=['tray','support_ring','leg_frame_a','leg_frame_b'],note='separated: not inside/touching each other')]
    return emit(sid,k,d,o,core,notes='parts on worktable; 2 screws counted; separated parts (apart, NEEDS_MEASURE); video distances >=0.28 and hex_key proximity DETAIL; loose DETAIL')
run('holoassist__z140-aug-16-22-gladom_disassemble',z140)
# openaoe
def t65(sid,k,d,o):
    c=F(o,'containment')[0]
    return emit(sid,k,d,o,[setv(c,value=0.8)],nm=['unfold/fold, press flat'],notes='foam sheet over keyboard (soft body: centroid in region + 0.8 vertices); distance 0.035 DETAIL')
run('openaoe__raw_019fd4ae-bfd0-46da-966a-19204b7884c5_seg_1__t0065',t65)
def calc(sid,k,d,o):
    parts=['rear_cover','battery_hatch','battery_a','battery_b']+['screw_%d'%i for i in range(1,7)]
    dd=F(o,'distance')
    core=[CNT(parts,'beside calculator (within ~one calculator width, off the calculator)',10,basis='removed from assembly and beside',interim=dd)]
    return emit(sid,k,d,o,core,notes='rear cover, hatch, 2 batteries, 6 screws removed and placed beside; snap/joint loose states DETAIL; the distance>X interim checks are removal-only (no "beside" upper bound) -> NEEDS beside bound',missing='',attn='beside bound not in released checks')
run('openaoe__raw_019fd4ba-5ea2-4695-b363-b5a0fc9f062a_seg_1',calc)
def wheels(sid,k,d,o):
    cs=F(o,'containment')
    return emit(sid,k,d,o,[CNT([A(c) for c in cs],'loading_bay',3,interim=cs)],notes='3 wheels counted in the last compartment; upright vs loaded_5_3 DETAIL')
run('openaoe__raw_019fd4d8-3335-4737-93cf-1c722ffff770_seg_4',wheels)
def wire(sid,k,d,o):
    dist=F(o,'distance'); ms=F(o,'mechanism_state')
    return emit(sid,k,d,o,dist+ms,nm=['twist tightness'],notes='lead inserted in terminal (point distance <=6mm) + screw seated (state; geometry = lead insertion) + stripped ends together (<=4mm; twist tightness not modelled)')
run('openaoe__raw_019fd4de-f012-4932-9118-43b18e95d500_seg_1__t0068',wire)
def ph(sid,k,d,o):
    core=F(o,'distance',a='standing_phone')
    proc=F(o,'height',a='phone')+F(o,'distance',a='screwdriver')
    return emit(sid,k,d,o,core,proc,missing='loosen 3 screws (shield, upper-board, battery-connector): NEEDS_NAME:screw mechanism names (only loose_screw_1..9 prims exist; no mechanism names in released task)',notes='standing phone beside bottle (<=0.16); supporting the handset and screwdriver contact are PROCESS',attn='NEEDS_NAME: screw mechanisms for the three loosened screws')
run('openaoe__raw_019fd4e4-0d89-4658-81b8-a3c4dfcf9672_seg_1__t0123',ph)
def calc2(sid,k,d,o):
    core=F(o,'distance',a='calculator_back',b='calculator_front')+F(o,'mechanism_state',a='shell_snap')
    bat=F(o,'distance',a='battery_1')+F(o,'distance',a='battery_2'); bs=F(o,'mechanism_state',a='battery_1_snap')+F(o,'mechanism_state',a='battery_2_snap')
    core+=[CNT(['battery_1','battery_2'],'calculator_back',2,basis='distance<=0.085 and snapped',interim=bat+bs)]
    core+=F(o,'distance',a='battery_cover')+F(o,'mechanism_state',a='battery_cover_snap')
    sc=F(o,'distance',a='screw_')+F(o,'mechanism_state',a='screw_')
    core+=[CNT(['screw_%d'%i for i in range(1,7)],'calculator_back',6,basis='distance<=0.13 and seated',interim=sc)]
    core+=F(o,'joint_position',a='tool_case')+[N('upright','>=',0.906,a='calculator_front',note='face up; local axis NEEDS verification (NEEDS_NAME:face-up axis)')]
    return emit(sid,k,d,o,core,missing='connect speaker wires (speaker_wire_black/red exist as prims; no connection check)',notes='shell on front, 2 batteries, cover, 6 screws seated (state + distance), tool case closed (joint > -0.15 rad ~ 8.6deg), calculator face-up added',attn='NEEDS_NAME:face-up axis; speaker wire connection not measured')
run('openaoe__raw_019fd4f6-25db-422b-85d3-6c34d2ccd4ef_seg_1',calc2)
def ph2(sid,k,d,o):
    parts=['connector_bracket','camera_bracket','connector_screw_1','connector_screw_2','camera_screw_1','camera_screw_2']
    return emit(sid,k,d,o,[CNT(parts,'removed from phone and on desk (phone_repair_desk)',6,basis='distance>0.09 from phone',interim=F(o,'distance',b='phone')+F(o,'distance',b='removed_display'))],notes='2 brackets + 4 screws removed and placed on desk; loose states DETAIL; distance-to-removed_display (<0.14) is a video proxy for "on desk" - NEEDS_MEASURE:on(phone_repair_desk) if available')
run('openaoe__raw_019fd4ff-99e2-45a7-91b2-14f80e6c9b96_seg_4',ph2)
def div0(sid,k,d,o):
    ins=[F(o,'distance',a='divider_1')[0],F(o,'distance',a='divider_2')[0],F(o,'mechanism_state',a='divider_1_snap')[0],F(o,'mechanism_state',a='divider_2_snap')[0]]
    core=[CNT(['divider_1','divider_2'],'slots (inserted: distance<=0.015 + snapped)',2,basis='inserted',interim=ins),N(nm_('mated_pose'),'<=',0.005,a='divider_i',b='slot_i',note='inserted pose geometry (rule e) - covered by slot distance interim')]
    core=core[:1]
    return emit(sid,k,d,o,core,nm=['unfold base'],notes='2 dividers inserted (slot distance + snap); base_tray at base_goal is exact pose -> DETAIL; third divider aligned (<=0.08, not inserted) DETAIL; divider uprights DETAIL')
run('openaoe__raw_019fd519-9819-43e3-a723-4566049234fe_seg_1__t0000',div0)
def div259(sid,k,d,o):
    sn=F(o,'mechanism_state'); org=F(o,'upright',a='organizer_frame')
    core=[CNT([A(c) for c in sn],'snapped',5,basis='mechanism_state==snapped',interim=sn),N(nm_('mated_pose'),'<=',0.005,a='divider_i',b='organizer_slot_i',note='snap needs mated-pose geometry (rule e)'),setv(org[0],value=0.906)]
    return emit(sid,k,d,o,core,notes='5 divider tabs snapped; organizer turned upright (<=25deg, loosened from 0.98); squeeze square DETAIL; divider uprights DETAIL; 3 snaps already hold at start (counted, not named)')
run('openaoe__raw_019fd519-9819-43e3-a723-4566049234fe_seg_1__t0259',div259)
def rack(sid,k,d,o):
    cs=F(o,'containment')
    return emit(sid,k,d,o,[CNT([A(c) for c in cs],'removed_parts_area (left of base)',6,interim=cs)],notes='6 removed parts stacked in the area; snap separate / upright<=0.25 / right side still snapped DETAIL; "left of base" assumed encoded in removed_parts_area')
run('openaoe__raw_019fd53a-5235-492d-8398-cc28b812f650_seg_1',rack)
def wipe(sid,k,d,o):
    return emit(sid,k,d,o,[],nm=['wipe/clean'],missing='reseat purple battery: battery_cradle_plug plugged holds at start (rule f, NO_CORE)',notes='NO_CORE: wipe/clean not modelled; battery reseat ends where it began; wipe-vs-battery distance DETAIL',attn='NO_CORE')
run('openaoe__raw_019fd53a-7188-42a5-b58d-d98a5f08594b_seg_1__t0201',wipe)
def fold0(sid,k,d,o):
    core=F(o,'mechanism_state',a='back_cover_snap')+F(o,'joint_position')+[N(nm_('side_of'),'==','behind',a='back_cover',b='folding_device',note='cover set behind the device')]
    return emit(sid,k,d,o,core,notes='base fold flat (rigid hinge) + back cover pried off + set behind device; distance>=0.14 and heights DETAIL; knife/pry tool PROCESS',attn='')
run('openaoe__raw_019fd53b-beff-4ee2-9df7-140a01e61587_seg_5__t0000',fold0)
def fold43(sid,k,d,o):
    core=F(o,'mechanism_state',a='right_component_snap')
    proc=F(o,'distance',a='swab_cleaning_tip')
    return emit(sid,k,d,o,core,proc,nm=['clean (swab)'],missing='pry open the exposed hinge: NEEDS_NAME:hinge joint (main_device_hinge prim exists; no joint name in task)',notes='right component released; pry tool/swab contact PROCESS',attn='NEEDS_NAME: hinge joint')
run('openaoe__raw_019fd53b-beff-4ee2-9df7-140a01e61587_seg_5__t0043',fold43)
def bowl(sid,k,d,o):
    cs=F(o,'distance',a='screw_')
    return emit(sid,k,d,o,[CNT([A(c) for c in cs],'parts_bowl',4,basis='distance<=0.045 (containment in bowl preferred)',interim=cs)],nm=['wipe'],missing='turn device over: NEEDS_NAME:folding device prim/axis (folding_device_disassembly exists)',notes='4 screws counted in green bowl; loose DETAIL',attn='NEEDS_NAME: device flip axis')
run('openaoe__raw_019fd53e-b2d7-4ccf-8b9e-db8548486bac_seg_1',bowl)
def f0(sid,k,d,o):
    core=F(o,'upright')+F(o,'joint_position')
    return emit(sid,k,d,o,core,nm=['wipe'],notes='device flipped (axis -z) + upper-left screw loosened one turn; tool/cloth near bowl DETAIL')
run('openaoe__raw_019fd53f-e168-4f2d-988e-d864ce8af2c8_seg_1__t0000',f0)
def f201(sid,k,d,o):
    core=[N('distance','<=',0.12,a='cotton_swab',b='screwdriver',note='swab set beside screwdrivers (~one swab width); names exist in scene')]
    proc=F(o,'distance',a='cleaning_wipe')
    return emit(sid,k,d,o,core,proc,nm=['clean/wipe'],notes='only physical outcome is swab beside screwdrivers (added from named clause); wipe contact PROCESS',attn='threshold chosen by meaning, screwdrivers plural may need count')
run('openaoe__raw_019fd53f-e168-4f2d-988e-d864ce8af2c8_seg_1__t0201',f201)
def tow(sid,k,d,o):
    core=F(o,'containment',a='grey_towel')+F(o,'containment',a='blue_base')+[N('upright','>=',0.906,a='blue_base',local_axis=[0,0,-1],note='turned over; axis assumed -z, verify')]
    return emit(sid,k,d,o,core,nm=['fold/roll towel'],notes='towel on ledge (cloth>=0.9) + base panel in work area + flipped; distance>=0.3 DETAIL',attn='flip axis assumed')
run('openaoe__raw_019fd540-518d-481e-8e98-8b69ceb4f2d6_seg_1__t0000',tow)
json.dump(rows,open('hand3_rows.json','w')); print(len(rows))
