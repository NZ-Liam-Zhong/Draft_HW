#!/usr/bin/env python3
"""set_corrected.py <csv name on ~/Desktop> <updates.tsv: scene<TAB>corrected_verdict>

Sets the corrected_verdict column for each scene row, holding flock on ~/Desktop/.<csvname>.lock for the whole
read-modify-write; writes a temp file and mv's it into place. Prints scenes not found."""
import csv
import fcntl
import os
import sys
import tempfile

name, upd = sys.argv[1], sys.argv[2]
desk = os.path.expanduser("~/Desktop")
path = os.path.join(desk, name)
want = {}
for line in open(upd):
    if line.strip():
        s, v = line.rstrip("\n").split("\t", 1)
        want[s] = v
with open(os.path.join(desk, f".{name}.lock"), "w") as lk:
    fcntl.flock(lk, fcntl.LOCK_EX)
    with open(path, newline="") as fh:
        rows = list(csv.reader(fh))
    head = rows[0]
    col = head.index("corrected_verdict")
    sc = head.index("scene")
    hit = set()
    for r in rows[1:]:
        if r and r[sc] in want:
            while len(r) <= col:
                r.append("")
            r[col] = want[r[sc]]
            hit.add(r[sc])
    fd, tmp = tempfile.mkstemp(dir=desk, prefix=f".{name}.", suffix=".tmp")
    with os.fdopen(fd, "w", newline="") as fh:
        csv.writer(fh).writerows(rows)
    os.chmod(tmp, os.stat(path).st_mode & 0o777)
    os.replace(tmp, path)
print("updated", len(hit), "missing", sorted(set(want) - hit))
