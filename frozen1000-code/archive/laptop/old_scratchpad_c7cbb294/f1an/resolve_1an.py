# fixer1an: append a resolution row (append-only) for one id: resolve_1ak.py ID_SUBSTR "claimed_by text" "detail"
import csv,fcntl,os,sys,tempfile
sub,cb,det=sys.argv[1:4]
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    latest={}
    for i,r in enumerate(rows):
        if sub in r['id']: latest[r['id']]=(i,r)
    assert len(latest)==1, latest.keys()
    (i,r),=latest.values(); n=dict(r); n['claimed_by']=cb; n['failure_detail']=f"SUPERSEDES line {i+2}: "+det
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows+[n])
    os.chmod(tmp,0o664); os.replace(tmp,Q)
print('ok',r['id'],len(rows)+1)
