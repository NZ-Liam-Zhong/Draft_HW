import csv,fcntl,os,sys,tempfile
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
fams=set(sys.argv[1].split(',')); old=sys.argv[2]; new=sys.argv[3]
with open(L,'a') as lf:
    fcntl.flock(lf,fcntl.LOCK_EX)
    rows=list(csv.DictReader(open(Q))); fields=list(rows[0].keys()); n=0
    for r in rows:
        if r['family'] in fams and r['claimed_by']==old: r['claimed_by']=new; n+=1
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fq_')
    with os.fdopen(fd,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q); print('reclaimed',n,'of',len(rows))
