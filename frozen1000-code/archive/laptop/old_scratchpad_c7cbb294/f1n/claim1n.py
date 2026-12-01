import csv,fcntl,os,sys,tempfile
me="fixer1n"
SKIP=['36c262a5','7ea35b0d','GX011138','2dc16d71','91ab9c25','GX011136']
NEW=['GX011141_255317012516','c06c78162f96','61ffc4dcfbd0']
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    n=0
    for r in rows:
        if r['family']!='film-bag-pouch' or any(s in r['id'] for s in SKIP): continue
        if r['claimed_by']=='fixer1l' or (r['claimed_by']=='' and any(k in r['id'] for k in NEW)):
            r['claimed_by']=me; n+=1
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q); print("claimed",n)
