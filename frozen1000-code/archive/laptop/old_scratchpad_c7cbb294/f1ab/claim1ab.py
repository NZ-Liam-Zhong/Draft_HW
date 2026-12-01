import csv,fcntl,os,tempfile
me="fixer1ab"
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
HOLD=" [fixer1ab 2026-11-13] HELD FOR RELEASE L: proven bounding-box false positive (film rests at the 0.5 mm rest offset on bent single-layer hair_tie_card SURFACE sheets; 123/126 film pts in card bbox within +-1.1 mm of the card plane). Re-gate once Release L is live."
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    for r in rows:
        if r['claimed_by']!='fixer1x': continue
        if r['id'].startswith('c1bce19b'): r['claimed_by']=''; print('released',r['id'][:40],r['family']); continue
        r['claimed_by']=me; print('claimed',r['id'][:50],r['family'])
        if '61ffc4dc' in r['id'] and 'HELD FOR RELEASE L' not in r['failure_detail']: r['failure_detail']+=HOLD
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q)
