import csv,fcntl,os,sys,tempfile
# usage: claim.py <family> [--take-from fixer2i]   or  claim.py --set <id> <claimed_by>
me="fixer2j"
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    if sys.argv[1]=='--set':
        n=0
        for r in rows:
            if r['id'].startswith(sys.argv[2]): r['claimed_by']=sys.argv[3]; n+=1
        if n!=1: sys.exit(f"matched {n}")
    else:
        fam=sys.argv[1]; prev=sys.argv[3] if len(sys.argv)>3 else None
        fr=[r for r in rows if r['family']==fam]
        if not fr: sys.exit("no such family")
        taken=[r for r in fr if r['claimed_by'] and r['claimed_by'] not in (me,prev) and not r['claimed_by'].startswith('resolved:')]
        if taken: sys.exit(f"ALREADY CLAIMED by {set(r['claimed_by'] for r in taken)}")
        for r in fr:
            if not r['claimed_by'].startswith('resolved:'): r['claimed_by']=me
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp, 0o664); os.replace(tmp,Q); print("ok")
