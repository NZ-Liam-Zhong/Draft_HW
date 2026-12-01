"""sums.py J SID TWINSRC ENV -> per-arm summary lines + summary.json (f7c tape-snap A/B)."""
import json, sys
from pathlib import Path
J, sid, ts, env = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
out = {"sid": sid, "twin": ts, "env": env, "toolkit": (J / "toolkit_md5.txt").read_text() if (J / "toolkit_md5.txt").exists() else None}
def L(p):
    try: return json.loads(Path(p).read_text())
    except Exception: return None
for v in ("old", "new"):
    d = J / v
    if not d.exists(): continue
    r = {}
    m = L(d / "isaac/manifest.json")
    if m:
        c = m.get("counts", {})
        r["counts"] = {k: c[k] for k in c if any(t in k for t in ("tape_snap", "mechanism", "break_limits", "filtered_pairs"))}
        r["tape_snaps"] = [x["name"] for x in m.get("mechanisms", []) if (x.get("params") or {}).get("tape_snap")]
    ck = L(d / "isaac/isaac_check.json")
    if ck: r["check"] = {k: ck.get(k) for k in ("ok", "strict_ok", "rigid_ok", "deformables_ok", "mechanisms_ok", "finite", "max_rest_drift_m", "n_bodies_over_rest_tol")}
    if ck: r["check_joint_breaks"] = ck.get("joint_break_events")
    l1 = L(d / "l1/level1_result.json")
    if l1:
        cs = l1.get("checks", [])
        r["l1"] = {"pass": l1.get("pass"), "n": f"{sum(1 for x in cs if x.get('pass'))}/{len(cs)}", "stable": l1.get("stable"),
                   "joint_breaks": [b.get("jointPath") for b in (l1.get("joint_breaks") or [])],
                   "fails": [(x["check"].get("measure"), json.dumps(x["check"].get("args"))[:80], x.get("value")) for x in cs if not x.get("pass")]}
    out[v] = r
    print(f"{v}: tape_snaps={r.get('tape_snaps')} counts={r.get('counts')}")
    print(f"{v}: check={r.get('check')} check_breaks={r.get('check_joint_breaks')}")
    print(f"{v}: L1={r.get('l1')}")
(J / "summary.json").write_text(json.dumps(out, indent=1, default=str))
t = J / "times.txt"
if t.exists(): print("times:", " ".join(t.read_text().split()))
