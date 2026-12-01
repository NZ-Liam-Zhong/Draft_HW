# strow.py ID CATEGORY STATUS NOTE : upsert a row in frozen1000_fixes_status.csv under flock
import csv,fcntl,os,sys,tempfile
sid,cat,st,note=sys.argv[1:5]
Q=os.path.expanduser('~/Desktop/frozen1000_fixes_status.csv'); L=Q.replace('frozen1000_fixes_status.csv','.frozen1000_fixes_status.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    hit=[r for r in rows if r['scene_id']==sid]
    if hit: hit[0].update(category=cat,status=st,note=note)
    else: rows.append(dict(scene_id=sid,category=cat,status=st,note=note))
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fxs_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q); print('ok',sid,st)
