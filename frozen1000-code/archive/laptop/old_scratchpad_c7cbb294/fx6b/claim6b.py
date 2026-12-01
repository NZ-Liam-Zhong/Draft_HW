# claim6.py IDSUB... : claim specific unclaimed fix-queue rows as fixer6b (flock RMW, keeps others, 0664)
import csv,fcntl,os,sys,tempfile
me="fixer6b"; subs=sys.argv[1:]
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    for s in subs:
        h=[r for r in rows if s in r['id']]
        for r in h:
            if r['claimed_by'] in ('',me): r['claimed_by']=me; print('claimed',r['id'],r['family'])
            else: print('SKIP',r['id'],r['claimed_by'][:50])
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q)
