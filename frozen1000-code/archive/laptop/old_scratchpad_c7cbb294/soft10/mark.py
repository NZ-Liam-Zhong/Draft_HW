import csv,fcntl,os,tempfile
D=os.path.expanduser('~/Desktop')
IDS={'2401e39859114669bfbbf23ba8108c09','2995586ea7d4433388afed79d43503d5','6a55d63c76624e40af8963df00c058db','6ea801efd05f425c9cc214812aec6d45','86103c97131641ec8caf2cd2d58b427e','9c52c67308cd42889489eebdb7563dda','a7e5fe5e97d7438ea8dd6a551b93a975','ca7775494bf64b1fa88ff5dbcebf0d3a','fe5f0e5ed62c40d9839b5d814c700572','82bc321230714ff59cf3605e49e915be'}
def rmw(name, upd):
    Q=os.path.join(D,name); L=os.path.join(D,'.'+name+'.lock')
    if not os.path.exists(Q): print('absent',name); return
    with open(L,'a') as lf:
        fcntl.flock(lf,fcntl.LOCK_EX)
        with open(Q,newline='') as f:
            rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
        n=0
        for r in rows:
            if r['id'] in IDS: upd(r); n+=1
        fd,tmp=tempfile.mkstemp(dir=D,prefix='.soft10_')
        with os.fdopen(fd,'w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
        os.chmod(tmp,0o664); os.replace(tmp,Q)
        print(name,'rows',len(rows),'marked',n)
def l1(r): r['owner_now']='rebuild'; r['next_action']='RSS rebuild (soft task objects; user decision 2026-11-13)'
def fq(r): r['claimed_by']='rebuild'
rmw('frozen1000_L1_STATUS.csv',l1); rmw('frozen1000_fix_queue.csv',fq)
