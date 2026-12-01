import json,csv,collections
ex=open('/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/triage/collect.py').read()
old={r['sid']:r['cause'] for r in csv.DictReader(open('TRIAGE.tsv'),delimiter='\t')}
ctl=set(open('rerun_control.txt').read().split())
sids=open('rerun_sids.txt').read().split()
R={}
for l in open('v3r_all.jsonl'):
    try:d=json.loads(l)
    except: continue
    if 'sid' in d: R[d['sid']]=d
def fmt(c): return f"{c[0]}({c[1]})={c[2]}"
rows=[];cnt=collections.Counter();chg=collections.Counter()
for s in sids:
    d=R.get(s)
    if d is None: cnt['PENDING']+=1; continue
    errs=[str(x)[:120].replace("\n"," ").replace("\t"," ") for x in (d.get("fetch_error"),d.get("neg_error"),d.get("settle_errors"),d.get("settle_error"),d.get("l1_error")) if x]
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
    o=old.get(s,'?'); 
    ch='unchanged' if o==cause else f"{o} -> {cause}"
    if s in ctl: ch=('CONTROL ok' if cause==o=='READY-candidate' else 'CONTROL '+ch)
    cnt[cause]+=1; chg[ch]+=1
    se=''
    if d.get('settle_ok') is False: se=str(d.get('settle_error') or d.get('settle_errors'))[:150].replace("\n"," ").replace("\t"," ")
    rows.append([s,";".join(negp) or ("-" if not errs else "?"),d.get("settle_ok"),d.get("l1_pass"),f"{d.get('core_pass')}/{d.get('core_n')}","; ".join(fails),d.get("stable"),d.get("breaks"),se," | ".join(errs),cause,o,ch,d.get('settle_hold')])
H=["sid","neg_control_core_pass_at_start","settle_ok","L1_v3_pass","core_x/y","failing_core_checks_values","stable","breaks","settle_error","errors","cause","cause_triage","change_vs_triage","settle_hold"]
open('RERUN1.tsv','w').write("\t".join(H)+"\n"+"\n".join("\t".join(str(x) for x in r) for r in rows)+"\n")
print(cnt);
for k,v in sorted(chg.items(),key=lambda x:-x[1]): print(v,k)
