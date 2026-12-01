# status.py SID CATEGORY STATUS NOTE : upsert a row in ~/Desktop/frozen1000_fixes_status.csv (prev note kept after ||)
import csv,fcntl,os,sys,tempfile
P=os.path.expanduser('~/Desktop/frozen1000_fixes_status.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fixes_status.csv.lock')
sid,cat,st,note=sys.argv[1:5]
with open(L,'a') as lf:
    fcntl.flock(lf,fcntl.LOCK_EX)
    rows=list(csv.DictReader(open(P))); f=['scene_id','category','status','note']
    for r in rows:
        if r['scene_id']==sid:
            r['note']=note+(' || prev: '+r['note'] if r['note'] else ''); r['status']=st; r['category']=r['category'] or cat; break
    else: rows.append(dict(scene_id=sid,category=cat,status=st,note=note))
    fd,t=tempfile.mkstemp(dir=os.path.dirname(P),prefix='.fs_')
    with os.fdopen(fd,'w',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=f,quoting=csv.QUOTE_MINIMAL); w.writeheader(); w.writerows(rows)
    os.chmod(t,0o664); os.replace(t,P); print('ok',sid,st)
