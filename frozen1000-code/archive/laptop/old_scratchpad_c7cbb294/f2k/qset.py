import csv,fcntl,os,sys,tempfile
# usage: qset.py ID_PREFIX NEW_CLAIMED_BY [--only-if CUR]
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
pid,val=sys.argv[1],sys.argv[2]; only=sys.argv[4] if len(sys.argv)>4 else None
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    hit=[r for r in rows if r['id'].startswith(pid)]
    if len(hit)!=1: sys.exit(f"{len(hit)} matches")
    r=hit[0]
    if only is not None and r['claimed_by']!=only: sys.exit(f"claimed_by is {r['claimed_by']!r}")
    r['claimed_by']=val
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q); print("set",r['id'],val)
