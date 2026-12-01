import json, copy, os, shutil, csv, sys
R='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite'
LOG=[]; CH=set()
def load(s): return json.load(open(f'{R}/v3/{s}/task.json'))
def save(s,t):
    if s not in CH:
        os.makedirs(f'{R}/v3_pre_fix3/{s}',exist_ok=True)
        if not os.path.exists(f'{R}/v3_pre_fix3/{s}/task.json'): shutil.copy(f'{R}/v3/{s}/task.json',f'{R}/v3_pre_fix3/{s}/task.json')
        CH.add(s)
    json.dump(t,open(f'{R}/v3/{s}/task.json','w'),indent=2)
def short(c): return json.dumps(c,separators=(',',':'))[:260]
def log(s,cls,idx,old,new,why): LOG.append([s,cls,idx,old,new,why])
def region(x,y,z,m=0.04,mz=0.04): return {"ranges":[round(x-m,4),round(y-m,4),round(x+m,4),round(y+m,4)],"z_range":[round(z-mz,4),round(z+mz,4)]}
def replace(s,idx,new,cls,why):
    t=load(s); old=t['success']['checks'][idx]; t['success']['checks'][idx]=new; save(s,t); log(s,cls,idx,short(old),short(new),why)
def sid(x): 
    import glob
    m=[p.split('/')[-2] for p in glob.glob(f'{R}/v3/*{x}*/task.json')]; assert len(m)==1,(x,m); return m[0]
CLS_A='A_check_wrong_for_task'
# --- D: unmeasurable names
s=sid('4480dd179ed9'); t=load(s); old=t['success']['checks'].pop(2); save(s,t); log(s,'D_unmeasurable',2,short(old),'REMOVED (CORE 3-6 per-stack counts + 24 per-tag DETAIL distance checks already carry the cyclic tag->stack assignment)','same_index:stack_# is not a measure arg: no prim named; per-stack counts remain CORE')
s=sid('GX011295_24050c68d6aa'); t=load(s)
old=t['success']['checks'][0]
new=[{"measure":"count","args":{"items":["oil_pan_1","oil_pan_2"],"check":{"measure":"upright","args":{"axis":[0,0,-1]},"op":">=","value":0.9}},"op":">=","value":2,"units":"count","hold_s":1.0,"holds_at_start":False,"tier":"CORE","note":"both pans face-down (local -Z up), cos>=0.9 (~25 deg)"},
     {"measure":"distance","args":{"a":"oil_pan_1","b":"engine_block_1"},"op":"<","value":0.09,"units":"m","hold_s":1.0,"holds_at_start":False,"tier":"CORE","note":"per-pair (fixed assignment, 'its corresponding block'); 0.09 allows the 77 mm inverted-pan origin offset"},
     {"measure":"distance","args":{"a":"oil_pan_2","b":"engine_block_2"},"op":"<","value":0.09,"units":"m","hold_s":1.0,"holds_at_start":False,"tier":"CORE","note":"per-pair (fixed assignment)"}]
