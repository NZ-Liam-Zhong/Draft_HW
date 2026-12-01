import csv,fcntl,os,sys,tempfile
sid,cat,status,note=sys.argv[1:5]
Q=os.path.expanduser('~/Desktop/frozen1000_fixes_status.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fixes_status.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    rows.append({'scene_id':sid,'category':cat,'status':status,'note':note})
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fxst_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q)
print('ok',len(rows))
