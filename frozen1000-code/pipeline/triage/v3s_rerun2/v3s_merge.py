import json,csv,collections,sys,os
os.chdir('/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite')
R2={}
for l in open('/tmp/v3s_all.jsonl'):
    try:d=json.loads(l)
    except: continue
    if 'sid' in d: R2[d['sid']]=d
def rd(p): return {r['sid']:r for r in csv.DictReader(open(p),delimiter='\t')}
T=rd('TRIAGE.tsv'); R1=rd('RERUN1.tsv'); E=rd('EVALRUN.tsv')
def fmt(c): return f"{c[0]}({c[1]})={c[2]}"
def thr(sid):
    try:t=json.load(open(f'v3/{sid}/task.json'))
    except: return []
    return [(c.get('measure'),c.get('op'),c.get('value')) for c in (t.get('success') or {}).get('checks') or []]
def classify(s,d):
    errs=[str(x)[:120].replace("\n"," ").replace("\t"," ") for x in (d.get("fetch_error"),d.get("neg_error"),d.get("settle_errors"),d.get("settle_error"),d.get("l1_error")) if x]
    unm=d.get("unmeasurable") or []
    if unm: errs.append("unmeasurable:"+";".join(str(u[1]) for u in unm)[:150])
    neg_hit=bool(d.get("neg_already_passing")) or d.get("neg_conj") is True
    fails=[fmt(c) for c in d.get("checks") or [] if c[3] is not True]
    if "fetch_error" in d or d.get("neg_error") or d.get("l1_error") or unm or d.get("settle_ok") is False: cause="unmeasurable/error"
    elif d.get("core_n")==0: cause="no core"
    elif neg_hit: cause="neg-control hit"
    elif d.get("stable") is False or (d.get("breaks") not in (None,0,[],False)): cause="physics unstable"
    elif d.get("l1_pass") is not True: cause="core not reached"
    else: cause="READY-candidate"
    cl='';det=''
    if cause=='core not reached':
        ch=d.get('checks') or []; bad=[(i,c) for i,c in enumerate(ch) if c[3] is not True]
        mv=max([m[1] or 0 for m in d.get('settle_worst_moved') or []] or [0]); Tt=thr(s)
        if not bad: cl='L1_FLAG_NOT_CORE'; det='all core pass; l1 pass flag false'
        else:
            ts=[]
            for i,c in bad:
                t=Tt[i] if len(Tt)==len(ch) else None
                ts.append(f"{c[0]}={c[2]} need {t[1]}{t[2]}" if t else f"{c[0]}={c[2]}")
            hold=d.get('settle_hold')
            if hold is False: cl='PHYSICS' if mv>0.02 else 'GOAL_WRONG_FOR_CORE'; ts.append(f'hold=False moved={mv:.3f}')
            else: cl='TASK'; ts.append(f'hold={hold}')
            det=' ; '.join(ts)
    return dict(sid=s,cause=cause,core=f"{d.get('core_pass')}/{d.get('core_n')}",fails="; ".join(fails),errors=" | ".join(errs)[:300],cls=cl,det=det,stage=d.get('l1_pass'))
rows={}
for s,r in T.items(): rows[s]=dict(sid=s,cause=r['cause'],source_round='TRIAGE',core=r['core_x/y'],fails=r['failing_core_checks_values'],errors=r['errors'],core_fail_class='',core_fail_detail='')
for s,r in R1.items(): rows[s]=dict(sid=s,cause=r['cause'],source_round='RERUN1',core=r['core_x/y'],fails=r['failing_core_checks_values'],errors=r['errors'],core_fail_class=r['core_fail_class'],core_fail_detail=r['core_fail_detail'])
r2rows={}
for s,d in R2.items():
    c=classify(s,d); r2rows[s]=c
    rows[s]=dict(sid=s,cause=c['cause'],source_round='RERUN2',core=c['core'],fails=c['fails'],errors=c['errors'],core_fail_class=c['cls'],core_fail_detail=c['det'])
for s,r in E.items():
    if s in rows and rows[s]['source_round']=='RERUN2': continue
    rows[s]=dict(sid=s,cause=r['cause'],source_round='EVALRUN',core=r['core_x/y'],fails=r['failing_core_checks_values'],errors=r['errors'],core_fail_class=r['core_fail_class'],core_fail_detail=r['core_fail_detail'])
H=['sid','cause','source_round','core_x/y','failing_core_values','core_fail_class','core_fail_detail','errors']
with open('STATUS_v3.tsv','w') as f:
    f.write("\t".join(H)+"\n")
    for s in T: 
        r=rows[s]; f.write("\t".join(str(r[k]).replace("\t"," ").replace("\n"," ") for k in ['sid','cause','source_round','core','fails','core_fail_class','core_fail_detail','errors'])+"\n")
tot=collections.Counter(r['cause'] for r in rows.values())
r1=collections.Counter()
for s in T:
    r1[(R1.get(s) or T[s])['cause']]+=1   # state after round 1 (TRIAGE->RERUN1); eval not run yet at that time
src=collections.Counter(r['source_round'] for r in rows.values())
tr=collections.Counter(R1[s]['cause'] if s in R1 else T[s]['cause'] for s in R2)
chg=collections.Counter()
for s,c in r2rows.items():
    o=(R1.get(s) or T[s])['cause']; chg['unchanged' if o==c['cause'] else f"{o} -> {c['cause']}"]+=1
cfc=collections.Counter(r['core_fail_class'] or '-' for r in rows.values() if r['cause']=='core not reached')
out=["# RERUN2 (grader v3 LIVE, round 2; staging fixed)\n",
f"Merged table: rewrite/STATUS_v3.tsv (1000 scenes, latest result per scene: TRIAGE -> RERUN1 -> RERUN2 -> EVALRUN). Source rounds: {dict(src)}.\n",
f"Round 2 re-ran {len(R2)} scenes (jobs 4_v3s_s00-s02, s04-s09, 10 scenes each; s03 died in host setup and was re-posted as s09; s10 = 2-scene fix-up for GX011106 (scene.usda missing in the bucket copy, restaged from NAS) and raw_198e54086200 (released goal.json was 0 bytes, goal taken from from_gcp/doability_level1)). Staging fix: full twin folder (assets/textures, ref, run text) - round 1 dropped *.png/*.jpg; 37 scenes (15 md5/files, 7 twin_info, 4 scene.py, 1 run/, 1 bad JSON, 9 pass=false, 2 controls, permission) restaged from the NAS release copies (scene.usda md5 verified against release_scene_md5.tsv; missing goals taken from from_gcp/doability_level1); the rest from to_gcp/doability.\n",
"## Counts by cause, all 1000 (latest)\n","| cause | n | after round 1 (TRIAGE+RERUN1) | change |\n|---|---|---|---|"]
for k in sorted(set(tot)|set(r1),key=lambda k:-tot[k]):
    out.append(f"| {k} | {tot[k]} | {r1[k]} | {tot[k]-r1[k]:+d} |")
out+=["\n(The EVALRUN 137 eval-package scenes are included in the 'latest' column; 'after round 1' still has them at their TRIAGE cause.)\n",
"## Round-2 scenes: change vs previous state\n"]
out+=[f"- {v} {k}" for k,v in chg.most_common()]
out+=["\n## core not reached by class (all 1000)\n"]+[f"- {k}: {v}" for k,v in cfc.most_common()]
open('RERUN2.md','w').write("\n".join(out)+"\n")
print("\n".join(out))