t['success']['checks']=new+t['success']['checks'][1:]
t['detail_checks']=[c for c in t['detail_checks'] if c['measure']!='distance' and not (c['measure']=='upright')] + [dict(c,value=0.98,tier='DETAIL') for c in []]
t['detail_checks']=[c for c in load(s)['detail_checks'] if c['measure']=='upright']
save(s,t); log(s,'D_unmeasurable',0,short(old),'3 checks: count(upright axis -Z>=0.9)>=2; distance pan_1<->block_1 <0.09; pan_2<->block_2 <0.09','NEEDS_MEASURE:count replaced by existing count/upright + per-pair distance (the former DETAIL pair distances promoted; the DETAIL upright >=0.98 kept)')
s=sid('019ff440-22b1-4e56-91d1-a9afb8d8f89a'); t=load(s)
old=t['success']['checks'].pop(3); t.setdefault('not_modelled',[]).append('corner screw tightening (no screw bodies/mechanism in the released scene)'); save(s,t)
log(s,'D_unmeasurable',3,short(old),'REMOVED -> not_modelled','NEEDS_NAME:corner screws does not exist (FIX2 precedent for absent fastener mechanisms); name not guessed')
s=sid('1b4829c7-7652-42fd-b929-6e70ccf6f41a__t0635'); t=load(s); old=t['success']['checks'][4]
new=copy.deepcopy(old); new['args']['b']='tool_bin'; new['note']='wrench returned to its blue tool bin (scene.py tool_bin, task objects tool_bin); origin-only containment'
t['success']['checks'][4]=new; save(s,t); log(s,'D_unmeasurable',4,short(old),short(new),"'wrench_bin' absent; scene.py/task.json object 'tool_bin' is the wrench's own blue bin (phase: 'Return the pneumatic impact wrench to the blue tool bin')")
# --- A: checks wrong for the task
s=sid('347354e9644a'); t=load(s); c=t['success']['checks'][0]; old=short(c)
c['args']['check']['args']['b']={"ranges":[0.12,-0.32,0.34,-0.105],"z_range":[0.0,0.06]}; save(s,t)
log(s,CLS_A,0,old,short(c),'z_range was in world heights but regions are work-surface frame (surface z 0.40; CORE 1 proves it); loose tags gathered onto the stack: z 0..0.06 above the mat (stack 2 tags occupy 0..0.03)')
M={ 'ae9b57fed79c':(3,'new_black_toner',(-0.183,0.015,0.803),0.04),
    'e8370f06907':(1,'spare_toner',(-0.3,0.25,0.712),0.04),
    'f727486c33e4':(0,'spare_toner',(-0.19,-0.115,0.958),0.04),
    'Video_e32e6641f94e':(1,'new_black_toner',(-0.205,-0.003,0.823),0.04),
    'Video_ed2a305838d7':(1,'replacement_black_toner',(-0.205,0.050,0.897),0.04),
    'Video_f0cf6e1afc2a':(0,'spare_toner',(-0.222,-0.105,0.757),0.04),
    'Video_pitchshift_7ffde585c14e':(0,'relay_replacement',(0.095,0.251,0.91),0.03)}
for k,(idx,a,(x,y,z),m) in M.items():
    s=sid(k); t=load(s); old=t['success']['checks'][idx]
    new={"measure":"containment","args":{"a":a,"b":region(x,y,z,m,m)},"op":">=","value":0.95,"hold_s":1.0,"tier":"CORE","holds_at_start":False,"note":f"seated at the mated pose: origin within +-{m} m of the mate point ({x},{y},{z}) = socket origin + snap mated rel_pose (world frame, cell void); the old check used the thin rear socket box, outside the mated pose"}
    t['success']['checks'][idx]=new; save(s,t); log(s,CLS_A,idx,short(old),short(new),'origin-inside-socket-box contradicts the snap mated pose (toner origin in front of the box); region around the mate point instead')
s=sid('ae9b57fed79c'); t=load(s)
# ae9b: old CORE idx3 (b=/root frame bug) was replaced above; drop duplicated meaning in DETAIL '/root' upright? keep.
s=sid('GX011137_55b8d7edeba0'); t=load(s); old=json.dumps(t['success']['checks'])[:200]
wz=t['success']['checks']; 
t['detail_checks']=wz+[c for c in t['detail_checks'] if False]
t['success']['checks']=[dict(c,tier='CORE') for c in load(s)['detail_checks']]
for c in t['success']['checks']: c['note']='weights removed from the pouch (>0.18 m): the named outcome; wrist fastening is not modelled (wrist zones are floating volumes, no wrist body)'
for c in t['detail_checks']: c['tier']='DETAIL'
t.setdefault('not_modelled',[]).append('wrist fastening (wrist zones are non-physical floating volumes; no wrist body)'); save(s,t)
log(s,CLS_A,'0-1',old,'CORE = distance(left/right_weight,pouch)>0.18; wrist-zone containment -> DETAIL','wrist zones float 7-30 cm above the counter with no body, cannot hold through settle; keep the physical part (weights out of the pouch), label wrist fastening')
for k in ['49df6f0916f8','8c567b0a34bc']:
    s=sid(k); t=load(s); c=t['success']['checks'][1]; old=short(c); c['value']=0.15; c['note']='mate offset |rel_pose| 0.122/0.123 m (manifest head_snap) + ~0.025 tolerance'; save(s,t); log(s,CLS_A,1,old,short(c),'threshold 0.12 below the manifest mate offset 0.122/0.123')
