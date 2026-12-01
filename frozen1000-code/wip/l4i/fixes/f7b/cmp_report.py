"""cmp_report.py: one JSON line per finished scene in ~/rss/fixes/f7b/cmp: old vs crease-on Level 1."""
import json, os, glob, re
for D in sorted(glob.glob(os.path.expanduser("~/rss/fixes/f7b/cmp/*"))):
    if not os.path.exists(D + "/done"): continue
    row = dict(sid=os.path.basename(D), grp=open(D + "/done").read().strip())
    try: cj = json.load(open(D + "/crease.json")); row["sheets"] = len(cj["sheets"]); row["unmatched"] = cj["unmatched"]
    except Exception as e: row["sheets"] = f"ERR {e}"
    log = open(D + "/on.log", errors="ignore").read() if os.path.exists(D + "/on.log") else ""
    m = re.search(r"CREASE_REPORT (.*)", log)
    rep = json.loads(m.group(1)) if m else None
    row["creased"] = None if rep is None else [(r.get("path", "").rsplit("/", 1)[-1], r.get("yielded")) for r in rep]
    for k in ("old", "on"):
        try:
            r = json.load(open(f"{D}/{k}/level1_result.json"))
            row[k] = dict(p=r.get("pass"), cp=r.get("checks_pass"), st=r.get("stable"), dg=r.get("deformable_goal_ok"),
                          ch=[c.get("pass") for c in r.get("checks") or []], fin=r.get("finite"))
        except Exception as e:
            row[k] = f"MISSING ({'Traceback' in open(f'{D}/{k}.log', errors='ignore').read() if os.path.exists(f'{D}/{k}.log') else 'nolog'})"
    o, n = row["old"], row["on"]
    if isinstance(o, dict) and isinstance(n, dict):
        worse = []
        for k in ("p", "cp", "st", "dg", "fin"):
            if o[k] is True and n[k] is False: worse.append(k)
        worse += [f"check{i}" for i, (a, b) in enumerate(zip(o["ch"], n["ch"])) if a is True and b is False]
        better = [k for k in ("p", "cp", "st", "dg") if o[k] is False and n[k] is True]
        row["verdict"] = "WORSE " + ",".join(worse) if worse else ("better " + ",".join(better) if better else "same")
    else:
        row["verdict"] = "INCOMPLETE"
    print(json.dumps(row))
