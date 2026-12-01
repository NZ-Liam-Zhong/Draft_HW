"""setstatus.py SID STATUS NOTE : locked read-modify-write of ~/Desktop/frozen1000_fixes_status.csv (fixer2)."""
import csv, fcntl, os, sys, tempfile
from pathlib import Path
F = Path.home() / "Desktop/frozen1000_fixes_status.csv"; L = Path.home() / "Desktop/.frozen1000_fixes_status.csv.lock"
sid, status, note = sys.argv[1:4]
with open(L, "a") as lk:
    fcntl.flock(lk, fcntl.LOCK_EX)
    rows = list(csv.reader(open(F, newline="")))
    hit = 0
    for r in rows[1:]:
        if r and r[0] == sid:
            r[2] = status; r[3] = note; hit += 1
    if not hit:
        rows.append([sid, "", status, note])
    fd, tmp = tempfile.mkstemp(dir=F.parent, prefix=".fst_"); 
    with os.fdopen(fd, "w", newline="") as f:
        csv.writer(f).writerows(rows)
    os.chmod(tmp, 0o664); os.replace(tmp, F)
    print("updated", hit, sid, status)
