import csv,fcntl,os,tempfile
D=os.path.expanduser('~/Desktop')
IDS={'GX011417_5238ab1466f4'}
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
def l1(r): r['owner_now']='rebuild'; r['next_action']='RSS rebuild (lead geometry: leads cannot reach module_bay; coordinator 2026-11-13)'
def fq(r): r['claimed_by']='rebuild'
rmw('frozen1000_L1_STATUS.csv',l1); rmw('frozen1000_fix_queue.csv',fq)
