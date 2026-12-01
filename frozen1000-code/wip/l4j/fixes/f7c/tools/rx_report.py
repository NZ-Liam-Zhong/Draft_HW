"""fx7c: DECISION B rerun report: per scene old_px / newx / restx: rest check + every L1 run (n passed, stable, breaks)."""
import json, os, glob
F = os.path.expanduser("~/rss/fixes/f7c/cmp")
def J(p):
    try: return json.load(open(p))
    except Exception: return None
def side(S, V):
    c = J(f"{F}/{S}/{V}/isaac/isaac_check.json"); runs = []
    for p in sorted(glob.glob(f"{F}/{S}/{V}/l1/level1_result.json") + glob.glob(f"{F}/{S}/{V}/l1r_*/level1_result.json")):
        l = J(p)
        if l: runs.append((sum(1 for x in l["checks"] if x.get("pass")), len(l["checks"]), l.get("stable"), len(l.get("joint_breaks") or [])))
    return {"rest_ok": c and c.get("ok"), "over": c and c.get("n_bodies_over_rest_tol"), "drift": c and round(1000 * (c.get("max_rest_drift_m") or 0)),
            "peak": c and round(1000 * max([x.get("peak_point_motion_m") or 0 for x in c.get("deformables") or []] or [0])), "runs": runs}
def fmt(d):
    r = " ".join(f"{n}{'' if st else 'u'}{'b%d' % b if b else ''}" for n, t, st, b in d["runs"])
    return f"rest {'ok' if d['rest_ok'] else 'FAIL'}({d['over']},{d['drift']}mm,pk{d['peak']}) L1[{r}]"
out = []
for m in sorted(glob.glob(F + "/*/RXDONE")):
    S = m.split("/")[-2]; o, n, x = side(S, "old_px"), side(S, "newx"), side(S, "restx")
    tot = o["runs"][0][1] if o["runs"] else None
    mean = lambda d: sum(r[0] for r in d["runs"]) / len(d["runs"]) if d["runs"] else None
    v = "?"
    if mean(o) is not None and mean(x) is not None:
        worse = (o["rest_ok"] and not x["rest_ok"]) or mean(x) < mean(o) - 0.5 or (all(r[2] for r in o["runs"]) and not all(r[2] for r in x["runs"])) \
            or max(r[3] for r in x["runs"]) > max(r[3] for r in o["runs"])
        better = (not o["rest_ok"] and x["rest_ok"]) or mean(x) > mean(o) + 0.5
        v = "WORSE" if worse else ("BETTER" if better else "same")
    out.append({"sid": S, "verdict": v, "old": o, "newx": n, "restx": x})
    print(f"{S.split('__')[-1][:12]:12s} /{tot} {v:6s} | old {fmt(o)} | new {fmt(n)} | rest {fmt(x)}")
json.dump(out, open(os.path.expanduser("~/rss/fixes/f7c/rx_report.json"), "w"), indent=1)
from collections import Counter; print(Counter(r["verdict"] for r in out))
