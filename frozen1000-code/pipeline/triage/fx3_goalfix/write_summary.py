import csv,collections,shutil,os,json
R='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite'
if not os.path.exists(f'{R}/SUMMARY_v3_pre_fix3.md'): shutil.copy(f'{R}/SUMMARY_v3.md',f'{R}/SUMMARY_v3_pre_fix3.md')
rows=list(csv.DictReader(open(f'{R}/LABELS_v3.tsv'),delimiter='\t')); old=list(csv.DictReader(open(f'{R}/LABELS_v3_pre_fix3.tsv'),delimiter='\t'))
n=collections.Counter(r['label'] for r in rows); o=collections.Counter(r['label'] for r in old)
ok=n['READY']+n['READY_WITH_LIMITATIONS']
lk=collections.Counter()
for r in rows:
    if r['label'] in('READY','READY_WITH_LIMITATIONS'):
        for k in filter(None,r['limitation_kinds'].split(',')): lk[k]+=1
nr=collections.Counter((r['cause_class'],r['owner']) for r in rows if r['label']=='NOT_READY_YET')
nc=collections.Counter(r['cause_class'] or 'nothing modelled' for r in rows if r['label']=='NO_CORE')
tab='\n'.join(f"- {c} ({ow}), {v}" for (c,ow),v in nr.most_common())
nrc=n['NOT_READY_YET']
txt=f"""# Frozen-1000 v3 re-grade: label draft (Level 1 only; Level 2 PENDING), after FIX3

Rule applied (coordinator): start-must-fail gate applies to the CORE checks together. FIX3 (task fixes + re-run, owner v3f) changed 42 task.json files (backups in v3_pre_fix3/, log FIX3.tsv) and re-ran 70+ scenes (negative control + goal-settle + L1 x1, live toolkit).

| label | before FIX3 | after FIX3 |
|---|---|---|
| READY | {o['READY']} | {n['READY']} |
| READY_WITH_LIMITATIONS | {o['READY_WITH_LIMITATIONS']} | {n['READY_WITH_LIMITATIONS']} |
| NOT_READY_YET | {o['NOT_READY_YET']} | {n['NOT_READY_YET']} |
| NO_CORE (incl. NO_DISCRIMINATING_CORE) | {o['NO_CORE']} | {n['NO_CORE']} |
| total | {sum(o.values())} | {sum(n.values())} |

READY + READY_WITH_LIMITATIONS = {ok} ({ok/10:.1f}%), subject to Level 2 (was {o['READY']+o['READY_WITH_LIMITATIONS']}).

Limitation kinds (READY rows; a scene can have several): {', '.join(f'{k} {v}' for k,v in lk.most_common())}.

NOT_READY causes now ({nrc}):
{tab}

NO_CORE ({n['NO_CORE']}): {', '.join(f'{c} {v}' for c,v in nc.most_common())}.
"""
open(f'{R}/SUMMARY_v3.md','w').write(txt+'\n@@PLAIN@@\n'); print(txt)
