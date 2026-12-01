"""f5sum.py TAG... : before/after summary of f5v.sh runs (fixer5)"""
import json, sys, glob, os
H = os.path.expanduser("~/rss/fixes/f5/work")
def js(p):
    try: return json.load(open(p))
    except Exception as e: return {"_err": repr(e)[:80]}
def one(T, w):
    W = f"{H}/{T}/{w}"; s = js(f"{W}/start/measure_start.json"); r = js(f"{W}/rest5/measure_start.json")
    s["start_agreement"] = None if "checks" not in s else not [c for c in s["checks"] if c.get("agrees_with_holds_at_start") is False]
    out = {"start": {k: s.get(k) for k in ("start_agreement", "stable", "finite")} | {"disagree": len([c for c in s.get("checks") or [] if c.get("agrees_with_holds_at_start") is False]), "unmeas": len(s.get("unmeasurable") or [])},
           "rest5": {k: r.get(k) for k in ("finite", "stable")} | {"jb": len(r.get("joint_breaks") or []), "worst": max([x.get("m", 0) for x in r.get("worst_motion_after_settle") or r.get("worst") or [{"m": 0}]])}}
    for g in sorted(glob.glob(f"{W}/l1_*/level1_result.json")):
        l = js(g); ch = l.get("checks") or []
        out[g.split("/")[-2]] = {"pass": l.get("pass"), "stable": l.get("stable"), "checks": f"{sum(1 for c in ch if c.get('pass'))}/{len(ch)}",
                                 "fail": [(c["check"].get("measure"), str((c["check"].get("args") or {}).get("a"))[-28:], round(c.get("value") or 0, 3)) for c in ch if not c.get("pass")][:8],
                                 "values": [round(c.get("value") or 0, 4) for c in ch]}
    return out
def worse(b, a):
    bad = []
    for k in ("start_agreement", "stable", "finite"):
        if b["start"].get(k) and not a["start"].get(k): bad.append("start." + k)
    for k in ("finite", "stable"):
        if b["rest5"].get(k) and not a["rest5"].get(k): bad.append("rest5." + k)
    if a["rest5"]["jb"] > b["rest5"]["jb"]: bad.append("rest5.joint_breaks")
    for k in b:
        if k.startswith("l1_"):
            x, y = b[k], a.get(k, {})
            if x.get("pass") and not y.get("pass"): bad.append(k + ".pass")
            if x.get("stable") and not y.get("stable"): bad.append(k + ".stable")
            nb = int(str(x.get("checks", "0/0")).split("/")[0]); na = int(str(y.get("checks", "0/0")).split("/")[0])
            if na < nb: bad.append(f"{k}.checks {nb}->{na}")
    return bad
res = {}
for T in sys.argv[1:]:
    b, a = one(T, "before"), one(T, "after"); res[T] = {"before": b, "after": a, "worse": worse(b, a)}
    print(T, "WORSE" if res[T]["worse"] else "ok", res[T]["worse"])
    for w in ("before", "after"):
        x = res[T][w]; print("  ", w, "start", x["start"], "rest5", x["rest5"])
        for k in x:
            if k.startswith("l1_"): print("     ", k, x[k]["pass"], x[k]["stable"], x[k]["checks"], x[k]["fail"][:4])
    json.dump(res[T], open(f"{H}/{T}/summary.json", "w"), indent=1)
