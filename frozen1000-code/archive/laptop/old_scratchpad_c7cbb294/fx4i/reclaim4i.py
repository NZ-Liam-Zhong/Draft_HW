# reclaim4h.py : claimed_by fixer4h -> fixer4i (flock RMW, mode 0664)
import csv,fcntl,os,tempfile
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    got=[]
    for r in rows:
        if r['claimed_by']=='fixer4h': r['claimed_by']='fixer4i'; got.append((r['family'],r['id'][:40]))
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q)
print(len(got)); [print(*g) for g in got]
