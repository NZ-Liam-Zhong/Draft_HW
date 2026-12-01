# claim4h.py FAMILY [--takeover fixer4c] : claim the family's open rows as fixer4h (flock RMW, other rows/claims kept, mode 0664)
import csv,fcntl,os,sys,tempfile
fam=sys.argv[1]; me="fixer4h"; take=sys.argv[sys.argv.index("--takeover")+1] if "--takeover" in sys.argv else None
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    got=[];skip=[]
    for r in rows:
        if r['family']!=fam: continue
        c=r['claimed_by']
        if c=='' or c==me or (take and c==take): r['claimed_by']=me; got.append(r['id'])
        else: skip.append((r['id'],c[:60]))
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q)
print("claimed",fam,len(got),got); print("left",skip)
