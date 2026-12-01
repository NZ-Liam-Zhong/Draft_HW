import sys, math
C = {"seal": 1200, "snap": 120, "plug": 120, "button": 120, "switch": 120, "screw": 150, "stick": 120, "join": 120}
import os
REPS = int(os.environ.get("REPS", "3"))
OVH, CAP = 150 * REPS, 5400   # per job: Isaac start-ups per repeat+state, job wall cap 1.5 h (Timeout 60*REPS+30 min)
jobs = []; tot = 0; tested = 0; split = []
for i, ln in enumerate(open(sys.argv[1])):
    f = ln.rstrip("\n").split("\t")
    if i == 0 or f[2] == "-" or not f[3] or int(f[3]) == 0: continue
    ts = f[4].split(",")
    work = REPS * sum(C.get(t, 0) for t in ts)
    if work == 0: continue
    tested += sum(t in C for t in ts)
    n = max(1, math.ceil(work / (CAP - OVH)))
    if n > 1: split.append((f[0], n, work))
    jobs.append((f[0], n)); tot += work + n * OVH
print("scenes", len(jobs), "jobs", sum(n for _, n in jobs), "testable mechs", tested, "slot-h %.0f" % (tot / 3600))
for s in split: print("split", *s)
