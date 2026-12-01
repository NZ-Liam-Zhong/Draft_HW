# st4f.py SID CATEGORY STATUS NOTE : upsert a row in frozen1000_fixes_status.csv (flock RMW, mode 0664); keeps prior note after ' || prev: '
import csv,fcntl,os,sys,tempfile
sid,cat,stt,note=sys.argv[1:5]
Q=os.path.expanduser('~/Desktop/frozen1000_fixes_status.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fixes_status.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    hit=[r for r in rows if r['scene_id']==sid]
    if hit:
        r=hit[0]; r['category']=cat or r['category']; r['status']=stt; r['note']=note+' || prev: '+r['note'][:600]
    else: rows.append({'scene_id':sid,'category':cat,'status':stt,'note':note})
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixst_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q)
print('ok',sid,stt,'updated' if hit else 'added')
