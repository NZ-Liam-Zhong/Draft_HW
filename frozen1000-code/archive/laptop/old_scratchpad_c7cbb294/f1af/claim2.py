import csv,fcntl,os,tempfile
D=os.path.expanduser('~/Desktop'); Q=D+'/frozen1000_fix_queue.csv'
want=['egoinfinity__26d5f0149cbb4564b69b189133dd4c96','egoinfinity__GX011128_c1649ebaf7a7','egoinfinity__3da8c7b7b1f149b1946de8d18a06c743']
with open(D+'/.frozen1000_fix_queue.csv.lock','a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(Q,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    for r in rows:
        if r['id'] in want and r['claimed_by']=='': r['claimed_by']='fixer1af'; print('claimed',r['id'],r['family'])
    fd,tmp=tempfile.mkstemp(dir=D,prefix='.fixq_')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp,0o664); os.replace(tmp,Q)
