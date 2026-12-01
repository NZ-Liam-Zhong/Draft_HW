# fixer1aj: append ONE superseding row to the fix queue (append-only; flock + temp + os.replace). Usage: claim1aj.py ID "note"
import csv,fcntl,os,sys,tempfile
sid,note=sys.argv[1:3]; me="fixer1aj"
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    mine=[(i+2,r) for i,r in enumerate(rows) if r['id']==sid]
    if not mine: sys.exit("no such id")
    ln,last=mine[-1]
    if last['claimed_by'].strip() and last['claimed_by']!=me: sys.exit(f"latest row line {ln} claimed by {last['claimed_by']}")
    new=dict(last); new['failure_detail']=f"SUPERSEDES line {ln}: {note}"; new['claimed_by']=me
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows+[new])
    os.chmod(tmp, os.stat(Q).st_mode & 0o777); os.replace(tmp,Q); print("appended line",len(rows)+2,sid)
