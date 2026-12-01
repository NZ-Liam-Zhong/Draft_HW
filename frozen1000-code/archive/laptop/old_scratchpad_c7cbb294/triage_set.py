import csv, fcntl, os, sys, json, tempfile
F = os.path.expanduser("~/Desktop/frozen1000_eval_triage.csv"); L = os.path.expanduser("~/Desktop/.frozen1000_eval_triage.csv.lock")
upd = json.load(open(sys.argv[1]))   # {scene_prefix: [status, note_append]}
with open(L, "w") as lk:
    fcntl.flock(lk, fcntl.LOCK_EX)
    rows = list(csv.DictReader(open(F))); fn = list(rows[0].keys())
    for r in rows:
        for k, (st, note) in upd.items():
            if r["scene"].startswith(k):
                if st: r["status"] = st
                if note: r["notes"] = (r["notes"] + " | " + note).strip(" |")
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(F)); 
    with os.fdopen(fd, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fn); w.writeheader(); w.writerows(rows)
    os.replace(tmp, F)
print("updated", len(upd))