s=sid('GX011509_2c7910712a1d'); t=load(s); c=t['success']['checks'][2]; old=short(c); c['op']='>='; c['value']=0.9; c['note']='inverted = rim down: cup.obj local +z points to the closed base, so base-up = local +z up (cos>=0.9); the old <=-0.9 meant mouth-up'; save(s,t); log(s,CLS_A,2,old,short(c),'sign: instruction says inverted, check demanded the cup NOT inverted')
s=sid('raw_198e54086200'); t=load(s); old=t['success']['checks'][1]
new=[{"measure":"distance","args":{"a":f"hair_tie_{i}","b":f"backing_card_{i}"},"op":"<=","value":0.05,"units":"m","hold_s":1.0,"holds_at_start":False,"tier":"CORE","note":"tie attached to its card (per-pair; card 62x64 mm, deformable centroid distance)"} for i in (1,2,3)]
t['success']['checks'][1:2]=new; save(s,t); log(s,CLS_A,1,short(old),'3 per-pair distance(hair_tie_i, backing_card_i)<=0.05','containment of a tie in a single paper sheet cannot pass (bag-pocket test needs points on both sides)')
s=sid('Video_c5e968096780'); t=load(s); c=t['success']['checks'][7]; old=short(c)
c['args']['items']=["retainer_east","retainer_west","retainer_north","retainer_south","center_bolt","center_nut","seat","leg_frame_a","leg_frame_b"]; c['note']='what the instruction names: 4 retainers + center bolt + nut + seat + both leg frames (9) laid on the desk'; save(s,t); log(s,CLS_A,7,old,short(c),'count >=9 listed only 4 items; list now the 9 named parts (all exist in scene.py/task objects)')
s=sid('112768bda8b3'); t=load(s); c=t['success']['checks'][2]; old=short(c)
txt=json.dumps(c).replace('/World/asset_0004/authored/base_link','/World/asset_0005/authored/base_link'); n=json.loads(txt); t['success']['checks'][2]=n; save(s,t)
log(s,CLS_A,2,old,short(n),'compartment frame asset_0004 (first bin, already holding part_1/2) -> asset_0005 (yellow_bin_2, the empty second bin the instruction names)')
for k in ['7ef6ee907b5d','b646bcb9783e']:
    s=sid(k); t=load(s)
    for i,c in enumerate(t['success']['checks']):
        if c['measure']=='count' and c['args']['check']['measure']=='upright':
            old=short(c); c['args']['check']={"measure":"upright","args":{"unsigned":True},"op":"<=","value":0.2588}; c['note']='on edge: thin axis (local +z) within 15 deg of horizontal, |cos|<=0.2588 (the old <=25 deg meant lying flat)'; log(s,CLS_A,i,old,short(c),'"upright" for these on-edge parts = thin axis horizontal, not body +z within 25 deg of vertical')
    save(s,t)
for k,items in [('8686c06e095f','center'),('ae1ba99185eb','rightmost')]:
    s=sid(k); t=load(s)
    for i,c in enumerate(t['success']['checks']):
        if c['measure']=='count' and c['args']['check']['measure']=='on' and c['value']>=8:
            old=short(c); g=0.03 if items=='center' else 0.012
            c['args']['check']['args']['support_gap_m']=g; c['note']=f'8 tags stacked: support gap scales with the pile (tag thickness x 8 + margin): support_gap_m {g}'; log(s,CLS_A,i,old,short(c),'on() default 5 mm gap only admits the bottom 1-2 layers of a pile; gap sized for 8 stacked tags')
    save(s,t)
