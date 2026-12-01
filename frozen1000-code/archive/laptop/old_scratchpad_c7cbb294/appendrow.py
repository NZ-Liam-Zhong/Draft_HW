import csv,sys
p='/home/test/Desktop/frozen1000_fixes_status.csv'
sid,add=sys.argv[1],sys.argv[2]
rows=list(csv.DictReader(open(p))); f=list(rows[0].keys()); n=0
for r in rows:
    if sid in r['scene_id']:
        r['note']=r['note']+' | '+add; n+=1
assert n==1,n
w=csv.DictWriter(open(p,'w',newline=''),f); w.writeheader(); w.writerows(rows); print('ok',sid)
