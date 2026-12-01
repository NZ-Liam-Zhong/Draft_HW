# tri.py SCENE STATUS : set status column of triage row (flock + temp-replace), fixer2c
import csv, sys, os, fcntl, tempfile
P = os.path.expanduser("~/Desktop/frozen1000_eval_triage.csv")
with open(P + ".lock", "w") as lk:
    fcntl.flock(lk, fcntl.LOCK_EX)
    rows = list(csv.reader(open(P)))
    n = 0
    for r in rows:
        if r and r[0] == sys.argv[1]: r[2] = sys.argv[2]; n += 1
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(P)); 
    with os.fdopen(fd, "w", newline="") as f: csv.writer(f).writerows(rows)
    os.replace(tmp, P); print("updated", n)