s=sid('b786b02b7140'); t=load(s); c=t['success']['checks'][0]; old=short(c)
c['args']['b']={"frame":"yellow_bin_1","xy_ranges":[-0.21,-0.14,0.21,0.14],"z_range":[-0.04,0.07]}; c['note']='whole-bin footprint (compartment span of the same bin asset) with z headroom above the rim (origin of a 20 mm part rests >=0.041 local)'; save(s,t)
log(s,CLS_A,0,old,short(c),'default bin box top (0.0384) is below the origin of a resting 20.6 mm part (>=0.041): region with z headroom')
s=sid('019fe5b7-c6c8'); t=load(s); old=t['success']['checks'][1]
new=[{"measure":"containment","args":{"a":f"dome_{i:02d}","b":f"stem_seat_{i:02d}"},"op":">=","value":0.75,"hold_s":1.0,"holds_at_start":False,"tier":"CORE","note":"dome on its own switch stem (scene.py RegionSpec stem_seat_%02d, keyboard frame)"%i} for i in range(6)]
t['success']['checks'][1:2]=new; save(s,t); log(s,CLS_A,1,short(old),'6 per-dome containment checks in scene.py regions stem_seat_00..05 >=0.75','one 16 mm box (key_066 only) required all 6 domes; each dome has its own stem_seat region in scene.py')
s=sid('019fea1c-16b7'); t=load(s); c=t['success']['checks'][0]; old=short(c); c['args']['items'].append('active_tag'); c['note']='first stack = 9 held tags + active_tag (10)'; save(s,t); log(s,CLS_A,0,old,short(c),'count >=10 over 9 listed items; the 10th is active_tag (named in the task DETAIL)')
s=sid('019fec35-74bc'); t=load(s); c=t['success']['checks'][2]; old=short(c); c['args']['items'].append('red_pencil_093'); c['note']='bundle = the 5 loose pencils + the anchor red_pencil_093 (6)'; save(s,t); log(s,CLS_A,2,old,short(c),'count >=6 over 5 items; the anchor pencil is part of the bundle')
s=sid('019ff50b-fa65-48d9-8583-3f6d2d705baf_seg_4__t0196'); t=load(s); c=t['success']['checks'].pop(2); t['detail_checks'].append(dict(c,tier='DETAIL',note='demoted: mate offset 0.05-0.066 m, start 0.066 m, so no threshold <=0.03 is feasible and a mate-band threshold cannot discriminate from the start')); t.setdefault('not_modelled',[]).append('board turned back into base (start distance ~ seated distance)'); save(s,t); log(s,CLS_A,2,short(c),'moved to DETAIL','distance<=0.03 below the board seat offset 0.05-0.066 m (start 0.066)')
# --- C: start passes all core
Cs=[l.strip() for l in open(f'{R}/fx3job/list_C.txt')]
for s in Cs:
    t=load(s); t['no_discriminating_core']=True; t['no_discriminating_core_note']='every CORE check passes at the start (round-trip, round-trip-by-touch, goal==start, or already-satisfied state); not tightenable by meaning without inventing a different outcome; kept unchanged (FIX2 precedent)'; save(s,t); log(s,'C_start_passes_all_core','-','unchanged','flag no_discriminating_core=true','NO_DISCRIMINATING_CORE')
w=csv.writer(open(f'{R}/FIX3.tsv','w'),delimiter='\t'); w.writerow(['sid','class','check_idx','old','new','reason']); w.writerows(LOG)
open(f'{R}/fx3job/changed_sids.txt','w').write('\n'.join(sorted(CH))+'\n'); print(len(LOG),len(CH))
