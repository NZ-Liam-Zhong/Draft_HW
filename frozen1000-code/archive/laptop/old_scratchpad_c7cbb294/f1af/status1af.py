import csv,fcntl,os,sys,tempfile
D=os.path.expanduser('~/Desktop')
sid,status,note,qclaim=sys.argv[1:5]
with open(D+'/.frozen1000_fixes_status.csv.lock','a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(D+'/frozen1000_fixes_status.csv','a',newline='') as f: csv.writer(f).writerow([sid,'film-bag-pouch',status,note])
if qclaim!='-':
  Q=D+'/frozen1000_fix_queue.csv'
  with open(D+'/.frozen1000_fix_queue.csv.lock','a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    for r in rows:
        if r['id'].startswith(sid[:40]) and r['claimed_by'].startswith('fixer1af'): r['claimed_by']=qclaim; print('queue',r['id'][:40],'->',qclaim)
    fd,tmp=tempfile.mkstemp(dir=D,prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q)
print('status row',sid[:40],status)
