import csv,fcntl,os,sys,tempfile
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
fam=sys.argv[1]; who=sys.argv[2] if len(sys.argv)>2 else 'fixer3'
with open(L,'a') as lf:
    fcntl.flock(lf,fcntl.LOCK_EX)
    rows=list(csv.DictReader(open(Q))); fields=list(rows[0].keys())
    mine=[r for r in rows if r['family']==fam]
    if not mine: print('NOFAMILY'); sys.exit(1)
    if any(r['claimed_by'] and r['claimed_by']!=who for r in mine):
        print('TAKEN', {r['claimed_by'] for r in mine}); sys.exit(2)
    for r in mine: r['claimed_by']=who
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fq_')
    with os.fdopen(fd,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q)
    print('CLAIMED',fam,len(mine))
