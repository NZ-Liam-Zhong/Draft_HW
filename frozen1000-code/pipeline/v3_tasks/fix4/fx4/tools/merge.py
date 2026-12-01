"""Final merge: FIX4.tsv (+ collector results already applied) <- overrides.tsv (fix4a decisions after re-runs) <- FIX4b.tsv
(fix4b goal-repair results for GOAL rows, and its scope-only rows). fix4a decisions win for the TASK hand-backs."""
import csv, os
FX = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RW = os.path.dirname(FX)
rd = lambda p: list(csv.reader(open(p), delimiter="\t"))
rows = rd(f"{RW}/FIX4.tsv"); hdr, body = rows[0], rows[1:]
idx = {r[0]: i for i, r in enumerate(body)}
b4 = {r[0]: r for r in rd(f"{RW}/FIX4b.tsv")[1:]}
ov = {r[0]: r for r in rd(f"{FX}/overrides.tsv") if r}
HANDBACK = set(ov)  # fix4a-owned outcomes
for s, r in b4.items():
    if s in HANDBACK: continue
    if s in idx:
        cur = body[idx[s]]
        if cur[1] == "GOAL" and cur[5] == "":
            pre = cur[2] if cur[2].startswith("TASK edit by fix4a") else ""
            body[idx[s]] = [s, "GOAL", (pre + " | " if pre else "") + "fix4b: " + r[2], cur[3], r[4], r[5]]
    else:
        body.append([s, r[1] + " (fix4b scope)", "fix4b: " + r[2], r[3], r[4], r[5]])
for s, r in ov.items():
    row = [s] + r[1:2] + r[2:5]
    row = [s, r[1], r[2], body[idx[s]][3] if s in idx else "", r[3], r[4]] if s in idx else [s, r[1], r[2], "", r[3], r[4]]
    if s in idx: body[idx[s]] = row
    else: body.append(row)
with open(f"{RW}/FIX4.tsv", "w") as f:
    f.write("\t".join(hdr) + "\n")
    for r in body: f.write("\t".join(x.replace("\t", " ").replace("\n", " ") for x in r) + "\n")
from collections import Counter
print(len(body), Counter(r[1] for r in body)); print(Counter(r[5].split(" (")[0].split(":")[0] for r in body))
print("unfinished:", [r[0] for r in body if r[5] in ("", "pending re-run (v3h)")])
