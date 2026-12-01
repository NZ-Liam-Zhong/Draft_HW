"""l1_summary.py <level1_result.json> <isaac_check.json> <label>: one line for the packed-bag diagnosis"""
import json, sys
r = json.load(open(sys.argv[1])); c = json.load(open(sys.argv[2])); L = sys.argv[3]
ck = r.get("checks", [])
bag = [(x["check"]["args"].get("a"), round(x["value"], 3) if isinstance(x["value"], (int, float)) else x["value"], x.get("pass"),
        (x.get("detail") or {}).get("pocket")) for x in ck if x["check"].get("measure") == "containment"
       and str((x["check"].get("args") or {}).get("b", "")).startswith("plastic_bag")]
mech = [(x["check"]["args"].get("a"), x["value"]) for x in ck if x["check"].get("measure") == "mechanism_state"]
print(L, "| rest ok", c.get("ok"), "| L1", sum(1 for x in ck if x.get("pass")), "/", len(ck), "| stable", r.get("stable"),
      "| joint_breaks", len(r.get("joint_breaks") or []), "| moved>20mm", r.get("bodies_moved_over_20mm_after_settle"),
      "| worst", str(r.get("worst_motion_after_settle"))[:160], "| seal_strip", str(r.get("seal_strip_motion_after_settle"))[:160],
      "| mech", mech, "| box-in-bag", bag, "| goal_applied", str((r.get("goal_applied") or {}).get("deformables") or (r.get("goal_applied") or {}).get("deformable_points"))[:200])
