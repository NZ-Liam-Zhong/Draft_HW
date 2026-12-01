#!/usr/bin/env python3
"""l1_recheck.py <sid> <dir> <doab_eval md5>: recompute the Level 1 part of the film verdict from a fresh replay
(same rule as fr_one.sh st(): a check passing on the shipped bundle and failing on the patched one is a regression,
unless it is a containment in a film -- a false-pass correction). Rest / bag / completeness criteria are kept."""
import json, sys
s, W, md5 = sys.argv[1:4]
def J(p):
    try: return json.load(open(p))
    except Exception: return None
lb, lp = J(f"{W}/l1_base/level1_result.json"), J(f"{W}/l1_patched/level1_result.json")
if not (lb and lp): print(json.dumps({"scene": s, "l1g": "replay failed"})); sys.exit(1)
summ = lambda r: {"pass": r.get("pass"), "checks": f"{sum(1 for c in r['checks'] if c.get('pass'))}/{len(r['checks'])}",
                  "name_map_error": r.get("name_map_error"), "unmeasurable": r.get("unmeasurable")}
man = J(f"{W}/isaac/manifest.json") or {}
soft = {k.rsplit("/", 1)[-1] for k in (man.get("cloth") or {})}
def film(n): return isinstance(n, str) and (n in soft or any(x.startswith(n + "_") for x in soft))
newly = [(c["check"].get("measure"), (c["check"].get("args") or {}).get("a"), (c["check"].get("args") or {}).get("b"))
         for c0, c in zip(lb["checks"], lp["checks"]) if c0.get("pass") and not c.get("pass")]
other = [x for x in newly if not (x[0] == "containment" and film(x[2]))]
l1reg, fpc = [], None
if lb.get("pass") and not lp.get("pass") or newly:
    if other or (not newly and lb.get("stable") and not lp.get("stable")):
        l1reg = ["L1 check(s) pass->fail beyond film containment: " + str(other or "stability")[:200]]
    else:
        fpc = "only film-containment checks flipped: the saved goal overlaps the film (passes only while film interpenetrates)"
npass = lambda r: sum(1 for c in r.get("checks", []) if c.get("pass"))
for f in ("status.json", "VERIFY.json"):
    v = J(f"{W}/{f}")
    if v is None: continue
    old = v.get("regression") or []
    reg = [x for x in old if not x.startswith("L1 check")] + l1reg
    v["l1_recheck_G"] = {"doab_eval_md5": md5, "pose_map_timeout_s": 600, "previous_regression": old,
                         "previous_level1": v.get("level1") or {"shipped": v.get("l1_base"), "reexport": v.get("l1_patched")},
                         "shipped": summ(lb), "reexport": summ(lp), "newly_failing": newly}
    v["regression"] = reg
    if f == "status.json":
        v["l1_base"], v["l1_patched"] = summ(lb), summ(lp)
        v["l1_newly_failing"] = newly; v["l1_false_pass_correction"] = fpc
    else:
        v["level1"] = {"shipped": summ(lb), "reexport": summ(lp), "false_pass_correction": fpc}
        c = v.setdefault("criteria", {})
        c["no_real_regression"] = not reg
        c["l1_not_worse"] = npass(lp) >= npass(lb) or bool(fpc)
        v["accepted"] = all(c.values()); v["verdict"] = "PASS" if v["accepted"] else "FAIL"
        acc = v["accepted"]
    json.dump(v, open(f"{W}/{f}", "w"), indent=1)
st = J(f"{W}/status.json"); st["accepted"] = acc; st["per_scene_unresolved"] = not acc
json.dump(st, open(f"{W}/status.json", "w"), indent=1)
print(json.dumps({"scene": s, "accepted": acc, "l1": [summ(lb)["checks"], summ(lp)["checks"]], "regression": l1reg,
                  "name_map_error": [bool(lb.get("name_map_error")), bool(lp.get("name_map_error"))]}))
