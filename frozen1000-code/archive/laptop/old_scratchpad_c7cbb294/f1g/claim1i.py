import csv,fcntl,os,sys,tempfile
fam=sys.argv[1]; me="fixer1i"; prev="fixer1g"
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    fr=[r for r in rows if r['family']==fam and r['claimed_by'] in ('fixer1g','fixer1i')]
    if not fr: sys.exit("no such family")
    taken=[r for r in fr if r['claimed_by'] and r['claimed_by'] not in (me,prev)]
    if taken: sys.exit(f"ALREADY CLAIMED by {set(r['claimed_by'] for r in taken)}")
    for r in fr:
        if r['claimed_by'] in (me,prev): r['claimed_by']=me
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_'); 
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp, os.stat(Q).st_mode & 0o777); os.replace(tmp,Q); print("claimed",fam,len(fr))
