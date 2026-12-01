import json,csv,collections,re,shutil,os
R='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite'
if not os.path.exists(f'{R}/LABELS_v3_pre_fix3.tsv'): shutil.copy(f'{R}/LABELS_v3.tsv',f'{R}/LABELS_v3_pre_fix3.tsv')
rows=list(csv.DictReader(open(f'{R}/LABELS_v3_pre_fix3.tsv'),delimiter='\t')); hdr=list(rows[0])
L={r['sid']:r for r in rows}
B=json.load(open(f'{R}/fx3job/res/best.json')); S=json.load(open(f'{R}/fx3job/sets.json'))
C=[l.strip() for l in open(f'{R}/fx3job/list_C.txt')]; Bl=[l.strip() for l in open(f'{R}/fx3job/list_B.txt')]
Fl=set(S['F']); changed=set(l.strip() for l in open(f'{R}/fx3job/changed_sids.txt'))
def kinds(nm):
    ks=[]
    for n in nm:
        t=n.lower()
        for k,pat in [('power/sound/LED','power|sound|led|sleep|screen|charg|velcro_fast|electric'),('seal','seal|zip'),('wipe/clean','wipe|clean|erase|brush'),('fold/crease','fold|crease|flap|tuck'),('adhesion/label','glue|adhes|stick|label|tape'),('wrap','wrap'),('tension','tension|tight'),('marking','mark|stamp|ink|draw'),('connector reseat','reseat'),('machining','machin|drill|cut')]:
            if re.search(pat,t) and k not in ks: ks.append(k)
        if not any(re.search(p,t) for p in ['power','sound','led','sleep','screen','charg','electric','seal','zip','wipe','clean','erase','brush','fold','crease','flap','tuck','glue','adhes','stick','label','tape','wrap','tension','tight','mark','stamp','ink','draw','reseat','machin','drill','cut']) and 'other' not in ks: ks.append('other')
    return ks
def task_nm(s):
    t=json.load(open(f'{R}/v3/{s}/task.json')); return [str(x) for x in t.get('not_modelled') or []]
def cat(r):
    if r.get('host_avoided'): return 'AVOIDED'
    if r.get('fetch_error'): return 'FETCH_ERR'
    if r.get('neg_error') and r.get('neg_conj') is None: return 'NEG_ERR'
    if not r.get('settle_ok'): return 'SETTLE_FAIL'
    if r.get('l1_pass') is None: return 'L1_ERR'
    if r.get('neg_conj'): return 'NEG_HIT'
    return 'READY_CAND' if r.get('l1_pass') else 'CORE_FAIL'
log=[]
def setrow(s,**kw):
    old=(L[s]['label'],L[s]['cause_class']); L[s].update(kw); L[s]['source']='FIX3'; log.append((s,old[0],L[s]['label'],old[1],L[s]['cause_class'],L[s]['detail'][:200]))
for s in C:
    setrow(s,label='NO_CORE',cause_class='no discriminating core (start passes all core)',owner='',detail='NO_DISCRIMINATING_CORE: every CORE check passes at the start (round trip / goal==start); task flagged no_discriminating_core, checks kept')
for s in Bl:
    setrow(s,label='NOT_READY_YET',cause_class='core not reached (goal does not meet instruction count)',owner='goal repair',detail=L[s]['detail']+' | FIX3: instruction names all items/explicit counts; goal (clip end) falls short; check kept, no task change')
INFEAS={'eval_1__7ef6ee907b5d436ca9f98a8e27ea339d':'asset geometry: 4 on-edge parts need >=123 mm vs <=90 mm free in the middle compartment; orientation re-spelled, count kept (needs human decision)'}
for s,r in B.items():
    c=cat(r)
    if c=='AVOIDED':
        L[s]['detail']=(L[s]['detail']+' | FIX3: not re-run on another host: only rss-pool-s8 alive (previous crash host)').strip(' |'); L[s]['source']='FIX3'; continue
    core=f"{r.get('core_pass')}/{r.get('core_n')}" if r.get('core_n') else L[s]['core']
    if c=='READY_CAND':
        nm=task_nm(s) if s in changed else None
        if nm is None:
            lk=L[s]['limitation_kinds']; lt=L[s]['limitation_text']
        else: lk=','.join(kinds(nm)); lt='; '.join(nm)
        if s not in changed and L[s]['label']=='NOT_READY_YET':  # goal-fixed scenes: task limitations from the live task
            nm=task_nm(s); lk=','.join(kinds(nm)); lt='; '.join(nm)
        lab='READY_WITH_LIMITATIONS' if lt else 'READY'
        setrow(s,label=lab,level2_status='PENDING',cause_class='',owner='',core=core,limitation_kinds=lk,limitation_text=lt,detail='')
    elif c=='NEG_HIT':
        setrow(s,label='NOT_READY_YET',cause_class='start already passes all core',owner='task fix',core=core,detail='neg conjunction passes at start')
    elif c in('NEG_ERR','SETTLE_FAIL'):
        txt=r.get('neg_error') if c=='NEG_ERR' else r.get('settle_error')
        setrow(s,label='NOT_READY_YET',cause_class='GPU/Kit crash',owner='GPU crash',core=L[s]['core'],detail=f"FIX3 re-run on rss-pool-s8: {'timeout 900 s in negative control (Kit started, no progress)' if 'rc=124' in str(txt) else 'Kit crash in goal-settle (exit 139)'}")
    elif c=='FETCH_ERR':
        setrow(s,label='NOT_READY_YET',cause_class='no bundle / md5 staging',owner='no bundle',detail=r['fetch_error'][:200])
    elif c=='CORE_FAIL':
        bad=[(x[0],x[2]) for x in r.get('checks',[]) if x[3] is not True]
        if s in INFEAS: cl,ow,dt='core not reached (task threshold/definition)','task fix',INFEAS[s]
        elif r.get('settle_hold') is False: cl,ow,dt='core not reached (physics)','goal repair',''
        else: cl,ow,dt='core not reached (goal does not meet core)','goal repair',''
        setrow(s,label='NOT_READY_YET',cause_class=cl,owner=ow,core=core,detail=f"FIX3 L1 {core}; failing {bad[:3]}; settle_hold={r.get('settle_hold')} {dt}".strip())
    else:
        setrow(s,label='NOT_READY_YET',cause_class='tool/asset limitation',owner='tool bug',detail=f'FIX3 {c}')
# 4 unmeasurable names that were not re-run? (all in B results)
w=csv.DictWriter(open(f'{R}/LABELS_v3.tsv','w'),fieldnames=hdr,delimiter='\t'); w.writeheader(); w.writerows(rows)
csv.writer(open(f'{R}/FIX3_label_changes.tsv','w'),delimiter='\t').writerows([('sid','old_label','new_label','old_cause','new_cause','detail')]+log)
a=collections.Counter(r['label'] for r in csv.DictReader(open(f'{R}/LABELS_v3_pre_fix3.tsv'),delimiter='\t')); b=collections.Counter(r['label'] for r in rows)
print('before',dict(a)); print('after',dict(b)); print('changed rows',len(log))
