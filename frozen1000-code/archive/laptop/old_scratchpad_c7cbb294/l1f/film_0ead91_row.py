import csv, fcntl, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import feeder2 as F
from prio import quiet_window
from tsuspect import fetch, suspect
s = "egoinfinity__0ead91b2452b423b95dbc2f85821c0ea"; OUT = F.DESK / "doability_l1_flagged389_results.csv"
r = F.bucket_result(s + "__film"); vl = r["verdict_line"]
n0 = F.LOG.read_text().count("\n")
while F.LOG.read_text().count("\n") == n0: __import__("time").sleep(10)  # wait for feeder2's first cycle after restart
quiet_window()
lk = open(OUT, "a"); fcntl.flock(lk, fcntl.LOCK_EX)
rows = list(csv.reader(open(OUT)))
for row in rows[1:]:
    if row and row[0] == s:
        while len(row) < len(F.BASE): row.append("")
        row[11] = (row[11] + "; " if row[11] else "") + f"SUPERSEDED by {s}__film (film re-export run; old GOAL VALID was a false pass: film let items through)"
rows.append([s + "__film", "rss-fix-l4d", "GOAL VALID", r.get("held"), r["tool_calls"].get("blocked"), vl + " [posed by film straddle]",
             round(sum((x.get("cost_usd") or 0) for x in r["agent_runs"]), 3), r.get("finished"), *suspect(fetch(s + "__film")), "",
             "pending Release B film-through check; posed by film straddle (penetration resolution); not a Level 2 insertion; supersedes the " + s + " row"])
tmp = OUT.with_suffix(".filmtmp")
with open(tmp, "w", newline="") as f: csv.writer(f).writerows(rows)
tmp.replace(OUT); fcntl.flock(lk, fcntl.LOCK_UN)
print("written")
