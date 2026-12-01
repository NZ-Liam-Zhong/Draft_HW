# appendq.py ID FAMILY FCLASS DETAIL EFFORT CLAIMED : append-only fix-queue row (flock, temp, os.replace, 0664)
import csv,fcntl,os,sys,tempfile
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
i,fam,fc,fd,eff,cb=sys.argv[1:7]
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    rows.append({'id':i,'family':fam,'failure_class':fc,'failure_detail':fd,'est_effort':eff,'claimed_by':cb})
    fd_,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd_,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q); print('appended',i,len(rows))
