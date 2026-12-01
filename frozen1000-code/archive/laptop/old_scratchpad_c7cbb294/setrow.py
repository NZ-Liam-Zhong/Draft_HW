import csv,sys
p='/home/test/Desktop/frozen1000_fixes_status.csv'
sid,status,note=sys.argv[1],sys.argv[2],sys.argv[3]
rows=list(csv.DictReader(open(p))); f=list(rows[0].keys()); n=0
for r in rows:
    if r['scene_id']==sid or r['scene_id'].endswith(sid) or sid in r['scene_id']:
        r['status']=status; r['note']=note; n+=1
assert n==1, n
w=csv.DictWriter(open(p,'w',newline=''),f); w.writeheader(); w.writerows(rows); print('ok',sid,status)
