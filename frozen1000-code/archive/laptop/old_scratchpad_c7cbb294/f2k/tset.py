import csv,fcntl,os,sys,tempfile
# tset.py SCENE_ID ROUTE STATUS NOTE : upsert a row of ~/Desktop/frozen1000_eval_triage.csv (flock), fields left "" keep their value
Q=os.path.expanduser('~/Desktop/frozen1000_eval_triage.csv'); L=Q+'.lock'
sid,route,stt,note=sys.argv[1:5]
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    hit=[r for r in rows if r['scene']==sid]
    if hit: r=hit[0]; r['route']=route or r['route']; r['status']=stt or r['status']; r['notes']=note
    else: rows.append({'scene':sid,'route':route,'status':stt,'notes':note})
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.tri_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q); print("triage upserted",sid)
