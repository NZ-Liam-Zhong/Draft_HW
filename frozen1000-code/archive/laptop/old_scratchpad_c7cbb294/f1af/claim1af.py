import csv,fcntl,os,tempfile
Q=os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv'); L=os.path.expanduser('~/Desktop/.frozen1000_fix_queue.csv.lock')
mine=['f36866f8','bec580c8','8c34603b','019fe1f5']
res={'019fe0df':'resolved:fixer1k staged/accepted (via fixer1af)','019ffb05':'resolved:fixer1i staged/accepted (via fixer1af)',
 'ce2ee245':'resolved:R4 accepted (via fixer1af)','019fdbd0':'resolved:fixer1t staged/accepted (via fixer1af)',
 '019feb95':'resolved:fixer1n staged/accepted (via fixer1af)','fe814b8a':'resolved:prior fixer staged/accepted (via fixer1af)',
 'GX011141':'resolved:fixer1v staged/accepted (via fixer1af)','019ff122':'resolved:fixer1q staged, Level 1 NOT APPLICABLE (via fixer1af)'}
to1ae=['019ff5d7','GX011422','GX011112','019ff5e2','019fd5ca']
with open(L,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    for r in rows:
        i=r['id']
        if r['claimed_by'] not in('fixer1ac','fixer1ae'): continue
        for k in mine:
            if k in i: r['claimed_by']='fixer1af'
        for k,v in res.items():
            if k in i: r['claimed_by']=v
        for k in to1ae:
            if k in i: r['claimed_by']='fixer1ae'
        print(i[:40],'->',r['claimed_by'])
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(Q),prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q)
