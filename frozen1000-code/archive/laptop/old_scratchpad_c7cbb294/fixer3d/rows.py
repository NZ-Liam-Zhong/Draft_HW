# rows.py SID STATUS NOTE [QUEUE_CLAIM] : upsert a frozen1000_fixes_status.csv row (and optionally set the queue claimed_by), under flock by caller
import csv, os, sys
sid, status, note = sys.argv[1:4]; claim = sys.argv[4] if len(sys.argv) > 4 else None
D = os.path.expanduser("~/Desktop/")
def rmw(name, fn):
    p = D + name; rows = list(csv.reader(open(p, newline=""))); fn(rows)
    t = p + ".tmp3d"
    with open(t, "w", newline="") as f: csv.writer(f).writerows(rows)
    os.chmod(t, 0o664); os.replace(t, p)
def st(rows):
    for r in rows[1:]:
        if r[0] == sid: r[2], r[3] = status, note; return
    cat = ""
    for r in csv.DictReader(open(D + "frozen1000_fix_queue.csv")):
        if r["id"] == sid: cat = r["failure_class"]
    rows.append([sid, cat, status, note])
rmw("frozen1000_fixes_status.csv", st)
if claim:
    def q(rows):
        for r in rows[1:]:
            if r[0] == sid: r[-1] = claim
    rmw("frozen1000_fix_queue.csv", q)
print("ok", sid, status)
