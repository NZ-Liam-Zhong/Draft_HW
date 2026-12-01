import csv, sys
P = '/home/test/Desktop/frozen1000_fixes_status.csv'
sid, st, note = sys.argv[1], sys.argv[2], sys.argv[3]
assert st in ('accepted', 'not_a_defect', 'l1_not_applicable', 'verified', 'failed', 'needs_decision', 'needs_rebuild', 'not_started')
rows = list(csv.DictReader(open(P))); n = 0
for r in rows:
    if r['scene_id'] == sid or r['scene_id'].endswith(sid): r['status'], r['note'] = st, note; n += 1
assert n == 1, (sid, n)
with open(P, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['scene_id', 'category', 'status', 'note']); w.writeheader(); w.writerows(rows)
