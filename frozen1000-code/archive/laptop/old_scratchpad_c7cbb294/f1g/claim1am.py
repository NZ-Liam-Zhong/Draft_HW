# fixer1am: append ONE claim row to the fix queue (append-only; flock + temp + os.replace).
# Usage: claim1am.py ID "note" [family failure_class]   (copies the latest row for ID; if none, a new row with given family/class)
import csv,fcntl,os,sys,tempfile
sid,note=sys.argv[1:3]; me=os.environ.get("CLAIM_AS","fixer1am")
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    mine=[(i+2,r) for i,r in enumerate(rows) if r['id']==sid]
    if mine:
        ln,last=mine[-1]; new=dict(last); new['failure_detail']=f"SUPERSEDES line {ln} (prev claim: {last['claimed_by'] or 'none'}): {note}"
    else:
        if len(sys.argv)<5: sys.exit("no row for id; give family failure_class")
        new={k:'' for k in fields}; new.update(id=sid,family=sys.argv[3],failure_class=sys.argv[4],failure_detail=note,est_effort='M')
    new['claimed_by']=me
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows+[new])
    os.chmod(tmp, os.stat(Q).st_mode & 0o777); os.replace(tmp,Q); print("appended line",len(rows)+2,sid)
