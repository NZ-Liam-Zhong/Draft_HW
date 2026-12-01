import json,sys,csv,collections,glob
W='/tmp/v3e_work'
sids=[l.strip() for l in open('/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/nobundle_sids.txt') if l.strip()]
R={}
for f in sorted(glob.glob(W+'/res/*/summary.jsonl')):
    for l in open(f):
        try:d=json.loads(l)
        except:continue
        if 'sid' in d: R[d['sid']]=d
def thr(sid,n):
    try:t=json.load(open(f'/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/v3/{sid}/task.json'))
    except: return None
    return None
def fmt(c): return f"{c[0]}({c[1]})={c[2]}"
rows=[];cnt=collections.Counter()
for s in sids:
    d=R.get(s)
    if d is None: cnt['PENDING']+=1; continue
    errs=[str(x)[:160].replace("\n"," ").replace("\t"," ") for x in (d.get("fetch_error"),d.get("neg_error"),d.get("settle_errors"),d.get("settle_error"),d.get("l1_error")) if x]
    unm=d.get("unmeasurable") or []
    if unm: errs.append("unmeasurable:"+";".join(str(u[1]) for u in unm)[:150])
    neg_hit=bool(d.get("neg_already_passing")) or d.get("neg_conj") is True
    negp=[fmt(c) for c in d.get("neg_checks") or [] if c[3] is True]
    fails=[fmt(c) for c in d.get("checks") or [] if c[3] is not True]
    if "fetch_error" in d or d.get("neg_error") or d.get("l1_error") or unm or d.get("settle_ok") is False: cause="unmeasurable/error"
    elif d.get("core_n")==0: cause="no core"
    elif neg_hit: cause="neg-control hit"
    elif d.get("stable") is False or (d.get("breaks") not in (None,0,[],False)): cause="physics unstable"
    elif d.get("l1_pass") is not True: cause="core not reached"
    else: cause="READY-candidate"
    cl='';why=''
    if cause=="core not reached":
        mv=max([m[1] or 0 for m in d.get('settle_worst_moved') or []] or [0]); hold=d.get('settle_hold')
        if not [c for c in d.get('checks') or [] if c[3] is not True]: cl='L1_FLAG_NOT_CORE'; why='all core pass; l1 pass flag false'
        elif hold is False: cl='PHYSICS' if mv>0.02 else 'GOAL_WRONG_FOR_CORE'; why=f'hold=False moved={mv:.3f}; '+'; '.join(fails)
        else: cl='TASK'; why=f'hold={hold}; '+'; '.join(fails)
    se=''
    if d.get('settle_ok') is False: se=str(d.get('settle_error') or d.get('settle_errors'))[:150].replace("\n"," ").replace("\t"," ")
    cnt[cause]+=1
    rows.append([s,";".join(negp) or ("-" if not errs else "?"),d.get("settle_ok"),d.get("l1_pass"),f"{d.get('core_pass')}/{d.get('core_n')}","; ".join(fails),d.get("stable"),d.get("breaks"),se," | ".join(errs),cause,'(no v3 run before: no bundle)','new',d.get('settle_hold'),cl,why])
H="sid\tneg_control_core_pass_at_start\tsettle_ok\tL1_v3_pass\tcore_x/y\tfailing_core_checks_values\tstable\tbreaks\tsettle_error\terrors\tcause\tcause_triage\tchange_vs_triage\tsettle_hold\tcore_fail_class\tcore_fail_detail".split("\t")
out='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/EVALRUN.tsv'
open(out,'w').write("\t".join(H)+"\n"+"\n".join("\t".join(str(x) for x in r) for r in rows)+"\n")
print(dict(cnt)); json.dump(dict(cnt),open(W+'/cnt.json','w'))
