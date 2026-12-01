# append a row (claim/resolution) to the fix queue: python3 append1af.py SID CLAIMED_BY ; copies family etc from the existing row
import csv,fcntl,os,sys
D=os.path.expanduser('~/Desktop'); Q=D+'/frozen1000_fix_queue.csv'; sid,cb=sys.argv[1:3]
with open(D+'/.frozen1000_fix_queue.csv.lock','a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    rows=list(csv.DictReader(open(Q,newline=''))); fields=list(rows[0].keys())
    base=[r for r in rows if r['id']==sid][-1]; new=dict(base); new['claimed_by']=cb
    with open(Q,'a',newline='') as f: csv.DictWriter(f,fields).writerow(new)
print('appended',sid[:40],cb)
