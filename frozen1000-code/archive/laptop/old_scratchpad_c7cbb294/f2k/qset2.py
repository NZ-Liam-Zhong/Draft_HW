import csv,fcntl,os,sys,tempfile
# usage: qset2.py ID_PREFIX FAMILY NEW_CLAIMED_BY  (FAMILY '-' = any)
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
pid,fam,val=sys.argv[1:4]
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    hit=[r for r in rows if r['id'].startswith(pid) and (fam=='-' or r['family']==fam)]
    if len(hit)!=1: sys.exit(f"{len(hit)} matches")
    r=hit[0]; r['claimed_by']=val
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q); print("set",r['id'],r['family'],val)
