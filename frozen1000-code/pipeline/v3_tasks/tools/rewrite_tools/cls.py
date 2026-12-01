import json,csv
R={}
for l in open('v3r_all.jsonl'):
    try:d=json.loads(l)
    except:continue
    if 'sid' in d:R[d['sid']]=d
def thr(sid):
    try:t=json.load(open(f'v3/{sid}/task.json'))
    except: return []
    out=[]
    for c in (t.get('success') or {}).get('checks') or []:
        a=c.get('args') or {}
        out.append((c.get('measure'),c.get('op'),c.get('value')))
    return out
rows=list(csv.DictReader(open('RERUN1.tsv'),delimiter='\t'))
res={}
for r in rows:
    if r['cause']!='core not reached': continue
    s=r['sid'];d=R[s];T=thr(s);why=[]
    ch=d.get('checks') or []
    bad=[(i,c) for i,c in enumerate(ch) if c[3] is not True]
    mv=max([m[1] or 0 for m in d.get('settle_worst_moved') or []] or [0])
    if not bad: cl='L1_FLAG_NOT_CORE';why=['all core pass; l1 pass flag false (other criterion)']
    else:
        # threshold strings aligned only when counts equal
        ts=[]
        for i,c in bad:
            t=T[i] if len(T)==len(ch) else None
            ts.append(f"{c[0]}={c[2]} need {t[1]}{t[2]}" if t else f"{c[0]}={c[2]}")
        why=ts
        hold=d.get('settle_hold')
        if hold is False:
            cl='PHYSICS' if mv>0.02 else 'GOAL_WRONG_FOR_CORE'
            why.append(f'hold=False moved={mv:.3f}')
        else:
            cl='TASK'
            why.append(f'hold={hold} (core held in settle; L1 value differs/threshold-meaning)')
    res[s]=(cl,' ; '.join(why))
import collections;print(collections.Counter(v[0] for v in res.values()))
json.dump(res,open('cls.json','w'))
for s,v in res.items(): print(s[:50],v[0],v[1][:160])
