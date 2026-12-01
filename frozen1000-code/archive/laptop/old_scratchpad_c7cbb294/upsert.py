import csv,sys
p='/home/test/Desktop/frozen1000_fixes_status.csv'
sid,cat,status,note=sys.argv[1:5]
rows=list(csv.DictReader(open(p))); f=list(rows[0].keys()); hit=[r for r in rows if sid in r['scene_id']]
assert len(hit)<=1
if hit: hit[0].update(status=status,note=note)
else: rows.append(dict(scene_id=sid,category=cat,status=status,note=note))
w=csv.DictWriter(open(p,'w',newline=''),f); w.writeheader(); w.writerows(rows); print('ok',sid,status,'new' if not hit else '')
