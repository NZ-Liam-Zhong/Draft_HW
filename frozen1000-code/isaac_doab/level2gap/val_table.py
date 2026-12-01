"""Validation table: level2gap results (bucket done/) vs planner (level2plan) and agent (level2op) results.
Light: reads small JSONs only. Usage: python3 val_table.py PREFIX CMP_JSON"""
import json
import subprocess
import sys

P = sys.argv[1] if len(sys.argv) > 1 else "gs://rss-frozen1000-sync/level2gap_dev"
cmp = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
OTHER = {  # earlier full-task / L2a evidence for groups not in level2plan/level2op
    "egoinfinity__GX011288_2b7b1c1efd23__g0": "agent L2a replay pass (autoscore); planner -",
    "caryx__EM1-0554__g0": "shown in full-task L2 (agent)",
}


def sh(*c):
    return subprocess.run(list(c), capture_output=True, text=True).stdout


urls = [u for u in sh("gcloud", "storage", "ls", f"{P}/done/").split() if u.strip()]
rows = []
for u in sorted(urls):
    try:
        r = json.loads(sh("gcloud", "storage", "cat", u))
    except Exception:  # noqa: BLE001
        continue
    key = f"{r.get('scene')}__g{r.get('group')}"
    c = cmp.get(key, {})
    pl = c.get("level2plan")
    ag = c.get("level2op")
    fmt = lambda x: "-" if not x else ("PASS" if x[0] else ("pass(relaxed)" if x[1] else "fail " + (x[2] or "")))
    tries = [n for n in r.get("nodes") or []]
    last_try = tries[-1]["node"].split(".")[0] if tries else ""
    rows.append((r.get("scene", "")[:44], r.get("group"), (r.get("operation") or "")[:60],
                 "PASS" if r.get("pass_strict") else ("pass(relaxed)" if r.get("pass_relaxed") else "fail"),
                 r.get("failure_label") or "", last_try, str(r.get("detail") or "")[:110],
                 OTHER.get(key) or f"planner {fmt(pl)}; agent {fmt(ag)}"))
print("scene\tK\toperation\tlevel2gap\tlabel\tlast try\tdetail\tvs planner/agent")
for x in rows:
    print("\t".join(map(str, x)))
