import csv,fcntl,os,sys,tempfile
P=os.path.expanduser('~/Desktop/frozen1000_fixes_status.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fixes_status.csv.lock')
row=dict(zip(['scene_id','category','status','note'],sys.argv[1:5]))
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(P,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    rows.append(row)
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(P),prefix='.fxs_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,P); print('appended',row['scene_id'])
