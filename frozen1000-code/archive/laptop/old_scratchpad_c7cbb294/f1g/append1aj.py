# fixer1aj: append rows to the fix queue (append-only; flock + temp + os.replace). Usage: append1aj.py ROWS.json  ([{field: value}])
import csv,fcntl,os,sys,tempfile,json
new=json.load(open(sys.argv[1]))
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    for n in new: assert set(n)<=set(fields), n
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows+[{k:n.get(k,'') for k in fields} for n in new])
    os.chmod(tmp, os.stat(Q).st_mode & 0o777); os.replace(tmp,Q)
    for i,n in enumerate(new): print("appended line",len(rows)+2+i,n['id'])
