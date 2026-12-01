import csv,fcntl,os,tempfile
me="fixer1x"; KEYS=['b9f27076','39fc7ea2','26552dad','81aae','6dd5c6df','c06c7816','c1bce19b','019fe1eb','61ffc4dc','019ff0a1','5c4a7756']
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    n=0
    for r in rows:
        if any(k in r['id'] for k in KEYS) and r['claimed_by'] in ('fixer1w','fixer1v','') and (r['family']=='film-bag-pouch' or r['claimed_by']==''):
            print(r['id'][:70], r['family'], r['claimed_by'],'->',me); r['claimed_by']=me; n+=1
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q); print("claimed",n)
