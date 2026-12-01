"""setrow.py CSV SCENE STATUS [NOTES_APPEND] : locked update of a Desktop triage row's status (and append to notes) (fixer2g)"""
import csv, fcntl, os, sys, tempfile
p, scene, status = sys.argv[1:4]; app = sys.argv[4] if len(sys.argv) > 4 else ""
d = os.path.dirname(p); lk = os.path.join(d, "." + os.path.basename(p) + ".lock")
with open(lk, "a") as L:
    fcntl.flock(L, fcntl.LOCK_EX)
    rows = list(csv.reader(open(p, newline=""))); h = rows[0]; n = 0
    for r in rows[1:]:
        if r[0] == scene:
            r[h.index("status")] = status
            if app: r[h.index("notes")] = (r[h.index("notes")] + " | " + app) if r[h.index("notes")] else app
            n += 1
    assert n == 1, n
    fd, tmp = tempfile.mkstemp(dir=d); 
    with os.fdopen(fd, "w", newline="") as f: csv.writer(f).writerows(rows)
    os.chmod(tmp, 0o600); os.replace(tmp, p); print("updated", scene)
