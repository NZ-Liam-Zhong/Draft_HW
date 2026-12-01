"""triage_summary.py <res/sid>: one JSON line per scene."""
import json, sys
from pathlib import Path
R = Path(sys.argv[1])
def load(p):
    try: return json.loads(p.read_text())
    except Exception: return None
def tail(a):
    p = R / a / "run.log"
    return p.read_text()[-300:] if p.exists() else "no log"
o = {"sid": R.name}
if (R / "md5_note.txt").exists(): o["md5_note"] = "unverified"
neg = load(R / "NEG" / "negative_control.json")
if neg is None: o["neg_error"] = tail("NEG")
else:
    n = neg.get("negative_control") or {}
    o["neg_checks"] = [[c["check"].get("measure"), (c["check"].get("args") or {}).get("a") or (c["check"].get("args") or {}).get("prefix") or "", c.get("value"), c.get("pass")] for c in neg.get("checks") or []]
    o["neg_already_passing"] = n.get("core_already_passing"); o["neg_no_clear_margin"] = n.get("core_failing_without_clear_margin")
    o["neg_conj"] = n.get("core_conjunction_passes_at_start"); o["neg_error"] = neg.get("error")
st = load(R / "SETTLE" / "goal_settle_result.json")
if st is None: o["settle_ok"] = False; o["settle_error"] = tail("SETTLE")
else:
    g = st.get("goal_settle") or {}
    o["settle_ok"] = bool((R / "settled_goal" / "goal.json").exists()) and not g.get("errors") and not st.get("error")
    o["settle_hold"] = g.get("core_hold_on_rested"); o["settle_errors"] = g.get("errors") or st.get("error")
    o["settle_worst_moved"] = sorted(((k, v.get("moved_m")) for k, v in (g.get("poses") or {}).items() if isinstance(v, dict)), key=lambda kv: -(kv[1] or 0))[:2]
l1 = load(R / "L1" / "level1_result.json")
if l1 is None: o["l1_error"] = tail("L1") if (R / "L1").exists() else "no L1 (settle failed)"
else:
    cs = l1.get("checks") or []
    o["l1_pass"] = l1.get("pass"); o["core_pass"] = sum(1 for c in cs if c.get("pass") is True); o["core_n"] = len(cs)
    o["checks"] = [[c["check"].get("measure"), (c["check"].get("args") or {}).get("a") or (c["check"].get("args") or {}).get("prefix") or "", c.get("value"), c.get("pass")] for c in cs]
    o["stable"] = l1.get("stable"); o["breaks"] = l1.get("joint_breaks", l1.get("breaks"))
    o["l1_error"] = l1.get("error"); o["unmeasurable"] = [(u.get("i"), str(u.get("why"))[:80]) for u in l1.get("unmeasurable") or []]
    if l1.get("detail_score"): o["detail"] = [l1["detail_score"].get("passed"), l1["detail_score"].get("total")]
print(json.dumps(o))
