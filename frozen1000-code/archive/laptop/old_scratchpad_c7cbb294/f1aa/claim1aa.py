import csv,fcntl,os,sys,tempfile
me="fixer1aa"; ok_prev=("fixer1u","fixer1p","fixer1o","fixer1m","fixer1l","fixer1k","fixer1i","",me)
keys=sys.argv[1:]
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    n=0
    for r in rows:
        if any(k in r['id'] for k in keys):
            if r['claimed_by'] in ok_prev: r['claimed_by']=me; n+=1
            else: print("SKIP owned by",r['claimed_by'],r['id'])
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q); print("claimed",n)
