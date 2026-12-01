import sys,re
# raw: sid loc mtime accline npy goal fnf_b fnf_p revoked
FIX='2026-11-15T00:46:51Z'
gm=dict(l.rstrip('\n').split('\t')[:2] for l in open('goal_mtime.tsv') if '\t' in l)
out=open('l1bug_affected.tsv','w')
out.write('sid\taccepted_utc\tnpy_goal\treleased\taffected\treason\tloc\tfnf_base\tfnf_patched\taccepted_line\n')
for l in open('raw.tsv'):
    f=l.rstrip('\n').split('\t')
    if len(f)<9: continue
    sid,loc,mt,acc,npy,goal,fb,fp,rv=f[:9]
    if acc=='-' and rv=='n': continue  # no ACCEPTED bundle at all
    m=re.search(r'20\d\d-\d\d-\d\dT\d\d:\d\d(:\d\d)?Z',acc); au=m.group(0) if m else mt
    fnf=(fb not in('0','')) or (fp not in('0',''))
    if fnf: aff,why='y','FileNotFoundError in level1_result'
    elif npy=='y' and gm.get(sid,'') > au: aff,why='stale_goal','L1 ran before current npy goal existed (goal.json '+gm.get(sid,'')+'); not npy bug, evidence is vs an older goal'
    elif npy=='y' and au<FIX: aff,why='y','npy goal, accepted before fix (no fnf line found)'
    elif npy=='y': aff,why='n','npy goal, accepted after fix, no fnf'
    else: aff,why='n','goal has no npy files' if npy=='n' else 'goal missing'
    out.write('\t'.join([sid,au,npy,'?',aff,why,loc,fb,fp,acc])+'\n')
