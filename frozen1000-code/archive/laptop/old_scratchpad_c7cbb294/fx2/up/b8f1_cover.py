"""b8f1_cover.py STAGED_DOAB : cover every native final condition of raw_b8f1b53fb677 (fixer2, 2026-11-13)."""
import json, sys, copy
from pathlib import Path
D = Path(sys.argv[1]); t = json.loads((D / "task_rss.json").read_text())
t["success"]["checks"] = [c for c in t["success"]["checks"] if not c.get("cover_fixer2")]
tmpl = next(c for c in t["success"]["checks"] if c["measure"] == "containment" and "fan_box_4" in c["args"]["a"])
for k in (1, 2):
    c = copy.deepcopy(tmpl); c["args"]["a"] = f"/World/scene_0/asset_fan_box_{k}/base_link"
    c["args"]["b"]["z_range"] = [tmpl["args"]["b"]["z_range"][0], -0.0975]   # any resting face (standing: origin ~0.106 world)
    c["pred_args"] = [f"fan_box_{k}", "shipping_box"]; c["cover_fixer2"] = True; c.pop("holds_at_start", None)
    c["source"] = (f"native final condition inside(fan_box_{k}, shipping_box) (it starts inside, standing; must stay there). Same "
                   "cavity xy as fan_box_4 (same 92x64x180 carton); z up to a standing carton's origin (0.12 world)")
    t["success"]["checks"].append(c)
t["native_coverage_fixer2"] = {
    "inside(fan_box_{7,5,6,4,3}, shipping_box)": "5 containment checks (converter)",
    "nextto(...) x4": "4 measured distance checks (round 4)",
    "inside(fan_box_1, shipping_box), inside(fan_box_2, shipping_box)": "2 containment checks (added)",
    "not grasped(task_robot, fan_box_{7,5,6,4,3})": "excluded_actor_clause: a robot-grasp state, not scene geometry; a goal-state check cannot measure it (Level 2 checks release)"}
(D / "task_rss.json").write_text(json.dumps(t, indent=1)); print(len(t["success"]["checks"]), "checks")
