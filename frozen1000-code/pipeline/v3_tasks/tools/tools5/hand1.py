from lib5 import *
rows=[]
def run(sid,fn):
    k,d=load(sid); orig=d.get('success',{}).get('checks',[])
    r=fn(sid,k,d,orig); rows.append(r)
def plug(sid,k,d,orig):
    st=F(orig,'mechanism_state',a='charger_plug')[:1]
    dist=F(orig,'distance')[:1]
    core=st+dist
    proc=F(orig,'hands_clear')+F(orig,'speed')
    return emit(sid,k,d,orig,core,proc,notes='plugged = state + mated-pose distance (state never gates alone); height/upright/other-adapters-stay-plugged are DETAIL (instruction says open socket, no preservation clause); power state not modelled',nm=['power/charging state'])
for s in ['eval_2__1f6dace3620f43c8ad486ff72d380197','eval_2__3971e1dab8104ccfb7fbefb7b90213cc','eval_2__5a5ef9599ab3463ca605f7e604177115','eval_2__a0e137f1ec4a44a9aa780f72cfd9cfe4','eval_2__da7caaea9ecd41d78044b0f26af36daf','eval_4__9278849d2dde4d52aa23a4f9182ea22e']:
    run(s,plug)
def unplug_b5(sid,k,d,orig):
    core=F(orig,'mechanism_state',a='charger_plug')+F(orig,'height',a='white_charger',op='<=')
    proc=F(orig,'hands_clear')+F(orig,'speed')
    return emit(sid,k,d,orig,core,proc,notes='unplugged + on table (height<=0.79 fails at start: charger sits in strip); other adapters/strip are unnamed preservation -> DETAIL')
run('eval_2__b5b2d11faf6b470a81e448ad55eeafe6',unplug_b5)
def unplug_floor(sid,k,d,orig):
    core=F(orig,'mechanism_state',a='adapter_in_outlet')+F(orig,'containment')
    proc=F(orig,'speed')+F(orig,'hands_clear')
    return emit(sid,k,d,orig,core,proc,notes='unplugged + adapter in floor region; height<=0.04 duplicates floor placement -> DETAIL; cable still plugged into adapter is unnamed preservation')
run('eval_4__e73fae621cb449ff99fb1947a2283173',unplug_floor)
def bags(sid,k,d,orig):
    bag=F(orig,'containment',a='ziplock_bag_1',b='finished_kit_bin')
    nuts=F(orig,'containment',a='hex_nut'); clips=F(orig,'containment',a='brass_clip'); brk=F(orig,'containment',a='nail_bracket')
    core=bag+[CNT([c['args']['a'] for c in nuts],'ziplock_bag_1',4,interim=nuts),CNT([c['args']['a'] for c in clips],'ziplock_bag_1',2,interim=clips),CNT([c['args']['a'] for c in brk],'ziplock_bag_1',2,interim=brk)]
    nmc=F(orig,'mechanism_state',a='bag_zip')
    return emit(sid,k,d,orig,core,nmc=nmc,nm=['seal'],notes='seal not modelled; bag in right bin + 4 nuts, 2 clips, 2 brackets counted into the bag (interim per-item containment kept, permutation within each group); spare bag + height H0 -> DETAIL')
run('eval_2__c1bce19b025e45d79f7c6de0636285ad',bags)
def stamp(sid,k,d,orig):
    cards=F(orig,'distance',a='card_',b='stamped_pile')
    stamph=F(orig,'height',a='stamp_1',op='<=')
    core=[CNT(['card_1','card_2'],'stamped_pile_1',2,basis='distance<=0.035',interim=cards)]+stamph
    proc=F(orig,'mechanism_state',a='stamp_press')+F(orig,'hands_clear')+F(orig,'speed')
    return emit(sid,k,d,orig,core,proc,nm=['stamp/ink effect'],notes='stamp effect not modelled (stamp press = PROCESS); 2 cards counted at finished pile; stamp back on workbench kept CORE as named placement (check holds at start: negative control relies on the cards check); card height/unstamped-stack distance/stamp band -> DETAIL')
run('eval_2__GX011519_24339eb3df01',stamp)
def rice(sid,k,d,orig):
    core=F(orig,'fill_fraction',op='>=')[:1]
    proc=[]
    return emit(sid,k,d,orig,core,proc,missing='mug placed back on table (check holds at start; demoted per rule f, no change-check)',notes='rice transferred into saucepan region is the modelled outcome; scoop/pour repetition PROCESS; mug-on-table, mug empty, container preservation -> DETAIL')
run('eval_4__07fba252ada945b8bdc406e6baaeb4d8',rice)
def tags(sid,k,d,orig):
    sn=F(orig,'mechanism_state'); pins=F(orig,'containment',a='tag_pin'); caps=F(orig,'containment',a='tag_cap')
    core=[CNT([c['args']['a'] for c in sn],'snapped',6,basis='mechanism_state==snapped',interim=sn),
          N(nm_('mated_pose'),'<=',0.005,a='tag_pin_i',b='tag_cap_i',note='mated-pose geometry for each pin/cap pair (rule e); no vocabulary measure'),
          CNT([c['args']['a'] for c in pins]+[c['args']['a'] for c in caps],'collection_box',12,interim=pins+caps)]
    return emit(sid,k,d,orig,core,missing='',notes='6 assembled tags (pin+cap) counted in lower-left box; snap state needs mated-pose geometry (NEEDS_MEASURE:mated_pose)')
run('eval_4__raw_f0c1993ffae2',tags)
import json
json.dump(rows,open('hand1_rows.json','w'))
print(len(rows))
