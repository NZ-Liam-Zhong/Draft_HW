import csv,fcntl,os,tempfile,shutil
me="fixer1ah"
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    # latest row per id decides the current owner
    latest={}
    for i,r in enumerate(rows): latest[r['id']]=(i,r)
    new=[]
    for sid,(i,r) in latest.items():
        if r["claimed_by"]!="fixer1aa": continue
        n=dict(r); n['claimed_by']=me
        n['failure_detail']=f"SUPERSEDING CLAIM of line {i+2} (fixer1aa stopped; coordinator reassigned 2026-11-14; fixer1ah takes over). "+r['failure_detail']
        new.append(n); print('claim',sid[:70])
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f:
        w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows+new)
    os.chmod(tmp,0o664); os.replace(tmp,Q)
