"""cmp_sum.py: per scene base vs dev level1 rows (jsonl on stdout)."""
import glob, json, os
rows = []
for d in sorted(glob.glob(os.path.expanduser("~/rss/fx7d/cmp/*/"))):
    sid = d.rstrip("/").split("/")[-1]
    row = {"sid": sid, "done": os.path.exists(d + "done")}
    for v in ("base", "dev"):
        f = d + v + "/level1_result.json"
        if not os.path.exists(f):
            row[v] = None
            continue
        r = json.load(open(f))
        ch = r.get("checks") or []
        dv = r.get("deformable_goal_vs_written") or {}
        row[v] = {"pass": r.get("pass"), "checks_pass": r.get("checks_pass"), "n_pass": sum(bool(c.get("pass")) for c in ch),
                  "n": len(ch), "stable": r.get("stable"), "deformable_goal_ok": r.get("deformable_goal_ok"),
                  "collapsed": sorted(k for k, x in dv.items() if isinstance(x, dict) and x.get("collapsed")),
                  "tet_vol": {k: x.get("tet_volume_ratio_median") for k, x in dv.items() if isinstance(x, dict) and "tet_volume_ratio_median" in x},
                  "failing": [c["check"].get("measure") + ":" + str(c["check"].get("args", {}).get("a")) for c in ch if not c.get("pass")],
                  "moved20": len(r.get("bodies_moved_over_20mm_after_settle") or []), "errors": (r.get("goal_applied") or {}).get("errors"),
                  "bind": (r.get("volume_bind_pose") or {}).get("rescale_avoided")}
    b, n = row.get("base"), row.get("dev")
    if b and n:
        worse = (b["pass"] and not n["pass"]) or n["n_pass"] < b["n_pass"] or (b["stable"] and not n["stable"]) \
            or (b["deformable_goal_ok"] and n["deformable_goal_ok"] is False)
        better = (n["pass"] and not b["pass"]) or n["n_pass"] > b["n_pass"] or (n["stable"] and not b["stable"]) \
            or (n["deformable_goal_ok"] and b["deformable_goal_ok"] is False)
        row["verdict"] = "WORSE" if worse and not better else "MIXED" if worse and better else "BETTER" if better else "SAME"
    rows.append(row)
for r in rows:
    print(json.dumps(r))
