# resolve4g.py ID_SUBSTR "resolved:..." : set claimed_by of one fix-queue row (flock RMW, mode 0664)
import csv,fcntl,os,sys,tempfile
sub,val=sys.argv[1:3]
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    hit=[r for r in rows if sub in r['id']]; assert len(hit)==1,(sub,len(hit))
    hit[0]['claimed_by']=val
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q)
print('ok',hit[0]['id'],val)
